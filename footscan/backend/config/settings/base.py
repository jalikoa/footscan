"""
FootScan — Base Django Settings
All environments inherit from this.
"""
import os
from pathlib import Path
from datetime import timedelta
from decouple import config

BASE_DIR = Path(__file__).resolve().parent.parent.parent

SECRET_KEY = config("DJANGO_SECRET_KEY")
DEBUG = config("DJANGO_DEBUG", default=False, cast=bool)
ALLOWED_HOSTS = config("DJANGO_ALLOWED_HOSTS", default="localhost").split(",")

# ── Applications ───────────────────────────────────────────
DJANGO_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
]

THIRD_PARTY_APPS = [
    "rest_framework",
    "rest_framework_simplejwt",
    "rest_framework_simplejwt.token_blacklist",
    "corsheaders",
    "django_filters",
    "channels",
    "django_celery_beat",
    "django_celery_results",
    "storages",
]

LOCAL_APPS = [
    "apps.authentication",
    "apps.users",
    "apps.scans",
    "apps.models3d",
    "apps.orders",
    "apps.admin_panel",
]

INSTALLED_APPS = DJANGO_APPS + THIRD_PARTY_APPS + LOCAL_APPS

# ── Middleware ─────────────────────────────────────────────
MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "corsheaders.middleware.CorsMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
    "middleware.audit_log.AuditLogMiddleware",
    "middleware.security_headers.SecurityHeadersMiddleware",
]

ROOT_URLCONF = "config.urls"
WSGI_APPLICATION = "config.wsgi.application"
ASGI_APPLICATION = "config.asgi.application"

# ── Templates ──────────────────────────────────────────────
TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [BASE_DIR / "templates"],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.debug",
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ],
        },
    },
]

# ── Database ───────────────────────────────────────────────
DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.postgresql",
        "NAME":     config("DB_NAME"),
        "USER":     config("DB_USER"),
        "PASSWORD": config("DB_PASSWORD"),
        "HOST":     config("DB_HOST", default="postgres"),
        "PORT":     config("DB_PORT", default="5432"),
        "OPTIONS": {
            "connect_timeout": 10,
        },
        "CONN_MAX_AGE": 60,
    }
}

# ── Auth ───────────────────────────────────────────────────
AUTH_USER_MODEL = "authentication.User"

AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator",
     "OPTIONS": {"min_length": 10}},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

# ── DRF ────────────────────────────────────────────────────
REST_FRAMEWORK = {
    "DEFAULT_AUTHENTICATION_CLASSES": (
        "rest_framework_simplejwt.authentication.JWTAuthentication",
    ),
    "DEFAULT_PERMISSION_CLASSES": (
        "rest_framework.permissions.IsAuthenticated",
    ),
    "DEFAULT_FILTER_BACKENDS": (
        "django_filters.rest_framework.DjangoFilterBackend",
        "rest_framework.filters.SearchFilter",
        "rest_framework.filters.OrderingFilter",
    ),
    "DEFAULT_PAGINATION_CLASS": "utils.pagination.StandardResultsPagination",
    "PAGE_SIZE": 20,
    "DEFAULT_RENDERER_CLASSES": (
        "rest_framework.renderers.JSONRenderer",
    ),
    "DEFAULT_THROTTLE_CLASSES": (
        "rest_framework.throttling.AnonRateThrottle",
        "rest_framework.throttling.UserRateThrottle",
    ),
    "DEFAULT_THROTTLE_RATES": {
        "anon": "100/hour",
        "user": "1000/hour",
        "scan_upload": "6/hour",
        "auth": "10/minute",
    },
    "EXCEPTION_HANDLER": "utils.exceptions.custom_exception_handler",
}

# ── JWT ────────────────────────────────────────────────────
with open(config("JWT_PRIVATE_KEY_PATH", default="/app/keys/private.pem")) as f:
    JWT_PRIVATE_KEY = f.read()

with open(config("JWT_PUBLIC_KEY_PATH", default="/app/keys/public.pem")) as f:
    JWT_PUBLIC_KEY = f.read()

SIMPLE_JWT = {
    "ACCESS_TOKEN_LIFETIME":    timedelta(minutes=config("JWT_ACCESS_TOKEN_LIFETIME_MINUTES", default=15, cast=int)),
    "REFRESH_TOKEN_LIFETIME":   timedelta(days=config("JWT_REFRESH_TOKEN_LIFETIME_DAYS", default=7, cast=int)),
    "ROTATE_REFRESH_TOKENS":    True,
    "BLACKLIST_AFTER_ROTATION": True,
    "UPDATE_LAST_LOGIN":        True,
    "ALGORITHM":                "RS256",
    "SIGNING_KEY":              JWT_PRIVATE_KEY,
    "VERIFYING_KEY":            JWT_PUBLIC_KEY,
    "AUTH_HEADER_TYPES":        ("Bearer",),
    "USER_ID_FIELD":            "id",
    "USER_ID_CLAIM":            "user_id",
    "TOKEN_OBTAIN_SERIALIZER":  "apps.authentication.serializers.CustomTokenObtainPairSerializer",
}

# ── Redis / Channels ───────────────────────────────────────
REDIS_URL = f"redis://:{config('REDIS_PASSWORD')}@{config('REDIS_HOST', default='redis')}:{config('REDIS_PORT', default=6379)}"

CHANNEL_LAYERS = {
    "default": {
        "BACKEND": "channels_redis.core.RedisChannelLayer",
        "CONFIG": {
            "hosts": [f"{REDIS_URL}/2"],
            "capacity": 1500,
            "expiry": 10,
        },
    }
}

# ── Celery ─────────────────────────────────────────────────
CELERY_BROKER_URL          = config("CELERY_BROKER_URL")
CELERY_RESULT_BACKEND      = config("CELERY_RESULT_BACKEND")
CELERY_ACCEPT_CONTENT      = ["json"]
CELERY_TASK_SERIALIZER     = "json"
CELERY_RESULT_SERIALIZER   = "json"
CELERY_TIMEZONE            = "UTC"
CELERY_TASK_TRACK_STARTED  = True
CELERY_TASK_TIME_LIMIT     = config("SCAN_PROCESSING_TIMEOUT_SECONDS", default=360, cast=int)
CELERY_TASK_SOFT_TIME_LIMIT = CELERY_TASK_TIME_LIMIT - 60
CELERY_WORKER_PREFETCH_MULTIPLIER = 1
CELERY_TASK_ROUTES = {
    "workers.scan_tasks.*":    {"queue": "scan_processing"},
    "workers.email_tasks.*":   {"queue": "emails"},
    "workers.ml_tasks.*":      {"queue": "ml_training"},
    "workers.cleanup_tasks.*": {"queue": "default"},
}

# ── Storage (MinIO / S3) ───────────────────────────────────
DEFAULT_FILE_STORAGE    = "storages.backends.s3boto3.S3Boto3Storage"
STATICFILES_STORAGE     = "django.contrib.staticfiles.storage.StaticFilesStorage"

AWS_S3_ENDPOINT_URL      = config("S3_ENDPOINT_URL")
AWS_ACCESS_KEY_ID        = config("S3_ACCESS_KEY_ID")
AWS_SECRET_ACCESS_KEY    = config("S3_SECRET_ACCESS_KEY")
AWS_STORAGE_BUCKET_NAME  = config("S3_BUCKET_NAME")
AWS_S3_REGION_NAME       = config("S3_REGION", default="us-east-1")
AWS_DEFAULT_ACL          = "private"          # never public
AWS_S3_FILE_OVERWRITE    = False
AWS_QUERYSTRING_AUTH     = True               # signed URLs always
AWS_QUERYSTRING_EXPIRE   = 300                # 5 minutes

# ── Cache ──────────────────────────────────────────────────
CACHES = {
    "default": {
        "BACKEND":  "django.core.cache.backends.redis.RedisCache",
        "LOCATION": f"{REDIS_URL}/3",
        "TIMEOUT":  300,
    }
}

# ── Email ──────────────────────────────────────────────────
EMAIL_BACKEND      = config("EMAIL_BACKEND")
EMAIL_HOST         = config("EMAIL_HOST")
EMAIL_PORT         = config("EMAIL_PORT", cast=int)
EMAIL_USE_TLS      = config("EMAIL_USE_TLS", cast=bool)
EMAIL_HOST_USER    = config("EMAIL_HOST_USER", default="")
EMAIL_HOST_PASSWORD = config("EMAIL_HOST_PASSWORD", default="")
DEFAULT_FROM_EMAIL = config("DEFAULT_FROM_EMAIL")

# ── CORS ───────────────────────────────────────────────────
CORS_ALLOWED_ORIGINS = config("CORS_ALLOWED_ORIGINS", default="http://localhost:3000").split(",")
CORS_ALLOW_CREDENTIALS = True
CORS_EXPOSE_HEADERS = ["Content-Type", "X-CSRFToken"]

# ── Security ───────────────────────────────────────────────
SECURE_CONTENT_TYPE_NOSNIFF = True
X_FRAME_OPTIONS             = "DENY"

# Cookie settings for refresh token
SESSION_COOKIE_HTTPONLY  = True
SESSION_COOKIE_SAMESITE  = "Strict"
CSRF_COOKIE_HTTPONLY     = True
CSRF_COOKIE_SAMESITE     = "Strict"

# ── Static / Media ─────────────────────────────────────────
STATIC_URL  = "/static/"
STATIC_ROOT = BASE_DIR / "staticfiles"
MEDIA_URL   = "/media/"
MEDIA_ROOT  = BASE_DIR / "media"

# ── Internationalisation ───────────────────────────────────
LANGUAGE_CODE = "en-us"
TIME_ZONE     = "UTC"
USE_I18N      = True
USE_TZ        = True

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

# ── App-specific settings ──────────────────────────────────
OTP_EXPIRY_MINUTES      = config("OTP_EXPIRY_MINUTES", default=10, cast=int)
OTP_LENGTH              = config("OTP_LENGTH", default=6, cast=int)
MAX_SCAN_IMAGES         = config("MAX_SCAN_IMAGES", default=12, cast=int)
MAX_UPLOAD_SIZE_MB      = config("MAX_UPLOAD_SIZE_MB", default=20, cast=int)
MAX_CONCURRENT_SCANS    = config("MAX_CONCURRENT_SCANS_PER_USER", default=2, cast=int)
FRONTEND_URL            = config("FRONTEND_URL", default="http://localhost:3000")
DATA_RETENTION_DAYS     = config("DATA_RETENTION_DAYS", default=365, cast=int)
SCAN_DATA_RETENTION_DAYS = config("SCAN_DATA_RETENTION_DAYS", default=90, cast=int)

# ClamAV
CLAMAV_HOST = config("CLAMAV_HOST", default="clamav")
CLAMAV_PORT = config("CLAMAV_PORT", default=3310, cast=int)

# Foot measurement validation (mm)
FOOT_LENGTH_MIN_MM = 150
FOOT_LENGTH_MAX_MM = 340
FOOT_WIDTH_MIN_MM  = 60
FOOT_WIDTH_MAX_MM  = 160
ARCH_HEIGHT_MIN_MM = 0
ARCH_HEIGHT_MAX_MM = 80

# A4 reference dimensions
A4_WIDTH_MM  = 210.0
A4_HEIGHT_MM = 297.0