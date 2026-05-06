"""
FootScan — Users App Models
Profile, Address, Consent (GDPR-compliant)
"""
import uuid
from django.db import models
from django.conf import settings
from django.utils import timezone


class Profile(models.Model):
    id         = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user       = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="profile")
    first_name = models.CharField(max_length=100)
    last_name  = models.CharField(max_length=100)
    phone      = models.CharField(max_length=20, blank=True)
    avatar_key = models.CharField(max_length=500, blank=True)   # S3 key
    date_of_birth = models.DateField(null=True, blank=True)
    created_at = models.DateTimeField(default=timezone.now)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "profiles"

    def __str__(self):
        return f"{self.first_name} {self.last_name}"

    @property
    def full_name(self):
        return f"{self.first_name} {self.last_name}".strip()


class Address(models.Model):
    id           = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user         = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="addresses")
    label        = models.CharField(max_length=50, default="Home")  # Home, Work, etc.
    line1        = models.CharField(max_length=255)
    line2        = models.CharField(max_length=255, blank=True)
    city         = models.CharField(max_length=100)
    state        = models.CharField(max_length=100, blank=True)
    postcode     = models.CharField(max_length=20)
    country      = models.CharField(max_length=2)   # ISO 3166-1 alpha-2
    is_default   = models.BooleanField(default=False)
    created_at   = models.DateTimeField(default=timezone.now)
    updated_at   = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "addresses"
        indexes  = [models.Index(fields=["user", "is_default"])]

    def save(self, *args, **kwargs):
        # Enforce only one default address per user
        if self.is_default:
            Address.objects.filter(user=self.user, is_default=True).exclude(pk=self.pk).update(is_default=False)
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.line1}, {self.city}, {self.country}"


class ConsentRecord(models.Model):
    """
    GDPR Article 7 — Records of consent.
    Never delete these, even on account deletion (legal requirement).
    Revocation is recorded, not deleted.
    """
    class ConsentType(models.TextChoices):
        MANUFACTURING = "manufacturing", "Use scan for manufacturing"
        ML_TRAINING   = "ml_training",   "Use scan data for ML training"
        MARKETING     = "marketing",     "Marketing communications"

    id           = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user         = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, related_name="consent_records")
    consent_type = models.CharField(max_length=30, choices=ConsentType.choices)
    is_granted   = models.BooleanField(default=False)
    granted_at   = models.DateTimeField(null=True, blank=True)
    revoked_at   = models.DateTimeField(null=True, blank=True)
    ip_address   = models.GenericIPAddressField(null=True, blank=True)
    user_agent   = models.TextField(blank=True)
    version      = models.CharField(max_length=20, default="1.0")  # consent form version
    created_at   = models.DateTimeField(default=timezone.now)

    class Meta:
        db_table = "consent_records"
        indexes  = [models.Index(fields=["user", "consent_type", "is_granted"])]

    def grant(self, ip=None, user_agent=""):
        self.is_granted  = True
        self.granted_at  = timezone.now()
        self.revoked_at  = None
        self.ip_address  = ip
        self.user_agent  = user_agent
        self.save()

    def revoke(self):
        self.is_granted = False
        self.revoked_at = timezone.now()
        self.save()

    @classmethod
    def has_manufacturing_consent(cls, user):
        return cls.objects.filter(
            user=user,
            consent_type=cls.ConsentType.MANUFACTURING,
            is_granted=True
        ).exists()

    @classmethod
    def has_ml_consent(cls, user):
        return cls.objects.filter(
            user=user,
            consent_type=cls.ConsentType.ML_TRAINING,
            is_granted=True
        ).exists()