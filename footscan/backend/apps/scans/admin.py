from django.contrib import admin
from .models import Scan, ScanImage, FootMeasurement


class ScanImageInline(admin.TabularInline):
    model  = ScanImage
    extra  = 0
    fields = ["angle", "is_verified", "file_size_kb", "created_at"]
    readonly_fields = ["created_at"]


@admin.register(Scan)
class ScanAdmin(admin.ModelAdmin):
    list_display  = ["id", "user", "status", "retry_count", "created_at", "completed_at"]
    list_filter   = ["status"]
    search_fields = ["user__email", "celery_task_id"]
    inlines       = [ScanImageInline]
    readonly_fields = ["celery_task_id", "created_at", "updated_at", "completed_at"]


@admin.register(FootMeasurement)
class FootMeasurementAdmin(admin.ModelAdmin):
    list_display  = ["scan", "foot_length_mm", "foot_width_mm", "arch_type", "confidence_score"]
    list_filter   = ["arch_type"]
    readonly_fields = [f.name for f in FootMeasurement._meta.fields]