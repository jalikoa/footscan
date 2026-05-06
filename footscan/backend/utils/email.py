"""
FootScan — Email Utility
Centralised email sending used by Celery email tasks.
"""
from django.core.mail import send_mail
from django.conf import settings
from django.template.loader import render_to_string


def send_otp_email(to_email: str, otp_code: str, purpose: str):
    subject_map = {
        "email_verify":   "Verify your FootScan account",
        "password_reset": "FootScan password reset code",
    }
    subject = subject_map.get(purpose, "FootScan — One-Time Code")
    message = (
        f"Your FootScan verification code is: {otp_code}\n\n"
        f"This code expires in {settings.OTP_EXPIRY_MINUTES} minutes.\n"
        f"If you did not request this, please ignore this email."
    )
    send_mail(
        subject=subject,
        message=message,
        from_email=settings.DEFAULT_FROM_EMAIL,
        recipient_list=[to_email],
        fail_silently=False,
    )


def send_order_status_email(to_email: str, order_id: str, new_status: str, note: str = ""):
    subject = f"FootScan Order Update — {new_status.replace('_', ' ').title()}"
    message = (
        f"Your order {order_id} has been updated.\n\n"
        f"New status: {new_status.replace('_', ' ').title()}\n"
        f"{('Note: ' + note) if note else ''}\n\n"
        f"Track your order at: {settings.FRONTEND_URL}/orders/{order_id}"
    )
    send_mail(
        subject=subject,
        message=message,
        from_email=settings.DEFAULT_FROM_EMAIL,
        recipient_list=[to_email],
        fail_silently=True,
    )


def send_welcome_email(to_email: str, first_name: str):
    send_mail(
        subject="Welcome to FootScan!",
        message=(
            f"Hi {first_name},\n\n"
            "Welcome to FootScan! Your account is ready.\n"
            "Start by scanning your foot to get a custom shoe model.\n\n"
            f"Get started: {settings.FRONTEND_URL}"
        ),
        from_email=settings.DEFAULT_FROM_EMAIL,
        recipient_list=[to_email],
        fail_silently=True,
    )