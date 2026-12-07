from django.contrib import messages
from django.conf import settings
# SMTP import retained for the previous Zoho SMTP implementation.
# from django.core.mail import EmailMessage
import json
import logging
import os
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen
from django.shortcuts import get_object_or_404, redirect, render

logger = logging.getLogger(__name__)

from .forms import PublicTestimonialForm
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
    HomePageContent,
    LegalPage,
    PortfolioPageContent,
    PortfolioProfile,
    PricingPlan,
    Project,
    ProjectCategory,
    Service,
    ServicesPageContent,
    TeamMember,
    Testimonial,
)


def home(request):
    services = Service.objects.filter(is_active=True).order_by("order")
    projects = Project.objects.filter(is_active=True).select_related("category").order_by(
        "order"
    )[:6]
    testimonials = Testimonial.objects.filter(is_active=True)
    pricing_plans = PricingPlan.objects.filter(is_active=True).order_by("order")

    context = {
        "home_page": HomePageContent.load(),
        "services": services[:6],
        "hero_services": services[:4],
        "projects": projects,
        "testimonials": testimonials,
        "testimonial_form": PublicTestimonialForm(),
        "pricing_plans": pricing_plans,
        "why_highlights": CompanyHighlight.objects.filter(is_active=True).order_by("order"),
        "latest_blogs": BlogPost.objects.filter(status="published")[:3],
    }
    return render(request, "core/home.html", context)


def services(request):
    context = {
        "services_page": ServicesPageContent.load(),
        "services": Service.objects.filter(is_active=True).order_by("order"),
    }
    return render(request, "core/services.html", context)


def service_detail(request, pk):
    service = get_object_or_404(Service, pk=pk, is_active=True)
    return render(request, "core/service_detail.html", {"service": service})


def about(request):
    context = {
        "about_page": AboutPageContent.load(),
        "highlights": CompanyHighlight.objects.filter(is_active=True).order_by("order")[:4],
        "team_members": TeamMember.objects.filter(is_active=True).order_by("order"),
        "testimonials": Testimonial.objects.filter(is_active=True)[:3],
    }
    return render(request, "core/about.html", context)


def portfolio(request):
    # Only projects with an uploaded image are displayed publicly.
    projects = (
        Project.objects.filter(is_active=True)
        .exclude(image="")
        .select_related("category")
        .order_by("order")
    )
    categories = (
        ProjectCategory.objects.filter(
            is_active=True,
            projects__is_active=True,
            projects__image__gt="",
        )
        .distinct()
        .order_by("order", "name")
    )
    context = {
        "portfolio_page": PortfolioPageContent.load(),
        "portfolio_profile": PortfolioProfile.load(),
        "projects": projects,
        "categories": categories,
    }
    return render(request, "core/portfolio.html", context)


def blogs(request):
    blog_page = BlogPageContent.load()
    if not blog_page.is_visible:
        return redirect("home")
    posts = BlogPost.objects.filter(status="published").order_by("-published_at", "-created_at")
    return render(request, "core/blogs.html", {"posts": posts, "blog_page": blog_page})


def blog_detail(request, slug):
    if not BlogPageContent.load().is_visible:
        return redirect("home")
    post = get_object_or_404(BlogPost, slug=slug, status="published")
    return render(request, "core/blog_detail.html", {"post": post})


def careers(request):
    openings = CareerOpening.objects.filter(is_active=True)
    return render(request, "core/careers.html", {"openings": openings, "career_page": CareerPageContent.load()})


def career_apply(request):
    if request.method != "POST":
        return redirect("careers")
    opening_id = request.POST.get("opening")
    opening = CareerOpening.objects.filter(pk=opening_id, is_active=True).first() if opening_id else None
    full_name = request.POST.get("full_name", "").strip()
    email = request.POST.get("email", "").strip()
    phone = request.POST.get("phone", "").strip()
    cover_letter = request.POST.get("cover_letter", "").strip()
    resume = request.FILES.get("resume")
    if not full_name or not email or not resume:
        messages.error(request, CareerPageContent.load().required_error)
        return redirect("careers")
    if resume.size > 5 * 1024 * 1024 or not resume.name.lower().endswith((".pdf", ".doc", ".docx")):
        messages.error(request, CareerPageContent.load().resume_error)
        return redirect("careers")
    CareerApplication.objects.create(
        opening=opening, full_name=full_name, email=email, phone=phone,
        cover_letter=cover_letter, resume=resume,
    )
    messages.success(request, CareerPageContent.load().success_message)
    return redirect("careers")


def _send_zoho_mail_api(subject, content, recipients, reply_to=None):
    """Send an email through Zoho Mail API over HTTPS (port 443)."""
    required_settings = {
        "ZOHO_MAIL_CLIENT_ID": settings.ZOHO_MAIL_CLIENT_ID,
        "ZOHO_MAIL_CLIENT_SECRET": settings.ZOHO_MAIL_CLIENT_SECRET,
        "ZOHO_MAIL_REFRESH_TOKEN": settings.ZOHO_MAIL_REFRESH_TOKEN,
        "ZOHO_MAIL_ACCOUNT_ID": settings.ZOHO_MAIL_ACCOUNT_ID,
    }
    missing = [key for key, value in required_settings.items() if not value]
    if missing:
        raise RuntimeError(
            "Zoho Mail API is not configured. Missing environment settings: "
            + ", ".join(missing)
        )

    token_url = f"{settings.ZOHO_ACCOUNTS_BASE_URL}/oauth/v2/token"
    token_data = urlencode({
        "refresh_token": settings.ZOHO_MAIL_REFRESH_TOKEN,
        "client_id": settings.ZOHO_MAIL_CLIENT_ID,
        "client_secret": settings.ZOHO_MAIL_CLIENT_SECRET,
        "grant_type": "refresh_token",
    }).encode("utf-8")
    token_request = Request(
        token_url,
        data=token_data,
        headers={"Content-Type": "application/x-www-form-urlencoded"},
        method="POST",
    )

    with urlopen(token_request, timeout=12) as response:
        token_result = json.loads(response.read().decode("utf-8"))

    access_token = token_result.get("access_token")
    if not access_token:
        raise RuntimeError(
            "Zoho OAuth did not return an access token: "
            + str(token_result.get("error", "unknown OAuth error"))
        )

    payload = {
        "fromAddress": settings.DEFAULT_FROM_EMAIL,
        "toAddress": ",".join(recipients),
        "subject": subject,
        "content": content,
        "mailFormat": "plaintext",
    }
    if reply_to:
        payload["replyTo"] = reply_to

    api_url = (
        f"{settings.ZOHO_MAIL_API_BASE_URL}/accounts/"
        f"{settings.ZOHO_MAIL_ACCOUNT_ID}/messages"
    )
    api_request = Request(
        api_url,
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Authorization": f"Zoho-oauthtoken {access_token}",
            "Content-Type": "application/json",
            "Accept": "application/json",
        },
        method="POST",
    )

    try:
        with urlopen(api_request, timeout=15) as response:
            result = json.loads(response.read().decode("utf-8"))
    except HTTPError as exc:
        # Do not log OAuth tokens or other credentials.
        error_body = exc.read().decode("utf-8", errors="replace")
        raise RuntimeError(
            f"Zoho Mail API returned HTTP {exc.code}: {error_body[:500]}"
        ) from exc
    except URLError as exc:
        raise RuntimeError(f"Could not connect to Zoho Mail API: {exc.reason}") from exc

    status = str(result.get("status", {}).get("code", ""))
    if status and status not in ("200", "201"):
        raise RuntimeError(f"Zoho Mail API rejected the message: {result}")
    return result


def contact(request):
    contact_page = ContactPageContent.load()

    if request.method == "POST":
        name = request.POST.get("name", "").strip()
        email = request.POST.get("email", "").strip()
        message_text = request.POST.get("message", "").strip()
        phone = request.POST.get("phone", "").strip()
        subject_text = request.POST.get("subject", "").strip()

        if not name or not email or not message_text:
            messages.error(
                request,
                "Name, email, and message are required.",
                extra_tags="contact",
            )
            return redirect("contact")

        # Save first: enquiries remain in the dashboard if SMTP is unavailable.
        contact_message = ContactMessage.objects.create(
            name=name,
            email=email,
            phone=phone,
            subject=subject_text,
            message=message_text,
        )

        # Support one or multiple comma-separated notification recipients.
        recipients = [
            address.strip()
            for address in getattr(
                settings,
                "CONTACT_NOTIFICATION_EMAILS",
                "contact@arbeox.in",
            ).split(",")
            if address.strip()
        ]
        mail_subject = (
            f"New website enquiry: {subject_text}"
            if subject_text
            else f"New website enquiry from {name}"
        )
        mail_body = (
            "New enquiry received through the ARBEOX website.\n\n"
            f"Name: {name}\n"
            f"Email: {email}\n"
            f"Phone: {phone or 'Not provided'}\n"
            f"Subject: {subject_text or 'Not provided'}\n"
            f"Received: {contact_message.created_at:%d %b %Y, %I:%M %p}\n\n"
            f"Message:\n{message_text}\n"
        )

        try:
            _send_zoho_mail_api(
                subject=mail_subject,
                content=mail_body,
                recipients=recipients,
                reply_to=email,
            )
            logger.info("ARBEOX contact notification sent through Zoho Mail API.")
        except Exception:
            # The enquiry is already saved; an email outage must never lose it.
            logger.exception(
                "Failed to send ARBEOX contact notification through Zoho Mail API "
                "to %s",
                recipients,
            )

        # Previous Zoho SMTP implementation retained for reference.
        # Render Free blocks outbound SMTP ports 25, 465 and 587.
        # try:
        #     email_message = EmailMessage(
        #         subject=mail_subject,
        #         body=mail_body,
        #         from_email=settings.DEFAULT_FROM_EMAIL,
        #         to=recipients,
        #         reply_to=[email],
        #     )
        #     email_message.send(fail_silently=False)
        # except Exception:
        #     logger.exception(
        #         "Failed to send ARBEOX contact notification to %s", recipients
        #     )

        next_url = request.POST.get("next", "").strip()
        messages.success(request, contact_page.success_message, extra_tags="contact")
        if next_url.startswith("/"):
            return redirect(next_url)
        return redirect("contact")

    context = {"contact_page": contact_page}
    return render(request, "core/contact.html", context)


def legal_page(request, slug):
    page = get_object_or_404(LegalPage, slug=slug, is_published=True)
    return render(request, "core/legal_page.html", {"legal_page": page})


def handler404(request, exception):
    return render(request, "core/404.html", status=404)


def handler500(request):
    return render(request, "core/500.html", status=500)


def submit_testimonial(request):
    if request.method != "POST":
        return redirect("home")

    form = PublicTestimonialForm(request.POST, request.FILES)
    next_url = request.POST.get("next", "").strip()

    if form.is_valid():
        testimonial = form.save(commit=False)
        testimonial.is_active = True
        testimonial.save()
        messages.success(
            request,
            "Thanks for your review. It is now live on the website.",
            extra_tags="testimonial",
        )
    else:
        messages.error(
            request,
            "Please fill all required testimonial fields correctly.",
            extra_tags="testimonial",
        )

    if next_url.startswith("/"):
        return redirect(next_url)
    return redirect("home")