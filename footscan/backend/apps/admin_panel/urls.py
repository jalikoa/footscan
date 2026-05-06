from django.urls import path
from . import views

app_name = "admin_panel"

urlpatterns = [
    path("dashboard/",                  views.DashboardView.as_view(),             name="dashboard"),

    # User management
    path("users/",                      views.AdminUserListView.as_view(),          name="user-list"),
    path("users/<uuid:id>/",            views.AdminUserDetailView.as_view(),        name="user-detail"),
    path("users/<uuid:id>/restrict/",   views.AdminRestrictUserView.as_view(),      name="user-restrict"),
    path("users/<uuid:id>/unrestrict/", views.AdminUnrestrictUserView.as_view(),    name="user-unrestrict"),
    path("users/<uuid:id>/delete/",     views.AdminDeleteUserView.as_view(),        name="user-delete"),

    # Order management
    path("orders/",                     views.AdminOrderListView.as_view(),         name="order-list"),
    path("orders/<uuid:id>/",           views.AdminOrderDetailView.as_view(),       name="order-detail"),
    path("orders/<uuid:id>/status/",    views.AdminOrderStatusUpdateView.as_view(), name="order-status"),
    path("orders/<uuid:id>/set-price/", views.AdminSetPriceView.as_view(),          name="order-set-price"),
    path("orders/<uuid:id>/add-tracking/", views.AdminAddTrackingView.as_view(),    name="order-tracking"),

    # Scans
    path("scans/",                      views.AdminScanListView.as_view(),          name="scan-list"),

    # Audit & ML
    path("audit-logs/",                 views.AuditLogListView.as_view(),           name="audit-logs"),
    path("ml-consent-users/",           views.MLConsentUsersView.as_view(),         name="ml-consent-users"),
]