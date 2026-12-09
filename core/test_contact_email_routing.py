from types import SimpleNamespace
from unittest.mock import patch

from django.test import TestCase, override_settings

from .models import ContactMessage
from .views import _send_contact_notification


class ContactNotificationReplyRoutingTests(TestCase):
    @override_settings(
        CONTACT_NOTIFICATION_EMAILS="contact@arbeox.in,imam@arbeox.in,shoaib@arbeox.in"
    )
    @patch("core.views.SiteConfiguration.load", return_value=SimpleNamespace(logo=None))
    @patch("core.views._send_zoho_mail_api")
    def test_notification_reply_to_is_visitor_and_internal_team_is_bcc(
        self, send_mail, _site_config
    ):
        enquiry = ContactMessage.objects.create(
            name="Website Visitor",
            email="visitor@example.com",
            subject="New website enquiry",
            message="I would like to discuss a project.",
        )

        result = _send_contact_notification(enquiry)

        self.assertTrue(result)
        send_mail.assert_called_once()
        args, kwargs = send_mail.call_args
        self.assertEqual(args[2], ["contact@arbeox.in"])
        self.assertEqual(kwargs["reply_to"], "visitor@example.com")
        self.assertEqual(
            kwargs["bcc_recipients"],
            ["imam@arbeox.in", "shoaib@arbeox.in"],
        )
        enquiry.refresh_from_db()
        self.assertEqual(enquiry.email_status, "sent")

    @override_settings(CONTACT_NOTIFICATION_EMAILS="contact@arbeox.in")
    @patch("core.views.SiteConfiguration.load", return_value=SimpleNamespace(logo=None))
    @patch("core.views._send_zoho_mail_api")
    def test_single_internal_recipient_still_sets_visitor_reply_to(
        self, send_mail, _site_config
    ):
        enquiry = ContactMessage.objects.create(
            name="Website Visitor",
            email="visitor@example.com",
            subject="Project enquiry",
            message="Please contact me.",
        )

        result = _send_contact_notification(enquiry)

        self.assertTrue(result)
        _, kwargs = send_mail.call_args
        self.assertEqual(kwargs["reply_to"], "visitor@example.com")
        self.assertEqual(kwargs["bcc_recipients"], [])
