"""
FootScan — Authentication Models
Custom User model + OTP tracking.
"""
import uuid
from django.contrib.auth.models import AbstractBaseUser, BaseUserManager, PermissionsMixin
from django.db import models
from django.utils import timezone


class UserManager(BaseUserManager):
    def create_user(self, email, password=None, **extra_fields):
        if not email:
            raise ValueError("Email is required")
        email = self.normalize_email(email)
        extra_fields.setdefault("is_active", False)   # inactive until email verified
        user = self.model(email=email, **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_superuser(self, email, password=None, **extra_fields):
        extra_fields.setdefault("is_active",    True)
        extra_fields.setdefault("is_staff",     True)
        extra_fields.setdefault("is_superuser", True)
        extra_fields.setdefault("role",         "superadmin")
        return self.create_user(email, password, **extra_fields)


class User(AbstractBaseUser, PermissionsMixin):
    class Role(models.TextChoices):
        USER       = "user",       "User"
        ADMIN      = "admin",      "Admin"
        SUPERADMIN = "superadmin", "Super Admin"

    id            = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    email         = models.EmailField(unique=True, db_index=True)
    role          = models.CharField(max_length=20, choices=Role.choices, default=Role.USER)
    is_active     = models.BooleanField(default=False)   # requires email verify
    is_staff      = models.BooleanField(default=False)
    is_restricted = models.BooleanField(default=False)   # admin can restrict
    email_verified = models.BooleanField(default=False)
    last_login_ip  = models.GenericIPAddressField(null=True, blank=True)
    created_at    = models.DateTimeField(default=timezone.now)
    updated_at    = models.DateTimeField(auto_now=True)

    objects = UserManager()

    USERNAME_FIELD  = "email"
    REQUIRED_FIELDS = []

    class Meta:
        db_table = "users"
        indexes  = [models.Index(fields=["email", "is_active"])]

    def __str__(self):
        return self.email

    @property
    def is_admin(self):
        return self.role in (self.Role.ADMIN, self.Role.SUPERADMIN)


class OTPCode(models.Model):
    class Purpose(models.TextChoices):
        EMAIL_VERIFY   = "email_verify",   "Email Verification"
        PASSWORD_RESET = "password_reset", "Password Reset"

    id         = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user       = models.ForeignKey(User, on_delete=models.CASCADE, related_name="otp_codes")
    purpose    = models.CharField(max_length=30, choices=Purpose.choices)
    code_hash  = models.CharField(max_length=128)    # bcrypt hash — never store plain
    is_used    = models.BooleanField(default=False)
    expires_at = models.DateTimeField()
    created_at = models.DateTimeField(default=timezone.now)
    used_at    = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "otp_codes"
        indexes  = [models.Index(fields=["user", "purpose", "is_used"])]

    def is_expired(self):
        return timezone.now() > self.expires_at

    def is_valid(self):
        return not self.is_used and not self.is_expired()


class AuditLog(models.Model):
    class Action(models.TextChoices):
        REGISTER          = "register",           "Register"
        LOGIN             = "login",              "Login"
        LOGOUT            = "logout",             "Logout"
        LOGIN_FAILED      = "login_failed",       "Login Failed"
        PASSWORD_CHANGE   = "password_change",    "Password Change"
        PASSWORD_RESET    = "password_reset",     "Password Reset"
        EMAIL_VERIFY      = "email_verify",       "Email Verify"
        SCAN_UPLOAD       = "scan_upload",        "Scan Upload"
        STL_DOWNLOAD      = "stl_download",       "STL Download"
        CONSENT_GRANT     = "consent_grant",      "Consent Grant"
        CONSENT_REVOKE    = "consent_revoke",     "Consent Revoke"
        DATA_EXPORT       = "data_export",        "Data Export"
        DATA_DELETE       = "data_delete",        "Data Delete"
        ACCOUNT_RESTRICT  = "account_restrict",   "Account Restrict"
        MALWARE_DETECTED  = "malware_detected",   "Malware Detected"
        ORDER_CREATE      = "order_create",       "Order Create"
        PROFILE_UPDATE    = "profile_update",     "Profile Update"

    id         = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user       = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name="audit_logs")
    action     = models.CharField(max_length=50, choices=Action.choices)
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    user_agent = models.TextField(blank=True)
    success    = models.BooleanField(default=True)
    detail     = models.JSONField(default=dict)
    created_at = models.DateTimeField(default=timezone.now)

    class Meta:
        db_table = "audit_logs"
        indexes  = [
            models.Index(fields=["user", "action"]),
            models.Index(fields=["created_at"]),
            models.Index(fields=["ip_address"]),
        ]

    def __str__(self):
        return f"{self.action} — {self.user} — {self.created_at}"