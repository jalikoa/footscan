"""
FootScan — Custom Exceptions + DRF Exception Handler
"""
from rest_framework.views import exception_handler
from rest_framework.response import Response
from rest_framework import status


class InvalidStatusTransition(Exception):
    pass


class SecurityError(Exception):
    pass


class InsufficientImagesError(Exception):
    pass


class MeshValidationError(Exception):
    pass


class ConsentRequiredError(Exception):
    pass


def custom_exception_handler(exc, context):
    """
    Wraps all DRF errors in consistent JSON envelope:
    { "error": { "code": "...", "message": "...", "detail": {} } }
    """
    response = exception_handler(exc, context)

    if response is not None:
        error_payload = {
            "error": {
                "code":    _get_error_code(response.status_code),
                "message": _flatten_errors(response.data),
                "detail":  response.data,
            }
        }
        response.data = error_payload
        return response

    # Handle our custom exceptions
    if isinstance(exc, InvalidStatusTransition):
        return Response(
            {"error": {"code": "invalid_transition", "message": str(exc), "detail": {}}},
            status=status.HTTP_400_BAD_REQUEST,
        )

    if isinstance(exc, ConsentRequiredError):
        return Response(
            {"error": {"code": "consent_required", "message": str(exc), "detail": {}}},
            status=status.HTTP_403_FORBIDDEN,
        )

    return None


def _get_error_code(status_code: int) -> str:
    mapping = {
        400: "bad_request",
        401: "unauthorized",
        403: "forbidden",
        404: "not_found",
        405: "method_not_allowed",
        409: "conflict",
        429: "rate_limited",
        500: "internal_error",
    }
    return mapping.get(status_code, "error")


def _flatten_errors(data) -> str:
    if isinstance(data, dict):
        for key, val in data.items():
            if key != "detail":
                return f"{key}: {_flatten_errors(val)}"
        return str(data.get("detail", "An error occurred"))
    if isinstance(data, list):
        return str(data[0]) if data else "An error occurred"
    return str(data)