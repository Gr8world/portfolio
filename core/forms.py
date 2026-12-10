from django import forms
from django.contrib.auth.forms import AuthenticationForm, PasswordResetForm
from django.urls import reverse
from django.utils.html import escape
from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from django.db import transaction
import unicodedata
from hashlib import sha256

from django.core.cache import cache

from .models import Testimonial, ContactFormValidationSettings, DashboardUserProfile
from .services.validation import (
    validate_email_address, validate_phone_number, validate_safe_url,
    validate_image_upload, validate_resume_upload,
    get_phone_country_data, validate_selected_phone_number,
)



def _normalize_person_name(value, error_message):
    """Accept Unicode names with spaces and common name punctuation."""
    value = unicodedata.normalize("NFC", " ".join(value.split()))
    allowed_punctuation = " .-'’"
    letter_count = 0
    for character in value:
        category = unicodedata.category(character)
        if category.startswith("L"):
            letter_count += 1
        elif not category.startswith("M") and character not in allowed_punctuation:
            raise forms.ValidationError(error_message)
    if letter_count < 2:
        raise forms.ValidationError(error_message)
    return value


class AdminValidationMixin:
    """Shared server-side validation for dynamically generated dashboard forms."""
    def clean(self):
        cleaned_data = super().clean()
        for field_name, value in list(cleaned_data.items()):
            if value in (None, ""):
                continue
            field = self.fields.get(field_name)
            try:
                if isinstance(field, forms.EmailField):
                    cleaned_data[field_name] = validate_email_address(value)
                elif isinstance(field, forms.URLField):
                    cleaned_data[field_name] = validate_safe_url(value)
                elif "phone" in field_name.lower() or "mobile" in field_name.lower():
                    cleaned_data[field_name] = validate_phone_number(value)
                elif isinstance(field, forms.ImageField):
                    cleaned_data[field_name] = validate_image_upload(value)
            except forms.ValidationError as error:
                self.add_error(field_name, error)
        return cleaned_data


class BrevoPasswordResetForm(PasswordResetForm):
    """Send Django's secure password-reset links through the configured Brevo API."""

    def get_users(self, email):
        """Only issue dashboard reset links to active staff accounts."""
        for user in super().get_users(email):
            if user.is_staff:
                yield user

    def save(self, *args, **kwargs):
        # Use the host that received the request, not a stale Django Site domain.
        request = kwargs.get("request")
        if request is not None:
            host = request.get_host().split(":", 1)[0].lower()
            kwargs["domain_override"] = request.get_host()
            kwargs["use_https"] = request.is_secure() or host not in {"localhost", "127.0.0.1"}

        # Do not let repeated requests flood a staff mailbox. The response from
        # PasswordResetView remains identical whether this cooldown is active or not.
        email = self.cleaned_data["email"].strip().casefold()
        throttle_key = "dashboard-password-reset:" + sha256(email.encode("utf-8")).hexdigest()
        if not cache.add(throttle_key, True, timeout=60):
            return
        try:
            return super().save(*args, **kwargs)
        except Exception:
            cache.delete(throttle_key)
            raise

    def send_mail(
        self, subject_template_name, email_template_name, context,
        from_email, to_email, html_email_template_name=None,
    ):
        from django.conf import settings
        from .views import _send_brevo_contact_email

        protocol = context.get("protocol", "https")
        domain = context.get("domain", "arbeox.in")
        reset_path = reverse(
            "password_reset_confirm",
            kwargs={"uidb64": context["uid"], "token": context["token"]},
        )
        reset_url = f"{protocol}://{domain}{reset_path}"
        subject = "Reset your ARBEOX dashboard password"
        safe_url = escape(reset_url)
        safe_username = escape(context["user"].get_username())
        html_message = f"""<!doctype html>
<html lang="en"><body style="margin:0;padding:28px;background:#f6f3ec;color:#24231f;font-family:Arial,Helvetica,sans-serif;line-height:1.6;">
  <div style="max-width:560px;margin:0 auto;padding:30px;background:#fff;border:1px solid #e9e3d7;border-radius:16px;">
    <p style="margin:0 0 8px;color:#9a7a3e;font-size:11px;font-weight:bold;letter-spacing:2px;">ARBEOX · ADMIN WORKSPACE</p>
    <h2 style="margin:0 0 14px;font-size:23px;">Reset your password</h2>
    <p>Hello {safe_username},</p>
    <p>We received a request to reset the password for your ARBEOX dashboard account. Use the secure button below to set a new password.</p>
    <p style="margin:26px 0;"><a href="{safe_url}" style="display:inline-block;padding:13px 22px;border-radius:9px;background:#211d18;color:#fff;text-decoration:none;font-weight:bold;">Reset password</a></p>
    <p style="font-size:12px;color:#777;">If the button does not work, copy this link into your browser:<br><a href="{safe_url}" style="color:#8a6c35;word-break:break-all;">{safe_url}</a></p>
    <p style="font-size:12px;color:#777;">If you did not request this change, you can safely ignore this email. Your password will not change unless you use the link.</p>
  </div></body></html>"""
        sender = getattr(settings, "BREVO_SENDER_EMAIL", "") or from_email or settings.DEFAULT_FROM_EMAIL
        _send_brevo_contact_email(
            subject,
            html_message,
            [to_email],
            reply_to=sender,
            reply_name=getattr(settings, "BREVO_SENDER_NAME", "ARBEOX"),
        )


class DashboardResendVerificationForm(forms.Form):
    email = forms.EmailField(
        label="Work email address",
        widget=forms.EmailInput(attrs={
            "placeholder": "name@company.com",
            "autocomplete": "email",
            "inputmode": "email",
            "autocapitalize": "none",
            "spellcheck": "false",
            "maxlength": "254",
            "title": "Enter a complete email address, for example name@gmail.com.",
        }),
    )

    def clean_email(self):
        # Reuse the same normalization and validation used by the public contact form.
        return validate_email_address(self.cleaned_data["email"])


class DashboardLoginForm(AuthenticationForm):
    username = forms.CharField(
        widget=forms.TextInput(
            attrs={"placeholder": "Username", "autocomplete": "username"}
        )
    )
    password = forms.CharField(
        widget=forms.PasswordInput(
            attrs={"placeholder": "Password", "autocomplete": "current-password"}
        )
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        _apply_form_styles(self)



class DashboardStaffCreationForm(forms.Form):
    """Create a staff account through a superuser-authorized dashboard workflow."""
    role = forms.ChoiceField(
        label="Dashboard role",
        choices=DashboardUserProfile.ROLE_CHOICES,
        help_text="Access is restricted by role on both the dashboard menu and backend URLs.",
    )
    username = forms.CharField(max_length=150)
    email = forms.EmailField()
    phone_country = forms.ChoiceField(choices=(), required=True)
    phone = forms.CharField(max_length=30, required=True, strip=True)
    password1 = forms.CharField(widget=forms.PasswordInput, strip=False)
    password2 = forms.CharField(widget=forms.PasswordInput, strip=False)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        choices, self.phone_country_data = get_phone_country_data()
        self.fields["phone_country"].choices = choices
        if not self.is_bound:
            self.initial.setdefault("phone_country", "IN|91")
        self.fields["email"].widget.attrs.update({
            "autocomplete": "email",
            "inputmode": "email",
            "autocapitalize": "none",
            "spellcheck": "false",
            "maxlength": "254",
            "title": "Enter a complete email address, for example name@gmail.com.",
        })
        _apply_form_styles(self)

    def clean_username(self):
        username = self.cleaned_data["username"].strip()
        user_model = get_user_model()
        if user_model._default_manager.filter(username__iexact=username).exists():
            raise forms.ValidationError("This username is already in use.")
        return username

    def clean_email(self):
        email = validate_email_address(self.cleaned_data["email"])
        user_model = get_user_model()
        if user_model._default_manager.filter(email__iexact=email).exists():
            raise forms.ValidationError("An account with this email already exists.")
        return email

    def clean(self):
        cleaned = super().clean()
        phone = cleaned.get("phone", "")
        country = cleaned.get("phone_country", "")
        if phone and country:
            try:
                cleaned["phone"] = validate_selected_phone_number(
                    phone, country, allow_blank=False
                )
                if DashboardUserProfile.objects.filter(phone=cleaned["phone"]).exists():
                    self.add_error("phone", "This mobile number is already linked to a staff account.")
            except forms.ValidationError as error:
                self.add_error("phone", error)

        password1 = cleaned.get("password1")
        password2 = cleaned.get("password2")
        if password1 and password2 and password1 != password2:
            self.add_error("password2", "The passwords do not match.")
        if password1:
            try:
                validate_password(password1)
            except forms.ValidationError as error:
                self.add_error("password1", error)
        return cleaned

    @transaction.atomic
    def save(self):
        cleaned = self.cleaned_data
        user_model = get_user_model()
        user = user_model._default_manager.create_user(
            username=cleaned["username"],
            email=cleaned["email"],
            password=cleaned["password1"],
        )
        user.is_staff = True
        user.save(update_fields=["is_staff"])
        DashboardUserProfile.objects.create(
            user=user,
            phone=cleaned["phone"],
            role=cleaned["role"],
        )
        return user


class TestimonialDashboardForm(AdminValidationMixin, forms.ModelForm):
    class Meta:
        model = Testimonial
        exclude = ("rating",)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        _apply_form_styles(self)


class PublicTestimonialForm(AdminValidationMixin, forms.ModelForm):
    class Meta:
        model = Testimonial
        fields = ["name", "position", "company", "photo", "message", "rating"]
        widgets = {
            "name": forms.TextInput(attrs={"placeholder": "Your full name"}),
            "position": forms.TextInput(
                attrs={"placeholder": "Your role or designation"}
            ),
            "company": forms.TextInput(attrs={"placeholder": "Company name"}),
            "message": forms.Textarea(
                attrs={
                    "placeholder": "Share your experience working with us",
                    "rows": 4,
                }
            ),
            "rating": forms.Select(
                attrs={
                    "class": "w-full rounded-xl border border-slate-200 bg-white px-4 py-3 text-slate-900 outline-none transition focus:border-blue-500 focus:ring-2 focus:ring-blue-100"
                },
                choices=[(i, f"{'★' * i} ({i}/5)") for i in range(1, 6)],
            ),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["rating"].help_text = "Choose a rating from 1 to 5."
        self.fields["photo"].required = False
        self.fields["name"].min_length = 2
        self.fields["position"].min_length = 2
        self.fields["message"].min_length = 10
        self.fields["message"].max_length = 3000
        self.fields["name"].widget.attrs.update({
            "required": "required", "minlength": "2", "maxlength": "200",
            "data-testimonial-validate": "name",
            "title": "Use letters, spaces, apostrophes or hyphens only.",
        })
        self.fields["position"].widget.attrs.update({
            "required": "required", "minlength": "2", "maxlength": "200",
            "data-testimonial-validate": "position",
            "title": "Enter a role using letters, spaces and common punctuation; numbers are not allowed.",
        })
        self.fields["company"].widget.attrs.update({
            "maxlength": "200", "data-testimonial-validate": "company",
            "title": "Use a company name with letters; numbers and common company punctuation are allowed.",
        })
        self.fields["message"].widget.attrs.update({
            "required": "required", "minlength": "10", "maxlength": "3000",
            "data-testimonial-validate": "message",
            "title": "Review must contain at least 10 characters.",
        })
        _apply_form_styles(self)

    def clean_name(self):
        value = " ".join(self.cleaned_data["name"].split())
        if len(value) < 2:
            raise forms.ValidationError("Enter a valid name with at least 2 characters.")
        return _normalize_person_name(value, "Enter a valid name using letters only.")

    def clean_position(self):
        value = unicodedata.normalize("NFC", " ".join(self.cleaned_data["position"].split()))
        if len(value) < 2:
            raise forms.ValidationError("Position must contain at least 2 characters.")
        allowed_punctuation = " .-'’&/+,()"
        letter_count = 0
        for character in value:
            category = unicodedata.category(character)
            if category.startswith("L"):
                letter_count += 1
            elif not category.startswith("M") and character not in allowed_punctuation:
                raise forms.ValidationError(
                    "Position must use letters and common punctuation only; numbers are not allowed."
                )
        if letter_count < 2:
            raise forms.ValidationError("Enter a meaningful job title or position.")
        return value

    def clean_company(self):
        value = unicodedata.normalize("NFC", " ".join(self.cleaned_data.get("company", "").split()))
        if not value:
            return value
        allowed_punctuation = " .-'’&/+,()"
        letter_count = 0
        for character in value:
            category = unicodedata.category(character)
            if category.startswith("L"):
                letter_count += 1
            elif category.startswith("N"):
                continue
            elif not category.startswith("M") and character not in allowed_punctuation:
                raise forms.ValidationError("Enter a valid company name.")
        if letter_count < 2:
            raise forms.ValidationError("Company name must contain at least 2 letters.")
        return value

    def clean_message(self):
        value = self.cleaned_data["message"].strip()
        if len(value) < 10:
            raise forms.ValidationError("Review must contain at least 10 characters.")
        if len(value) > 3000:
            raise forms.ValidationError("Review cannot exceed 3000 characters.")
        return value


def build_styled_modelform(model, fields="__all__"):
    class BaseStyledModelForm(AdminValidationMixin, forms.ModelForm):
        def __init__(self, *args, **kwargs):
            super().__init__(*args, **kwargs)
            _apply_form_styles(self)

    meta = type("Meta", (), {"model": model, "fields": fields})
    return type(
        f"{model.__name__}DashboardForm", (BaseStyledModelForm,), {"Meta": meta}
    )


def _apply_form_styles(form):
    for field in form.fields.values():
        widget = field.widget

        if "class" in widget.attrs:
            continue

        if isinstance(widget, forms.CheckboxInput):
            widget.attrs["class"] = (
                "h-4 w-4 rounded border-slate-300 text-blue-600 focus:ring-blue-500"
            )
            continue

        if isinstance(widget, (forms.Select, forms.SelectMultiple)):
            widget.attrs["class"] = (
                "w-full rounded-xl border border-slate-200 bg-white px-4 py-3 "
                "text-slate-900 outline-none transition focus:border-blue-500 "
                "focus:ring-2 focus:ring-blue-100"
            )
            continue

        if isinstance(widget, forms.FileInput):
            widget.attrs["class"] = (
                "block w-full rounded-xl border border-dashed border-slate-300 "
                "bg-slate-50 px-4 py-3 text-sm text-slate-600"
            )
            if isinstance(field, forms.ImageField):
                widget.attrs["accept"] = "image/*"
            continue

        widget.attrs["class"] = (
            "w-full rounded-xl border border-slate-200 bg-white px-4 py-3 "
            "text-slate-900 outline-none transition focus:border-blue-500 "
            "focus:ring-2 focus:ring-blue-100"
        )

        if isinstance(widget, forms.Textarea):
            widget.attrs.setdefault("rows", 5)


class ContactForm(forms.Form):
    """Validate public contact enquiries on the server before saving them."""
    name = forms.CharField(
        min_length=2,
        max_length=200,
        strip=True,
        error_messages={
            "required": "Please enter your name.",
            "min_length": "Name must contain at least 2 characters.",
            "max_length": "Name cannot exceed 200 characters.",
        },
    )
    email = forms.EmailField(
        error_messages={
            "required": "Please enter your email address.",
            "invalid": "Please enter a valid email address.",
        },
    )
    phone_country = forms.ChoiceField(choices=(), required=False, label="Country")
    phone = forms.CharField(max_length=25, required=False, strip=True)
    subject = forms.CharField(max_length=300, required=False, strip=True)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.validation_settings = ContactFormValidationSettings.load()
        rules = self.validation_settings
        self.fields["name"].required = rules.name_required
        self.fields["name"].min_length = rules.name_min_length
        self.fields["name"].max_length = rules.name_max_length
        self.fields["email"].required = rules.email_required
        self.fields["phone"].required = rules.phone_required
        self.fields["subject"].required = rules.subject_required
        self.fields["subject"].max_length = rules.subject_max_length
        self.fields["message"].required = rules.message_required
        self.fields["message"].min_length = rules.message_min_length
        self.fields["message"].max_length = rules.message_max_length
        for field_name in ("name", "email", "phone", "subject", "message"):
            field = self.fields[field_name]
            field.widget.attrs["data-live-validate"] = "true"
            if field.required:
                field.widget.attrs["required"] = "required"
            else:
                field.widget.attrs.pop("required", None)
            if getattr(field, "min_length", None):
                field.widget.attrs["minlength"] = field.min_length
            if getattr(field, "max_length", None):
                field.widget.attrs["maxlength"] = field.max_length
        choices, self.phone_country_data = get_phone_country_data(include_empty=True)
        self.fields["phone_country"].choices = choices
        if not self.is_bound:
            self.initial.setdefault("phone_country", "IN|91")

    def clean(self):
        cleaned_data = super().clean()
        raw_phone = cleaned_data.get("phone", "")
        selected_country = cleaned_data.get("phone_country", "")
        if not raw_phone:
            cleaned_data["phone"] = ""
            return cleaned_data
        if not selected_country:
            self.add_error("phone_country", "Please select your country.")
            return cleaned_data
        try:
            cleaned_data["phone"] = validate_selected_phone_number(
                raw_phone, selected_country
            )
        except forms.ValidationError as error:
            self.add_error("phone", error)
        return cleaned_data

    message = forms.CharField(
        min_length=10,
        max_length=10000,
        strip=True,
        error_messages={
            "required": "Please enter your message.",
            "min_length": "Message must contain at least 10 characters.",
        },
    )

    def clean_email(self):
        value = self.cleaned_data.get("email", "")
        if not value and not self.validation_settings.email_required:
            return ""
        return validate_email_address(value)

    def clean_name(self):
        raw_value = self.cleaned_data.get("name", "")
        if not raw_value and not self.validation_settings.name_required:
            return ""
        value = _normalize_person_name(
            raw_value,
            "Please enter a valid name using letters only."
        )
        rules = self.validation_settings
        if len(value) < rules.name_min_length:
            raise forms.ValidationError(
                f"Name must contain at least {rules.name_min_length} characters."
            )
        if len(value) > rules.name_max_length:
            raise forms.ValidationError(
                f"Name cannot exceed {rules.name_max_length} characters."
            )
        return value

    def clean_subject(self):
        return " ".join(self.cleaned_data.get("subject", "").split())

    def clean_message(self):
        value = self.cleaned_data.get("message", "").strip()
        rules = self.validation_settings
        if rules.message_required and not value:
            raise forms.ValidationError("Please enter your message.")
        if value and len(value) < rules.message_min_length:
            raise forms.ValidationError(
                f"Message must contain at least {rules.message_min_length} characters."
            )
        if len(value) > rules.message_max_length:
            raise forms.ValidationError(
                f"Message cannot exceed {rules.message_max_length} characters."
            )
        return value



class CareerApplicationForm(forms.Form):
    """Validate public job applications before any uploaded file is stored."""
    full_name = forms.CharField(min_length=2, max_length=160, strip=True)
    email = forms.EmailField()
    phone_country = forms.ChoiceField(choices=(), required=False, label="Country code")
    phone = forms.CharField(max_length=30, required=False, strip=True)
    cover_letter = forms.CharField(max_length=5000, required=False, strip=True)
    resume = forms.FileField()

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        choices, self.phone_country_data = get_phone_country_data()
        self.fields["phone_country"].choices = choices
        if not self.is_bound:
            self.initial.setdefault("phone_country", "IN|91")

    def clean_full_name(self):
        return _normalize_person_name(
            self.cleaned_data["full_name"], "Please enter a valid full name using letters only."
        )

    def clean_email(self):
        return validate_email_address(self.cleaned_data["email"])

    def clean(self):
        cleaned = super().clean()
        phone = cleaned.get("phone", "")
        country = cleaned.get("phone_country", "")
        if phone:
            if not country:
                self.add_error("phone_country", "Select the country code for your mobile number.")
            else:
                try:
                    cleaned["phone"] = validate_selected_phone_number(phone, country)
                except forms.ValidationError as error:
                    self.add_error("phone", error)
        else:
            cleaned["phone"] = ""
        return cleaned

    def clean_resume(self):
        return validate_resume_upload(self.cleaned_data["resume"])
