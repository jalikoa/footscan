"""
FootScan — Celery Scan Processing Task
Orchestrates the full pipeline:
  download images → security scan → calibrate → point cloud
  → classify → morph STL → generate preview → notify via WS
"""
import logging
from celery import shared_task
from celery.exceptions import SoftTimeLimitExceeded
from django.core.cache import cache
from asgiref.sync import async_to_sync
from channels.layers import get_channel_layer

logger = logging.getLogger(__name__)
channel_layer = get_channel_layer()


def push_progress(task_id: str, status: str, progress: int, **kwargs):
    """
    Push progress update to:
    1. Redis cache (for reconnecting WS clients)
    2. Django Channels group (active WS connections)
    """
    payload = {"status": status, "progress": progress, **kwargs}
    cache.set(f"scan_progress:{task_id}", payload, timeout=3600)

    async_to_sync(channel_layer.group_send)(
        f"scan_{task_id}",
        {"type": "scan.progress", "status": status, "progress": progress, **kwargs}
    )
    logger.info(f"[Task {task_id}] {status} — {progress}%")


def push_error(task_id: str, message: str):
    cache.set(f"scan_progress:{task_id}", {"status": "error", "message": message}, timeout=3600)
    async_to_sync(channel_layer.group_send)(
        f"scan_{task_id}",
        {"type": "scan.error", "message": message}
    )


@shared_task(
    bind=True,
    max_retries=3,
    soft_time_limit=300,
    time_limit=360,
    queue="scan_processing",
    name="workers.scan_tasks.process_foot_scan",
)
def process_foot_scan(self, scan_id: str):
    """
    Main scan processing task.
    Called after user confirms all images are uploaded.
    """
    from apps.scans.models import Scan, FootMeasurement
    from apps.models3d.models import FootModel
    from processing.calibration import run_calibration
    from processing.point_cloud import build_point_cloud
    from processing.classifier import classify_arch
    from processing.stl_morpher import morph_stl
    from processing.mesh_validator import validate_mesh
    from processing.preview_generator import generate_preview
    from utils.storage import SecureStorage
    from apps.users.models import ConsentRecord

    task_id = self.request.id
    storage = SecureStorage()

    try:
        # ── Load scan from DB ────────────────────────────────
        scan = Scan.objects.select_related("user").prefetch_related("images").get(id=scan_id)
        scan.status = Scan.Status.PROCESSING
        scan.celery_task_id = task_id
        scan.save(update_fields=["status", "celery_task_id", "updated_at"])

        push_progress(task_id, "downloading_images", 5)

        # ── Download images from S3 ──────────────────────────
        images = {}
        for img in scan.images.filter(is_verified=True):
            images[img.angle] = storage.download_to_temp(img.s3_key)

        if len(images) < 6:
            raise ValueError(f"Insufficient verified images: {len(images)}/6 required")

        push_progress(task_id, "calibrating", 20)

        # ── OpenCV calibration + A4/ArUco scale detection ────
        calibration_result = run_calibration(images)
        scale_factor = calibration_result["scale_factor_mm_per_px"]

        push_progress(task_id, "point_cloud", 35)

        # ── Build point cloud from multiple angles ───────────
        point_cloud = build_point_cloud(images, calibration_result)

        push_progress(task_id, "classifying", 50)

        # ── TF classifier — arch type + measurements ─────────
        classification = classify_arch(point_cloud, scale_factor)
        measurements = {
            "foot_length_mm":  classification["length_mm"],
            "foot_width_mm":   classification["width_mm"],
            "arch_height_mm":  classification["arch_height_mm"],
            "arch_type":       classification["arch_type"],
            "confidence":      classification["confidence"],
            "recommended_size": classification["shoe_size"],
        }

        push_progress(task_id, "morphing_mesh", 65)

        # ── Morph base STL template ──────────────────────────
        morphed_mesh = morph_stl(
            arch_type=classification["arch_type"],
            length_mm=classification["length_mm"],
            width_mm=classification["width_mm"],
            arch_height_mm=classification["arch_height_mm"],
            point_cloud=point_cloud,
        )

        push_progress(task_id, "validating_mesh", 80)

        # ── Validate manufacturing tolerances ────────────────
        validation = validate_mesh(morphed_mesh)
        if not validation["is_valid"]:
            raise ValueError(f"Mesh validation failed: {validation['errors']}")

        push_progress(task_id, "generating_preview", 88)

        # ── Export STL + GLB preview ─────────────────────────
        stl_key     = f"stl-files/{scan.user_id}/{scan_id}/model.stl"
        preview_key = f"previews/{scan_id}/preview.glb"

        storage.upload_mesh(morphed_mesh, stl_key, format="stl")
        storage.upload_mesh(morphed_mesh, preview_key, format="glb")

        push_progress(task_id, "saving_results", 94)

        # ── Save to DB ───────────────────────────────────────
        foot_measurement = FootMeasurement.objects.create(
            scan=scan,
            foot_length_mm=classification["length_mm"],
            foot_width_mm=classification["width_mm"],
            arch_height_mm=classification["arch_height_mm"],
            arch_type=classification["arch_type"],
            scale_factor=scale_factor,
            confidence_score=classification["confidence"],
            raw_pca_data=classification.get("pca_data", {}),
        )

        foot_model = FootModel.objects.create(
            user=scan.user,
            scan=scan,
            measurement=foot_measurement,
            stl_s3_key=stl_key,
            preview_glb_key=preview_key,
            base_stl_template=classification["arch_type"],
            mesh_vertex_count=validation["vertex_count"],
            is_valid_for_manufacturing=validation["is_valid"],
        )

        scan.mark_completed()

        # ── Generate presigned preview URL (5 min) ───────────
        preview_url = storage.generate_preview_url(
            model_id=str(foot_model.id),
            user_id=str(scan.user_id)
        )

        push_progress(
            task_id, "complete", 100,
            model_id=str(foot_model.id),
            preview_url=preview_url,
            measurements=measurements,
        )

        # ── Queue ML training data if consented ─────────────
        if ConsentRecord.has_ml_consent(scan.user):
            from workers.ml_tasks import queue_training_sample
            queue_training_sample.delay(str(foot_measurement.id))

        logger.info(f"[Task {task_id}] Scan {scan_id} completed successfully.")
        return {"status": "completed", "model_id": str(foot_model.id)}

    except SoftTimeLimitExceeded:
        scan = Scan.objects.get(id=scan_id)
        scan.mark_failed("Processing timeout — please retry with clearer images")
        push_error(task_id, "Processing timed out. Please retry.")
        logger.warning(f"[Task {task_id}] Soft time limit exceeded")

    except Exception as exc:
        logger.error(f"[Task {task_id}] Error: {exc}", exc_info=True)
        try:
            scan = Scan.objects.get(id=scan_id)
            if self.request.retries < self.max_retries:
                scan.status = Scan.Status.QUEUED
                scan.retry_count += 1
                scan.save(update_fields=["status", "retry_count", "updated_at"])
                push_progress(task_id, "retrying", 0)
                raise self.retry(exc=exc, countdown=2 ** self.request.retries * 10)
            else:
                scan.mark_failed(str(exc))
                push_error(task_id, "Processing failed after retries. Please contact support.")
        except Exception as inner_exc:
            logger.critical(f"[Task {task_id}] Failed to handle error: {inner_exc}")