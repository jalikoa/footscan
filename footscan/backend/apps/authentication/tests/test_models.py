import pytest
from apps.authentication.models import User, OTPCode, AuditLog
from django.utils import timezone
from datetime import timedelta


class TestUserModelUnit:
    def test_user_str(self, db):
        u = User.objects.create_user(email="str@test.com", password="Pass123!")
        assert "str@test.com" in str(u)

    def test_password_is_hashed(self, db):
        u = User.objects.create_user(email="hash@test.com", password="Pass123!")
        assert u.password != "Pass123!"
        assert u.check_password("Pass123!")

    def test_role_default_is_user(self, db):
        u = User.objects.create_user(email="role@test.com", password="Pass123!")
        assert u.role == User.Role.USER

    def test_unique_email_constraint(self, db):
        User.objects.create_user(email="dup@test.com", password="Pass123!")
        with pytest.raises(Exception):
            User.objects.create_user(email="dup@test.com", password="Pass123!")