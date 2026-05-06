"""
FootScan — Scans Tests
Unit + Integration tests for scan upload flow and processing.
"""
import pytest
from unittest.mock import patch, MagicMock
from rest_framework import status
from django.utils import timezone

from apps.scans.models import Scan, ScanImage, FootMeasurement
from apps.authentication.models import User


# ============================================================
# FIXTURES
# ============================================================

@pytest.fixture
def active_user(db):
    user = User.objects.create_user(email="scanner@test.com", password="Pass123!")
    user.is_active = True
    user.email_verified = True
    user.save()
    return user


@pytest.fixture
def auth_client(active_user):
    from rest_framework.test import APIClient
    client = APIClient()
    client.force_authenticate(user=active_user)
    return client, active_user


@pytest.fixture
def scan(db, active_user):
    return Scan.objects.create(user=active_user, status=Scan.Status.INITIATED)


# ============================================================
# MODEL UNIT TESTS
# ============================================================

class TestScanModel:
    def test_scan_default_status(self, scan):
        assert scan.status == Scan.Status.INITIATED

    def test_mark_completed(self, scan):
        scan.mark_completed()
        assert scan.status == Scan.Status.COMPLETED
        assert scan.completed_at is not None

    def test_mark_failed(self, scan):
        scan.mark_failed("OpenCV calibration failed")
        assert scan.status == Scan.Status.FAILED
        assert scan.error_message == "OpenCV calibration failed"

    def test_scan_str(self, scan, active_user):
        assert str(active_user.email) in str(scan)


class TestScanImageModel:
    def test_unique_angle_per_scan(self, db, scan):
        ScanImage.objects.create(
            scan=scan, angle=ScanImage.Angle.TOP,
            s3_key="raw-scans/user/scan/top.jpg"
        )
        with pytest.raises(Exception):  # IntegrityError
            ScanImage.objects.create(
                scan=scan, angle=ScanImage.Angle.TOP,
                s3_key="raw-scans/user/scan/top2.jpg"
            )

    def test_required_angles_constant(self):
        required = ScanImage.REQUIRED_ANGLES
        assert len(required) == 6
        assert ScanImage.Angle.TOP in required
        assert ScanImage.Angle.LEFT in required
        assert ScanImage.Angle.RIGHT in required


class TestFootMeasurementModel:
    def test_recommended_size_eu(self, db, scan):
        m = FootMeasurement(
            scan=scan,
            foot_length_mm=255,
            foot_width_mm=90,
            arch_type="neutral",
        )
        assert m.recommended_size() == "41"

    def test_recommended_size_small(self, db, scan):
        m = FootMeasurement(
            scan=scan, foot_length_mm=200, foot_width_mm=75, arch_type="neutral"
        )
        assert m.recommended_size() == "35"

    def test_recommended_size_large(self, db, scan):
        m = FootMeasurement(
            scan=scan, foot_length_mm=300, foot_width_mm=120, arch_type="neutral"
        )
        assert m.recommended_size() == "48+"


# ============================================================
# API INTEGRATION TESTS
# ============================================================

class TestInitiateScanView:
    url = "/api/v1/scans/initiate/"

    def test_initiate_scan_success(self, auth_client):
        client, user = auth_client
        response = client.post(self.url)
        assert response.status_code == status.HTTP_201_CREATED
        assert "scan_id" in response.data
        assert "ws_url" in response.data
        assert Scan.objects.filter(user=user).exists()

    def test_initiate_scan_unauthenticated(self, db):
        from rest_framework.test import APIClient
        response = APIClient().post(self.url)
        assert response.status_code == status.HTTP_401_UNAUTHORIZED

    def test_max_concurrent_scans_enforced(self, auth_client, db):
        client, user = auth_client
        # Create 2 processing scans
        Scan.objects.create(user=user, status=Scan.Status.PROCESSING)
        Scan.objects.create(user=user, status=Scan.Status.QUEUED)
        response = client.post(self.url)
        assert response.status_code == status.HTTP_429_TOO_MANY_REQUESTS


class TestGetUploadURLView:
    def test_get_upload_url_success(self, auth_client, scan):
        client, user = auth_client
        with patch("utils.storage.SecureStorage.generate_upload_url") as mock_url:
            mock_url.return_value = {
                "url": "https://s3.example.com/presigned",
                "key": "raw-scans/user/scan/top.jpg",
                "expires_in": 300,
            }
            response = client.post(
                f"/api/v1/scans/{scan.id}/upload-url/",
                {"angle": "top"}
            )
        assert response.status_code == status.HTTP_200_OK
        assert "url" in response.data

    def test_upload_url_invalid_angle(self, auth_client, scan):
        client, user = auth_client
        response = client.post(
            f"/api/v1/scans/{scan.id}/upload-url/",
            {"angle": "invalid_angle"}
        )
        assert response.status_code == status.HTTP_400_BAD_REQUEST

    def test_upload_url_other_users_scan(self, db, scan):
        from rest_framework.test import APIClient
        other_user = User.objects.create_user(email="other@test.com", password="Pass123!")
        other_user.is_active = True
        other_user.save()
        client = APIClient()
        client.force_authenticate(user=other_user)
        response = client.post(f"/api/v1/scans/{scan.id}/upload-url/", {"angle": "top"})
        assert response.status_code == status.HTTP_404_NOT_FOUND


class TestConfirmUploadView:
    def test_confirm_upload_fires_celery_task(self, auth_client, scan, db):
        client, user = auth_client
        # Add 6 verified images
        for angle in ScanImage.REQUIRED_ANGLES:
            ScanImage.objects.create(
                scan=scan, angle=angle,
                s3_key=f"raw-scans/{user.id}/{scan.id}/{angle}.jpg",
                is_verified=True,
            )

        with patch("workers.scan_tasks.process_foot_scan.delay") as mock_task:
            mock_task.return_value = MagicMock(id="celery-task-123")
            response = client.post(f"/api/v1/scans/{scan.id}/confirm-upload/")

        assert response.status_code == status.HTTP_202_ACCEPTED
        assert "task_id" in response.data
        mock_task.assert_called_once_with(str(scan.id))

    def test_confirm_upload_insufficient_images(self, auth_client, scan):
        client, user = auth_client
        # Only 3 images — not enough
        for angle in list(ScanImage.REQUIRED_ANGLES)[:3]:
            ScanImage.objects.create(
                scan=scan, angle=angle,
                s3_key=f"raw-scans/{user.id}/{scan.id}/{angle}.jpg",
                is_verified=True,
            )
        response = client.post(f"/api/v1/scans/{scan.id}/confirm-upload/")
        assert response.status_code == status.HTTP_400_BAD_REQUEST


class TestScanStatusView:
    def test_status_from_cache(self, auth_client, scan):
        client, user = auth_client
        from django.core.cache import cache
        cache.set(
            f"scan_progress:{scan.celery_task_id}",
            {"status": "calibrating", "progress": 20}
        )
        response = client.get(f"/api/v1/scans/{scan.id}/status/")
        assert response.status_code == status.HTTP_200_OK

    def test_status_not_found_returns_db_status(self, auth_client, scan):
        client, user = auth_client
        response = client.get(f"/api/v1/scans/{scan.id}/status/")
        assert response.status_code == status.HTTP_200_OK
        assert "status" in response.data