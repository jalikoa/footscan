import pytest
from rest_framework.test import APIClient
from rest_framework import status
from apps.authentication.models import User
from apps.users.models import Profile, Address, ConsentRecord


@pytest.fixture
def user(db):
    u = User.objects.create_user(email="u@test.com", password="Pass123!")
    u.is_active = True
    u.email_verified = True
    u.save()
    Profile.objects.create(user=u, first_name="Test", last_name="User")
    return u


@pytest.fixture
def client(user):
    c = APIClient()
    c.force_authenticate(user=user)
    return c, user


class TestProfileView:
    def test_get_profile(self, client):
        c, user = client
        r = c.get("/api/v1/users/profile/")
        assert r.status_code == status.HTTP_200_OK
        assert r.data["first_name"] == "Test"

    def test_update_profile(self, client):
        c, user = client
        r = c.patch("/api/v1/users/profile/", {"first_name": "Updated"})
        assert r.status_code == status.HTTP_200_OK
        assert r.data["first_name"] == "Updated"

    def test_unauthenticated(self, db):
        r = APIClient().get("/api/v1/users/profile/")
        assert r.status_code == status.HTTP_401_UNAUTHORIZED


class TestAddressView:
    def test_create_address(self, client):
        c, user = client
        r = c.post("/api/v1/users/addresses/", {
            "line1": "123 Main St", "city": "Nairobi",
            "postcode": "00100", "country": "KE"
        })
        assert r.status_code == status.HTTP_201_CREATED

    def test_invalid_country_code(self, client):
        c, user = client
        r = c.post("/api/v1/users/addresses/", {
            "line1": "123 Main St", "city": "Nairobi",
            "postcode": "00100", "country": "KEN"  # 3-letter — invalid
        })
        assert r.status_code == status.HTTP_400_BAD_REQUEST

    def test_set_default_address(self, client, db):
        c, user = client
        a1 = Address.objects.create(user=user, line1="A", city="X", postcode="1", country="KE")
        r  = c.post(f"/api/v1/users/addresses/{a1.id}/set-default/")
        assert r.status_code == status.HTTP_200_OK
        a1.refresh_from_db()
        assert a1.is_default is True


class TestConsentViews:
    def test_grant_consent(self, client):
        c, user = client
        r = c.post("/api/v1/users/consent/grant/", {"consent_types": ["manufacturing"]})
        assert r.status_code == status.HTTP_200_OK
        assert ConsentRecord.objects.filter(user=user, consent_type="manufacturing", is_granted=True).exists()

    def test_revoke_consent(self, client, db):
        c, user = client
        ConsentRecord.objects.create(user=user, consent_type="ml_training", is_granted=True)
        r = c.post("/api/v1/users/consent/revoke/", {"consent_type": "ml_training"})
        assert r.status_code == status.HTTP_200_OK
        assert not ConsentRecord.has_ml_consent(user)


class TestDataExport:
    def test_data_export_returns_user_data(self, client):
        c, user = client
        r = c.get("/api/v1/users/data-export/")
        assert r.status_code == status.HTTP_200_OK
        assert "user" in r.data
        assert "profile" in r.data
        assert r.data["user"]["email"] == user.email