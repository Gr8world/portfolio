from django import forms
from django.contrib.auth.forms import AuthenticationForm

from .models import Testimonial



class AdminValidationMixin:
    """Shared server-side validation for dynamically generated dashboard forms."""
    MAX_IMAGE_SIZE = 5 * 1024 * 1024

    def clean(self):
        cleaned_data = super().clean()
        import re
        from urllib.parse import urlsplit
        from django.core.exceptions import ValidationError
        from django.core.validators import validate_email

        for field_name, value in cleaned_data.items():
            if value in (None, ""):
                continue
            field = self.fields.get(field_name)
            if isinstance(field, forms.EmailField):
                try:
                    validate_email(value)
                    local_part, domain = value.rsplit("@", 1)
                    labels = domain.split(".")
                    if (not local_part or len(local_part) > 64 or len(labels) < 2
                            or any(not label or len(label) > 63 or label.startswith("-") or label.endswith("-") for label in labels)
                            or len(labels[-1]) < 2 or not labels[-1].isalpha()):
                        raise ValidationError("Enter a complete email address with a valid domain.")
                except (ValidationError, ValueError):
                    self.add_error(field_name, "Enter a complete, valid email address (e.g. name@gmail.com).")
            elif isinstance(field, forms.URLField):
                try:
                    parsed = urlsplit(value)
                    if parsed.scheme not in {"http", "https"} or not parsed.hostname or parsed.username or parsed.password:
                        raise ValueError("Unsafe URL")
                except ValueError:
                    self.add_error(field_name, "Enter a valid http:// or https:// URL.")
            elif "phone" in field_name.lower() or "mobile" in field_name.lower():
                digits = re.sub(r"\D", "", str(value))
                if (not re.fullmatch(r"[+0-9().\-\s]{7,50}", str(value))
                        or not 7 <= len(digits) <= 15):
                    self.add_error(field_name, "Enter a valid phone number containing 7 to 15 digits.")
            if isinstance(field, forms.ImageField):
                if getattr(value, "size", 0) > self.MAX_IMAGE_SIZE:
                    self.add_error(field_name, "Image must be 5 MB or smaller.")
                elif getattr(value, "size", 0):
                    try:
                        from PIL import Image
                        value.seek(0)
                        with Image.open(value) as uploaded_image:
                            uploaded_image.verify()
                        value.seek(0)
                    except Exception:
                        self.add_error(field_name, "Upload a valid, uncorrupted image file.")
                        try:
                            value.seek(0)
                        except Exception:
                            pass
        return cleaned_data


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
        _apply_form_styles(self)

    def clean_name(self):
        value = " ".join(self.cleaned_data["name"].split())
        if len(value) < 2 or not any(character.isalpha() for character in value):
            raise forms.ValidationError("Enter a valid name with at least 2 characters.")
        return value

    def clean_position(self):
        value = " ".join(self.cleaned_data["position"].split())
        if len(value) < 2:
            raise forms.ValidationError("Position must contain at least 2 characters.")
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
        import phonenumbers
        import pycountry

        choices = [("", "Select country")]
        for region in phonenumbers.SUPPORTED_REGIONS:
            country = pycountry.countries.get(alpha_2=region)
            calling_code = phonenumbers.country_code_for_region(region)
            if country and calling_code:
                flag = "".join(chr(0x1F1E6 + ord(char) - ord("A")) for char in region)
                choices.append((f"{region}|{calling_code}", f"{flag} +{calling_code} · {country.name}"))
        choices[1:] = sorted(choices[1:], key=lambda item: item[1].casefold())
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

        import re
        import phonenumbers
        region, calling_code = selected_country.split("|", 1)
        if not re.fullmatch(r"[0-9().\-\s]{5,25}", raw_phone):
            self.add_error("phone", "Use digits only; spaces, brackets and hyphens are allowed.")
            return cleaned_data
        try:
            parsed = phonenumbers.parse(raw_phone, region)
        except phonenumbers.NumberParseException:
            self.add_error("phone", "Enter a valid phone number for the selected country.")
            return cleaned_data
        if parsed.country_code != int(calling_code) or not phonenumbers.is_valid_number_for_region(parsed, region):
            self.add_error("phone", "This number is not valid for the selected country.")
            return cleaned_data
        number_type = phonenumbers.number_type(parsed)
        if number_type not in (phonenumbers.PhoneNumberType.MOBILE, phonenumbers.PhoneNumberType.FIXED_LINE_OR_MOBILE):
            self.add_error("phone", "Please enter a mobile number for the selected country, not a landline.")
            return cleaned_data
        if region == "IN":
            national_number = str(parsed.national_number)
            if len(national_number) != 10 or national_number[0] not in "6789":
                self.add_error("phone", "Indian mobile numbers must be 10 digits and start with 6, 7, 8 or 9.")
                return cleaned_data
        cleaned_data["phone"] = phonenumbers.format_number(parsed, phonenumbers.PhoneNumberFormat.E164)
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
        from django.core.validators import validate_email
        from django.core.exceptions import ValidationError

        value = self.cleaned_data['email'].strip().lower()
        try:
            validate_email(value)
        except ValidationError:
            raise forms.ValidationError('Enter a complete, valid email address.')
        if '@' not in value:
            raise forms.ValidationError('Enter a complete email address, such as name@gmail.com.')
        local_part, domain = value.rsplit('@', 1)
        labels = domain.split('.')
        if (not local_part or len(local_part) > 64 or len(labels) < 2
                or any(not label or len(label) > 63 or label.startswith('-') or label.endswith('-') for label in labels)
                or len(labels[-1]) < 2 or not labels[-1].isalpha()):
            raise forms.ValidationError('Enter a complete email address with a valid domain, such as name@gmail.com.')
        return value

    def clean_name(self):
        value = " ".join(self.cleaned_data["name"].split())
        if not any(character.isalpha() for character in value):
            raise forms.ValidationError("Please enter a valid name.")
        return value

    def clean_phone(self):
        value = self.cleaned_data.get("phone", "")
        if value:
            import re
            digits = re.sub(r"\D", "", value)
            if not re.fullmatch(r"[+0-9().\-\s]{7,20}", value) or not 7 <= len(digits) <= 15:
                raise forms.ValidationError("Please enter a valid phone number containing 7 to 15 digits.")
        return value

    def clean_subject(self):
        return " ".join(self.cleaned_data.get("subject", "").split())

    def clean_message(self):
        value = self.cleaned_data["message"].strip()
        if len(value) < 10:
            raise forms.ValidationError("Message must contain at least 10 characters.")
        return value



class CareerApplicationForm(forms.Form):
    """Validate public job applications before any uploaded file is stored."""
    full_name = forms.CharField(min_length=2, max_length=160, strip=True)
    email = forms.EmailField()
    phone = forms.CharField(max_length=30, required=False, strip=True)
    cover_letter = forms.CharField(max_length=5000, required=False, strip=True)
    resume = forms.FileField()

    def clean_full_name(self):
        value = " ".join(self.cleaned_data["full_name"].split())
        if not any(character.isalpha() for character in value):
            raise forms.ValidationError("Please enter a valid full name.")
        return value

    def clean_email(self):
        from django.core.exceptions import ValidationError
        from django.core.validators import validate_email

        value = self.cleaned_data["email"].strip().lower()
        try:
            validate_email(value)
        except ValidationError:
            raise forms.ValidationError("Enter a complete, valid email address.")
        local_part, domain = value.rsplit("@", 1)
        labels = domain.split(".")
        if (not local_part or len(local_part) > 64 or len(labels) < 2
                or any(not label or len(label) > 63 or label.startswith("-") or label.endswith("-") for label in labels)
                or len(labels[-1]) < 2 or not labels[-1].isalpha()):
            raise forms.ValidationError("Enter a complete email address with a valid domain, such as name@gmail.com.")
        return value

    def clean_phone(self):
        import re
        value = self.cleaned_data.get("phone", "")
        if value:
            digits = re.sub(r"\D", "", value)
            if not re.fullmatch(r"[+0-9().\-\s]{7,30}", value) or not 7 <= len(digits) <= 15:
                raise forms.ValidationError("Enter a valid phone number containing 7 to 15 digits.")
        return value

    def clean_resume(self):
        resume = self.cleaned_data["resume"]
        allowed_extensions = (".pdf", ".doc", ".docx")
        if not resume.name.lower().endswith(allowed_extensions):
            raise forms.ValidationError("Resume must be a PDF, DOC or DOCX file.")
        if resume.size == 0:
            raise forms.ValidationError("The uploaded resume is empty.")
        if resume.size > 5 * 1024 * 1024:
            raise forms.ValidationError("Resume must be 5 MB or smaller.")

        # Check the actual file signature; extensions alone can be spoofed.
        import zipfile
        resume.seek(0)
        signature = resume.read(8)
        resume.seek(0)
        valid_pdf = signature.startswith(b"%PDF-")
        valid_doc = signature.startswith(bytes.fromhex("D0CF11E0A1B11AE1"))
        valid_docx = signature.startswith(b"PK\x03\x04")
        if not (valid_pdf or valid_doc or valid_docx):
            raise forms.ValidationError("The file content does not match a supported PDF, DOC or DOCX document.")
        if valid_docx:
            try:
                with zipfile.ZipFile(resume) as archive:
                    if "word/document.xml" not in archive.namelist():
                        raise forms.ValidationError("Upload a valid DOCX document.")
            except (zipfile.BadZipFile, OSError):
                raise forms.ValidationError("Upload a valid DOCX document.")
            finally:
                resume.seek(0)
        return resume
