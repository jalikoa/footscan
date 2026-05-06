"""
FootScan — Cleanup Celery Tasks
Scheduled maintenance jobs.
"""
import logging
from celery import shared_task
from django.utils import timezone
from datetime import timedelta

logger = logging.getLogger(__name__)


@shared_task(queue="default", name="workers.cleanup_tasks.purge_expired_otps")
def purge_expired_otps():
    """Delete expired OTP codes every 15 minutes."""
    from apps.authentication.models import OTPCode
    deleted, _ = OTPCode.objects.filter(expires_at__lt=timezone.now()).delete()
    if deleted:
        logger.info(f"Purged {deleted} expired OTP codes")


@shared_task(queue="default", name="workers.cleanup_tasks.purge_old_scan_images")
def purge_old_scan_images():
    """
    GDPR: Delete raw scan images older than SCAN_DATA_RETENTION_DAYS.
    Keeps the FootModel and measurements — only deletes raw images.
    """
    from django.conf import settings
    from apps.scans.models import ScanImage, Scan
    from utils.storage import SecureStorage

    cutoff = timezone.now() - timedelta(days=settings.SCAN_DATA_RETENTION_DAYS)
    old_images = ScanImage.objects.filter(created_at__lt=cutoff)
    storage = SecureStorage()
    deleted = 0

    for img in old_images.iterator(chunk_size=100):
        try:
            storage.s3.delete_object(Bucket=storage.bucket, Key=img.s3_key)
            img.delete()
            deleted += 1
        except Exception as e:
            logger.warning(f"Failed to delete scan image {img.id}: {e}")

    logger.info(f"GDPR cleanup: {deleted} old scan images purged")


@shared_task(queue="default", name="workers.cleanup_tasks.cleanup_stale_scans")
def cleanup_stale_scans():
    """
    Mark scans stuck in PROCESSING for >2h as FAILED.
    Prevents zombie tasks from blocking users.
    """
    from apps.scans.models import Scan

    cutoff = timezone.now() - timedelta(hours=2)
    stale = Scan.objects.filter(
        status__in=[Scan.Status.PROCESSING, Scan.Status.QUEUED],
        updated_at__lt=cutoff,
    )
    count = stale.count()
    stale.update(
        status=Scan.Status.FAILED,
        error_message="Processing timed out. Please retry.",
    )
    if count:
        logger.warning(f"Marked {count} stale scans as failed")