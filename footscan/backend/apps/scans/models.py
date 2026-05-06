"""
FootScan — Scans App Models
Scan session, individual images, processing task state.
"""
import uuid
from django.db import models
from django.conf import settings
from django.utils import timezone


class Scan(models.Model):
    class Status(models.TextChoices):
        INITIATED  = "initiated",  "Initiated"
        UPLOADING  = "uploading",  "Uploading Images"
        QUEUED     = "queued",     "Queued for Processing"
        PROCESSING = "processing", "Processing"
        COMPLETED  = "completed",  "Completed"
        FAILED     = "failed",     "Failed"
        CANCELLED  = "cancelled",  "Cancelled"

    id         = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user       = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="scans")
    status     = models.CharField(max_length=20, choices=Status.choices, default=Status.INITIATED)
    celery_task_id = models.CharField(max_length=255, blank=True, db_index=True)
    error_message  = models.TextField(blank=True)
    retry_count    = models.PositiveSmallIntegerField(default=0)
    created_at     = models.DateTimeField(default=timezone.now)
    updated_at     = models.DateTimeField(auto_now=True)
    completed_at   = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "scans"
        indexes  = [
            models.Index(fields=["user", "status"]),
            models.Index(fields=["celery_task_id"]),
        ]

    def __str__(self):
        return f"Scan {self.id} — {self.user} — {self.status}"

    def mark_completed(self):
        self.status       = self.Status.COMPLETED
        self.completed_at = timezone.now()
        self.save(update_fields=["status", "completed_at", "updated_at"])

    def mark_failed(self, error: str):
        self.status        = self.Status.FAILED
        self.error_message = error
        self.save(update_fields=["status", "error_message", "updated_at"])


class ScanImage(models.Model):
    class Angle(models.TextChoices):
        TOP        = "top",        "Top (overhead)"
        LEFT       = "left",       "Left side"
        RIGHT      = "right",      "Right side"
        HEEL       = "heel",       "Heel"
        TOE        = "toe",        "Toe"
        ANGLE_45   = "angle_45",   "45° angle"
        SOLE       = "sole",       "Sole (foot lifted)"
        EXTRA_1    = "extra_1",    "Extra angle 1"
        EXTRA_2    = "extra_2",    "Extra angle 2"

    # Required angles — minimum viable scan
    REQUIRED_ANGLES = [Angle.TOP, Angle.LEFT, Angle.RIGHT, Angle.HEEL, Angle.TOE, Angle.ANGLE_45]

    id           = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    scan         = models.ForeignKey(Scan, on_delete=models.CASCADE, related_name="images")
    angle        = models.CharField(max_length=20, choices=Angle.choices)
    s3_key       = models.CharField(max_length=500)     # raw path, never exposed
    file_size_kb = models.PositiveIntegerField(default=0)
    mime_type    = models.CharField(max_length=50, default="image/jpeg")
    is_verified  = models.BooleanField(default=False)   # passed ClamAV + MIME check
    created_at   = models.DateTimeField(default=timezone.now)

    class Meta:
        db_table = "scan_images"
        unique_together = [("scan", "angle")]
        indexes = [models.Index(fields=["scan", "angle"])]

    def __str__(self):
        return f"ScanImage {self.angle} — Scan {self.scan_id}"


class FootMeasurement(models.Model):
    """
    Extracted measurements from processing pipeline.
    Stored separately for ML training (if consented).
    """
    class ArchType(models.TextChoices):
        FLAT    = "flat",    "Flat (Low Arch)"
        NEUTRAL = "neutral", "Neutral Arch"
        HIGH    = "high",    "High Arch"
        UNKNOWN = "unknown", "Unknown"

    id              = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    scan            = models.OneToOneField(Scan, on_delete=models.CASCADE, related_name="measurement")
    foot_length_mm  = models.FloatField()
    foot_width_mm   = models.FloatField()
    arch_height_mm  = models.FloatField(null=True, blank=True)
    arch_type       = models.CharField(max_length=10, choices=ArchType.choices, default=ArchType.UNKNOWN)
    scale_factor    = models.FloatField(null=True, blank=True)   # pixels → mm ratio (A4/ArUco)
    confidence_score = models.FloatField(null=True, blank=True)  # TF classifier confidence
    raw_pca_data    = models.JSONField(default=dict)             # stored for ML retraining
    created_at      = models.DateTimeField(default=timezone.now)

    class Meta:
        db_table = "foot_measurements"

    def recommended_size(self) -> str:
        """EU shoe size from foot length."""
        length = self.foot_length_mm
        if length < 215:   return "35"
        elif length < 222: return "36"
        elif length < 228: return "37"
        elif length < 235: return "38"
        elif length < 242: return "39"
        elif length < 248: return "40"
        elif length < 255: return "41"
        elif length < 262: return "42"
        elif length < 268: return "43"
        elif length < 275: return "44"
        elif length < 282: return "45"
        elif length < 290: return "46"
        elif length < 298: return "47"
        else:              return "48+"