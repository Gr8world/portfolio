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
    @patch("core.views._send_brevo_contact_email")
    def test_success_marks_notification_sent_without_changing_enquiry_status(self, send_mail):
        send_mail.return_value = {"messageId": "test-message"}

        sent = _send_contact_notification(self.enquiry)

        self.assertTrue(sent)
        self.enquiry.refresh_from_db()
        self.assertEqual(self.enquiry.email_status, "sent")
        self.assertEqual(self.enquiry.email_attempts, 1)
        self.assertIsNotNone(self.enquiry.email_sent_at)
        self.assertEqual(self.enquiry.status, "new")
        send_mail.assert_called_once()

    @override_settings(CONTACT_NOTIFICATION_EMAILS="team@example.com")
    @patch("core.views._send_brevo_contact_email", side_effect=RuntimeError("Brevo unavailable"))
    def test_failure_is_recorded_without_deleting_enquiry(self, send_mail):
        sent = _send_contact_notification(self.enquiry)

        self.assertFalse(sent)
        self.enquiry.refresh_from_db()
        self.assertEqual(self.enquiry.email_status, "failed")
        self.assertEqual(self.enquiry.email_attempts, 1)
        self.assertIn("Brevo unavailable", self.enquiry.email_error)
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


class WebsiteFormValidationTests(TestCase):
    def test_contact_form_rejects_incomplete_email_domains(self):
        from .forms import ContactForm

        for email in ("visitor@gmail", "visitor@", "@gmail.com", "visitor@gmail.c"):
            form = ContactForm(data={
                "name": "Test Visitor",
                "email": email,
                "phone": "",
                "subject": "Website enquiry",
                "message": "Please contact me about a project.",
            })
            self.assertFalse(form.is_valid(), email)
            self.assertIn("email", form.errors)

    def test_contact_form_accepts_complete_email_and_valid_data(self):
        from .forms import ContactForm

        form = ContactForm(data={
            "name": "Test Visitor",
            "email": "visitor@gmail.com",
            "phone_country": "IN|91",
            "phone": "9876543210",
            "subject": "Website enquiry",
            "message": "Please contact me about a project.",
        })
        self.assertTrue(form.is_valid(), form.errors)

    def test_contact_post_does_not_save_invalid_email(self):
        response = self.client.post("/contact/", {
            "name": "Test Visitor",
            "email": "visitor@gmail",
            "phone": "",
            "subject": "Test",
            "message": "This message should not be saved.",
        })
        self.assertEqual(response.status_code, 400)
        self.assertEqual(ContactMessage.objects.count(), 0)

    def test_testimonial_rejects_too_short_review(self):
        from .forms import PublicTestimonialForm

        form = PublicTestimonialForm(data={
            "name": "Test Visitor",
            "position": "Developer",
            "company": "",
            "message": "Short",
            "rating": "5",
        })
        self.assertFalse(form.is_valid())
        self.assertIn("message", form.errors)

    def test_career_application_rejects_incomplete_email(self):
        from .forms import CareerApplicationForm
        from django.core.files.uploadedfile import SimpleUploadedFile

        form = CareerApplicationForm(data={
            "full_name": "Test Candidate",
            "email": "candidate@gmail",
            "phone": "",
            "cover_letter": "",
        }, files={
            "resume": SimpleUploadedFile("resume.pdf", b"%PDF-1.7 test content", content_type="application/pdf")
        })
        self.assertFalse(form.is_valid())
        self.assertIn("email", form.errors)

    def test_career_application_rejects_fake_pdf_signature(self):
        from .forms import CareerApplicationForm
        from django.core.files.uploadedfile import SimpleUploadedFile

        form = CareerApplicationForm(data={
            "full_name": "Test Candidate",
            "email": "candidate@gmail.com",
            "phone": "",
            "cover_letter": "",
        }, files={
            "resume": SimpleUploadedFile("resume.pdf", b"this is not a PDF", content_type="application/pdf")
        })
        self.assertFalse(form.is_valid())
        self.assertIn("resume", form.errors)

    def test_contact_form_rejects_phone_with_more_than_15_digits(self):
        from .forms import ContactForm

        form = ContactForm(data={
            "name": "Test Visitor",
            "email": "visitor@gmail.com",
            "phone_country": "IN|91",
            "phone": "1234567890123456",
            "subject": "",
            "message": "Please contact me about a project.",
        })
        self.assertFalse(form.is_valid())
        self.assertIn("phone", form.errors)

    def test_contact_form_normalizes_indian_number_with_country_selector(self):
        from .forms import ContactForm
        form = ContactForm(data={"name":"Test Visitor","email":"visitor@gmail.com","phone_country":"IN|91","phone":"9876543210","subject":"","message":"Please contact me about a project."})
        self.assertTrue(form.is_valid(), form.errors)
        self.assertEqual(form.cleaned_data["phone"], "+919876543210")

    def test_contact_form_rejects_number_for_wrong_selected_country(self):
        from .forms import ContactForm
        form = ContactForm(data={"name":"Test Visitor","email":"visitor@gmail.com","phone_country":"US|1","phone":"1234567890","subject":"","message":"Please contact me about a project."})
        self.assertFalse(form.is_valid())
        self.assertIn("phone", form.errors)

    def test_contact_form_allows_optional_blank_phone(self):
        from .forms import ContactForm
        form = ContactForm(data={"name":"Test Visitor","email":"visitor@gmail.com","phone_country":"","phone":"","subject":"","message":"Please contact me about a project."})
        self.assertTrue(form.is_valid(), form.errors)

    def test_indian_mobile_rejects_invalid_starting_digit(self):
        from .forms import ContactForm
        form = ContactForm(data={"name":"Test Visitor","email":"visitor@gmail.com","phone_country":"IN|91","phone":"5876543210","subject":"","message":"Please contact me about a project."})
        self.assertFalse(form.is_valid())
        self.assertIn("phone", form.errors)

    def test_indian_mobile_rejects_eleven_digits(self):
        from .forms import ContactForm
        form = ContactForm(data={"name":"Test Visitor","email":"visitor@gmail.com","phone_country":"IN|91","phone":"98765432101","subject":"","message":"Please contact me about a project."})
        self.assertFalse(form.is_valid())
        self.assertIn("phone", form.errors)

    def test_indian_mobile_accepts_valid_ten_digit_number(self):
        from .forms import ContactForm
        form = ContactForm(data={"name":"Test Visitor","email":"visitor@gmail.com","phone_country":"IN|91","phone":"9876543210","subject":"","message":"Please contact me about a project."})
        self.assertTrue(form.is_valid(), form.errors)
        self.assertEqual(form.cleaned_data["phone"], "+919876543210")


class SharedBackendValidationServiceTests(TestCase):
    def test_email_service_rejects_missing_domain_suffix(self):
        from django.core.exceptions import ValidationError
        from .services.validation import validate_email_address
        with self.assertRaises(ValidationError):
            validate_email_address("visitor@gmail")

    def test_email_service_normalizes_valid_address(self):
        from .services.validation import validate_email_address
        self.assertEqual(validate_email_address(" Visitor@Gmail.com "), "visitor@gmail.com")

    def test_indian_phone_service_requires_valid_mobile_prefix(self):
        from django.core.exceptions import ValidationError
        from .services.validation import validate_phone_number
        with self.assertRaises(ValidationError):
            validate_phone_number("5876543210", region="IN", calling_code="91")

    def test_indian_phone_service_returns_e164(self):
        from .services.validation import validate_phone_number
        self.assertEqual(validate_phone_number("9876543210", region="IN", calling_code="91"), "+919876543210")

    def test_generic_phone_service_rejects_more_than_15_digits(self):
        from django.core.exceptions import ValidationError
        from .services.validation import validate_phone_number
        with self.assertRaises(ValidationError):
            validate_phone_number("1234567890123456")
