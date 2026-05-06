"""
FootScan — ML Training Celery Tasks
Only processes data from users who have given ML consent.
"""
import logging
from celery import shared_task

logger = logging.getLogger(__name__)


@shared_task(queue="ml_training", name="workers.ml_tasks.queue_training_sample")
def queue_training_sample(measurement_id: str):
    """
    Tag a foot measurement as available for ML training.
    Called after scan completes IF user has ml_training consent.
    """
    try:
        from apps.scans.models import FootMeasurement
        m = FootMeasurement.objects.get(id=measurement_id)
        logger.info(f"ML training sample queued: measurement={measurement_id} arch={m.arch_type}")
        # In production: write to ML data store / feature store
    except Exception as e:
        logger.error(f"Failed to queue ML sample {measurement_id}: {e}")


@shared_task(queue="ml_training", name="workers.ml_tasks.check_and_trigger_retraining")
def check_and_trigger_retraining():
    """
    Weekly check — if enough new consented samples exist, trigger retraining.
    Minimum 500 new samples required before retraining.
    """
    from apps.scans.models import FootMeasurement
    from apps.users.models import ConsentRecord
    from django.conf import settings

    consented_users = ConsentRecord.objects.filter(
        consent_type="ml_training", is_granted=True
    ).values_list("user_id", flat=True)

    sample_count = FootMeasurement.objects.filter(
        scan__user_id__in=consented_users
    ).count()

    logger.info(f"ML retraining check: {sample_count} consented samples available")

    if sample_count >= 500:
        logger.info("Sufficient samples for retraining — triggering job")
        # In production: submit job to ML platform (SageMaker, Vertex AI, etc.)
    else:
        logger.info(f"Not enough samples yet ({sample_count}/500)")