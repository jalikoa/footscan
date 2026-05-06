from rest_framework import serializers
from .models import FootModel, Customization


class CustomizationSerializer(serializers.ModelSerializer):
    class Meta:
        model  = Customization
        fields = ["id", "name", "is_active", "zones", "created_at", "updated_at"]
        read_only_fields = ["id", "created_at", "updated_at"]

    def validate_zones(self, value):
        import re
        valid_zones = {c[0] for c in Customization.Zone.choices}
        hex_pattern = re.compile(r"^#[0-9A-Fa-f]{6}$")
        for zone, color in value.items():
            if zone not in valid_zones:
                raise serializers.ValidationError(f"Invalid zone: {zone}")
            if not hex_pattern.match(color):
                raise serializers.ValidationError(f"Invalid hex color '{color}' for zone '{zone}'")
        return value


class FootModelSerializer(serializers.ModelSerializer):
    measurement      = serializers.SerializerMethodField()
    active_customization = serializers.SerializerMethodField()

    class Meta:
        model  = FootModel
        fields = ["id", "scan_id", "base_stl_template", "mesh_vertex_count",
                  "is_valid_for_manufacturing", "created_at", "measurement",
                  "active_customization"]
        read_only_fields = fields

    def get_measurement(self, obj):
        if obj.measurement:
            from apps.scans.serializers import FootMeasurementSerializer
            return FootMeasurementSerializer(obj.measurement).data
        return None

    def get_active_customization(self, obj):
        c = obj.customizations.filter(is_active=True).first()
        return CustomizationSerializer(c).data if c else None