"""
FootScan — Orders Tests
Unit + Integration tests for order lifecycle and state machine.
"""
import pytest
from unittest.mock import patch
from rest_framework import status
from rest_framework.test import APIClient

from apps.authentication.models import User
from apps.orders.models import Order, OrderStatusLog
from apps.scans.models import Scan
from apps.models3d.models import FootModel


# ============================================================
# FIXTURES
# ============================================================

@pytest.fixture
def user(db):
    u = User.objects.create_user(email="customer@test.com", password="Pass123!")
    u.is_active = True
    u.email_verified = True
    u.save()
    return u


@pytest.fixture
def admin(db):
    u = User.objects.create_user(email="admin@test.com", password="Pass123!")
    u.is_active = True
    u.email_verified = True
    u.role = User.Role.ADMIN
    u.is_staff = True
    u.save()
    return u


@pytest.fixture
def foot_model(db, user):
    scan = Scan.objects.create(user=user, status=Scan.Status.COMPLETED)
    return FootModel.objects.create(
        user=user,
        scan=scan,
        stl_s3_key=f"stl-files/{user.id}/{scan.id}/model.stl",
        is_valid_for_manufacturing=True,
    )


@pytest.fixture
def order(db, user, foot_model):
    return Order.objects.create(
        user=user,
        foot_model=foot_model,
        status=Order.Status.RECEIVED,
    )


@pytest.fixture
def user_client(user):
    c = APIClient()
    c.force_authenticate(user=user)
    return c, user


@pytest.fixture
def admin_client(admin):
    c = APIClient()
    c.force_authenticate(user=admin)
    return c, admin


# ============================================================
# ORDER MODEL UNIT TESTS — STATE MACHINE
# ============================================================

class TestOrderStateMachine:
    def test_valid_transition_received_to_priced(self, order, admin):
        order.transition_to(Order.Status.PRICED, updated_by=admin, note="Priced at $150")
        order.refresh_from_db()
        assert order.status == Order.Status.PRICED

    def test_invalid_transition_raises(self, order, admin):
        from utils.exceptions import InvalidStatusTransition
        with pytest.raises(InvalidStatusTransition):
            order.transition_to(Order.Status.DELIVERED, updated_by=admin)

    def test_transition_logs_history(self, order, admin):
        order.transition_to(Order.Status.PRICED, updated_by=admin, note="test note")
        log = OrderStatusLog.objects.get(order=order)
        assert log.from_status == Order.Status.RECEIVED
        assert log.to_status   == Order.Status.PRICED
        assert log.note        == "test note"
        assert log.updated_by  == admin

    def test_cannot_transition_from_cancelled(self, order, admin):
        from utils.exceptions import InvalidStatusTransition
        order.transition_to(Order.Status.CANCELLED, updated_by=admin)
        with pytest.raises(InvalidStatusTransition):
            order.transition_to(Order.Status.RECEIVED, updated_by=admin)

    def test_cannot_transition_from_refunded(self, db, user, foot_model, admin):
        from utils.exceptions import InvalidStatusTransition
        o = Order.objects.create(
            user=user, foot_model=foot_model, status=Order.Status.REFUNDED
        )
        with pytest.raises(InvalidStatusTransition):
            o.transition_to(Order.Status.RECEIVED, updated_by=admin)

    def test_full_happy_path(self, order, admin):
        """Simulate complete order lifecycle."""
        transitions = [
            Order.Status.PRICED,
            Order.Status.PAYMENT_PENDING,
            Order.Status.PAYMENT_CONFIRMED,
            Order.Status.IN_PRODUCTION,
            Order.Status.QUALITY_CHECK,
            Order.Status.SHIPPING,
            Order.Status.OUT_FOR_DELIVERY,
            Order.Status.DELIVERED,
        ]
        for next_status in transitions:
            order.transition_to(next_status, updated_by=admin)

        order.refresh_from_db()
        assert order.status == Order.Status.DELIVERED
        assert OrderStatusLog.objects.filter(order=order).count() == len(transitions)

    def test_can_transition_to(self, order):
        assert order.can_transition_to(Order.Status.PRICED) is True
        assert order.can_transition_to(Order.Status.DELIVERED) is False


# ============================================================
# ORDER API TESTS
# ============================================================

class TestOrderListCreateView:
    url = "/api/v1/orders/"

    def test_create_order_success(self, user_client, foot_model):
        client, user = user_client
        response = client.post(self.url, {
            "foot_model_id": str(foot_model.id),
            "notes":         "Please make extra wide",
        })
        assert response.status_code == status.HTTP_201_CREATED
        assert Order.objects.filter(user=user).exists()

    def test_create_order_invalid_model_for_manufacturing(self, user_client, db, user):
        scan = Scan.objects.create(user=user, status=Scan.Status.COMPLETED)
        invalid_model = FootModel.objects.create(
            user=user, scan=scan,
            stl_s3_key="test.stl",
            is_valid_for_manufacturing=False,  # not valid
        )
        client, _ = user_client
        response = client.post(self.url, {"foot_model_id": str(invalid_model.id)})
        assert response.status_code == status.HTTP_400_BAD_REQUEST

    def test_list_only_own_orders(self, user_client, order, db):
        other = User.objects.create_user(email="other@test.com", password="Pass!")
        other.is_active = True
        other.save()
        other_scan = Scan.objects.create(user=other, status=Scan.Status.COMPLETED)
        other_model = FootModel.objects.create(
            user=other, scan=other_scan, stl_s3_key="other.stl",
            is_valid_for_manufacturing=True
        )
        Order.objects.create(user=other, foot_model=other_model)

        client, user = user_client
        response = client.get(self.url)
        assert response.status_code == status.HTTP_200_OK
        order_ids = [o["id"] for o in response.data["results"]]
        assert str(order.id) in order_ids
        assert all(o["user_id"] == str(user.id) for o in response.data["results"])

    def test_unauthenticated_cannot_list(self, db):
        response = APIClient().get(self.url)
        assert response.status_code == status.HTTP_401_UNAUTHORIZED


class TestOrderStatusHistory:
    def test_status_history_endpoint(self, user_client, order, admin):
        order.transition_to(Order.Status.PRICED, updated_by=admin)
        client, user = user_client
        response = client.get(f"/api/v1/orders/{order.id}/status-history/")
        assert response.status_code == status.HTTP_200_OK
        assert len(response.data) >= 1


# ============================================================
# ADMIN ORDER MANAGEMENT TESTS
# ============================================================

class TestAdminOrderManagement:
    def test_admin_can_update_order_status(self, admin_client, order):
        client, admin = admin_client
        response = client.patch(
            f"/api/v1/admin/orders/{order.id}/status/",
            {"status": "priced", "note": "Cost calculated"}
        )
        assert response.status_code == status.HTTP_200_OK
        order.refresh_from_db()
        assert order.status == Order.Status.PRICED

    def test_admin_can_set_price(self, admin_client, order):
        client, _ = admin_client
        response = client.post(
            f"/api/v1/admin/orders/{order.id}/set-price/",
            {"price": "149.99", "currency": "USD"}
        )
        assert response.status_code == status.HTTP_200_OK
        order.refresh_from_db()
        assert float(order.price) == 149.99

    def test_regular_user_cannot_update_status(self, user_client, order):
        client, _ = user_client
        response = client.patch(
            f"/api/v1/admin/orders/{order.id}/status/",
            {"status": "priced"}
        )
        assert response.status_code == status.HTTP_403_FORBIDDEN

    def test_admin_can_add_tracking(self, admin_client, db, user, foot_model):
        o = Order.objects.create(
            user=user, foot_model=foot_model, status=Order.Status.SHIPPING
        )
        client, admin = admin_client
        response = client.post(
            f"/api/v1/admin/orders/{o.id}/add-tracking/",
            {"tracking_number": "DHL123456", "tracking_url": "https://dhl.com/track/123"}
        )
        assert response.status_code == status.HTTP_200_OK
        o.refresh_from_db()
        assert o.tracking_number == "DHL123456"