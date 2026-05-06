"""
FootScan — Test Settings
Fast, isolated, no external services.
"""
from config.settings.base import *  # noqa
import tempfile

SECRET_KEY = "test-secret-key-not-for-production"
DEBUG = True

DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME":   ":memory:",
    }
}

# Use in-memory channel layer for tests
CHANNEL_LAYERS = {
    "default": {
        "BACKEND": "channels.layers.InMemoryChannelLayer"
    }
}

# Synchronous task execution in tests
CELERY_TASK_ALWAYS_EAGER = True
CELERY_TASK_EAGER_PROPAGATES = True

# Fast password hashing
PASSWORD_HASHERS = ["django.contrib.auth.hashers.MD5PasswordHasher"]

# Disable rate limiting in tests
RATELIMIT_ENABLE = False

# Local media storage
DEFAULT_FILE_STORAGE = "django.core.files.storage.FileSystemStorage"
MEDIA_ROOT = tempfile.mkdtemp()

# Email to memory
EMAIL_BACKEND = "django.core.mail.backends.locmem.EmailBackend"

# JWT test keys (not secure — tests only)
JWT_PRIVATE_KEY = """-----BEGIN RSA PRIVATE KEY-----
MIIEpAIBAAKCAQEA0Z3VS5JJcds3xHn/ygWep4jMO8L8QNgASa9jj7jJFXhJL8iO
r9SyAnSBDs5MkXTbWNd2PoMnRiNsAVGJ3BaWWXFLNdGEsYX6ND6MG5gO8Y0TKVM
test_key_not_real
-----END RSA PRIVATE KEY-----"""

JWT_PUBLIC_KEY = """-----BEGIN PUBLIC KEY-----
MIIBIjANBgkqhkiG9w0BAQEFAAOCAQ8AMIIBCgKCAQEA0Z3VS5JJcds3xHn/ygWe
test_key_not_real
-----END PUBLIC KEY-----"""

from unittest.mock import MagicMock
import sys

# Mock JWT key loading for tests — use HS256 instead
SIMPLE_JWT = {
    "ACCESS_TOKEN_LIFETIME":    __import__("datetime").timedelta(minutes=15),
    "REFRESH_TOKEN_LIFETIME":   __import__("datetime").timedelta(days=7),
    "ROTATE_REFRESH_TOKENS":    True,
    "BLACKLIST_AFTER_ROTATION": True,
    "UPDATE_LAST_LOGIN":        True,
    "ALGORITHM":                "HS256",
    "SIGNING_KEY":              SECRET_KEY,
    "AUTH_HEADER_TYPES":        ("Bearer",),
}

# Disable ClamAV in tests
CLAMAV_HOST = "localhost"
CLAMAV_PORT = 3310

# Cache — local memory for tests
CACHES = {
    "default": {
        "BACKEND": "django.core.cache.backends.locmem.LocMemCache",
    }
}