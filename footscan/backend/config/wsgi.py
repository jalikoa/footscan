"""
FootScan — ASGI Configuration
Handles both HTTP (Django) and WebSocket (Channels) connections.
"""
import os
from django.core.asgi import get_asgi_application
from channels.routing import ProtocolTypeRouter, URLRouter
from channels.security.websocket import AllowedHostsOriginValidator
from channels.auth import AuthMiddlewareStack
from django.urls import path

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings.development")

# Import consumers after Django setup
django_asgi_app = get_asgi_application()

from apps.scans.consumers import ScanProgressConsumer  # noqa: E402

# ── WebSocket URL patterns ─────────────────────────────────
# ws://host/ws/scan/{task_id}/    — real-time scan processing progress
websocket_urlpatterns = [
    path("ws/scan/<str:task_id>/", ScanProgressConsumer.as_asgi()),
]

application = ProtocolTypeRouter({
    # HTTP → Django REST Framework
    "http": django_asgi_app,

    # WebSocket → Django Channels (JWT auth middleware)
    "websocket": AllowedHostsOriginValidator(
        AuthMiddlewareStack(
            URLRouter(websocket_urlpatterns)
        )
    ),
})