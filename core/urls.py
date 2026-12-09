from django.urls import path
from django.contrib.auth import views as auth_views
from . import api_views, dashboard_views, views
from .forms import BrevoPasswordResetForm

urlpatterns = [
    path("api/validate/phone/", api_views.validate_phone_api, name="validate_phone_api"),
    path("admin/", dashboard_views.dashboard_login, name="dashboard_login"),
    path(
        "dashboard/logout/", dashboard_views.dashboard_logout, name="dashboard_logout"
    ),
    path("dashboard/", dashboard_views.dashboard_home, name="dashboard_home"),
    path("dashboard/accounts/create/", dashboard_views.dashboard_staff_create, name="dashboard_staff_create"),
    path("dashboard/email/verify/<str:token>/", dashboard_views.dashboard_verify_email, name="dashboard_verify_email"),
    path("dashboard/email/resend/", dashboard_views.dashboard_resend_verification, name="dashboard_resend_verification"),
    path(
        "dashboard/content/<slug:key>/",
        dashboard_views.singleton_edit,
        name="dashboard_singleton_edit",
    ),
    path(
        "dashboard/<slug:key>/add/",
        dashboard_views.collection_create,
        name="dashboard_collection_create",
    ),
    path("dashboard/contact-messages/<int:pk>/", dashboard_views.contact_message_detail, name="dashboard_contact_message_detail"),
    path(
        "dashboard/<slug:key>/<int:pk>/edit/",
        dashboard_views.collection_edit,
        name="dashboard_collection_edit",
    ),
    path(
        "dashboard/<slug:key>/<int:pk>/delete/",
        dashboard_views.collection_delete,
        name="dashboard_collection_delete",
    ),
    path(
        "dashboard/<slug:key>/",
        dashboard_views.collection_list,
        name="dashboard_collection_list",
    ),
    # Password Reset URLs
    path(
        "password-reset/",
        views.DashboardPasswordResetView.as_view(
            template_name="dashboard/password_reset.html",
            form_class=BrevoPasswordResetForm,
        ),
        name="password_reset",
    ),
    path(
        "password-reset/done/",
        auth_views.PasswordResetDoneView.as_view(
            template_name="dashboard/password_reset_done.html"
        ),
        name="password_reset_done",
    ),
    path(
        "password-reset-confirm/<uidb64>/<token>/",
        views.DashboardPasswordResetConfirmView.as_view(
            template_name="dashboard/password_reset_confirm.html"
        ),
        name="password_reset_confirm",
    ),
    path(
        "password-reset-complete/",
        auth_views.PasswordResetCompleteView.as_view(
            template_name="dashboard/password_reset_complete.html"
        ),
        name="password_reset_complete",
    ),
    path("", views.home, name="home"),
    path("services/", views.services, name="services"),
    path("services/<int:pk>/", views.service_detail, name="service_detail"),
    path("about/", views.about, name="about"),
    path("portfolio/", views.portfolio, name="portfolio"),
    path("blogs/", views.blogs, name="blogs"),
    path("blogs/<slug:slug>/", views.blog_detail, name="blog_detail"),
    path("careers/", views.careers, name="careers"),
    path("careers/apply/", views.career_apply, name="career_apply"),
    path("legal/<slug:slug>/", views.legal_page, name="legal_page"),
    path("contact/", views.contact, name="contact"),
    path("testimonials/submit/", views.submit_testimonial, name="submit_testimonial"),
]
