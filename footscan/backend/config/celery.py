"""
FootScan — Celery Configuration
"""
import os
from celery import Celery
from celery.schedules import crontab

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings.development")

app = Celery("footscan")
app.config_from_object("django.conf:settings", namespace="CELERY")
app.autodiscover_tasks([
    "workers.scan_tasks",
    "workers.email_tasks",
    "workers.ml_tasks",
    "workers.cleanup_tasks",
])

# ── Scheduled Tasks (Celery Beat) ─────────────────────────
app.conf.beat_schedule = {
    # Purge expired OTP codes from Redis every 15 minutes
    "purge-expired-otps": {
        "task":     "workers.cleanup_tasks.purge_expired_otps",
        "schedule": crontab(minute="*/15"),
    },
    # Delete raw scan images older than SCAN_DATA_RETENTION_DAYS (GDPR)
    "purge-old-scan-images": {
        "task":     "workers.cleanup_tasks.purge_old_scan_images",
        "schedule": crontab(hour=2, minute=0),   # daily at 2am UTC
    },
    # Trigger ML retraining if enough new consented data
    "ml-retrain-check": {
        "task":     "workers.ml_tasks.check_and_trigger_retraining",
        "schedule": crontab(hour=3, minute=0, day_of_week=1),  # weekly Monday
    },
    # Clean up stale scan tasks (processing > 2h = dead)
    "cleanup-stale-scans": {
        "task":     "workers.cleanup_tasks.cleanup_stale_scans",
        "schedule": crontab(minute="*/30"),
    },
}

app.conf.task_queues_max_priority = 10
app.conf.task_default_priority    = 5