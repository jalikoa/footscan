"""
FootScan — Authentication Service
Business logic separated from views.
"""
import logging
from datetime import timedelta

from django.conf import settings
from django.contrib.auth import authenticate
from django.utils import timezone
from rest_framework import serializers
from rest_framework_simplejwt.tokens import RefreshToken

from utils.security import generate_otp, hash_otp, verify_otp, generate_reset_token, hash_token
from workers.email_tasks import send_otp_email_task
from .models import User, OTPCode

logger = logging.getLogger(__name__)


class AuthService:

    @staticmethod
    def register(data: dict) -> User:
        user = User.objects.create_user(
            email=data["email"],
            password=data["password"],
        )
        AuthService._create_and_send_otp(user, OTPCode.Purpose.EMAIL_VERIFY)
        return user

    @staticmethod
    def verify_email(data: dict) -> User:
        try:
            user = User.objects.get(email=data["email"])
        except User.DoesNotExist:
            raise serializers.ValidationError("Invalid email or OTP.")

        otp_obj = OTPCode.objects.filter(
            user=user,
            purpose=OTPCode.Purpose.EMAIL_VERIFY,
            is_used=False,
        ).order_by("-created_at").first()

        if not otp_obj or not otp_obj.is_valid() or not verify_otp(data["otp"], otp_obj.code_hash):
            raise serializers.ValidationError("Invalid or expired verification code.")

        otp_obj.is_used = True
        otp_obj.used_at = timezone.now()
        otp_obj.save()

        user.is_active      = True
        user.email_verified = True
        user.save(update_fields=["is_active", "email_verified"])
        return user

    @staticmethod
    def resend_otp(email: str):
        try:
            user = User.objects.get(email=email, email_verified=False)
            AuthService._create_and_send_otp(user, OTPCode.Purpose.EMAIL_VERIFY)
        except User.DoesNotExist:
            pass  # silent — prevent enumeration

    @staticmethod
    def login(data: dict, ip: str = None):
        user = authenticate(username=data["email"], password=data["password"])

        if not user:
            from apps.authentication.models import AuditLog
            from utils.audit import log_action
            # Try to find user for audit log
            try:
                u = User.objects.get(email=data["email"])
                log_action(AuditLog.Action.LOGIN_FAILED, u, type("R", (), {"META": {"REMOTE_ADDR": ip}, "user": u})(), success=False)
            except User.DoesNotExist:
                pass
            raise serializers.ValidationError("Invalid email or password.", code="unauthorized")

        if not user.is_active:
            raise serializers.ValidationError("Account not verified. Check your email.", code="unauthorized")

        if user.is_restricted:
            from rest_framework.exceptions import PermissionDenied
            raise PermissionDenied("Your account has been restricted. Contact support.")

        refresh = RefreshToken.for_user(user)
        tokens = {
            "access":  str(refresh.access_token),
            "refresh": str(refresh),
        }
        return user, tokens

    @staticmethod
    def send_password_reset_otp(email: str):
        try:
            user = User.objects.get(email=email, is_active=True)
            AuthService._create_and_send_otp(user, OTPCode.Purpose.PASSWORD_RESET)
        except User.DoesNotExist:
            pass  # silent — prevent enumeration

    @staticmethod
    def verify_password_reset_otp(data: dict) -> str:
        try:
            user = User.objects.get(email=data["email"])
        except User.DoesNotExist:
            raise serializers.ValidationError("Invalid email or OTP.")

        otp_obj = OTPCode.objects.filter(
            user=user,
            purpose=OTPCode.Purpose.PASSWORD_RESET,
            is_used=False,
        ).order_by("-created_at").first()

        if not otp_obj or not otp_obj.is_valid() or not verify_otp(data["otp"], otp_obj.code_hash):
            raise serializers.ValidationError("Invalid or expired reset code.")

        otp_obj.is_used = True
        otp_obj.used_at = timezone.now()
        otp_obj.save()

        # Issue a short-lived reset token stored in cache
        token = generate_reset_token()
        from django.core.cache import cache
        cache.set(f"pwd_reset:{hash_token(token)}", str(user.id), timeout=600)
        return token

    @staticmethod
    def reset_password(data: dict) -> User:
        from django.core.cache import cache
        token_hash = hash_token(data["reset_token"])
        user_id = cache.get(f"pwd_reset:{token_hash}")

        if not user_id:
            raise serializers.ValidationError("Reset token is invalid or expired.")

        try:
            user = User.objects.get(id=user_id)
        except User.DoesNotExist:
            raise serializers.ValidationError("User not found.")

        user.set_password(data["password"])
        user.save()

        # Invalidate token
        cache.delete(f"pwd_reset:{token_hash}")
        return user

    # ── Private Helpers ──────────────────────────────────────
    @staticmethod
    def _create_and_send_otp(user: User, purpose: str):
        # Invalidate any previous unused OTPs for this purpose
        OTPCode.objects.filter(user=user, purpose=purpose, is_used=False).update(is_used=True)

        otp = generate_otp()
        OTPCode.objects.create(
            user=user,
            purpose=purpose,
            code_hash=hash_otp(otp),
            expires_at=timezone.now() + timedelta(minutes=settings.OTP_EXPIRY_MINUTES),
        )
        send_otp_email_task.delay(user.email, otp, purpose)
        logger.info(f"OTP sent to {user.email} for {purpose}")

    @staticmethod
    def _send_verification_email(user: User):
        """Alias kept for test compatibility."""
        AuthService._create_and_send_otp(user, OTPCode.Purpose.EMAIL_VERIFY)