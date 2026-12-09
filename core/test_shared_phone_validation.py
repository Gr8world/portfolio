import json

import phonenumbers
from django.test import TestCase
from django.urls import reverse

from .services.validation import get_phone_country_data, validate_selected_phone_number


class SharedPhoneValidationTests(TestCase):
    def test_mobile_metadata_and_examples_cover_every_supported_country(self):
        _, countries = get_phone_country_data()
        self.assertGreater(len(countries), 200)
        united_states = next((item for item in countries if item["region"] == "US"), None)
        self.assertIsNotNone(united_states)
        self.assertIn("USA", united_states["search_terms"])
        self.assertIn("United States (USA)", united_states["label"])
        for country in countries:
            with self.subTest(country=country["region"]):
                self.assertGreaterEqual(country["max_length"], 1)
                self.assertLessEqual(country["max_length"], 15)
                self.assertTrue(country["allowed_lengths"])
                self.assertLessEqual(len(country["example"]), country["max_length"])
                normalized = validate_selected_phone_number(
                    country["example"],
                    country["value"],
                )
                self.assertTrue(normalized.startswith("+" + country["calling_code"]))

    def test_indian_mobile_is_normalized_to_e164(self):
        example = phonenumbers.example_number_for_type(
            "IN", phonenumbers.PhoneNumberType.MOBILE
        )
        national_number = phonenumbers.national_significant_number(example)
        normalized = validate_selected_phone_number(national_number, "IN|91")
        self.assertTrue(normalized.startswith("+91"))
        self.assertEqual(
            normalized,
            phonenumbers.format_number(example, phonenumbers.PhoneNumberFormat.E164),
        )

    def test_wrong_indian_prefix_is_rejected(self):
        with self.assertRaises(Exception):
            validate_selected_phone_number("4566616964", "IN|91")

    def test_country_code_token_is_verified(self):
        with self.assertRaises(Exception):
            validate_selected_phone_number("9876543210", "IN|44")

    def test_api_uses_the_same_backend_phone_service(self):
        example = phonenumbers.example_number_for_type(
            "IN", phonenumbers.PhoneNumberType.MOBILE
        )
        national_number = phonenumbers.national_significant_number(example)
        response = self.client.post(
            reverse("validate_phone_api"),
            data=json.dumps({"phone": national_number, "country": "IN|91"}),
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.json()["valid"])
        self.assertTrue(response.json()["normalized"].startswith("+91"))

    def test_api_rejects_invalid_mobile(self):
        response = self.client.post(
            reverse("validate_phone_api"),
            data=json.dumps({"phone": "4566616964", "country": "IN|91"}),
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 200)
        self.assertFalse(response.json()["valid"])
        self.assertTrue(response.json()["message"])
