"""Reusable server-side validation helpers shared by public and dashboard forms.

Keep business rules here so every form uses the same validation behavior.
"""
import re
import zipfile
from urllib.parse import urlsplit

from django import forms
from django.core.exceptions import ValidationError
from django.core.validators import validate_email


def validate_email_address(value):
    """Return a normalized email or raise Django ValidationError."""
    value = (value or "").strip().lower()
    try:
        validate_email(value)
    except ValidationError:
        raise ValidationError("Enter a complete, valid email address (e.g. name@gmail.com).")

    local_part, separator, domain = value.rpartition("@")
    labels = domain.split(".")
    if (
        not separator
        or not local_part
        or len(local_part) > 64
        or len(labels) < 2
        or any(
            not label
            or len(label) > 63
            or label.startswith("-")
            or label.endswith("-")
            for label in labels
        )
        or len(labels[-1]) < 2
        or not labels[-1].isalpha()
    ):
        raise ValidationError(
            "Enter a complete email address with a valid domain, such as name@gmail.com."
        )
    return value


def validate_phone_number(
    value,
    *,
    region=None,
    calling_code=None,
    mobile_only=True,
    allow_blank=True,
):
    """Validate a phone number against the selected region's libphonenumber metadata."""
    value = (value or "").strip()
    if not value:
        if allow_blank:
            return ""
        raise ValidationError("Please enter a phone number.")

    if not re.fullmatch(r"[+0-9().\-\s]{1,50}", value):
        raise ValidationError("Use digits only; spaces, brackets and hyphens are allowed.")
    digits = re.sub(r"\D", "", value)

    if not region:
        if not 7 <= len(digits) <= 15:
            raise ValidationError("Enter a phone number containing 7 to 15 digits.")
        return value

    import phonenumbers
    import pycountry

    try:
        parsed = phonenumbers.parse(value, region)
    except phonenumbers.NumberParseException:
        raise ValidationError("Enter a valid mobile number for the selected country.")

    if calling_code and parsed.country_code != int(calling_code):
        raise ValidationError("The number's country code does not match the selected country.")

    national_number = str(parsed.national_number)
    if region == "IN":
        if len(national_number) != 10:
            raise ValidationError("For India (+91), mobile numbers must contain exactly 10 digits.")
        if national_number[0] not in "6789":
            raise ValidationError(
                "For India (+91), mobile numbers must be 10 digits and start with 6, 7, 8 or 9."
            )

    possible = phonenumbers.is_possible_number_with_reason(parsed)
    if possible != phonenumbers.ValidationResult.IS_POSSIBLE:
        country = pycountry.countries.get(alpha_2=region)
        country_name = country.name if country else region
        metadata = phonenumbers.PhoneMetadata.metadata_for_region(region)
        desc = metadata.mobile if mobile_only and metadata else (metadata.general_desc if metadata else None)
        lengths = sorted({n for n in (desc.possible_length if desc else ()) if 1 <= n <= 15})
        if lengths:
            if len(lengths) == 1:
                length_text = f"must contain exactly {lengths[0]} digits"
            else:
                length_text = f"must contain {min(lengths)} to {max(lengths)} digits"
            raise ValidationError(f"For {country_name} (+{calling_code or parsed.country_code}), mobile numbers {length_text}.")
        raise ValidationError(f"Enter a valid {country_name} mobile number.")

    if not phonenumbers.is_valid_number_for_region(parsed, region):
        country = pycountry.countries.get(alpha_2=region)
        country_name = country.name if country else region
        example = phonenumbers.example_number_for_type(region, phonenumbers.PhoneNumberType.MOBILE)
        example_text = phonenumbers.national_significant_number(example) if example else ""
        suffix = f" Example: {example_text}." if example_text else ""
        raise ValidationError(
            f"Enter a valid {country_name} (+{calling_code or parsed.country_code}) mobile number.{suffix}"
        )

    if mobile_only:
        number_type = phonenumbers.number_type(parsed)
        if number_type not in (
            phonenumbers.PhoneNumberType.MOBILE,
            phonenumbers.PhoneNumberType.FIXED_LINE_OR_MOBILE,
        ):
            country = pycountry.countries.get(alpha_2=region)
            country_name = country.name if country else region
            raise ValidationError(f"For {country_name}, enter a valid mobile number, not a landline.")

    return phonenumbers.format_number(parsed, phonenumbers.PhoneNumberFormat.E164)


def get_phone_country_data(*, include_empty=False):
    """Build country picker rules from libphonenumber's numbering metadata."""
    import phonenumbers
    import pycountry

    choices = [("", "Select country")] if include_empty else []
    countries = []
    for region in phonenumbers.SUPPORTED_REGIONS:
        country = pycountry.countries.get(alpha_2=region)
        calling_code = phonenumbers.country_code_for_region(region)
        if not calling_code:
            continue
        # Keep every numbering-plan region, even if pycountry lacks a display name.
        country_name = country.name if country else region
        if region == "US":
            country_name = "United States (USA)"
        flag = "".join(chr(0x1F1E6 + ord(char) - ord("A")) for char in region)
        value = f"{region}|{calling_code}"
        label = f"{flag} +{calling_code} · {country_name}"
        aliases = "USA United States America" if region == "US" else ""
        aliases += " UK Britain Great Britain United Kingdom" if region == "GB" else ""
        search_terms = f"{region} {calling_code} {country_name} {aliases}"
        metadata = phonenumbers.PhoneMetadata.metadata_for_region(region)
        mobile_desc = metadata.mobile if metadata else None
        # Only mobile-number metadata is authoritative here. General-number
        # lengths also include landlines and can make the mobile limit too loose.
        lengths = sorted({
            n for n in (mobile_desc.possible_length if mobile_desc else ())
            if 1 <= n <= 15
        })
        example = phonenumbers.example_number_for_type(
            region, phonenumbers.PhoneNumberType.MOBILE
        )
        example_number = phonenumbers.national_significant_number(example) if example else ""
        # Exclude territories that have no mobile-number metadata/example;
        # exposing them would create an unusable country-picker option.
        if not lengths and not example_number:
            continue
        # When a region has no explicit mobile length list, use its official
        # mobile example length rather than a broad general/landline length.
        if not lengths and example_number:
            lengths = [len(example_number)]
        max_length = max(lengths) if lengths else (len(example_number) if example_number else 15)
        if region == "IN":
            rule_message = "For India (+91), mobile numbers must be 10 digits and start with 6, 7, 8 or 9."
            max_length = 10
        else:
            rule_message = (
                f"For {country_name} (+{calling_code}), enter a valid mobile number"
                + (f", for example {example_number}." if example_number else ".")
            )
        countries.append({
            "value": value,
            "label": label,
            "search_terms": search_terms,
            "region": region,
            "calling_code": str(calling_code),
            "example": example_number,
            "max_length": max_length,
            "allowed_lengths": lengths,
            "rule_message": rule_message,
        })
    countries.sort(key=lambda item: item["label"].casefold())
    choices.extend((item["value"], item["label"]) for item in countries)
    return choices, countries


def validate_selected_phone_number(value, country, *, allow_blank=True):
    """Apply the shared country-aware mobile rule used by APIs and Django forms."""
    value = (value or "").strip()
    if not value and allow_blank:
        return ""
    if not country or "|" not in country:
        raise ValidationError("Please select a country calling code.")
    region, calling_code = country.split("|", 1)
    import phonenumbers
    if region not in phonenumbers.SUPPORTED_REGIONS:
        raise ValidationError("Please select a valid country.")
    expected_code = str(phonenumbers.country_code_for_region(region))
    if calling_code != expected_code:
        raise ValidationError("The selected country calling code is invalid.")
    return validate_phone_number(
        value, region=region, calling_code=calling_code, mobile_only=True,
        allow_blank=allow_blank,
    )

def validate_safe_url(value):
    """Allow only absolute HTTP(S) URLs without embedded credentials."""
    try:
        parsed = urlsplit(value)
        if (
            parsed.scheme not in {"http", "https"}
            or not parsed.hostname
            or parsed.username
            or parsed.password
        ):
            raise ValueError("Unsafe URL")
    except (TypeError, ValueError):
        raise ValidationError("Enter a valid http:// or https:// URL.")
    return value


def validate_image_upload(upload, *, max_size=5 * 1024 * 1024):
    """Check image size and actual image readability, not only its extension."""
    if not upload:
        return upload
    if getattr(upload, "size", 0) > max_size:
        raise ValidationError("Image must be 5 MB or smaller.")
    try:
        from PIL import Image

        upload.seek(0)
        with Image.open(upload) as image:
            image.verify()
        upload.seek(0)
    except Exception:
        try:
            upload.seek(0)
        except Exception:
            pass
        raise ValidationError("Upload a valid, uncorrupted image file.")
    return upload


def validate_resume_upload(upload, *, max_size=5 * 1024 * 1024):
    """Validate resume extension, size and PDF/DOC/DOCX file signature."""
    if not upload:
        raise ValidationError("Please upload your resume.")
    allowed = (".pdf", ".doc", ".docx")
    if not upload.name.lower().endswith(allowed):
        raise ValidationError("Resume must be a PDF, DOC or DOCX file.")
    if upload.size == 0:
        raise ValidationError("The uploaded resume is empty.")
    if upload.size > max_size:
        raise ValidationError("Resume must be 5 MB or smaller.")

    upload.seek(0)
    signature = upload.read(8)
    upload.seek(0)
    valid_pdf = signature.startswith(b"%PDF-")
    valid_doc = signature.startswith(bytes.fromhex("D0CF11E0A1B11AE1"))
    valid_docx = signature.startswith(b"PK\x03\x04")
    if not (valid_pdf or valid_doc or valid_docx):
        raise ValidationError(
            "The file content does not match a supported PDF, DOC or DOCX document."
        )

    if valid_docx:
        try:
            with zipfile.ZipFile(upload) as archive:
                if "word/document.xml" not in archive.namelist():
                    raise ValidationError("Upload a valid DOCX document.")
        except (zipfile.BadZipFile, OSError):
            raise ValidationError("Upload a valid DOCX document.")
        finally:
            upload.seek(0)
    return upload
