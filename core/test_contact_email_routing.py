from types import SimpleNamespace
from unittest.mock import patch

from django.test import TestCase, override_settings

from .models import ContactMessage
from .views import _send_contact_notification


class ContactNotificationReplyRoutingTests(TestCase):
    def make_enquiry(self):
        return ContactMessage.objects.create(
            name="Website Visitor",
            email="visitor@example.com",
            subject="New website enquiry",
            message="I would like to discuss a project.",
        )

    @override_settings(
        CONTACT_NOTIFICATION_EMAILS="contact@arbeox.in,imam@arbeox.in,shoaib@arbeox.in",
        BREVO_API_KEY="test-brevo-key",
        BREVO_SENDER_EMAIL="contact@arbeox.in",
    )
    @patch("core.views.SiteConfiguration.load", return_value=SimpleNamespace(logo=None))
    @patch("core.views._send_brevo_contact_email")
    def test_brevo_notification_sets_visitor_reply_to_and_hides_team_recipients(
        self, send_mail, _site_config
    ):
        enquiry = self.make_enquiry()

        result = _send_contact_notification(enquiry)

        self.assertTrue(result)
        send_mail.assert_called_once()
        args, kwargs = send_mail.call_args
        self.assertEqual(args[2], ["contact@arbeox.in"])
        self.assertEqual(kwargs["reply_to"], "visitor@example.com")
        self.assertEqual(kwargs["reply_name"], "Website Visitor")
        self.assertEqual(
            kwargs["bcc_recipients"],
            ["imam@arbeox.in", "shoaib@arbeox.in"],
        )
        enquiry.refresh_from_db()
        self.assertEqual(enquiry.email_status, "sent")

    @override_settings(
        CONTACT_NOTIFICATION_EMAILS="contact@arbeox.in",
        BREVO_API_KEY="test-brevo-key",
        BREVO_SENDER_EMAIL="contact@arbeox.in",
    )
    @patch("core.views.SiteConfiguration.load", return_value=SimpleNamespace(logo=None))
    @patch("core.views._send_brevo_contact_email")
    def test_single_recipient_still_sets_visitor_reply_to(self, send_mail, _site_config):
        enquiry = self.make_enquiry()

        result = _send_contact_notification(enquiry)

        self.assertTrue(result)
        _, kwargs = send_mail.call_args
        self.assertEqual(kwargs["reply_to"], "visitor@example.com")
        self.assertEqual(kwargs["bcc_recipients"], [])

    @override_settings(
        CONTACT_NOTIFICATION_EMAILS="contact@arbeox.in",
        BREVO_API_KEY="",
        BREVO_SENDER_EMAIL="contact@arbeox.in",
    )
    @patch("core.views.SiteConfiguration.load", return_value=SimpleNamespace(logo=None))
    @patch("core.views._send_brevo_contact_email")
    def test_missing_brevo_key_marks_only_contact_notification_failed(
        self, send_mail, _site_config
    ):
        enquiry = self.make_enquiry()

        result = _send_contact_notification(enquiry)

        self.assertFalse(result)
        send_mail.assert_called_once()
        enquiry.refresh_from_db()
        self.assertEqual(enquiry.email_status, "failed")
        self.assertIn("BREVO_API_KEY", enquiry.email_error)
