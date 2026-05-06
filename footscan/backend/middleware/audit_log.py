"""
Audit Log Middleware — logs sensitive route access automatically.
"""
import logging

logger = logging.getLogger(__name__)

SENSITIVE_PATHS = [
    "/api/v1/auth/",
    "/api/v1/users/data-export/",
    "/api/v1/users/data-delete/",
    "/api/v1/admin/",
]


class AuditLogMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        response = self.get_response(request)

        # Log 4xx/5xx on sensitive paths
        if response.status_code >= 400:
            for path in SENSITIVE_PATHS:
                if request.path.startswith(path):
                    user = getattr(request, "user", None)
                    logger.warning(
                        f"Sensitive path error: {request.method} {request.path} "
                        f"→ {response.status_code} | user={getattr(user, 'id', 'anon')}"
                    )
                    break

        return response