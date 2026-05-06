from rest_framework import serializers
from apps.authentication.models import User, AuditLog
from apps.orders.models import Order
from apps.scans.models import Scan


class AdminUserSerializer(serializers.ModelSerializer):
    full_name    = serializers.SerializerMethodField()
    total_scans  = serializers.SerializerMethodField()
    total_orders = serializers.SerializerMethodField()

    class Meta:
        model  = User
        fields = ["id", "email", "role", "is_active", "is_restricted",
                  "email_verified", "last_login", "last_login_ip",
                  "created_at", "full_name", "total_scans", "total_orders"]
        read_only_fields = fields

    def get_full_name(self, obj):
        profile = getattr(obj, "profile", None)
        return profile.full_name if profile else ""

    def get_total_scans(self, obj):
        return obj.scans.count()

    def get_total_orders(self, obj):
        return obj.orders.count()


class AdminOrderSerializer(serializers.ModelSerializer):
    user_email   = serializers.EmailField(source="user.email", read_only=True)
    status_display = serializers.CharField(source="get_status_display", read_only=True)

    class Meta:
        model  = Order
        fields = ["id", "user_email", "status", "status_display", "price",
                  "currency", "tracking_number", "created_at", "updated_at"]


class AdminOrderStatusUpdateSerializer(serializers.Serializer):
    status = serializers.ChoiceField(choices=Order.Status.choices)
    note   = serializers.CharField(required=False, allow_blank=True, max_length=500)


class AdminSetPriceSerializer(serializers.Serializer):
    price    = serializers.DecimalField(max_digits=10, decimal_places=2, min_value=0)
    currency = serializers.CharField(max_length=3, default="USD")


class AdminAddTrackingSerializer(serializers.Serializer):
    tracking_number = serializers.CharField(max_length=100)
    tracking_url    = serializers.URLField(required=False, allow_blank=True)


class AuditLogSerializer(serializers.ModelSerializer):
    user_email = serializers.SerializerMethodField()

    class Meta:
        model  = AuditLog
        fields = ["id", "user_email", "action", "ip_address",
                  "success", "detail", "created_at"]

    def get_user_email(self, obj):
        return obj.user.email if obj.user else None


class DashboardSerializer(serializers.Serializer):
    total_users   = serializers.IntegerField()
    active_users  = serializers.IntegerField()
    total_scans   = serializers.IntegerField()
    total_orders  = serializers.IntegerField()
    pending_orders = serializers.IntegerField()
    revenue_total = serializers.DecimalField(max_digits=14, decimal_places=2)
    ml_consent_users = serializers.IntegerField()