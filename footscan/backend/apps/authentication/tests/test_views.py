"""
FootScan — Authentication Tests
Unit + Integration tests for all auth flows.
"""
import pytest
from datetime import timedelta
from unittest.mock import patch, MagicMock
from django.urls import reverse
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APIClient
from freezegun import freeze_time

from apps.authentication.models import User, OTPCode, AuditLog
from apps.authentication.services import AuthService


# ============================================================
# FACTORIES
# ============================================================

@pytest.fixture
def api_client():
    return APIClient()


@pytest.fixture
def active_user(db):
    user = User.objects.create_user(
        email="test@example.com",
        password="SecurePass123!",
    )
    user.is_active     = True
    user.email_verified = True
    user.save()
    return user


@pytest.fixture
def inactive_user(db):
    return User.objects.create_user(
        email="inactive@example.com",
        password="SecurePass123!",
    )


@pytest.fixture
def admin_user(db):
    user = User.objects.create_user(
        email="admin@example.com",
        password="AdminPass123!",
    )
    user.is_active     = True
    user.email_verified = True
    user.role          = User.Role.ADMIN
    user.is_staff      = True
    user.save()
    return user


@pytest.fixture
def auth_client(api_client, active_user):
    api_client.force_authenticate(user=active_user)
    return api_client, active_user


# ============================================================
# MODEL UNIT TESTS
# ============================================================

class TestUserModel:
    def test_create_user_inactive_by_default(self, db):
        user = User.objects.create_user(email="new@test.com", password="Pass123!")
        assert user.is_active is False
        assert user.email_verified is False

    def test_create_user_requires_email(self, db):
        with pytest.raises(ValueError, match="Email is required"):
            User.objects.create_user(email="", password="Pass123!")

    def test_email_normalized(self, db):
        user = User.objects.create_user(email="Test@EXAMPLE.COM", password="Pass123!")
        assert user.email == "test@example.com"

    def test_is_admin_property(self, active_user):
        assert active_user.is_admin is False

    def test_is_admin_for_admin_role(self, admin_user):
        assert admin_user.is_admin is True

    def test_create_superuser(self, db):
        su = User.objects.create_superuser(email="su@test.com", password="Pass123!")
        assert su.is_active is True
        assert su.is_staff is True
        assert su.is_superuser is True
        assert su.role == User.Role.SUPERADMIN


class TestOTPCodeModel:
    def test_otp_is_valid(self, db, active_user):
        otp = OTPCode.objects.create(
            user=active_user,
            purpose=OTPCode.Purpose.EMAIL_VERIFY,
            code_hash="hashed",
            expires_at=timezone.now() + timedelta(minutes=10),
        )
        assert otp.is_valid() is True

    def test_otp_expired(self, db, active_user):
        otp = OTPCode.objects.create(
            user=active_user,
            purpose=OTPCode.Purpose.EMAIL_VERIFY,
            code_hash="hashed",
            expires_at=timezone.now() - timedelta(minutes=1),
        )
        assert otp.is_expired() is True
        assert otp.is_valid() is False

    def test_otp_used(self, db, active_user):
        otp = OTPCode.objects.create(
            user=active_user,
            purpose=OTPCode.Purpose.EMAIL_VERIFY,
            code_hash="hashed",
            expires_at=timezone.now() + timedelta(minutes=10),
            is_used=True,
        )
        assert otp.is_valid() is False


# ============================================================
# REGISTRATION INTEGRATION TESTS
# ============================================================

class TestRegisterView:
    url = "/api/v1/auth/register/"

    def test_register_success(self, api_client, db):
        with patch("apps.authentication.services.AuthService._send_verification_email"):
            response = api_client.post(self.url, {
                "email":             "new@test.com",
                "password":          "SecurePass123!",
                "password_confirm":  "SecurePass123!",
            })
        assert response.status_code == status.HTTP_201_CREATED
        assert User.objects.filter(email="new@test.com").exists()

    def test_register_duplicate_email(self, api_client, active_user, db):
        response = api_client.post(self.url, {
            "email":            active_user.email,
            "password":         "SecurePass123!",
            "password_confirm": "SecurePass123!",
        })
        assert response.status_code == status.HTTP_400_BAD_REQUEST

    def test_register_password_mismatch(self, api_client, db):
        response = api_client.post(self.url, {
            "email":            "new@test.com",
            "password":         "SecurePass123!",
            "password_confirm": "DifferentPass!",
        })
        assert response.status_code == status.HTTP_400_BAD_REQUEST

    def test_register_weak_password(self, api_client, db):
        response = api_client.post(self.url, {
            "email":            "new@test.com",
            "password":         "1234",
            "password_confirm": "1234",
        })
        assert response.status_code == status.HTTP_400_BAD_REQUEST

    def test_register_invalid_email(self, api_client, db):
        response = api_client.post(self.url, {
            "email":            "notanemail",
            "password":         "SecurePass123!",
            "password_confirm": "SecurePass123!",
        })
        assert response.status_code == status.HTTP_400_BAD_REQUEST

    def test_register_creates_audit_log(self, api_client, db):
        with patch("apps.authentication.services.AuthService._send_verification_email"):
            api_client.post(self.url, {
                "email":            "audit@test.com",
                "password":         "SecurePass123!",
                "password_confirm": "SecurePass123!",
            })
        assert AuditLog.objects.filter(action=AuditLog.Action.REGISTER).exists()


# ============================================================
# LOGIN INTEGRATION TESTS
# ============================================================

class TestLoginView:
    url = "/api/v1/auth/login/"

    def test_login_success(self, api_client, active_user):
        response = api_client.post(self.url, {
            "email":    active_user.email,
            "password": "SecurePass123!",
        })
        assert response.status_code == status.HTTP_200_OK
        assert "access" in response.data
        assert "user" in response.data
        assert "refresh_token" in response.cookies

    def test_login_refresh_cookie_is_httponly(self, api_client, active_user):
        response = api_client.post(self.url, {
            "email": active_user.email, "password": "SecurePass123!"
        })
        cookie = response.cookies.get("refresh_token")
        assert cookie is not None
        assert cookie["httponly"] is True

    def test_login_wrong_password(self, api_client, active_user):
        response = api_client.post(self.url, {
            "email": active_user.email, "password": "WrongPass!"
        })
        assert response.status_code == status.HTTP_401_UNAUTHORIZED

    def test_login_inactive_user(self, api_client, inactive_user):
        response = api_client.post(self.url, {
            "email": inactive_user.email, "password": "SecurePass123!"
        })
        assert response.status_code == status.HTTP_401_UNAUTHORIZED

    def test_login_restricted_user(self, api_client, active_user):
        active_user.is_restricted = True
        active_user.save()
        response = api_client.post(self.url, {
            "email": active_user.email, "password": "SecurePass123!"
        })
        assert response.status_code == status.HTTP_403_FORBIDDEN

    def test_login_records_failed_attempt(self, api_client, active_user):
        api_client.post(self.url, {
            "email": active_user.email, "password": "WrongPass!"
        })
        assert AuditLog.objects.filter(
            action=AuditLog.Action.LOGIN_FAILED,
            success=False
        ).exists()

    def test_login_nonexistent_email(self, api_client, db):
        response = api_client.post(self.url, {
            "email": "nobody@test.com", "password": "AnyPass123!"
        })
        assert response.status_code == status.HTTP_401_UNAUTHORIZED


# ============================================================
# LOGOUT TESTS
# ============================================================

class TestLogoutView:
    url = "/api/v1/auth/logout/"

    def test_logout_success(self, auth_client):
        client, user = auth_client
        response = client.post(self.url)
        assert response.status_code == status.HTTP_200_OK

    def test_logout_clears_cookie(self, auth_client):
        client, user = auth_client
        response = client.post(self.url)
        # Cookie should be deleted (max-age=0)
        assert "refresh_token" not in response.cookies or \
               response.cookies["refresh_token"].value == ""

    def test_logout_unauthenticated(self, api_client):
        response = api_client.post(self.url)
        assert response.status_code == status.HTTP_401_UNAUTHORIZED


# ============================================================
# PASSWORD RESET FLOW TESTS
# ============================================================

class TestPasswordResetFlow:
    forgot_url       = "/api/v1/auth/forgot-password/"
    verify_otp_url   = "/api/v1/auth/verify-otp/"
    reset_url        = "/api/v1/auth/reset-password/"

    def test_forgot_password_always_returns_200(self, api_client, db):
        """Prevent email enumeration — always returns success."""
        response = api_client.post(self.forgot_url, {
            "email": "nobody@test.com"
        })
        assert response.status_code == status.HTTP_200_OK

    def test_forgot_password_existing_user(self, api_client, active_user):
        with patch("workers.email_tasks.send_otp_email.delay") as mock_email:
            response = api_client.post(self.forgot_url, {
                "email": active_user.email
            })
        assert response.status_code == status.HTTP_200_OK

    def test_verify_otp_invalid(self, api_client, active_user):
        response = api_client.post(self.verify_otp_url, {
            "email": active_user.email,
            "otp":   "000000",
        })
        assert response.status_code == status.HTTP_400_BAD_REQUEST

    @freeze_time("2024-01-01 12:00:00")
    def test_verify_otp_expired(self, api_client, active_user, db):
        OTPCode.objects.create(
            user=active_user,
            purpose=OTPCode.Purpose.PASSWORD_RESET,
            code_hash="fakehash",
            expires_at=timezone.now() - timedelta(minutes=1),
        )
        response = api_client.post(self.verify_otp_url, {
            "email": active_user.email,
            "otp":   "123456",
        })
        assert response.status_code == status.HTTP_400_BAD_REQUEST


# ============================================================
# ME ENDPOINT TESTS
# ============================================================

class TestMeView:
    url = "/api/v1/auth/me/"

    def test_me_authenticated(self, auth_client):
        client, user = auth_client
        response = client.get(self.url)
        assert response.status_code == status.HTTP_200_OK
        assert response.data["email"] == user.email

    def test_me_unauthenticated(self, api_client):
        response = api_client.get(self.url)
        assert response.status_code == status.HTTP_401_UNAUTHORIZED

    def test_me_response_excludes_password(self, auth_client):
        client, user = auth_client
        response = client.get(self.url)
        assert "password" not in response.data


# ============================================================
# RATE LIMITING TESTS
# ============================================================

class TestRateLimiting:
    def test_auth_endpoint_rate_limited(self, api_client, db):
        url = "/api/v1/auth/login/"
        # Send 15 requests — should eventually get 429
        responses = [
            api_client.post(url, {"email": "x@x.com", "password": "wrong"})
            for _ in range(15)
        ]
        status_codes = [r.status_code for r in responses]
        assert status.HTTP_429_TOO_MANY_REQUESTS in status_codes