from rest_framework import serializers
from django.conf import settings
from .models import Scan, ScanImage, FootMeasurement


class ScanImageSerializer(serializers.ModelSerializer):
    class Meta:
        model  = ScanImage
        fields = ["id", "angle", "is_verified", "created_at"]


class ScanSerializer(serializers.ModelSerializer):
    images       = ScanImageSerializer(many=True, read_only=True)
    image_count  = serializers.SerializerMethodField()
    ws_url       = serializers.SerializerMethodField()

    class Meta:
        model  = Scan
        fields = ["id", "status", "celery_task_id", "error_message",
                  "retry_count", "created_at", "completed_at",
                  "images", "image_count", "ws_url"]
        read_only_fields = fields

    def get_image_count(self, obj):
        return obj.images.count()

    def get_ws_url(self, obj):
        if obj.celery_task_id:
            return f"/ws/scan/{obj.celery_task_id}/"
        return None


class InitiateScanSerializer(serializers.Serializer):
    pass  # no input needed — scan tied to authenticated user


class UploadURLSerializer(serializers.Serializer):
    angle = serializers.ChoiceField(choices=ScanImage.Angle.choices)


class ConfirmUploadSerializer(serializers.Serializer):
    pass  # triggers processing after all images uploaded


class FootMeasurementSerializer(serializers.ModelSerializer):
    recommended_size = serializers.SerializerMethodField()

    class Meta:
        model  = FootMeasurement
        fields = ["id", "foot_length_mm", "foot_width_mm", "arch_height_mm",
                  "arch_type", "confidence_score", "recommended_size", "created_at"]

    def get_recommended_size(self, obj):
        return obj.recommended_size()