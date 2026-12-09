from django.contrib import messages
from django.contrib.auth.views import PasswordResetView, PasswordResetConfirmView
from django.conf import settings
# SMTP import retained for the previous Zoho SMTP implementation.
# from django.core.mail import EmailMessage
import base64
import threading
import json
import html
import logging
import os
import re
from urllib.error import HTTPError, URLError
from urllib.parse import quote, urlencode
from urllib.request import Request, urlopen
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.utils.http import url_has_allowed_host_and_scheme
from django.db import models

logger = logging.getLogger(__name__)

from .forms import CareerApplicationForm, ContactForm, PublicTestimonialForm
from .services.errors import collect_form_errors, run_with_messages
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
    SiteConfiguration,
    TeamMember,
    Testimonial,
)





class DashboardPasswordResetView(PasswordResetView):
    """Keep provider outages from surfacing as an unhandled 500 page."""

    def form_valid(self, form):
        try:
            return super().form_valid(form)
        except Exception:
            logger.exception("Dashboard password reset email could not be sent.")
            messages.error(
                self.request,
                "We could not send the reset email right now. Please try again later or contact the site administrator.",
            )
            return self.form_invalid(form)


class DashboardPasswordResetConfirmView(PasswordResetConfirmView):
    """A successful mailbox password reset also verifies dashboard email."""

    def form_valid(self, form):
        response = super().form_valid(form)
        user = form.user
        profile = getattr(user, "dashboard_profile", None)
        if profile is not None and not profile.email_verified:
            profile.email_verified = True
            profile.save(update_fields=["email_verified"])
        return response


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
        "contact_form": ContactForm(),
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
    return render(request, "core/careers.html", {
        "openings": openings,
        "career_page": CareerPageContent.load(),
        "application_form": CareerApplicationForm(),
    })


def _send_career_application_emails(application_id, resume_filename, resume_content):
    """Send career emails outside the applicant's HTTP request."""
    from django.db import close_old_connections

    try:
        close_old_connections()
        application = CareerApplication.objects.select_related("opening").get(pk=application_id)
        recipients = [
            address.strip()
            for address in getattr(settings, "CONTACT_NOTIFICATION_EMAILS", "").split(",")
            if address.strip()
        ]
        if not recipients:
            raise RuntimeError("No career notification recipients are configured.")

        applicant_email = html.escape(application.email)
        applicant_name = html.escape(application.full_name)
        role_name = application.opening.title if application.opening else "General Application"
        safe_role = html.escape(role_name)
        cover_letter = html.escape(application.cover_letter or "Not provided").replace("\\r\\n", "\\n").replace("\\r", "\\n").replace("\\n", "<br>")
        received = timezone.localtime(application.created_at).strftime("%d %b %Y, %I:%M %p")

        company_body = f"""
        <!doctype html><html lang="en"><body style="margin:0;padding:24px;background:#f7f5ef;color:#202b38;font-family:Arial,Helvetica,sans-serif;line-height:1.6;">
          <div style="max-width:640px;margin:auto;padding:24px;background:#fff;border-radius:12px;">
            <h2 style="margin-top:0;color:#8b6b32;">New Career Application – ARBEOX</h2>
            <p>A new application has been submitted through the ARBEOX Careers page.</p>
            <p><strong>Applicant:</strong> {applicant_name}<br>
            <strong>Email:</strong> <a href="mailto:{applicant_email}">{applicant_email}</a><br>
            <strong>Mobile:</strong> {html.escape(application.phone or "Not provided")}<br>
            <strong>Position:</strong> {safe_role}<br>
            <strong>Submitted:</strong> {html.escape(received)}</p>
            <p><strong>Cover letter:</strong><br>{cover_letter}</p>
            <p>The applicant's resume is attached to this email.</p>
            <p>Regards,<br><strong>ARBEOX Website</strong></p>
          </div>
        </body></html>
        """
        _send_brevo_contact_email(
            f"New career application: {role_name} – {application.full_name}",
            company_body,
            recipients[:1],
            reply_to=application.email,
            reply_name=application.full_name,
            bcc_recipients=recipients[1:],
            attachments=[{"name": resume_filename, "content": resume_content}],
        )
        logger.info("Brevo career application notification sent for application id=%s.", application.pk)

        confirmation_body = f"""
        <!doctype html><html lang="en"><body style="margin:0;padding:24px;background:#f7f5ef;color:#202b38;font-family:Arial,Helvetica,sans-serif;line-height:1.6;">
          <div style="max-width:640px;margin:auto;padding:24px;background:#fff;border-radius:12px;">
            <h2 style="margin-top:0;color:#8b6b32;">Application received</h2>
            <p>Dear {applicant_name},</p>
            <p>Thank you for your interest in joining ARBEOX. We have successfully received your application for <strong>{safe_role}</strong>.</p>
            <p>Our team will review your profile and contact you if your experience matches our requirements.</p>
            <p>Regards,<br><strong>ARBEOX Hiring Team</strong><br>ARBEOX</p>
          </div>
        </body></html>
        """
        _send_brevo_contact_email(
            "Your application has been received – ARBEOX",
            confirmation_body,
            [application.email],
            reply_to=recipients[0],
            reply_name="ARBEOX Hiring Team",
        )
        logger.info("Career application confirmation sent for application id=%s.", application.pk)
    except Exception as exc:
        logger.exception(
            "Career application email notification failed for application id=%s: %s",
            application_id,
            str(exc)[:300],
        )
    finally:
        close_old_connections()


def career_apply(request):
    if request.method != "POST":
        return redirect("careers")

    form = CareerApplicationForm(request.POST, request.FILES)
    if not form.is_valid():
        for error in collect_form_errors(form):
            messages.error(request, error)
        return render(
            request,
            "core/careers.html",
            {
                "openings": CareerOpening.objects.filter(is_active=True),
                "career_page": CareerPageContent.load(),
                "application_form": form,
            },
            status=400,
        )

    opening_id = request.POST.get("opening", "").strip()
    opening = None
    if opening_id:
        opening = CareerOpening.objects.filter(pk=opening_id, is_active=True).first()
        if opening is None:
            messages.error(request, "The selected job opening is no longer available.")
            return redirect("careers")

    cleaned = form.cleaned_data
    uploaded_resume = cleaned["resume"]
    resume_filename = os.path.basename(uploaded_resume.name)
    uploaded_resume.seek(0)
    resume_content = base64.b64encode(uploaded_resume.read()).decode("ascii")
    uploaded_resume.seek(0)

    saved, application = run_with_messages(
        request,
        lambda: CareerApplication.objects.create(
            opening=opening, full_name=cleaned["full_name"], email=cleaned["email"],
            phone=cleaned["phone"], cover_letter=cleaned["cover_letter"], resume=uploaded_resume,
        ),
        action="save career application",
        success_message=CareerPageContent.load().success_message,
        failure_message="Your application could not be submitted right now. Please try again later.",
    )
    if not saved:
        return redirect("careers")

    # Send both Brevo emails in a background thread so the applicant does not
    # wait for external email API calls before seeing the success page.
    email_thread = threading.Thread(
        target=_send_career_application_emails,
        args=(application.pk, resume_filename, resume_content),
        name=f"career-email-{application.pk}",
        daemon=True,
    )
    email_thread.start()

    return redirect("careers")

def _zoho_http_error_summary(exc, secrets=()):
    """Extract useful, non-sensitive fields from a Zoho HTTP error response."""
    try:
        raw_body = exc.read(4096).decode("utf-8", errors="replace")
    except Exception:
        raw_body = ""

    if not raw_body:
        return "Zoho returned an empty error response."

    try:
        payload = json.loads(raw_body)
    except json.JSONDecodeError:
        content_type = exc.headers.get("Content-Type", "unknown") if exc.headers else "unknown"
        return f"Non-JSON error response (content-type: {content_type}, {len(raw_body)} bytes)."

    allowed_keys = {"code", "error", "message", "description", "status", "details", "moreinfo"}
    parts = []

    def collect(value, depth=0):
        if depth > 2 or len(parts) >= 6:
            return
        if isinstance(value, dict):
            for key, item in value.items():
                normalized_key = str(key).lower()
                if normalized_key in allowed_keys:
                    if isinstance(item, (str, int, float, bool)):
                        text = str(item)
                        for secret in secrets:
                            if secret:
                                text = text.replace(secret, "[redacted]")
                        text = re.sub(r"[A-Z0-9._%+-]+@[A-Z0-9.-]+\\.[A-Z]{2,}", "[email]", text, flags=re.I)
                        parts.append(f"{normalized_key}={text[:180]}")
                    elif isinstance(item, (dict, list)):
                        collect(item, depth + 1)
                elif isinstance(item, (dict, list)) and normalized_key in {"data", "response", "result", "errorinfo"}:
                    collect(item, depth + 1)
        elif isinstance(value, list):
            for item in value[:5]:
                collect(item, depth + 1)

    collect(payload)
    return "; ".join(parts) if parts else "JSON error response contained no recognized diagnostic fields."


def _send_zoho_mail_api(subject, content, recipients, reply_to=None, bcc_recipients=None):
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

    try:
        with urlopen(token_request, timeout=12) as response:
            token_result = json.loads(response.read().decode("utf-8"))
    except HTTPError as exc:
        detail = _zoho_http_error_summary(
            exc,
            secrets=(settings.ZOHO_MAIL_CLIENT_SECRET, settings.ZOHO_MAIL_REFRESH_TOKEN),
        )
        logger.warning("Zoho OAuth returned HTTP %s: %s", exc.code, detail)
        raise RuntimeError(f"Zoho OAuth returned HTTP {exc.code}: {detail}") from exc
    except URLError as exc:
        raise RuntimeError(f"Could not connect to Zoho OAuth: {exc.reason}") from exc
    except (json.JSONDecodeError, UnicodeDecodeError) as exc:
        raise RuntimeError("Zoho OAuth returned an unreadable response.") from exc

    access_token = token_result.get("access_token")
    if not access_token:
        error_code = str(token_result.get("error", "unknown"))[:80]
        raise RuntimeError(f"Zoho OAuth did not return an access token (error: {error_code}).")

    payload = {
        "fromAddress": settings.DEFAULT_FROM_EMAIL,
        "toAddress": ",".join(recipients),
        "subject": subject,
        "content": content,
        "mailFormat": "html",
    }
    if reply_to:
        payload["replyTo"] = reply_to
    if bcc_recipients:
        payload["bccAddress"] = ",".join(bcc_recipients)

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
        detail = _zoho_http_error_summary(
            exc,
            secrets=(
                settings.ZOHO_MAIL_CLIENT_SECRET,
                settings.ZOHO_MAIL_REFRESH_TOKEN,
                access_token,
            ),
        )
        logger.warning("Zoho Mail API returned HTTP %s: %s", exc.code, detail)
        raise RuntimeError(f"Zoho Mail API returned HTTP {exc.code}: {detail}") from exc
    except URLError as exc:
        raise RuntimeError(f"Could not connect to Zoho Mail API: {exc.reason}") from exc
    except (json.JSONDecodeError, UnicodeDecodeError) as exc:
        raise RuntimeError("Zoho Mail API returned an unreadable response.") from exc

    status_data = result.get("status")
    status_code = str(status_data.get("code", "")) if isinstance(status_data, dict) else ""
    if status_code not in ("200", "201"):
        safe_code = str(status_data.get("description", "unknown"))[:120] if isinstance(status_data, dict) else "missing status"
        raise RuntimeError(f"Zoho Mail API did not confirm success ({safe_code}).")
    return result



def _send_brevo_contact_email(subject, content, recipients, reply_to, reply_name="", bcc_recipients=None, attachments=None):
    """Send website enquiry notifications through Brevo with the visitor as Reply-To."""
    api_key = getattr(settings, "BREVO_API_KEY", "")
    sender_email = getattr(settings, "BREVO_SENDER_EMAIL", "") or settings.DEFAULT_FROM_EMAIL
    sender_name = getattr(settings, "BREVO_SENDER_NAME", "ARBEOX")
    if not api_key:
        raise RuntimeError("Brevo is not configured: BREVO_API_KEY is missing.")
    if not sender_email:
        raise RuntimeError("Brevo is not configured: BREVO_SENDER_EMAIL is missing.")

    payload = {
        "sender": {"name": sender_name, "email": sender_email},
        "to": [{"email": recipients[0]}],
        "subject": subject,
        "htmlContent": content,
        "replyTo": {
            "email": reply_to,
            **({"name": reply_name} if reply_name else {}),
        },
    }
    if bcc_recipients:
        payload["bcc"] = [{"email": address} for address in bcc_recipients]
    if attachments:
        payload["attachment"] = attachments

    api_request = Request(
        "https://api.brevo.com/v3/smtp/email",
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "api-key": api_key,
            "Content-Type": "application/json",
            "Accept": "application/json",
        },
        method="POST",
    )
    try:
        with urlopen(api_request, timeout=15) as response:
            response_body = response.read().decode("utf-8")
            result = json.loads(response_body) if response_body else {}
            if response.status not in (200, 201, 202):
                raise RuntimeError(f"Brevo did not confirm email delivery (HTTP {response.status}).")
            return result
    except HTTPError as exc:
        # Do not expose API keys or raw provider payloads in application logs.
        try:
            error_data = json.loads(exc.read().decode("utf-8"))
            error_message = str(error_data.get("message", "Provider rejected the request"))[:240]
        except Exception:
            error_message = "Provider rejected the request"
        logger.warning("Brevo contact notification returned HTTP %s: %s", exc.code, error_message)
        raise RuntimeError(f"Brevo email API returned HTTP {exc.code}: {error_message}") from exc
    except URLError as exc:
        raise RuntimeError(f"Could not connect to Brevo email API: {exc.reason}") from exc
    except (json.JSONDecodeError, UnicodeDecodeError) as exc:
        raise RuntimeError("Brevo email API returned an unreadable response.") from exc


def _send_contact_notification(contact_message):
    """Persist notification state independently from the enquiry lifecycle."""
    now = timezone.now()
    claimed = ContactMessage.objects.filter(
        pk=contact_message.pk,
        email_status__in=("pending", "failed"),
    ).update(
        email_status="sending",
        email_attempts=models.F("email_attempts") + 1,
        last_email_attempt_at=now,
        email_error="",
    )
    if not claimed:
        # Prevent simultaneous admin retries from dispatching duplicate messages.
        return False
    contact_message.refresh_from_db()
    recipients = [
        address.strip()
        for address in getattr(settings, "CONTACT_NOTIFICATION_EMAILS", "").split(",")
        if address.strip()
    ]
    if not recipients:
        ContactMessage.objects.filter(pk=contact_message.pk).update(
            email_status="failed", email_error="No notification recipients are configured."
        )
        return False
    subject = (
        f"New website enquiry: {contact_message.subject}"
        if contact_message.subject else f"New website enquiry from {contact_message.name}"
    )
    message_html = html.escape(contact_message.message or "").replace("\\r\\n", "\\n").replace("\\r", "\\n").replace("\\n", "<br>")
    details = [
        ("Name", contact_message.name),
        ("Email", contact_message.email),
        ("Phone", contact_message.phone or "Not provided"),
        ("Subject", contact_message.subject or "Not provided"),
        ("Received", timezone.localtime(contact_message.created_at).strftime("%d %b %Y, %I:%M %p")),
    ]
    detail_rows = "".join(
        f'<tr><td style="padding:7px 18px 7px 0;color:#596579;font-size:14px;vertical-align:top;white-space:nowrap;">{html.escape(label)}</td>'
        f'<td style="padding:7px 0;color:#182230;font-size:14px;vertical-align:top;">{html.escape(str(value))}</td></tr>'
        for label, value in details
    )
    # Use the logo currently configured in the Django admin (Site Configuration).
    # Cloudinary returns an absolute URL; local media URLs are made absolute for email clients.
    logo_html = ""
    try:
        site_config = SiteConfiguration.load()
        if site_config.logo:
            logo_url = site_config.logo.url
            if logo_url.startswith("/"):
                logo_url = f"https://www.arbeox.in{logo_url}"
            logo_html = (
                f'<img src="{html.escape(logo_url, quote=True)}" alt="ARBEOX" '
                'width="132" style="display:block;width:132px;max-width:132px;height:auto;border:0;">'
            )
    except Exception:
        logger.exception("Could not load ARBEOX logo for contact notification email.")

    body = f'''
    <!doctype html>
    <html lang="en">
      <body style="margin:0;padding:0;background:#ffffff;color:#202b38;font-family:Arial,Helvetica,sans-serif;font-size:14px;line-height:1.65;">
        <div style="max-width:620px;margin:0 auto;padding:24px 22px;">
          <div style="margin:0 0 24px;">{logo_html}</div>
          <p style="margin:0 0 16px;">Hello,</p>
          <p style="margin:0 0 18px;">A new enquiry has been submitted through the ARBEOX website. The details are below.</p>
          <p style="margin:0 0 12px;">Name: <strong>{html.escape(contact_message.name)}</strong><br>
          Email: <a href="mailto:{html.escape(contact_message.email, quote=True)}" style="color:#2457a7;">{html.escape(contact_message.email)}</a>
          &nbsp; <a href="mailto:{html.escape(contact_message.email, quote=True)}?subject={quote('Re: ' + (contact_message.subject or 'Your ARBEOX enquiry'))}" style="color:#2457a7;font-weight:600;">Reply to visitor</a><br>
          Phone: {html.escape(contact_message.phone or "Not provided")}<br>
          Subject: {html.escape(contact_message.subject or "Not provided")}<br>
          Received: {html.escape(timezone.localtime(contact_message.created_at).strftime("%d %b %Y, %I:%M %p"))}</p>
          <p style="margin:0 0 6px;"><strong>Message:</strong></p>
          <p style="margin:0 0 20px;color:#202b38;">{message_html}</p>
          <p style="margin:0 0 4px;">Please follow up with the visitor using the email address above.</p>
          <p style="margin:18px 0 0;">Regards,<br><strong>ARBEOX Team</strong></p>
          <p style="margin:22px 0 0;padding-top:12px;border-top:1px solid #e4e7ec;color:#7a8493;font-size:11px;">Automated notification from <a href="https://www.arbeox.in" style="color:#7a8493;">www.arbeox.in</a>.</p>
        </div>
      </body>
    </html>
    '''
    # Only website contact notifications use Brevo. Other site email flows remain unchanged.
    primary_recipient = recipients[:1]
    hidden_recipients = recipients[1:]
    try:
        _send_brevo_contact_email(
            subject,
            body,
            primary_recipient,
            reply_to=contact_message.email,
            reply_name=contact_message.name,
            bcc_recipients=hidden_recipients,
        )
    except Exception as exc:
        safe_error = str(exc)
        if getattr(settings, "BREVO_API_KEY", ""):
            safe_error = safe_error.replace(settings.BREVO_API_KEY, "[redacted]")
        ContactMessage.objects.filter(pk=contact_message.pk).update(
            email_status="failed", email_error=safe_error[:1000]
        )
        logger.warning("Brevo contact notification failed for enquiry id=%s: %s", contact_message.pk, safe_error[:300])
        return False
    ContactMessage.objects.filter(pk=contact_message.pk).update(
        email_status="sent", email_sent_at=timezone.now(), email_error=""
    )
    logger.info("Zoho contact notification sent for enquiry id=%s.", contact_message.pk)
    return True


def contact(request):
    contact_page = ContactPageContent.load()

    form = ContactForm(request.POST if request.method == "POST" else None)
    if request.method == "POST":
        if not form.is_valid():
            for error in collect_form_errors(form):
                messages.error(request, error, extra_tags="contact")
            # Re-render the bound form so entered values and server-side errors are not lost.
            return render(
                request,
                "core/contact.html",
                {"contact_page": contact_page, "contact_form": form},
                status=400,
            )

        cleaned = form.cleaned_data
        saved, contact_message = run_with_messages(
            request,
            lambda: ContactMessage.objects.create(
                name=cleaned["name"], email=cleaned["email"],
                phone=cleaned["phone"], subject=cleaned["subject"],
                message=cleaned["message"],
            ),
            action="save contact enquiry",
            success_message=contact_page.success_message,
            failure_message="Your enquiry could not be saved right now. Please try again later.",
        )
        if not saved:
            return redirect(f"{reverse('contact')}#contact-form")

        _send_contact_notification(contact_message)

        next_url = request.POST.get("next", "").strip()
        if next_url and url_has_allowed_host_and_scheme(next_url, allowed_hosts={request.get_host()}):
            return redirect(next_url)
        return redirect(f"{reverse('contact')}#contact-form")

    context = {"contact_page": contact_page, "contact_form": form}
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
        saved, _ = run_with_messages(
            request, testimonial.save, action="save public testimonial",
            success_message="Thanks for your review. It is now live on the website.",
            failure_message="Your review could not be saved right now. Please try again later.",
        )
    else:
        for error in collect_form_errors(form):
            messages.error(request, error, extra_tags="testimonial")

    if next_url and url_has_allowed_host_and_scheme(next_url, allowed_hosts={request.get_host()}):
        return redirect(next_url)
    return redirect("home")