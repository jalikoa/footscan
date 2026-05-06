"""
FootScan — Audit Logging Utility
GDPR Article 30 — Records of Processing Activities
"""
import logging
from typing import Optional

logger = logging.getLogger(__name__)


def log_action(
    action: str,
    user,
    request,
    success: bool = True,
    detail: Optional[dict] = None,
):
    """
    Write to AuditLog. Fire-and-forget — never raise exceptions.
    """
    try:
        from apps.authentication.models import AuditLog

        ip = _get_ip(request)
        ua = request.META.get("HTTP_USER_AGENT", "")[:500]

        AuditLog.objects.create(
            user=user if user and user.is_authenticated else None,
            action=action,
            ip_address=ip,
            user_agent=ua,
            success=success,
            detail=detail or {},
        )
    except Exception as e:
        # Audit logging must never break the main request
        logger.error(f"AuditLog write failed: {e}")


def _get_ip(request) -> Optional[str]:
    x_forwarded = request.META.get("HTTP_X_FORWARDED_FOR")
    if x_forwarded:
        return x_forwarded.split(",")[0].strip()
    return request.META.get("REMOTE_ADDR")