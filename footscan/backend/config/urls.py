"""
FootScan — Master URL Configuration
All API routes defined here.
"""
from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static

# ── API Version prefix ─────────────────────────────────────
API_V1 = "api/v1"

urlpatterns = [
    # Django admin (restricted in prod via Nginx)
    path("django-admin/", admin.site.urls),

    # ── Authentication ─────────────────────────────────────
    # POST   /api/v1/auth/register/
    # POST   /api/v1/auth/verify-email/
    # POST   /api/v1/auth/login/
    # POST   /api/v1/auth/logout/
    # POST   /api/v1/auth/token/refresh/
    # POST   /api/v1/auth/forgot-password/
    # POST   /api/v1/auth/verify-otp/
    # POST   /api/v1/auth/reset-password/
    # POST   /api/v1/auth/resend-otp/
    # GET    /api/v1/auth/me/
    path(f"{API_V1}/auth/", include("apps.authentication.urls")),

    # ── Users ──────────────────────────────────────────────
    # GET    /api/v1/users/profile/
    # PATCH  /api/v1/users/profile/
    # DELETE /api/v1/users/profile/       (GDPR account deletion)
    # GET    /api/v1/users/addresses/
    # POST   /api/v1/users/addresses/
    # GET    /api/v1/users/addresses/{id}/
    # PATCH  /api/v1/users/addresses/{id}/
    # DELETE /api/v1/users/addresses/{id}/
    # POST   /api/v1/users/addresses/{id}/set-default/
    # GET    /api/v1/users/consent/
    # POST   /api/v1/users/consent/grant/
    # POST   /api/v1/users/consent/revoke/
    # GET    /api/v1/users/data-export/    (GDPR data portability)
    # DELETE /api/v1/users/data-delete/    (GDPR right to erasure)
    path(f"{API_V1}/users/", include("apps.users.urls")),

    # ── Scans ──────────────────────────────────────────────
    # GET    /api/v1/scans/                (list user's scans)
    # POST   /api/v1/scans/initiate/       (start scan session)
    # GET    /api/v1/scans/{id}/
    # DELETE /api/v1/scans/{id}/
    # POST   /api/v1/scans/{id}/upload-url/      (get presigned S3 PUT URL)
    # POST   /api/v1/scans/{id}/confirm-upload/  (all images uploaded, start processing)
    # GET    /api/v1/scans/{id}/status/    (task progress — for reconnect)
    # POST   /api/v1/scans/{id}/cancel/
    path(f"{API_V1}/scans/", include("apps.scans.urls")),

    # ── 3D Models ──────────────────────────────────────────
    # GET    /api/v1/models/               (list user's models)
    # GET    /api/v1/models/{id}/
    # DELETE /api/v1/models/{id}/
    # GET    /api/v1/models/{id}/preview-url/    (presigned GLB URL)
    # GET    /api/v1/models/{id}/stl-url/        (presigned STL URL)
    # GET    /api/v1/models/{id}/customizations/ (list saved customizations)
    # POST   /api/v1/models/{id}/customizations/ (save customization)
    # GET    /api/v1/models/{id}/customizations/{cid}/
    # PATCH  /api/v1/models/{id}/customizations/{cid}/
    # DELETE /api/v1/models/{id}/customizations/{cid}/
    # POST   /api/v1/models/{id}/customizations/{cid}/set-active/
    path(f"{API_V1}/models/", include("apps.models3d.urls")),

    # ── Orders ─────────────────────────────────────────────
    # GET    /api/v1/orders/               (list user's orders)
    # POST   /api/v1/orders/               (create order from model)
    # GET    /api/v1/orders/{id}/
    # DELETE /api/v1/orders/{id}/          (cancel — only if received/priced)
    # GET    /api/v1/orders/{id}/status-history/
    # POST   /api/v1/orders/{id}/confirm-price/  (user accepts quoted price)
    # GET    /api/v1/orders/{id}/tracking/
    path(f"{API_V1}/orders/", include("apps.orders.urls")),

    # ── Admin Panel ────────────────────────────────────────
    # GET    /api/v1/admin/dashboard/            (stats overview)
    # GET    /api/v1/admin/users/                (list all users)
    # GET    /api/v1/admin/users/{id}/
    # PATCH  /api/v1/admin/users/{id}/
    # POST   /api/v1/admin/users/{id}/restrict/
    # POST   /api/v1/admin/users/{id}/unrestrict/
    # DELETE /api/v1/admin/users/{id}/           (hard delete, GDPR)
    # GET    /api/v1/admin/orders/               (all orders)
    # GET    /api/v1/admin/orders/{id}/
    # PATCH  /api/v1/admin/orders/{id}/status/   (update order state)
    # POST   /api/v1/admin/orders/{id}/set-price/
    # POST   /api/v1/admin/orders/{id}/add-tracking/
    # GET    /api/v1/admin/scans/                (all scans)
    # GET    /api/v1/admin/scans/{id}/
    # GET    /api/v1/admin/audit-logs/           (security audit trail)
    # GET    /api/v1/admin/ml-consent-users/     (users who consented to ML)
    path(f"{API_V1}/admin/", include("apps.admin_panel.urls")),
]

# Dev only — serve media files locally
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)