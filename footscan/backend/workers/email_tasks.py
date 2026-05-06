"""
FootScan — Email Celery Tasks
"""
import logging
from celery import shared_task
from utils.email import send_otp_email, send_order_status_email, send_welcome_email

logger = logging.getLogger(__name__)


@shared_task(bind=True, max_retries=3, queue="emails", name="workers.email_tasks.send_otp_email_task")
def send_otp_email_task(self, to_email: str, otp_code: str, purpose: str):
    try:
        send_otp_email(to_email, otp_code, purpose)
        logger.info(f"OTP email sent to {to_email} for {purpose}")
    except Exception as exc:
        logger.error(f"Failed to send OTP email to {to_email}: {exc}")
        raise self.retry(exc=exc, countdown=30)


@shared_task(bind=True, max_retries=3, queue="emails", name="workers.email_tasks.send_order_status_task")
def send_order_status_task(self, to_email: str, order_id: str, new_status: str, note: str = ""):
    try:
        send_order_status_email(to_email, order_id, new_status, note)
    except Exception as exc:
        raise self.retry(exc=exc, countdown=30)


@shared_task(bind=True, max_retries=2, queue="emails", name="workers.email_tasks.send_welcome_email_task")
def send_welcome_email_task(self, to_email: str, first_name: str):
    try:
        send_welcome_email(to_email, first_name)
    except Exception as exc:
        raise self.retry(exc=exc, countdown=60)


@shared_task(bind=True, max_retries=2, queue="emails", name="workers.email_tasks.send_admin_new_order_task")
def send_admin_new_order_task(self, order_id: str):
    try:
        from django.conf import settings
        from django.core.mail import send_mail
        send_mail(
            subject=f"New FootScan Order — {order_id}",
            message=f"A new order has been placed.\nOrder ID: {order_id}\nReview at: {settings.FRONTEND_URL}/admin/orders/{order_id}",
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[settings.DEFAULT_FROM_EMAIL],
            fail_silently=True,
        )
    except Exception as exc:
        logger.warning(f"Admin order notification failed: {exc}")