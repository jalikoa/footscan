import pytest
from rest_framework.test import APIClient
from rest_framework import status
from apps.authentication.models import User
from apps.scans.models import Scan
from apps.models3d.models import FootModel
from apps.orders.models import Order


@pytest.fixture
def admin(db):
    u = User.objects.create_user(email="admin@test.com", password="AdminPass123!")
    u.is_active = True
    u.is_staff  = True
    u.role      = User.Role.ADMIN
    u.save()
    return u


@pytest.fixture
def regular_user(db):
    u = User.objects.create_user(email="user@test.com", password="Pass123!")
    u.is_active = True
    u.save()
    return u


@pytest.fixture
def admin_client(admin):
    c = APIClient()
    c.force_authenticate(user=admin)
    return c


@pytest.fixture
def order(db, regular_user):
    scan  = Scan.objects.create(user=regular_user, status=Scan.Status.COMPLETED)
    model = FootModel.objects.create(user=regular_user, scan=scan, stl_s3_key="s.stl", is_valid_for_manufacturing=True)
    return Order.objects.create(user=regular_user, foot_model=model)


class TestDashboard:
    def test_admin_can_access(self, admin_client):
        r = admin_client.get("/api/v1/admin/dashboard/")
        assert r.status_code == status.HTTP_200_OK
        assert "total_users" in r.data

    def test_regular_user_cannot_access(self, db, regular_user):
        c = APIClient()
        c.force_authenticate(user=regular_user)
        r = c.get("/api/v1/admin/dashboard/")
        assert r.status_code == status.HTTP_403_FORBIDDEN

    def test_unauthenticated_cannot_access(self, db):
        r = APIClient().get("/api/v1/admin/dashboard/")
        assert r.status_code == status.HTTP_401_UNAUTHORIZED


class TestAdminUserManagement:
    def test_list_users(self, admin_client, regular_user):
        r = admin_client.get("/api/v1/admin/users/")
        assert r.status_code == status.HTTP_200_OK
        emails = [u["email"] for u in r.data["results"]]
        assert regular_user.email in emails

    def test_restrict_user(self, admin_client, regular_user):
        r = admin_client.post(f"/api/v1/admin/users/{regular_user.id}/restrict/")
        assert r.status_code == status.HTTP_200_OK
        regular_user.refresh_from_db()
        assert regular_user.is_restricted is True

    def test_unrestrict_user(self, admin_client, regular_user):
        regular_user.is_restricted = True
        regular_user.save()
        r = admin_client.post(f"/api/v1/admin/users/{regular_user.id}/unrestrict/")
        assert r.status_code == status.HTTP_200_OK
        regular_user.refresh_from_db()
        assert regular_user.is_restricted is False


class TestAdminOrderManagement:
    def test_list_orders(self, admin_client, order):
        r = admin_client.get("/api/v1/admin/orders/")
        assert r.status_code == status.HTTP_200_OK

    def test_set_price(self, admin_client, order):
        r = admin_client.post(f"/api/v1/admin/orders/{order.id}/set-price/",
                              {"price": "199.99", "currency": "USD"})
        assert r.status_code == status.HTTP_200_OK
        order.refresh_from_db()
        assert float(order.price) == 199.99
        assert order.status == Order.Status.PRICED

    def test_update_status_valid_transition(self, admin_client, order):
        r = admin_client.patch(f"/api/v1/admin/orders/{order.id}/status/",
                               {"status": "priced", "note": "manual price"})
        assert r.status_code == status.HTTP_200_OK

    def test_update_status_invalid_transition(self, admin_client, order):
        r = admin_client.patch(f"/api/v1/admin/orders/{order.id}/status/",
                               {"status": "delivered"})
        assert r.status_code == status.HTTP_400_BAD_REQUEST

    def test_add_tracking(self, admin_client, db, regular_user):
        scan  = Scan.objects.create(user=regular_user, status=Scan.Status.COMPLETED)
        model = FootModel.objects.create(user=regular_user, scan=scan, stl_s3_key="s.stl", is_valid_for_manufacturing=True)
        o = Order.objects.create(user=regular_user, foot_model=model, status=Order.Status.SHIPPING)
        r = admin_client.post(f"/api/v1/admin/orders/{o.id}/add-tracking/",
                              {"tracking_number": "TRACK123", "tracking_url": "https://track.co/TRACK123"})
        assert r.status_code == status.HTTP_200_OK
        o.refresh_from_db()
        assert o.tracking_number == "TRACK123"


class TestAuditLogs:
    def test_admin_can_view_audit_logs(self, admin_client):
        r = admin_client.get("/api/v1/admin/audit-logs/")
        assert r.status_code == status.HTTP_200_OK