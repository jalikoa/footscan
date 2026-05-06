"""
FootScan — Secure Storage Utility
S3/MinIO operations with:
- Presigned URLs (never expose raw S3 paths)
- Direct client upload (Django never touches file bytes)
- ClamAV malware scanning
- EXIF stripping (GDPR — remove GPS data)
- MIME type verification
"""
import io
import logging
import tempfile
import os
from typing import Optional

import boto3
import clamd
import magic
from PIL import Image
from django.conf import settings

logger = logging.getLogger(__name__)

ALLOWED_MIME_TYPES = {"image/jpeg", "image/png", "image/webp"}


class SecurityError(Exception):
    pass


class SecureStorage:
    def __init__(self):
        self.s3 = boto3.client(
            "s3",
            endpoint_url=settings.AWS_S3_ENDPOINT_URL,
            aws_access_key_id=settings.AWS_ACCESS_KEY_ID,
            aws_secret_access_key=settings.AWS_SECRET_ACCESS_KEY,
            region_name=settings.AWS_S3_REGION_NAME,
        )
        self.bucket = settings.AWS_STORAGE_BUCKET_NAME

        try:
            self.clam = clamd.ClamdNetworkSocket(
                host=settings.CLAMAV_HOST,
                port=settings.CLAMAV_PORT,
                timeout=30,
            )
        except Exception:
            self.clam = None
            logger.warning("ClamAV unavailable — skipping malware scan")

    # ── Upload Flow ─────────────────────────────────────────
    def generate_upload_url(self, user_id: str, scan_id: str, angle: str) -> dict:
        """
        Generate presigned PUT URL.
        Client uploads directly to S3 — Django never handles file bytes.
        Returns { url, key, expires_in }
        """
        key = f"raw-scans/{user_id}/{scan_id}/{angle}.jpg"
        url = self.s3.generate_presigned_url(
            "put_object",
            Params={
                "Bucket":      self.bucket,
                "Key":         key,
                "ContentType": "image/jpeg",
                "Metadata": {
                    "user_id": str(user_id),
                    "scan_id": str(scan_id),
                    "angle":   angle,
                },
            },
            ExpiresIn=300,
        )
        return {"url": url, "key": key, "expires_in": 300}

    def verify_uploaded_image(self, s3_key: str) -> bool:
        """
        Called after client confirms upload.
        Runs: MIME check → ClamAV → EXIF strip → re-upload clean version.
        """
        with tempfile.NamedTemporaryFile(suffix=".jpg", delete=False) as tmp:
            tmp_path = tmp.name

        try:
            # Download from S3
            self.s3.download_file(self.bucket, s3_key, tmp_path)

            with open(tmp_path, "rb") as f:
                data = f.read()

            # 1. MIME type check
            mime = magic.from_buffer(data[:2048], mime=True)
            if mime not in ALLOWED_MIME_TYPES:
                logger.warning(f"Invalid MIME type {mime} for key {s3_key}")
                self.s3.delete_object(Bucket=self.bucket, Key=s3_key)
                raise SecurityError(f"Invalid file type: {mime}")

            # 2. ClamAV scan
            if self.clam:
                result = self.clam.instream(io.BytesIO(data))
                scan_result, reason = result["stream"]
                if scan_result == "FOUND":
                    logger.critical(f"Malware detected: {reason} in {s3_key}")
                    self.s3.delete_object(Bucket=self.bucket, Key=s3_key)
                    raise SecurityError(f"File failed security scan: {reason}")

            # 3. EXIF strip (removes GPS, device info — GDPR requirement)
            clean_data = self._strip_exif(data)

            # 4. Re-upload clean version
            self.s3.put_object(
                Bucket=self.bucket,
                Key=s3_key,
                Body=clean_data,
                ContentType="image/jpeg",
            )

            return True

        finally:
            if os.path.exists(tmp_path):
                os.unlink(tmp_path)

    def _strip_exif(self, image_bytes: bytes) -> bytes:
        """Remove ALL EXIF metadata from image (GDPR — GPS coordinates)."""
        img = Image.open(io.BytesIO(image_bytes))
        clean = Image.new(img.mode, img.size)
        clean.putdata(list(img.getdata()))
        output = io.BytesIO()
        clean.save(output, format="JPEG", quality=95)
        output.seek(0)
        return output.read()

    # ── Download (for processing workers) ──────────────────
    def download_to_temp(self, s3_key: str) -> str:
        """Download S3 file to temp path. Returns local path."""
        suffix = "." + s3_key.split(".")[-1]
        tmp = tempfile.NamedTemporaryFile(suffix=suffix, delete=False)
        self.s3.download_file(self.bucket, s3_key, tmp.name)
        return tmp.name

    # ── Presigned GET URLs ──────────────────────────────────
    def generate_preview_url(self, model_id: str, user_id: str, expires: int = 300) -> str:
        """Presigned URL for GLB preview. Verifies ownership via model_id."""
        from apps.models3d.models import FootModel
        model = FootModel.objects.get(id=model_id, user_id=user_id)
        return self.s3.generate_presigned_url(
            "get_object",
            Params={"Bucket": self.bucket, "Key": model.preview_glb_key},
            ExpiresIn=expires,
        )

    def generate_stl_url(self, model_id: str, user_id: str, expires: int = 300) -> str:
        from apps.models3d.models import FootModel
        model = FootModel.objects.get(id=model_id, user_id=user_id)
        return self.s3.generate_presigned_url(
            "get_object",
            Params={"Bucket": self.bucket, "Key": model.stl_s3_key},
            ExpiresIn=expires,
        )

    # ── Mesh upload (from Celery worker) ───────────────────
    def upload_mesh(self, mesh, s3_key: str, format: str = "stl"):
        """Export trimesh object and upload to S3."""
        with tempfile.NamedTemporaryFile(suffix=f".{format}", delete=False) as tmp:
            tmp_path = tmp.name

        try:
            mesh.export(tmp_path)
            content_type = "model/stl" if format == "stl" else "model/gltf-binary"
            self.s3.upload_file(
                tmp_path,
                self.bucket,
                s3_key,
                ExtraArgs={"ContentType": content_type},
            )
        finally:
            if os.path.exists(tmp_path):
                os.unlink(tmp_path)

    # ── Deletion (GDPR) ─────────────────────────────────────
    def delete_user_data(self, user_id: str):
        """Delete all S3 objects for a user (GDPR right to erasure)."""
        prefixes = [
            f"raw-scans/{user_id}/",
            f"stl-files/{user_id}/",
        ]
        for prefix in prefixes:
            paginator = self.s3.get_paginator("list_objects_v2")
            for page in paginator.paginate(Bucket=self.bucket, Prefix=prefix):
                objects = [{"Key": obj["Key"]} for obj in page.get("Contents", [])]
                if objects:
                    self.s3.delete_objects(
                        Bucket=self.bucket,
                        Delete={"Objects": objects}
                    )
        logger.info(f"Deleted all S3 data for user {user_id}")