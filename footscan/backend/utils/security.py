"""
FootScan — Security Utility
OTP generation, hashing, verification.
"""
import hashlib
import hmac
import os
import secrets
from django.conf import settings


def generate_otp(length: int = None) -> str:
    """Generate a cryptographically secure numeric OTP."""
    length = length or settings.OTP_LENGTH
    return "".join([str(secrets.randbelow(10)) for _ in range(length)])


def hash_otp(otp: str) -> str:
    """Hash OTP using HMAC-SHA256 with Django secret key as salt."""
    return hmac.new(
        settings.SECRET_KEY.encode(),
        otp.encode(),
        hashlib.sha256,
    ).hexdigest()


def verify_otp(plain_otp: str, stored_hash: str) -> bool:
    """Constant-time comparison to prevent timing attacks."""
    expected = hash_otp(plain_otp)
    return hmac.compare_digest(expected, stored_hash)


def generate_reset_token() -> str:
    """Secure URL-safe token for password reset flow (after OTP verified)."""
    return secrets.token_urlsafe(48)


def hash_token(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()