import pytest
from apps.authentication.models import User
from apps.users.models import Profile, Address, ConsentRecord


@pytest.fixture
def user(db):
    u = User.objects.create_user(email="m@test.com", password="Pass123!")
    u.is_active = True
    u.save()
    return u


class TestAddressModel:
    def test_only_one_default_per_user(self, db, user):
        a1 = Address.objects.create(user=user, line1="A", city="X", postcode="1", country="KE", is_default=True)
        a2 = Address.objects.create(user=user, line1="B", city="Y", postcode="2", country="KE", is_default=True)
        a1.refresh_from_db()
        assert a1.is_default is False
        assert a2.is_default is True

    def test_address_str(self, db, user):
        a = Address.objects.create(user=user, line1="123 St", city="NYC", postcode="10001", country="US")
        assert "NYC" in str(a)


class TestConsentModel:
    def test_grant_consent(self, db, user):
        c = ConsentRecord.objects.create(user=user, consent_type="ml_training")
        c.grant(ip="1.2.3.4", user_agent="TestBrowser/1.0")
        assert c.is_granted is True
        assert c.granted_at is not None

    def test_revoke_consent(self, db, user):
        c = ConsentRecord.objects.create(user=user, consent_type="ml_training", is_granted=True)
        c.grant()
        c.revoke()
        assert c.is_granted is False
        assert c.revoked_at is not None

    def test_has_ml_consent(self, db, user):
        assert ConsentRecord.has_ml_consent(user) is False
        c = ConsentRecord.objects.create(user=user, consent_type="ml_training")
        c.grant()
        assert ConsentRecord.has_ml_consent(user) is True