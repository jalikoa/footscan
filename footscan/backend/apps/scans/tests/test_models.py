import pytest
from apps.scans.models import Scan, ScanImage, FootMeasurement
from apps.authentication.models import User


@pytest.fixture
def user(db):
    u = User.objects.create_user(email="sm@test.com", password="Pass123!")
    u.is_active = True
    u.save()
    return u


@pytest.fixture
def scan(db, user):
    return Scan.objects.create(user=user)


class TestScanModelUnit:
    def test_default_status_initiated(self, scan):
        assert scan.status == Scan.Status.INITIATED

    def test_mark_completed_sets_timestamp(self, scan):
        scan.mark_completed()
        assert scan.completed_at is not None

    def test_mark_failed_stores_error(self, scan):
        scan.mark_failed("calibration error")
        assert "calibration" in scan.error_message


class TestFootMeasurementSizes:
    @pytest.mark.parametrize("length,expected", [
        (200, "35"), (225, "36"), (248, "40"),
        (255, "41"), (282, "45"), (310, "48+"),
    ])
    def test_eu_size(self, db, scan, length, expected):
        m = FootMeasurement(scan=scan, foot_length_mm=length, foot_width_mm=90, arch_type="neutral")
        assert m.recommended_size() == expected