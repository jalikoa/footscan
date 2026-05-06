import pytest
from unittest.mock import patch
from django.utils import timezone
from datetime import timedelta
from rest_framework import serializers as drf_serializers

from apps.authentication.models import User, OTPCode
from apps.authentication.services import AuthService


@pytest.fixture
def user(db):
    u = User.objects.create_user(email="svc@test.com", password="Pass123!")
    u.is_active = True
    u.email_verified = True
    u.save()
    return u


class TestAuthServiceRegister:
    def test_register_creates_inactive_user(self, db):
        with patch("workers.email_tasks.send_otp_email_task.delay"):
            u = AuthService.register({"email": "new@test.com", "password": "SecurePass123!"})
        assert u.is_active is False

    def test_register_sends_otp(self, db):
        with patch("workers.email_tasks.send_otp_email_task.delay") as mock:
            AuthService.register({"email": "otp@test.com", "password": "SecurePass123!"})
        mock.assert_called_once()


class TestAuthServiceLogin:
    def test_login_success_returns_tokens(self, user):
        u, tokens = AuthService.login({"email": user.email, "password": "Pass123!"}, ip="127.0.0.1")
        assert "access" in tokens
        assert "refresh" in tokens

    def test_login_wrong_password_raises(self, user):
        with pytest.raises(drf_serializers.ValidationError):
            AuthService.login({"email": user.email, "password": "WrongPass"})

    def test_login_restricted_user_raises(self, user):
        from rest_framework.exceptions import PermissionDenied
        user.is_restricted = True
        user.save()
        with pytest.raises(PermissionDenied):
            AuthService.login({"email": user.email, "password": "Pass123!"})


class TestAuthServiceOTP:
    def test_verify_email_marks_user_active(self, db):
        with patch("workers.email_tasks.send_otp_email_task.delay"):
            u = AuthService.register({"email": "verify@test.com", "password": "SecurePass123!"})

        from utils.security import generate_otp, hash_otp
        otp_plain = "123456"
        OTPCode.objects.filter(user=u).update(
            code_hash=hash_otp(otp_plain),
            expires_at=timezone.now() + timedelta(minutes=10),
        )
        AuthService.verify_email({"email": "verify@test.com", "otp": otp_plain})
        u.refresh_from_db()
        assert u.is_active is True

    def test_verify_email_expired_raises(self, db):
        with patch("workers.email_tasks.send_otp_email_task.delay"):
            u = AuthService.register({"email": "exp@test.com", "password": "SecurePass123!"})

        OTPCode.objects.filter(user=u).update(
            expires_at=timezone.now() - timedelta(minutes=1)
        )
        with pytest.raises(drf_serializers.ValidationError):
            AuthService.verify_email({"email": "exp@test.com", "otp": "000000"})