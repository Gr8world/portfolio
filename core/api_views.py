"""Small JSON endpoints used by reusable frontend form components."""
import json

from django.core.exceptions import ValidationError
from django.http import JsonResponse
from django.views.decorators.http import require_POST

from .services.validation import validate_selected_phone_number


@require_POST
def validate_phone_api(request):
    """Validate a phone value using the exact service used by Django forms."""
    try:
        payload = json.loads(request.body or b"{}")
    except (json.JSONDecodeError, UnicodeDecodeError):
        return JsonResponse({"valid": False, "message": "Invalid request."}, status=400)

    if not isinstance(payload, dict):
        return JsonResponse({"valid": False, "message": "Invalid request."}, status=400)

    phone = str(payload.get("phone", "")).strip()
    country = str(payload.get("country", "")).strip()
    if not phone:
        return JsonResponse({"valid": True, "message": "", "normalized": ""})

    try:
        normalized = validate_selected_phone_number(phone, country, allow_blank=False)
    except ValidationError as error:
        message = error.messages[0] if error.messages else "Enter a valid mobile number."
        return JsonResponse({"valid": False, "message": message})

    return JsonResponse({"valid": True, "message": "", "normalized": normalized})
