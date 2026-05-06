from django.urls import path
from . import views

app_name = "orders"

urlpatterns = [
    path("",                                    views.OrderListCreateView.as_view(),  name="order-list"),
    path("<uuid:order_id>/",                    views.OrderDetailView.as_view(),      name="order-detail"),
    path("<uuid:order_id>/status-history/",     views.OrderStatusHistoryView.as_view(), name="order-history"),
    path("<uuid:order_id>/confirm-price/",      views.ConfirmPriceView.as_view(),     name="order-confirm-price"),
    path("<uuid:order_id>/tracking/",           views.TrackingView.as_view(),         name="order-tracking"),
]