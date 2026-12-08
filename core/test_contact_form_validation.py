from django.test import TestCase

from .forms import ContactForm
from .models import ContactFormValidationSettings


class ContactFormValidationTests(TestCase):
    def valid_payload(self, **overrides):
        payload = {
            "name": "Jane Doe",
            "email": "jane@example.com",
            "phone_country": "IN|91",
            "phone": "",
            "subject": "Project enquiry",
            "message": "I would like to discuss a new website project.",
        }
        payload.update(overrides)
        return payload

    def test_full_name_with_internal_space_is_valid(self):
        form = ContactForm(data=self.valid_payload())
        self.assertTrue(form.is_valid(), form.errors)

    def test_name_with_digits_is_rejected(self):
        form = ContactForm(data=self.valid_payload(name="Jane123 Doe"))
        self.assertFalse(form.is_valid())
        self.assertIn("name", form.errors)

    def test_whitespace_only_name_is_rejected(self):
        form = ContactForm(data=self.valid_payload(name="     "))
        self.assertFalse(form.is_valid())
        self.assertIn("name", form.errors)

    def test_short_message_is_rejected(self):
        form = ContactForm(data=self.valid_payload(message="Hi"))
        self.assertFalse(form.is_valid())
        self.assertIn("message", form.errors)

    def test_dashboard_message_minimum_is_used_by_backend(self):
        rules = ContactFormValidationSettings.load()
        rules.message_min_length = 25
        rules.save()
        form = ContactForm(data=self.valid_payload(message="A short message."))
        self.assertFalse(form.is_valid())
        self.assertIn("message", form.errors)

    def test_invalid_email_domain_is_rejected(self):
        form = ContactForm(data=self.valid_payload(email="jane@-example.com"))
        self.assertFalse(form.is_valid())
        self.assertIn("email", form.errors)
