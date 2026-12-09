from django.contrib.auth import get_user_model
from django.core import signing
from django.core.cache import cache
from django.test import Client, TestCase
from django.urls import reverse
from unittest.mock import patch

from .forms import BrevoPasswordResetForm
from .models import DashboardUserProfile


User = get_user_model()


class DashboardAuthenticationSecurityTests(TestCase):
    def setUp(self):
        cache.clear()
        self.staff = User.objects.create_user(
            username="dashboard-staff",
            email="staff@example.com",
            password="Strong-Test-Password-2026!",
            is_staff=True,
        )
        self.profile = DashboardUserProfile.objects.create(
            user=self.staff,
            phone="+919876543210",
            email_verified=False,
        )

    def verification_token(self, user=None):
        user = user or self.staff
        return signing.dumps(
            {"user_id": user.pk, "email": user.email},
            salt="arbeox-dashboard-email-verification",
        )

    def test_opening_verification_link_does_not_verify_or_log_in(self):
        response = self.client.get(
            reverse("dashboard_verify_email", kwargs={"token": self.verification_token()})
        )

        self.assertEqual(response.status_code, 200)
        self.profile.refresh_from_db()
        self.assertFalse(self.profile.email_verified)
        self.assertNotIn("_auth_user_id", self.client.session)

    def test_verification_confirmation_requires_csrf_protection(self):
        client = Client(enforce_csrf_checks=True)
        url = reverse("dashboard_verify_email", kwargs={"token": self.verification_token()})

        response = client.get(url)
        self.assertEqual(response.status_code, 200)
        csrf_token = client.cookies["csrftoken"].value

        response = client.post(url, HTTP_X_CSRFTOKEN=csrf_token)
        self.assertRedirects(response, reverse("dashboard_login"))
        self.profile.refresh_from_db()
        self.assertTrue(self.profile.email_verified)
        self.assertNotIn("_auth_user_id", client.session)

    def test_verification_post_without_csrf_is_rejected(self):
        client = Client(enforce_csrf_checks=True)
        url = reverse("dashboard_verify_email", kwargs={"token": self.verification_token()})

        response = client.post(url)
        self.assertEqual(response.status_code, 403)
        self.profile.refresh_from_db()
        self.assertFalse(self.profile.email_verified)

    def test_explicit_post_verifies_email_but_does_not_log_in(self):
        response = self.client.post(
            reverse("dashboard_verify_email", kwargs={"token": self.verification_token()})
        )

        self.assertRedirects(response, reverse("dashboard_login"))
        self.profile.refresh_from_db()
        self.assertTrue(self.profile.email_verified)
        self.assertNotIn("_auth_user_id", self.client.session)

    def test_inactive_staff_cannot_use_verification_link(self):
        self.staff.is_active = False
        self.staff.save(update_fields=["is_active"])

        response = self.client.get(
            reverse("dashboard_verify_email", kwargs={"token": self.verification_token()})
        )

        self.assertRedirects(response, reverse("dashboard_login"))
        self.profile.refresh_from_db()
        self.assertFalse(self.profile.email_verified)

    def test_unverified_staff_cannot_sign_in(self):
        response = self.client.post(
            reverse("dashboard_login"),
            {"username": self.staff.username, "password": "Strong-Test-Password-2026!"},
        )

        self.assertEqual(response.status_code, 200)
        self.assertNotIn("_auth_user_id", self.client.session)
        self.assertContains(response, "verify your email address")

    def test_password_reset_form_only_yields_staff_accounts(self):
        regular_user = User.objects.create_user(
            username="public-user",
            email="staff@example.com",
            password="Strong-Test-Password-2026!",
        )
        form = BrevoPasswordResetForm({"email": "staff@example.com"})

        # A matching public account is not eligible for dashboard reset mail.
        self.assertNotIn(regular_user, list(form.get_users("staff@example.com")))
        self.assertIn(self.staff, list(form.get_users("staff@example.com")))

    def test_password_reset_emails_are_rate_limited_per_address(self):
        form = BrevoPasswordResetForm({"email": "staff@example.com"})
        self.assertTrue(form.is_valid())

        with patch.object(form, "send_mail") as send_email:
            form.save(domain_override="arbeox.in", use_https=True)
            form.save(domain_override="arbeox.in", use_https=True)

        self.assertEqual(send_email.call_count, 1)

    @patch("core.dashboard_views._send_dashboard_verification_email")
    def test_resend_sends_only_for_unverified_staff_and_uses_cooldown(self, send_email):
        url = reverse("dashboard_resend_verification")
        first = self.client.post(url, {"email": "STAFF@example.com"})
        second = self.client.post(url, {"email": "staff@example.com"})

        self.assertRedirects(first, url)
        self.assertRedirects(second, url)
        self.assertEqual(send_email.call_count, 1)
        self.assertContains(self.client.get(url), "Resend email verification")

    def test_invalid_verification_token_never_authenticates(self):
        response = self.client.post(
            reverse("dashboard_verify_email", kwargs={"token": "not-a-valid-token"})
        )

        self.assertRedirects(response, reverse("dashboard_login"))
        self.assertNotIn("_auth_user_id", self.client.session)
        self.profile.refresh_from_db()
        self.assertFalse(self.profile.email_verified)
