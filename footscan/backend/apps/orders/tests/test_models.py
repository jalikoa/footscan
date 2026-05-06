import pytest
from apps.authentication.models import User
from apps.scans.models import Scan
from apps.models3d.models import FootModel
from apps.orders.models import Order, OrderStatusLog
from utils.exceptions import InvalidStatusTransition


@pytest.fixture
def users(db):
    customer = User.objects.create_user(email="c@test.com", password="Pass123!")
    customer.is_active = True
    customer.save()
    admin = User.objects.create_user(email="a@test.com", password="Pass123!")
    admin.is_active = True
    admin.role = "admin"
    admin.save()
    return customer, admin


@pytest.fixture
def order(db, users):
    customer, _ = users
    scan = Scan.objects.create(user=customer, status=Scan.Status.COMPLETED)
    model = FootModel.objects.create(user=customer, scan=scan, stl_s3_key="s.stl", is_valid_for_manufacturing=True)
    return Order.objects.create(user=customer, foot_model=model)


class TestOrderStatusMachine:
    def test_transition_creates_log(self, order, users):
        _, admin = users
        order.transition_to(Order.Status.PRICED, updated_by=admin)
        assert OrderStatusLog.objects.filter(order=order, to_status=Order.Status.PRICED).exists()

    def test_invalid_transition_raises(self, order, users):
        _, admin = users
        with pytest.raises(InvalidStatusTransition):
            order.transition_to(Order.Status.DELIVERED, updated_by=admin)

    def test_cancelled_is_terminal(self, order, users):
        _, admin = users
        order.transition_to(Order.Status.CANCELLED, updated_by=admin)
        with pytest.raises(InvalidStatusTransition):
            order.transition_to(Order.Status.RECEIVED, updated_by=admin)