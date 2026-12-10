from django.test import SimpleTestCase

from .forms import PublicTestimonialForm


class PublicTestimonialValidationTests(SimpleTestCase):
    def make_form(self, **overrides):
        data = {
            "name": "Aisha Khan",
            "position": "Senior Engineer",
            "company": "3M Company",
            "message": "Great service and support.",
            "rating": "5",
        }
        data.update(overrides)
        return PublicTestimonialForm(data=data)

    def test_valid_testimonial_accepts_company_name_with_digits(self):
        form = self.make_form()
        self.assertTrue(form.is_valid(), form.errors)

    def test_name_rejects_digits(self):
        form = self.make_form(name="Aisha123")
        self.assertFalse(form.is_valid())
        self.assertIn("name", form.errors)

    def test_position_rejects_random_alphanumeric_value(self):
        form = self.make_form(position="7283893uei")
        self.assertFalse(form.is_valid())
        self.assertIn("position", form.errors)

    def test_position_accepts_common_role_punctuation(self):
        form = self.make_form(position="Co-founder & CEO")
        self.assertTrue(form.is_valid(), form.errors)

    def test_company_rejects_numeric_only_value(self):
        form = self.make_form(company="123456")
        self.assertFalse(form.is_valid())
        self.assertIn("company", form.errors)

    def test_company_is_optional(self):
        form = self.make_form(company="")
        self.assertTrue(form.is_valid(), form.errors)

    def test_review_requires_at_least_ten_characters(self):
        form = self.make_form(message="Hhwhwj")
        self.assertFalse(form.is_valid())
        self.assertIn("message", form.errors)

    def test_review_rejects_more_than_three_thousand_characters(self):
        form = self.make_form(message="x" * 3001)
        self.assertFalse(form.is_valid())
        self.assertIn("message", form.errors)
