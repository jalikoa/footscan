"""
Security Headers Middleware — adds hardened HTTP response headers.
"""


class SecurityHeadersMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        response = self.get_response(request)
        response["X-Content-Type-Options"]  = "nosniff"
        response["X-Frame-Options"]         = "DENY"
        response["X-XSS-Protection"]        = "1; mode=block"
        response["Referrer-Policy"]         = "strict-origin-when-cross-origin"
        response["Permissions-Policy"]      = "geolocation=(), microphone=(), camera=(self)"
        response["Cache-Control"]           = "no-store, max-age=0"
        return response