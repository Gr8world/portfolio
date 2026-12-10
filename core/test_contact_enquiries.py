from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from .models import ContactMessage, DashboardUserProfile


class ContactMessageDashboardTests(TestCase):
    def setUp(self):
        user_model = get_user_model()
        self.admin = user_model.objects.create_user(
            username="contact-admin",
            password="test-password",
            is_staff=True,
        )
        DashboardUserProfile.objects.create(
            user=self.admin,
            phone="+919876543210",
            email_verified=True,
            role=DashboardUserProfile.ROLE_ENQUIRY,
        )
        self.client.force_login(self.admin)
        self.message = ContactMessage.objects.create(
            name="Test Visitor",
            email="visitor@example.com",
            subject="Website enquiry",
            message="Please contact me.",
        )
        self.detail_url = reverse(
            "dashboard_contact_message_detail",
            kwargs={"pk": self.message.pk},
        )

    def test_opening_new_enquiry_marks_it_read_not_replied(self):
        response = self.client.get(self.detail_url)
        self.assertEqual(response.status_code, 200)
        self.message.refresh_from_db()
        self.assertEqual(self.message.status, "read")
        self.assertTrue(self.message.is_read)
        self.assertIsNotNone(self.message.read_at)
        self.assertEqual(self.message.read_by, self.admin)
        self.assertIsNone(self.message.replied_at)
        self.assertEqual(self.message.email_status, "pending")

    def test_recording_reply_does_not_change_email_notification_status(self):
        response = self.client.post(
            self.detail_url,
            {
                "action": "reply",
                "reply_method": "phone",
                "reply_message": "Called the visitor and discussed the requirement.",
                "reply_notes": "Follow up next week.",
            },
        )
        self.assertRedirects(response, self.detail_url)
        self.message.refresh_from_db()
        self.assertEqual(self.message.status, "replied")
        self.assertEqual(self.message.reply_method, "phone")
        self.assertEqual(self.message.replied_by, self.admin)
        self.assertIsNotNone(self.message.replied_at)
        self.assertEqual(self.message.email_status, "pending")

    def test_status_cannot_be_set_to_replied_without_a_reply_record(self):
        response = self.client.post(
            self.detail_url,
            {"action": "status", "status": "replied"},
            follow=True,
        )
        self.assertEqual(response.status_code, 200)
        self.message.refresh_from_db()
        self.assertNotEqual(self.message.status, "replied")
        self.assertIsNone(self.message.replied_at)

    def test_invalid_reply_method_does_not_mark_enquiry_replied(self):
        response = self.client.post(
            self.detail_url,
            {
                "action": "reply",
                "reply_method": "telegram",
                "reply_message": "We replied.",
            },
            follow=True,
        )
        self.assertEqual(response.status_code, 200)
        self.message.refresh_from_db()
        self.assertNotEqual(self.message.status, "replied")
        self.assertIsNone(self.message.replied_at)

    def test_contact_list_edit_action_redirects_to_detail_screen(self):
        response = self.client.get(
            reverse(
                "dashboard_collection_edit",
                kwargs={"key": "contact-messages", "pk": self.message.pk},
            )
        )
        self.assertRedirects(response, self.detail_url)
