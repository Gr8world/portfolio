"""Shared backend error utilities for views and form workflows."""
import logging

from django.core.exceptions import ValidationError
from django.db import DatabaseError, transaction


class BackendOperationError(Exception):
    """Safe exception raised when a backend write cannot be completed."""


def run_backend_operation(operation, *, action):
    """Run a database-backed operation atomically and log expected failures.

    The original exception is retained as the cause for server-side diagnostics;
    callers should show only a safe message to the visitor.
    """
    try:
        with transaction.atomic():
            return operation()
    except (DatabaseError, ValidationError, OSError):
        logging.getLogger("core.backend").exception(
            "Backend operation failed: %s", action
        )
        raise BackendOperationError(action) from None


def collect_form_errors(form):
    """Return user-safe validation messages from a bound Django form."""
    errors = []
    for field_name, field_errors in form.errors.items():
        if field_name == "__all__":
            label = "Form"
        else:
            label = str(form.fields.get(field_name).label or field_name.replace("_", " ").title()) if form.fields.get(field_name) else field_name.replace("_", " ").title()
        for error in field_errors:
            errors.append(f"{label}: {error}")
    return errors


def try_backend_operation(operation, *, action):
    """Return (success, result) while keeping expected write failures logged."""
    try:
        return True, run_backend_operation(operation, action=action)
    except BackendOperationError:
        return False, None

def run_with_messages(request, operation, *, action, success_message, failure_message):
    """Execute a write and attach safe success/failure feedback to the request."""
    from django.contrib import messages

    success, result = try_backend_operation(operation, action=action)
    if success:
        messages.success(request, success_message)
        return True, result
    messages.error(request, failure_message)
    return False, None
