from rest_framework import serializers
from .models import Order, OrderStatusLog


class OrderStatusLogSerializer(serializers.ModelSerializer):
    updated_by_email = serializers.SerializerMethodField()

    class Meta:
        model  = OrderStatusLog
        fields = ["id", "from_status", "to_status", "note", "updated_by_email", "created_at"]

    def get_updated_by_email(self, obj):
        return obj.updated_by.email if obj.updated_by else None


class OrderSerializer(serializers.ModelSerializer):
    status_display = serializers.CharField(source="get_status_display", read_only=True)

    class Meta:
        model  = Order
        fields = ["id", "foot_model_id", "customization_id", "address_id",
                  "status", "status_display", "price", "currency",
                  "notes", "tracking_number", "tracking_url",
                  "created_at", "updated_at"]
        read_only_fields = ["id", "status", "price", "tracking_number",
                            "tracking_url", "created_at", "updated_at"]


class CreateOrderSerializer(serializers.Serializer):
    foot_model_id    = serializers.UUIDField()
    customization_id = serializers.UUIDField(required=False, allow_null=True)
    address_id       = serializers.UUIDField(required=False, allow_null=True)
    notes            = serializers.CharField(required=False, allow_blank=True, max_length=1000)

    def validate_foot_model_id(self, value):
        from apps.models3d.models import FootModel
        try:
            model = FootModel.objects.get(pk=value, user=self.context["request"].user)
        except FootModel.DoesNotExist:
            raise serializers.ValidationError("Foot model not found.")
        if not model.is_valid_for_manufacturing:
            raise serializers.ValidationError("This model has not passed manufacturing validation.")
        return value