from unittest.mock import patch

from django.test import TestCase, override_settings

from .models import ContactMessage
from .views import _send_contact_notification


class ContactNotificationTrackingTests(TestCase):
    def setUp(self):
        self.enquiry = ContactMessage.objects.create(
            name="Test Visitor",
            email="visitor@example.com",
            subject="Website enquiry",
            message="Please contact me.",
        )

    @override_settings(CONTACT_NOTIFICATION_EMAILS="team@example.com")
    @patch("core.views._send_zoho_mail_api")
    def test_success_marks_notification_sent_without_changing_enquiry_status(self, send_mail):
        send_mail.return_value = {"status": {"code": "200"}}

        sent = _send_contact_notification(self.enquiry)

        self.assertTrue(sent)
        self.enquiry.refresh_from_db()
        self.assertEqual(self.enquiry.email_status, "sent")
        self.assertEqual(self.enquiry.email_attempts, 1)
        self.assertIsNotNone(self.enquiry.email_sent_at)
        self.assertEqual(self.enquiry.status, "new")
        send_mail.assert_called_once()

    @override_settings(CONTACT_NOTIFICATION_EMAILS="team@example.com")
    @patch("core.views._send_zoho_mail_api", side_effect=RuntimeError("Zoho unavailable"))
    def test_failure_is_recorded_without_deleting_enquiry(self, send_mail):
        sent = _send_contact_notification(self.enquiry)

        self.assertFalse(sent)
        self.enquiry.refresh_from_db()
        self.assertEqual(self.enquiry.email_status, "failed")
        self.assertEqual(self.enquiry.email_attempts, 1)
        self.assertIn("Zoho unavailable", self.enquiry.email_error)
        self.assertTrue(ContactMessage.objects.filter(pk=self.enquiry.pk).exists())

    @override_settings(CONTACT_NOTIFICATION_EMAILS="")
    def test_missing_recipients_marks_notification_failed(self):
        sent = _send_contact_notification(self.enquiry)

        self.assertFalse(sent)
        self.enquiry.refresh_from_db()
        self.assertEqual(self.enquiry.email_status, "failed")
        self.assertEqual(self.enquiry.email_attempts, 1)
        self.assertIn("No notification recipients", self.enquiry.email_error)

    @override_settings(CONTACT_NOTIFICATION_EMAILS="team@example.com")
    @patch("core.views._send_zoho_mail_api")
    def test_already_sending_notification_is_not_dispatched_again(self, send_mail):
        ContactMessage.objects.filter(pk=self.enquiry.pk).update(email_status="sending")

        sent = _send_contact_notification(self.enquiry)

        self.assertFalse(sent)
        send_mail.assert_not_called()
        self.enquiry.refresh_from_db()
        self.assertEqual(self.enquiry.email_status, "sending")
        self.assertEqual(self.enquiry.email_attempts, 0)


    @override_settings(
        CONTACT_NOTIFICATION_EMAILS="contact@arbeox.in,imam@arbeox.in",
        BREVO_API_KEY="test-brevo-key",
        CONTACT_NOTIFICATION_SENDER_MAP={
            "contact@arbeox.in": "shoaib@arbeox.in",
            "imam@arbeox.in": "imam@arbeox.in",
        },
    )
    @patch("core.views.EmailMultiAlternatives")
    def test_brevo_sends_each_inbox_with_its_own_sender_and_visitor_reply_to(self, email_class):
        sent = _send_contact_notification(self.enquiry)

        self.assertTrue(sent)
        self.assertEqual(email_class.call_count, 2)
        first = email_class.call_args_list[0].kwargs
        second = email_class.call_args_list[1].kwargs
        self.assertEqual(first["from_email"], "shoaib@arbeox.in")
        self.assertEqual(first["to"], ["contact@arbeox.in"])
        self.assertEqual(first["reply_to"], ["visitor@example.com"])
        self.assertEqual(second["from_email"], "imam@arbeox.in")
        self.assertEqual(second["to"], ["imam@arbeox.in"])
        self.assertEqual(second["reply_to"], ["visitor@example.com"])
        self.assertEqual(email_class.return_value.send.call_count, 2)
