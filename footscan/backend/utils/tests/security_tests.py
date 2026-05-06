"""
FootScan — Storage + Security Tests
Unit tests for ClamAV, EXIF stripping, MIME validation, presigned URLs.
"""
import io
import pytest
from unittest.mock import patch, MagicMock, PropertyMock
from PIL import Image, ExifTags

from utils.storage import SecureStorage, SecurityError


def make_jpeg_bytes(with_exif=False) -> bytes:
    """Create a valid JPEG image in memory."""
    img = Image.new("RGB", (100, 100), color=(255, 0, 0))
    buf = io.BytesIO()
    if with_exif:
        # Embed fake GPS data in EXIF
        exif = img.getexif()
        exif[34853] = {1: "N", 2: ((51, 1), (30, 1), (0, 1))}   # GPSLatitude
        img.save(buf, format="JPEG", exif=exif.tobytes())
    else:
        img.save(buf, format="JPEG")
    return buf.getvalue()


@pytest.fixture
def storage():
    with patch("utils.storage.boto3.client") as mock_boto:
        with patch("utils.storage.clamd.ClamdNetworkSocket") as mock_clam:
            s = SecureStorage()
            s.s3   = mock_boto.return_value
            s.clam = mock_clam.return_value
            yield s


# ============================================================
# MIME TYPE VALIDATION
# ============================================================

class TestMimeValidation:
    def test_valid_jpeg_passes(self, storage, tmp_path):
        jpeg = make_jpeg_bytes()
        key  = "raw-scans/user/scan/top.jpg"

        storage.s3.download_file = MagicMock(
            side_effect=lambda bucket, k, path: open(path, "wb").write(jpeg)
        )
        storage.clam.instream = MagicMock(return_value={"stream": ("OK", None)})
        storage.s3.put_object = MagicMock()

        result = storage.verify_uploaded_image(key)
        assert result is True

    def test_invalid_mime_raises(self, storage, tmp_path):
        # Write a text file with .jpg extension
        fake_data = b"I am not an image"
        key = "raw-scans/user/scan/top.jpg"

        storage.s3.download_file = MagicMock(
            side_effect=lambda bucket, k, path: open(path, "wb").write(fake_data)
        )

        with pytest.raises(SecurityError, match="Invalid file type"):
            storage.verify_uploaded_image(key)

    def test_invalid_mime_deletes_from_s3(self, storage):
        fake_data = b"not an image"
        key = "raw-scans/user/scan/top.jpg"

        storage.s3.download_file = MagicMock(
            side_effect=lambda bucket, k, path: open(path, "wb").write(fake_data)
        )
        storage.s3.delete_object = MagicMock()

        with pytest.raises(SecurityError):
            storage.verify_uploaded_image(key)

        storage.s3.delete_object.assert_called_once_with(
            Bucket=storage.bucket, Key=key
        )


# ============================================================
# CLAMAV MALWARE SCANNING
# ============================================================

class TestClamAVScanning:
    def test_clean_file_passes(self, storage):
        jpeg = make_jpeg_bytes()
        key  = "raw-scans/user/scan/top.jpg"

        storage.s3.download_file = MagicMock(
            side_effect=lambda bucket, k, path: open(path, "wb").write(jpeg)
        )
        storage.clam.instream = MagicMock(return_value={"stream": ("OK", None)})
        storage.s3.put_object = MagicMock()

        result = storage.verify_uploaded_image(key)
        assert result is True
        storage.clam.instream.assert_called_once()

    def test_malware_raises_security_error(self, storage):
        jpeg = make_jpeg_bytes()
        key  = "raw-scans/user/scan/top.jpg"

        storage.s3.download_file = MagicMock(
            side_effect=lambda bucket, k, path: open(path, "wb").write(jpeg)
        )
        storage.clam.instream = MagicMock(
            return_value={"stream": ("FOUND", "Eicar-Test-Signature")}
        )
        storage.s3.delete_object = MagicMock()

        with pytest.raises(SecurityError, match="security scan"):
            storage.verify_uploaded_image(key)

    def test_malware_deleted_from_s3(self, storage):
        jpeg = make_jpeg_bytes()
        key  = "raw-scans/user/scan/top.jpg"

        storage.s3.download_file = MagicMock(
            side_effect=lambda bucket, k, path: open(path, "wb").write(jpeg)
        )
        storage.clam.instream = MagicMock(
            return_value={"stream": ("FOUND", "Eicar-Test-Signature")}
        )
        storage.s3.delete_object = MagicMock()

        with pytest.raises(SecurityError):
            storage.verify_uploaded_image(key)

        storage.s3.delete_object.assert_called_once()

    def test_clamav_unavailable_does_not_block(self, storage):
        """If ClamAV is down, processing should still work (log warning)."""
        jpeg = make_jpeg_bytes()
        key  = "raw-scans/user/scan/top.jpg"
        storage.clam = None   # simulate ClamAV unavailable

        storage.s3.download_file = MagicMock(
            side_effect=lambda bucket, k, path: open(path, "wb").write(jpeg)
        )
        storage.s3.put_object = MagicMock()

        result = storage.verify_uploaded_image(key)
        assert result is True


# ============================================================
# EXIF STRIPPING (GDPR — GPS metadata)
# ============================================================

class TestExifStripping:
    def test_exif_stripped_from_image(self, storage):
        jpeg_with_exif = make_jpeg_bytes(with_exif=True)
        cleaned = storage._strip_exif(jpeg_with_exif)

        # Reload the cleaned image — should have no EXIF
        img = Image.open(io.BytesIO(cleaned))
        exif = img.getexif()
        assert len(exif) == 0

    def test_stripped_image_is_valid_jpeg(self, storage):
        jpeg = make_jpeg_bytes()
        cleaned = storage._strip_exif(jpeg)
        img = Image.open(io.BytesIO(cleaned))
        assert img.format == "JPEG"

    def test_exif_strip_preserves_dimensions(self, storage):
        jpeg = make_jpeg_bytes()
        cleaned = storage._strip_exif(jpeg)
        original = Image.open(io.BytesIO(jpeg))
        stripped  = Image.open(io.BytesIO(cleaned))
        assert original.size == stripped.size


# ============================================================
# PRESIGNED URL GENERATION
# ============================================================

class TestPresignedURLs:
    def test_upload_url_structure(self, storage):
        storage.s3.generate_presigned_url = MagicMock(
            return_value="https://s3.example.com/presigned-put"
        )
        result = storage.generate_upload_url("user-1", "scan-1", "top")
        assert result["url"] == "https://s3.example.com/presigned-put"
        assert result["key"] == "raw-scans/user-1/scan-1/top.jpg"
        assert result["expires_in"] == 300

    def test_upload_url_metadata_includes_user_scan(self, storage):
        captured_params = {}

        def mock_presign(method, Params=None, ExpiresIn=None):
            captured_params.update(Params)
            return "https://s3.example.com/url"

        storage.s3.generate_presigned_url = mock_presign
        storage.generate_upload_url("user-123", "scan-456", "heel")

        assert captured_params["Metadata"]["user_id"] == "user-123"
        assert captured_params["Metadata"]["scan_id"] == "scan-456"
        assert captured_params["Metadata"]["angle"]   == "heel"