import pytest
from apps.authentication.models import User
from apps.scans.models import Scan
from apps.models3d.models import FootModel, Customization


@pytest.fixture
def user(db):
    u = User.objects.create_user(email="m3d@test.com", password="Pass123!")
    u.is_active = True
    u.save()
    return u


@pytest.fixture
def foot_model(db, user):
    scan = Scan.objects.create(user=user, status=Scan.Status.COMPLETED)
    return FootModel.objects.create(user=user, scan=scan, stl_s3_key="test.stl")


class TestCustomizationModel:
    def test_only_one_active_per_model(self, db, foot_model, user):
        c1 = Customization.objects.create(foot_model=foot_model, user=user, name="A", is_active=True)
        c2 = Customization.objects.create(foot_model=foot_model, user=user, name="B", is_active=True)
        c1.refresh_from_db()
        assert c1.is_active is False
        assert c2.is_active is True

    def test_customization_str(self, db, foot_model, user):
        c = Customization.objects.create(foot_model=foot_model, user=user, name="MyDesign")
        assert "MyDesign" in str(c)

    def test_zones_default_empty(self, db, foot_model, user):
        c = Customization.objects.create(foot_model=foot_model, user=user)
        assert c.zones == {}