from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from .models import DashboardUserProfile


class DashboardRoleAccessTests(TestCase):
    def make_staff(self, username, role):
        user = get_user_model().objects.create_user(
            username=username,
            email=f"{username}@example.com",
            password="Strong-test-password-2026!",
            is_staff=True,
        )
        DashboardUserProfile.objects.create(
            user=user,
            phone=f"+9198765{get_user_model().objects.count():05d}",
            email_verified=True,
            role=role,
        )
        return user

    def test_content_manager_cannot_open_enquiries_or_site_configuration(self):
        user = self.make_staff("contentstaff", DashboardUserProfile.ROLE_CONTENT)
        self.client.force_login(user)

        enquiries = self.client.get(
            reverse("dashboard_collection_list", kwargs={"key": "contact-messages"})
        )
        settings_page = self.client.get(
            reverse("dashboard_singleton_edit", kwargs={"key": "site-configuration"})
        )

        self.assertEqual(enquiries.status_code, 403)
        self.assertEqual(settings_page.status_code, 403)

    def test_hr_manager_can_access_applications_but_not_contact_enquiries(self):
        user = self.make_staff("hrstaff", DashboardUserProfile.ROLE_HR)
        self.client.force_login(user)

        applications = self.client.get(
            reverse("dashboard_collection_list", kwargs={"key": "career-applications"})
        )
        enquiries = self.client.get(
            reverse("dashboard_collection_list", kwargs={"key": "contact-messages"})
        )

        self.assertEqual(applications.status_code, 200)
        self.assertEqual(enquiries.status_code, 403)

    def test_enquiry_manager_cannot_open_career_applications(self):
        user = self.make_staff("enquirystaff", DashboardUserProfile.ROLE_ENQUIRY)
        self.client.force_login(user)

        enquiries = self.client.get(
            reverse("dashboard_collection_list", kwargs={"key": "contact-messages"})
        )
        applications = self.client.get(
            reverse("dashboard_collection_list", kwargs={"key": "career-applications"})
        )

        self.assertEqual(enquiries.status_code, 200)
        self.assertEqual(applications.status_code, 403)

    def test_viewer_cannot_post_changes(self):
        user = self.make_staff("viewstaff", DashboardUserProfile.ROLE_VIEWER)
        self.client.force_login(user)

        response = self.client.post(
            reverse("dashboard_singleton_edit", kwargs={"key": "home-page"}),
            {},
        )

        self.assertEqual(response.status_code, 403)

    def test_superuser_retains_full_dashboard_access(self):
        user = get_user_model().objects.create_superuser(
            username="rootadmin",
            email="rootadmin@example.com",
            password="Strong-test-password-2026!",
        )
        self.client.force_login(user)

        enquiries = self.client.get(
            reverse("dashboard_collection_list", kwargs={"key": "contact-messages"})
        )
        self.assertEqual(enquiries.status_code, 200)
