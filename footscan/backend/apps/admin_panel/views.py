from django.db.models import Sum, Count, Q
from rest_framework import generics, status
from rest_framework.response import Response
from rest_framework.views import APIView
from django_filters.rest_framework import DjangoFilterBackend
from rest_framework.filters import SearchFilter, OrderingFilter

from apps.authentication.models import User, AuditLog
from apps.authentication.permissions import IsAdminUser
from apps.orders.models import Order
from apps.scans.models import Scan
from apps.users.models import ConsentRecord
from utils.audit import log_action
from .serializers import (
    AdminUserSerializer, AdminOrderSerializer,
    AdminOrderStatusUpdateSerializer, AdminSetPriceSerializer,
    AdminAddTrackingSerializer, AuditLogSerializer, DashboardSerializer,
)


class DashboardView(APIView):
    permission_classes = [IsAdminUser]

    def get(self, request):
        from django.db.models import DecimalField
        from django.db.models.functions import Coalesce

        data = {
            "total_users":     User.objects.count(),
            "active_users":    User.objects.filter(is_active=True).count(),
            "total_scans":     Scan.objects.count(),
            "total_orders":    Order.objects.count(),
            "pending_orders":  Order.objects.filter(
                status__in=[Order.Status.RECEIVED, Order.Status.PRICED]
            ).count(),
            "revenue_total":   Order.objects.filter(
                status__in=[Order.Status.PAYMENT_CONFIRMED, Order.Status.IN_PRODUCTION,
                            Order.Status.QUALITY_CHECK, Order.Status.SHIPPING,
                            Order.Status.OUT_FOR_DELIVERY, Order.Status.DELIVERED]
            ).aggregate(t=Sum("price"))["t"] or 0,
            "ml_consent_users": ConsentRecord.objects.filter(
                consent_type="ml_training", is_granted=True
            ).values("user").distinct().count(),
        }
        return Response(DashboardSerializer(data).data)


class AdminUserListView(generics.ListAPIView):
    serializer_class   = AdminUserSerializer
    permission_classes = [IsAdminUser]
    filter_backends    = [SearchFilter, OrderingFilter]
    search_fields      = ["email", "profile__first_name", "profile__last_name"]
    ordering_fields    = ["created_at", "email"]
    ordering           = ["-created_at"]

    def get_queryset(self):
        return User.objects.select_related("profile").prefetch_related("scans", "orders")


class AdminUserDetailView(generics.RetrieveUpdateAPIView):
    serializer_class   = AdminUserSerializer
    permission_classes = [IsAdminUser]
    queryset           = User.objects.select_related("profile")
    lookup_field       = "id"


class AdminRestrictUserView(APIView):
    permission_classes = [IsAdminUser]

    def post(self, request, id):
        user = generics.get_object_or_404(User, pk=id)
        user.is_restricted = True
        user.save(update_fields=["is_restricted"])
        log_action(AuditLog.Action.ACCOUNT_RESTRICT, user, request,
                   detail={"restricted_by": str(request.user.id)})
        return Response({"message": f"User {user.email} restricted."})


class AdminUnrestrictUserView(APIView):
    permission_classes = [IsAdminUser]

    def post(self, request, id):
        user = generics.get_object_or_404(User, pk=id)
        user.is_restricted = False
        user.save(update_fields=["is_restricted"])
        return Response({"message": f"User {user.email} unrestricted."})


class AdminDeleteUserView(APIView):
    permission_classes = [IsAdminUser]

    def delete(self, request, id):
        user = generics.get_object_or_404(User, pk=id)
        from apps.users.services import UserService
        UserService.delete_account(user)
        return Response(status=status.HTTP_204_NO_CONTENT)


class AdminOrderListView(generics.ListAPIView):
    serializer_class   = AdminOrderSerializer
    permission_classes = [IsAdminUser]
    filter_backends    = [DjangoFilterBackend, SearchFilter, OrderingFilter]
    filterset_fields   = ["status", "currency"]
    search_fields      = ["user__email", "tracking_number"]
    ordering_fields    = ["created_at", "price"]
    ordering           = ["-created_at"]
    queryset           = Order.objects.select_related("user").order_by("-created_at")


class AdminOrderDetailView(generics.RetrieveAPIView):
    serializer_class   = AdminOrderSerializer
    permission_classes = [IsAdminUser]
    queryset           = Order.objects.select_related("user")
    lookup_field       = "id"


class AdminOrderStatusUpdateView(APIView):
    permission_classes = [IsAdminUser]

    def patch(self, request, id):
        order = generics.get_object_or_404(Order, pk=id)
        serializer = AdminOrderStatusUpdateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        order.transition_to(
            serializer.validated_data["status"],
            updated_by=request.user,
            note=serializer.validated_data.get("note", ""),
        )
        return Response(AdminOrderSerializer(order).data)


class AdminSetPriceView(APIView):
    permission_classes = [IsAdminUser]

    def post(self, request, id):
        order = generics.get_object_or_404(Order, pk=id, status=Order.Status.RECEIVED)
        serializer = AdminSetPriceSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        order.price    = serializer.validated_data["price"]
        order.currency = serializer.validated_data["currency"]
        order.save(update_fields=["price", "currency", "updated_at"])
        order.transition_to(Order.Status.PRICED, updated_by=request.user,
                            note=f"Priced at {order.price} {order.currency}")
        return Response(AdminOrderSerializer(order).data)


class AdminAddTrackingView(APIView):
    permission_classes = [IsAdminUser]

    def post(self, request, id):
        order = generics.get_object_or_404(Order, pk=id)
        serializer = AdminAddTrackingSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        order.tracking_number = serializer.validated_data["tracking_number"]
        order.tracking_url    = serializer.validated_data.get("tracking_url", "")
        order.save(update_fields=["tracking_number", "tracking_url", "updated_at"])
        return Response(AdminOrderSerializer(order).data)


class AdminScanListView(generics.ListAPIView):
    from apps.scans.serializers import ScanSerializer
    serializer_class   = ScanSerializer
    permission_classes = [IsAdminUser]

    def get_queryset(self):
        from apps.scans.models import Scan
        return Scan.objects.select_related("user").order_by("-created_at")


class AuditLogListView(generics.ListAPIView):
    serializer_class   = AuditLogSerializer
    permission_classes = [IsAdminUser]
    filter_backends    = [DjangoFilterBackend, SearchFilter, OrderingFilter]
    filterset_fields   = ["action", "success"]
    search_fields      = ["user__email", "ip_address"]
    ordering           = ["-created_at"]
    queryset           = AuditLog.objects.select_related("user").order_by("-created_at")


class MLConsentUsersView(generics.ListAPIView):
    serializer_class   = AdminUserSerializer
    permission_classes = [IsAdminUser]

    def get_queryset(self):
        from apps.users.models import ConsentRecord
        consented_ids = ConsentRecord.objects.filter(
            consent_type="ml_training", is_granted=True
        ).values_list("user_id", flat=True)
        return User.objects.filter(id__in=consented_ids).select_related("profile")