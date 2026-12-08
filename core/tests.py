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
