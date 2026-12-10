from functools import wraps
import json
from hashlib import sha256

from django.conf import settings
from django.core import signing
from django.core.cache import cache
from django.contrib.auth import get_user_model

from django.contrib import messages
from django.db.models import Count, Q
from django.contrib.auth import login, logout
from django.contrib.auth.views import redirect_to_login
from django.http import Http404
from django.core.exceptions import PermissionDenied
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from datetime import date, timedelta
import logging

logger = logging.getLogger(__name__)

from django.utils import timezone
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.cache import never_cache

from .forms import DashboardLoginForm, DashboardStaffCreationForm, DashboardResendVerificationForm, TestimonialDashboardForm, build_styled_modelform
from .services.errors import run_with_messages
from .models import (
    AboutPageContent,
    BlogPost,
    BlogPageContent,
    CareerPageContent,
    CareerOpening,
    CareerApplication,
    CompanyHighlight,
    ContactMessage,
    ContactPageContent,
    ContactFormValidationSettings,
    DashboardUserProfile,
    HomePageContent,
    LegalPage,
    PortfolioPageContent,
    PortfolioProfile,
    PricingPlan,
    Project,
    ProjectCategory,
    Service,
    ServicesPageContent,
    SiteConfiguration,
    TeamMember,
    Testimonial,
)


SINGLETON_CONFIGS = {
    "site-configuration": {
        "label": "Site Configuration",
        "description": "Branding, SEO, footer, contact details, and social links.",
        "model": SiteConfiguration,
        "form": build_styled_modelform(SiteConfiguration),
        "icon": "fas fa-swatchbook",
    },
    "home-page": {
        "label": "Home Page Content",
        "description": "Hero, section headings, pricing labels, and homepage contact copy.",
        "model": HomePageContent,
        "form": build_styled_modelform(HomePageContent),
        "icon": "fas fa-house",
    },
    "services-page": {
        "label": "Services Page Content",
        "description": "Header and CTA content for the services page.",
        "model": ServicesPageContent,
        "form": build_styled_modelform(ServicesPageContent),
        "icon": "fas fa-laptop-code",
    },
    "about-page": {
        "label": "About Page Content",
        "description": "Intro, mission, vision, team section, and about-page CTA.",
        "model": AboutPageContent,
        "form": build_styled_modelform(AboutPageContent),
        "icon": "fas fa-circle-info",
    },
    "portfolio-page": {
        "label": "Portfolio Page Content",
        "description": "Portfolio header, filter labels, and CTA content.",
        "model": PortfolioPageContent,
        "form": build_styled_modelform(PortfolioPageContent),
        "icon": "fas fa-briefcase",
    },
    "portfolio-profile": {
        "label": "Portfolio Profile",
        "description": "Your photo, experience, intro, and personal stats for the portfolio page.",
        "model": PortfolioProfile,
        "form": build_styled_modelform(PortfolioProfile),
        "icon": "fas fa-id-badge",
    },
    "contact-form-validation": {
        "label": "Contact Form Validation",
        "description": "Control required fields and length limits. These rules apply to both live browser validation and Django backend validation.",
        "model": ContactFormValidationSettings,
        "form": build_styled_modelform(ContactFormValidationSettings),
        "icon": "fas fa-shield-halved",
    },
    "contact-page": {
        "label": "Contact Page Content",
        "description": "Contact page section titles and success message.",
        "model": ContactPageContent,
        "form": build_styled_modelform(ContactPageContent),
        "icon": "fas fa-envelope-open-text",
    },
    "blog-page": {
        "label": "Blog Page Content",
        "description": "Manage the public insights page heading and empty state.",
        "model": BlogPageContent,
        "form": build_styled_modelform(BlogPageContent, fields=["is_visible"]),
        "icon": "fas fa-newspaper",
    },
    "career-page": {
        "label": "Career Page Content",
        "description": "Manage careers page headings, application copy, and visitor messages.",
        "model": CareerPageContent,
        "form": build_styled_modelform(CareerPageContent),
        "icon": "fas fa-briefcase",
    },
}



HOMEPAGE_EDITOR_SECTIONS = {
    "hero": {
        "label": "Hero",
        "description": "Homepage hero visibility, background image, heading, description, buttons, and stats.",
        "fields": [
            "show_hero", "hero_background_image", "hero_badge",
            "hero_title_line_one", "hero_title_line_two", "hero_description",
            "hero_primary_cta_text", "hero_secondary_cta_text",
            "hero_stat_1_value", "hero_stat_1_label",
            "hero_stat_2_value", "hero_stat_2_label",
            "hero_stat_3_value", "hero_stat_3_label",
        ],
    },
    "services": {
        "label": "Services",
        "description": "Control the homepage services section and its introductory copy. Manage service cards in Collections → Services.",
        "fields": ["show_services", "services_eyebrow", "services_title", "services_description"],
    },
    "about": {
        "label": "About & Why Choose Us",
        "description": "Homepage about content, mission, vision, company highlights, and metrics.",
        "fields": [
            "show_about", "about_eyebrow", "about_title",
            "about_description_one", "about_description_two",
            "about_stat_1_value", "about_stat_1_label",
            "about_stat_2_value", "about_stat_2_label",
            "about_stat_3_value", "about_stat_3_label", "about_link_text",
            "mission_title", "mission_text", "vision_title", "vision_text",
            "why_is_visible", "why_title", "why_description", "why_image",
            "metric_1_value", "metric_1_label", "metric_2_value", "metric_2_label",
        ],
    },
    "portfolio": {
        "label": "Portfolio",
        "description": "Control the homepage portfolio section and its headings. Manage project cards in Collections → Projects.",
        "fields": ["show_portfolio", "portfolio_eyebrow", "portfolio_title", "portfolio_description", "portfolio_button_text"],
    },
    "testimonials": {
        "label": "Testimonials",
        "description": "Control the homepage testimonials section and its introductory copy. Manage testimonials in Collections → Testimonials.",
        "fields": ["show_testimonials", "testimonials_eyebrow", "testimonials_title", "testimonials_description"],
    },
    "pricing": {
        "label": "Pricing",
        "description": "Control the homepage pricing section and its headings. Manage pricing cards in Collections → Pricing Plans.",
        "fields": ["show_pricing", "pricing_eyebrow", "pricing_title", "pricing_description", "pricing_featured_badge_text"],
    },
    "contact": {
        "label": "Contact",
        "description": "Control the homepage contact section, form labels, and office heading.",
        "fields": ["show_contact", "contact_eyebrow", "contact_title", "contact_description", "contact_form_title", "contact_info_title", "office_title"],
    },
    "insights": {
        "label": "Latest Insights",
        "description": "Show or hide the latest blog insights section on the homepage. Manage articles in Collections → Blog Posts.",
        "fields": ["show_latest_insights", "insights_eyebrow", "insights_title", "insights_description", "insights_link_text", "insights_empty_text"],
    },
}


COLLECTION_CONFIGS = {
    "legal-pages": {
        "label": "Legal Pages",
        "singular_label": "Legal Page",
        "description": "Manage premium legal pages with rich text content, optional banner images, SEO metadata and publication controls. New pages stay hidden until published.",
        "model": LegalPage,
        "form": build_styled_modelform(LegalPage),
        "icon": "fas fa-scale-balanced",
        "columns": [
            {"field": "title", "label": "Title"},
            {"field": "page_type", "label": "Page Type"},
            {"field": "is_published", "label": "Published"},
            {"field": "show_in_footer", "label": "Footer"},
        ],
    },
    "services": {
        "label": "Services",
        "singular_label": "Service",
        "description": "The actual services shown across the site. Add images and detailed descriptions.",
        "model": Service,
        "form": build_styled_modelform(Service),
        "icon": "fas fa-layer-group",
        "columns": [
            {"field": "title", "label": "Title"},
            {"field": "icon", "label": "Icon"},
            {"field": "image", "label": "Image"},
            {"field": "order", "label": "Order"},
            {"field": "is_active", "label": "Active"},
        ],
    },
    "project-categories": {
        "label": "Project Categories",
        "singular_label": "Project Category",
        "description": "Filter groups used in the portfolio section.",
        "model": ProjectCategory,
        "form": build_styled_modelform(ProjectCategory),
        "icon": "fas fa-tags",
        "columns": [
            {"field": "name", "label": "Name"},
            {"field": "slug", "label": "Slug"},
            {"field": "order", "label": "Order"},
            {"field": "is_active", "label": "Active"},
        ],
    },
    "projects": {
        "label": "Projects",
        "singular_label": "Project",
        "description": "Portfolio items and featured work cards.",
        "model": Project,
        "form": build_styled_modelform(Project),
        "icon": "fas fa-diagram-project",
        "columns": [
            {"field": "title", "label": "Title"},
            {"field": "client_name", "label": "Client"},
            {"field": "category", "label": "Category"},
            {"field": "order", "label": "Order"},
            {"field": "is_active", "label": "Active"},
        ],
    },
    "team-members": {
        "label": "Team Members",
        "singular_label": "Team Member",
        "description": "People shown on the about page.",
        "model": TeamMember,
        "form": build_styled_modelform(TeamMember),
        "icon": "fas fa-people-group",
        "columns": [
            {"field": "name", "label": "Name"},
            {"field": "role", "label": "Role"},
            {"field": "show_on_dashboard", "label": "Dashboard Featured"},
            {"field": "order", "label": "Order"},
            {"field": "is_active", "label": "Active"},
        ],
    },
    "highlights": {
        "label": "Company Highlights",
        "singular_label": "Company Highlight",
        "description": "Why ARBEOX strength cards. Upload a picture or use an icon.",
        "model": CompanyHighlight,
        "form": build_styled_modelform(CompanyHighlight),
        "icon": "fas fa-bolt",
        "columns": [
            {"field": "title", "label": "Title"},
            {"field": "icon", "label": "Icon"},
            {"field": "image", "label": "Image"},
            {"field": "order", "label": "Order"},
            {"field": "is_active", "label": "Active"},
        ],
    },
    "testimonials": {
        "label": "Testimonials",
        "singular_label": "Testimonial",
        "description": "Client reviews submitted from the website. Use Active to show or hide them anytime.",
        "model": Testimonial,
        "form": TestimonialDashboardForm,
        "icon": "fas fa-quote-left",
        "columns": [
            {"field": "name", "label": "Name"},
            {"field": "position", "label": "Position"},
            {"field": "company", "label": "Company"},
            {"field": "rating", "label": "Rating"},
            {"field": "is_active", "label": "Active"},
        ],
        "allow_create": False,
    },
    "pricing-plans": {
        "label": "Pricing Plans",
        "singular_label": "Pricing Plan",
        "description": "Pricing cards used on the homepage.",
        "model": PricingPlan,
        "form": build_styled_modelform(PricingPlan),
        "icon": "fas fa-money-check-dollar",
        "columns": [
            {"field": "name", "label": "Name"},
            {"field": "price", "label": "Price"},
            {"field": "is_featured", "label": "Featured"},
            {"field": "order", "label": "Order"},
            {"field": "is_active", "label": "Active"},
        ],
    },
    "blogs": {
        "label": "Blog Posts", "singular_label": "Blog Post",
        "description": "Create, edit, publish and manage articles and SEO details.",
        "model": BlogPost, "form": build_styled_modelform(BlogPost),
        "icon": "fas fa-newspaper",
        "columns": [
            {"field": "title", "label": "Title"}, {"field": "category", "label": "Category"},
            {"field": "status", "label": "Status"}, {"field": "is_featured", "label": "Featured"},
        ],
    },
    "career-openings": {
        "label": "Career Openings", "singular_label": "Career Opening",
        "description": "Publish vacancies, internships and hiring details.",
        "model": CareerOpening, "form": build_styled_modelform(CareerOpening),
        "icon": "fas fa-briefcase",
        "columns": [
            {"field": "title", "label": "Position"}, {"field": "employment_type", "label": "Type"},
            {"field": "location", "label": "Location"}, {"field": "is_active", "label": "Active"},
        ],
    },
    "career-applications": {
        "label": "Career Applications", "singular_label": "Career Application",
        "description": "Review candidate details and download submitted resumes.",
        "model": CareerApplication, "form": build_styled_modelform(CareerApplication),
        "icon": "fas fa-file-lines",
        "columns": [
            {"field": "full_name", "label": "Candidate"}, {"field": "email", "label": "Email"},
            {"field": "opening", "label": "Position"}, {"field": "is_reviewed", "label": "Reviewed"},
            {"field": "created_at", "label": "Applied"},
        ],
        "allow_create": False,
    },
    "contact-messages": {
        "label": "Contact Messages",
        "singular_label": "Contact Message",
        "description": "Messages submitted from the public contact forms.",
        "model": ContactMessage,
        "form": build_styled_modelform(ContactMessage),
        "icon": "fas fa-inbox",
        "columns": [
            {"field": "name", "label": "Name"},
            {"field": "email", "label": "Email"},
            {"field": "subject", "label": "Subject"},
            {"field": "status", "label": "Enquiry Status"},
            {"field": "email_status", "label": "Email Notification"},
            {"field": "created_at", "label": "Received"},
        ],
        "allow_create": False,
    },
}


ROLE_SINGLETON_ACCESS = {
    "content_manager": {"home-page", "services-page", "about-page", "portfolio-page", "portfolio-profile", "contact-page", "blog-page", "career-page"},
    "hr_manager": {"career-page"},
    "enquiry_manager": set(),
    "viewer": {"home-page", "services-page", "about-page", "portfolio-page", "portfolio-profile", "contact-page", "blog-page", "career-page"},
}
ROLE_COLLECTION_ACCESS = {
    "content_manager": {"legal-pages", "services", "project-categories", "projects", "team-members", "highlights", "testimonials", "pricing-plans", "blogs"},
    "hr_manager": {"career-openings", "career-applications"},
    "enquiry_manager": {"contact-messages"},
    "viewer": {"legal-pages", "services", "project-categories", "projects", "team-members", "highlights", "testimonials", "pricing-plans", "blogs"},
}

def _staff_role(user):
    if user.is_superuser:
        return "super_admin"
    try:
        return user.dashboard_profile.role
    except DashboardUserProfile.DoesNotExist:
        return "viewer"

def _role_can_access(user, area, key=None, action="view"):
    if user.is_superuser:
        return True
    role = _staff_role(user)
    if role == "viewer" and action != "view":
        return False
    if action == "delete" and role != "content_manager":
        return False
    if area == "singleton":
        return key in ROLE_SINGLETON_ACCESS.get(role, set())
    if area == "collection":
        return key in ROLE_COLLECTION_ACCESS.get(role, set())
    return False

def _require_role_access(request, area, key=None, action="view"):
    if not _role_can_access(request.user, area, key, action):
        raise PermissionDenied("Your staff role does not have permission to perform this action.")

def dashboard_required(view_func):
    @wraps(view_func)
    def wrapped(request, *args, **kwargs):
        if not request.user.is_authenticated:
            return redirect_to_login(request.get_full_path(), reverse("dashboard_login"))
        if not request.user.is_staff:
            logout(request)
            messages.error(request, "This account does not have dashboard access.")
            return redirect("dashboard_login")
        return view_func(request, *args, **kwargs)

    return wrapped


def dashboard_login(request):
    if request.user.is_authenticated and request.user.is_staff:
        return redirect("dashboard_home")

    if request.user.is_authenticated and not request.user.is_staff:
        logout(request)

    form = DashboardLoginForm(request, data=request.POST or None)
    next_url = request.GET.get("next") or request.POST.get("next") or ""

    if request.method == "POST" and form.is_valid():
        user = form.get_user()
        if not user.is_staff:
            form.add_error(None, "This account does not have dashboard access.")
        else:
            profile = getattr(user, "dashboard_profile", None)
            if profile is not None and not profile.email_verified:
                form.add_error(
                    None,
                    "Please verify your email address before signing in. Use the verification link sent to your inbox.",
                )
            else:
                login(request, user)
                if next_url and url_has_allowed_host_and_scheme(
                    next_url, allowed_hosts={request.get_host()}
                ):
                    return redirect(next_url)
                return redirect("dashboard_home")

    return render(
        request,
        "dashboard/login.html",
        {"form": form, "next_url": next_url},
    )


def _send_dashboard_verification_email(request, user):
    from .views import _send_brevo_contact_email

    token = signing.dumps(
        {"user_id": user.pk, "email": user.email},
        salt="arbeox-dashboard-email-verification",
    )
    verify_url = request.build_absolute_uri(
        reverse("dashboard_verify_email", kwargs={"token": token})
    )
    safe_url = verify_url.replace("&", "&amp;").replace('"', "&quot;")
    safe_name = user.get_username().replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    sender = getattr(settings, "BREVO_SENDER_EMAIL", "") or settings.DEFAULT_FROM_EMAIL
    body = f"""<!doctype html><html lang="en"><body style="margin:0;padding:28px;background:#f6f3ec;color:#24231f;font-family:Arial,Helvetica,sans-serif;line-height:1.6;">
<div style="max-width:560px;margin:auto;padding:30px;background:#fff;border:1px solid #e9e3d7;border-radius:16px;">
<p style="margin:0 0 8px;color:#9a7a3e;font-size:11px;font-weight:bold;letter-spacing:2px;">ARBEOX · ADMIN WORKSPACE</p>
<h2 style="margin:0 0 14px;">Verify your work email</h2>
<p>Hello {safe_name},</p><p>Your ARBEOX dashboard staff account has been created. Verify this email address to activate dashboard sign-in.</p>
<p style="margin:26px 0;"><a href="{safe_url}" style="display:inline-block;padding:13px 22px;border-radius:9px;background:#211d18;color:#fff;text-decoration:none;font-weight:bold;">Verify email address</a></p>
<p style="font-size:12px;color:#777;">This verification link expires in 24 hours. If you did not expect this email, you can ignore it.</p>
</div></body></html>"""
    _send_brevo_contact_email(
        "Verify your ARBEOX dashboard email",
        body,
        [user.email],
        reply_to=sender,
        reply_name=getattr(settings, "BREVO_SENDER_NAME", "ARBEOX"),
    )


@never_cache
def dashboard_verify_email(request, token):
    """Confirm mailbox ownership; opening an email link never changes account state."""
    try:
        payload = signing.loads(
            token,
            salt="arbeox-dashboard-email-verification",
            max_age=60 * 60 * 24,
        )
        user = get_user_model().objects.get(
            pk=payload["user_id"],
            email__iexact=payload["email"],
            is_staff=True,
            is_active=True,
        )
        profile = user.dashboard_profile
    except (
        signing.BadSignature,
        signing.SignatureExpired,
        KeyError,
        TypeError,
        ValueError,
        get_user_model().DoesNotExist,
        DashboardUserProfile.DoesNotExist,
    ):
        messages.error(
            request,
            "This verification link is invalid or has expired. Request a new verification email.",
        )
        return redirect("dashboard_login")

    if request.method == "GET":
        if profile.email_verified:
            messages.info(request, "This email address has already been verified. Please sign in.")
            return redirect("dashboard_login")
        # Email security scanners commonly open links automatically. Requiring a
        # CSRF-protected POST prevents a GET/prefetch from verifying the account.
        return render(
            request,
            "dashboard/verify_email_confirm.html",
            {"username": user.get_username()},
        )

    if request.method != "POST":
        return redirect("dashboard_login")

    if not profile.email_verified:
        DashboardUserProfile.objects.filter(
            pk=profile.pk,
            email_verified=False,
        ).update(email_verified=True)

    # Verification is not authentication: never create a login session here.
    messages.success(request, "Email verified successfully. You can now sign in to the dashboard.")
    return redirect("dashboard_login")


def dashboard_resend_verification(request):
    form = DashboardResendVerificationForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        email = form.cleaned_data["email"].strip().casefold()
        throttle_key = "dashboard-verification-resend:" + sha256(email.encode("utf-8")).hexdigest()

        # Apply the same response to known and unknown addresses to avoid account
        # enumeration. A short per-address cooldown also limits email abuse.
        if cache.add(throttle_key, True, timeout=60):
            user = get_user_model().objects.filter(
                email__iexact=email,
                is_staff=True,
                is_active=True,
            ).first()
            profile = getattr(user, "dashboard_profile", None) if user else None
            if profile is not None and not profile.email_verified:
                try:
                    _send_dashboard_verification_email(request, user)
                except Exception:
                    cache.delete(throttle_key)
                    logger.exception("Could not resend dashboard email verification.")
        messages.success(
            request,
            "If an unverified staff account exists for that email, a verification link will be sent. "
            "If you requested one recently, please wait a minute before trying again.",
        )
        return redirect("dashboard_resend_verification")
    return render(request, "dashboard/resend_verification.html", {"form": form})

def dashboard_logout(request):
    logout(request)
    return redirect("dashboard_login")


@dashboard_required
def dashboard_staff_create(request):
    """Allow only superusers to provision staff accounts."""
    if not request.user.is_superuser:
        raise PermissionDenied

    form = DashboardStaffCreationForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        user = form.save()
        try:
            _send_dashboard_verification_email(request, user)
            messages.success(
                request,
                f"Staff account '{user.get_username()}' was created. A verification link has been sent to {user.email}.",
            )
        except Exception:
            logger.exception("Staff account created but verification email could not be sent.")
            messages.warning(
                request,
                f"Staff account '{user.get_username()}' was created but remains unverified. Use Resend verification to send the email after checking Brevo configuration.",
            )
        return redirect("dashboard_home")

    context = _dashboard_context("staff-create", "Create Staff Account", request.user)
    context["form"] = form
    return render(request, "dashboard/staff_create.html", context)


@dashboard_required
def dashboard_home(request):
    singleton_sections = _singleton_sections(active_key=None, user=request.user)
    collection_sections = _collection_sections(active_key=None, user=request.user)

    stats = [
        {"key": section["key"], "label": section["label"], "count": section["count"], "icon": section["icon"]}
        for section in collection_sections
    ]
    operational_keys = {"contact-messages", "career-applications"}
    content_stats = [item for item in stats if item["key"] not in operational_keys]
    content_total = sum(item["count"] for item in content_stats)

    status_totals = {
        row["status"]: row["total"]
        for row in ContactMessage.objects.values("status").annotate(total=Count("id"))
    }
    contact_statuses = [
        {"key": key, "label": label, "count": status_totals.pop(key, 0)}
        for key, label in ContactMessage.ENQUIRY_STATUS_CHOICES
    ]
    contact_statuses.extend(
        {"key": key, "label": key.replace("_", " ").title(), "count": count}
        for key, count in sorted(status_totals.items())
    )
    current_role = _staff_role(request.user)
    can_view_enquiries = current_role in {"super_admin", "enquiry_manager"}
    can_view_hiring = current_role in {"super_admin", "hr_manager"}
    contact_total = ContactMessage.objects.count() if can_view_enquiries else 0
    application_total = CareerApplication.objects.count() if can_view_hiring else 0
    reviewed_total = CareerApplication.objects.filter(is_reviewed=True).count() if can_view_hiring else 0
    pending_applications = application_total - reviewed_total
    if not can_view_enquiries:
        contact_statuses = []

    today = timezone.localdate()
    month_starts = []
    year, month = today.year, today.month
    for _ in range(12):
        month_starts.append((year, month))
        month -= 1
        if month == 0:
            month, year = 12, year - 1
    month_starts.reverse()

    month_labels, contact_monthly, application_monthly, monthly_activity = [], [], [], []
    for month_year, month_number in month_starts:
        label = date(month_year, month_number, 1).strftime("%b %Y")
        contacts = ContactMessage.objects.filter(
            created_at__year=month_year, created_at__month=month_number
        ).count() if can_view_enquiries else 0
        applications = CareerApplication.objects.filter(
            created_at__year=month_year, created_at__month=month_number
        ).count() if can_view_hiring else 0
        month_labels.append(label)
        contact_monthly.append(contacts)
        application_monthly.append(applications)
        monthly_activity.append({
            "label": label, "contacts": contacts,
            "applications": applications, "total": contacts + applications,
        })

    analytics = {
        "contentLabels": [item["label"] for item in content_stats],
        "contentCounts": [item["count"] for item in content_stats],
        "contactStatusLabels": [item["label"] for item in contact_statuses],
        "contactStatusCounts": [item["count"] for item in contact_statuses],
        "monthLabels": month_labels,
        "contactMonthly": contact_monthly,
        "applicationMonthly": application_monthly,
    }

    context = _dashboard_context("dashboard", "Dashboard Overview", request.user)
    context.update({
        "singleton_sections": singleton_sections,
        "collection_sections": collection_sections,
        "stats": stats,
        "content_total": content_total,
        "content_breakdown": content_stats,
        "contact_total": contact_total,
        "application_total": application_total,
        "reviewed_applications": reviewed_total,
        "pending_applications": pending_applications,
        "contact_statuses": contact_statuses,
        "monthly_activity": monthly_activity,
        "analytics_json": json.dumps(analytics),
        "leadership_members": TeamMember.objects.filter(
            is_active=True, show_on_dashboard=True
        ).order_by("order", "name"),
    })
    return render(request, "dashboard/home.html", context)


@dashboard_required
def singleton_edit(request, key):
    _require_role_access(request, "singleton", key, "edit" if request.method == "POST" else "view")
    config = SINGLETON_CONFIGS.get(key)
    if not config:
        raise Http404("Unknown dashboard section.")

    obj = config["model"].load()
    homepage_section = None
    homepage_sections = []

    if key == "home-page":
        section_key = request.GET.get("section") or request.POST.get("homepage_section") or "hero"
        homepage_section = HOMEPAGE_EDITOR_SECTIONS.get(section_key)
        if not homepage_section:
            raise Http404("Unknown homepage editor section.")
        homepage_sections = [
            {
                "key": section_name,
                "label": section_data["label"],
                "url": f"{reverse('dashboard_singleton_edit', kwargs={'key': key})}?section={section_name}",
                "active": section_name == section_key,
            }
            for section_name, section_data in HOMEPAGE_EDITOR_SECTIONS.items()
        ]
        form_class = build_styled_modelform(config["model"], fields=homepage_section["fields"])
    else:
        form_class = config["form"]

    form = form_class(request.POST or None, request.FILES or None, instance=obj)

    if request.method == "POST" and form.is_valid():
        saved, _ = run_with_messages(
            request, form.save, action=f"update dashboard section {key}",
            success_message=f"{homepage_section['label'] if homepage_section else config['label']} updated successfully.",
            failure_message="Changes could not be saved. Please check the form and try again.",
        )
        if saved and key == "home-page":
            return redirect(f"{reverse('dashboard_singleton_edit', kwargs={'key': key})}?section={section_key}")
        if saved:
            return redirect("dashboard_singleton_edit", key=key)

    context = _dashboard_context(key, f"Edit {config['label']}", request.user)
    context.update(
        {
            "section_label": homepage_section["label"] if homepage_section else config["label"],
            "section_description": homepage_section["description"] if homepage_section else config["description"],
            "form": form,
            "back_url": reverse("dashboard_home"),
            "submit_label": "Save Changes",
            "homepage_sections": homepage_sections,
            "active_homepage_section": section_key if key == "home-page" else "",
        }
    )
    return render(request, "dashboard/form.html", context)


@dashboard_required
def collection_list(request, key):
    _require_role_access(request, "collection", key, "view")
    config = _get_collection_config(key)
    items = config["model"].objects.all()

    context = _dashboard_context(key, config["label"], request.user)
    context.update(
        {
            "section_label": config["label"],
            "section_description": config["description"],
            "columns": config["columns"],
            "items": items,
            "key": key,
            "allow_create": config.get("allow_create", True),
            "allow_delete": config.get("allow_delete", True),
        }
    )
    return render(request, "dashboard/list.html", context)


@dashboard_required
def collection_create(request, key):
    _require_role_access(request, "collection", key, "create")
    config = _get_collection_config(key)
    if not config.get("allow_create", True):
        messages.error(request, f"You cannot create new {config['label'].lower()} here.")
        return redirect("dashboard_collection_list", key=key)

    form = config["form"](request.POST or None, request.FILES or None)
    if request.method == "POST" and form.is_valid():
        saved, _ = run_with_messages(
            request, form.save, action=f"create dashboard item {key}",
            success_message=f"{config['singular_label']} created successfully.",
            failure_message="The item could not be created. Please check the form and try again.",
        )
        if saved:
            return redirect("dashboard_collection_list", key=key)

    context = _dashboard_context(key, f"Add {config['label']}", request.user)
    context.update(
        {
            "section_label": config["label"],
            "section_description": config["description"],
            "form": form,
            "back_url": reverse("dashboard_collection_list", kwargs={"key": key}),
            "submit_label": "Create",
        }
    )
    return render(request, "dashboard/form.html", context)


@dashboard_required
def collection_edit(request, key, pk):
    _require_role_access(request, "collection", key, "edit")
    config = _get_collection_config(key)
    if key == "contact-messages":
        return redirect("dashboard_contact_message_detail", pk=pk)
    item = get_object_or_404(config["model"], pk=pk)
    form = config["form"](request.POST or None, request.FILES or None, instance=item)

    if request.method == "POST" and form.is_valid():
        saved, _ = run_with_messages(
            request, form.save, action=f"update dashboard item {key}",
            success_message=f"{config['singular_label']} updated successfully.",
            failure_message="The item could not be updated. Please check the form and try again.",
        )
        if saved:
            return redirect("dashboard_collection_list", key=key)

    context = _dashboard_context(key, f"Edit {config['label']}", request.user)
    context.update(
        {
            "section_label": config["label"],
            "section_description": config["description"],
            "form": form,
            "object_name": str(item),
            "back_url": reverse("dashboard_collection_list", kwargs={"key": key}),
            "submit_label": "Save Changes",
        }
    )
    return render(request, "dashboard/form.html", context)



@dashboard_required
def contact_message_detail(request, pk):
    _require_role_access(request, "collection", "contact-messages", "edit" if request.method == "POST" else "view")
    item = get_object_or_404(ContactMessage, pk=pk)
    if request.method == "POST":
        action = request.POST.get("action", "")
        if action == "reply":
            reply_message = request.POST.get("reply_message", "").strip()
            reply_method = request.POST.get("reply_method", "").strip()
            valid_methods = {choice[0] for choice in ContactMessage.REPLY_METHOD_CHOICES}
            reply_notes = request.POST.get("reply_notes", "").strip()
            if (not reply_message or len(reply_message) > 10000
                    or len(reply_notes) > 5000 or reply_method not in valid_methods):
                messages.error(request, "Enter a reply (maximum 10,000 characters), notes up to 5,000 characters, and select a valid reply method.")
            else:
                item.reply_message = reply_message
                item.reply_method = reply_method
                item.reply_notes = reply_notes
                item.status = "replied"
                item.replied_at = timezone.now()
                item.replied_by = request.user
                item.is_read = True
                if not item.read_at:
                    item.read_at = timezone.now()
                    item.read_by = request.user
                item.save(update_fields=["reply_message", "reply_method", "reply_notes", "status", "replied_at", "replied_by", "is_read", "read_at", "read_by"])
                messages.success(request, "Enquiry marked as Replied. Email notification status was not changed.")
        elif action == "status":
            status = request.POST.get("status", "")
            valid_statuses = {choice[0] for choice in ContactMessage.ENQUIRY_STATUS_CHOICES}
            if status not in valid_statuses:
                messages.error(request, "Please select a valid enquiry status.")
            elif status == "replied" and not item.replied_at:
                messages.error(request, "Use the reply form to mark an enquiry as Replied.")
            else:
                item.status = status
                item.save(update_fields=["status"])
                messages.success(request, "Enquiry status updated.")
        elif action == "retry_email":
            from .views import _send_contact_notification
            if item.email_status == "sending":
                stale_before = timezone.now() - timedelta(minutes=10)
                if item.last_email_attempt_at and item.last_email_attempt_at < stale_before:
                    ContactMessage.objects.filter(pk=item.pk, email_status="sending").update(email_status="failed", email_error="Previous attempt remained in Sending for over 10 minutes; retry was manually resumed.")
                    item.refresh_from_db()
                else:
                    messages.warning(request, "A notification attempt is still in progress. Wait at least 10 minutes before retrying.")
                    return redirect("dashboard_contact_message_detail", pk=pk)
            if item.email_status == "sent":
                messages.info(request, "Notification is already marked Sent; no duplicate email was sent.")
            else:
                sent = _send_contact_notification(item)
                if sent:
                    messages.success(request, "Zoho notification sent successfully.")
                else:
                    messages.error(request, "Zoho notification failed. The enquiry is still saved; see the email error below.")
        else:
            messages.error(request, "Unknown action.")
        return redirect("dashboard_contact_message_detail", pk=pk)

    if item.status == "new":
        item.status = "read"
        item.is_read = True
        item.read_at = timezone.now()
        item.read_by = request.user
        item.save(update_fields=["status", "is_read", "read_at", "read_by"])

    context = _dashboard_context("contact-messages", "Contact Enquiry", request.user)
    context.update({
        "section_label": "Contact Enquiry",
        "section_description": "Review the visitor's message, manage its lifecycle, and inspect Zoho notification delivery separately.",
        "item": item,
        "back_url": reverse("dashboard_collection_list", kwargs={"key": "contact-messages"}),
    })
    return render(request, "dashboard/contact_message_detail.html", context)


@dashboard_required
def collection_delete(request, key, pk):
    _require_role_access(request, "collection", key, "delete")
    config = _get_collection_config(key)
    if not config.get("allow_delete", True):
        messages.error(request, f"You cannot delete {config['label'].lower()} here.")
        return redirect("dashboard_collection_list", key=key)

    item = get_object_or_404(config["model"], pk=pk)
    if request.method == "POST":
        item.delete()
        messages.success(request, f"{config['singular_label']} deleted successfully.")
        return redirect("dashboard_collection_list", key=key)

    context = _dashboard_context(key, f"Delete {config['label']}", request.user)
    context.update(
        {
            "section_label": config["label"],
            "object_name": str(item),
            "back_url": reverse("dashboard_collection_list", kwargs={"key": key}),
        }
    )
    return render(request, "dashboard/confirm_delete.html", context)


def _dashboard_context(active_key, page_title, user):
    return {
        "page_title": page_title,
        "dashboard_singletons": _singleton_sections(active_key, user),
        "dashboard_collections": _collection_sections(active_key, user),
        "active_key": active_key,
        "dashboard_role": _staff_role(user),
    }


def _singleton_sections(active_key, user=None):
    sections = []
    for key, config in SINGLETON_CONFIGS.items():
        if user is not None and not _role_can_access(user, "singleton", key, "view"):
            continue
        sections.append(
            {
                "key": key,
                "label": config["label"],
                "description": config["description"],
                "icon": config["icon"],
                "url": reverse("dashboard_singleton_edit", kwargs={"key": key}),
                "active": active_key == key,
            }
        )
    return sections


def _collection_sections(active_key, user=None):
    sections = []
    for key, config in COLLECTION_CONFIGS.items():
        if user is not None and not _role_can_access(user, "collection", key, "view"):
            continue
        sections.append(
            {
                "key": key,
                "label": config["label"],
                "description": config["description"],
                "icon": config["icon"],
                "url": reverse("dashboard_collection_list", kwargs={"key": key}),
                "count": config["model"].objects.count(),
                "active": active_key == key,
            }
        )
    return sections


def _get_collection_config(key):
    config = COLLECTION_CONFIGS.get(key)
    if not config:
        raise Http404("Unknown dashboard section.")
    return config
