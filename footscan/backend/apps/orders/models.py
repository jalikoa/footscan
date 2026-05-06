"""
FootScan — Orders App Models
Full order lifecycle with status history.
"""
import uuid
from django.db import models
from django.conf import settings
from django.utils import timezone


class Order(models.Model):
    class Status(models.TextChoices):
        RECEIVED          = "received",          "Received"
        PRICED            = "priced",            "Priced by Admin"
        PAYMENT_PENDING   = "payment_pending",   "Awaiting Payment"
        PAYMENT_CONFIRMED = "payment_confirmed", "Payment Confirmed"
        IN_PRODUCTION     = "in_production",     "In Production"
        QUALITY_CHECK     = "quality_check",     "Quality Check"
        SHIPPING          = "shipping",          "Shipped"
        OUT_FOR_DELIVERY  = "out_for_delivery",  "Out for Delivery"
        DELIVERED         = "delivered",         "Delivered"
        CANCELLED         = "cancelled",         "Cancelled"
        REFUND_REQUESTED  = "refund_requested",  "Refund Requested"
        REFUNDED          = "refunded",          "Refunded"

    # Valid transitions — enforced in service layer
    VALID_TRANSITIONS = {
        Status.RECEIVED:          [Status.PRICED, Status.CANCELLED],
        Status.PRICED:            [Status.PAYMENT_PENDING, Status.CANCELLED],
        Status.PAYMENT_PENDING:   [Status.PAYMENT_CONFIRMED, Status.CANCELLED],
        Status.PAYMENT_CONFIRMED: [Status.IN_PRODUCTION],
        Status.IN_PRODUCTION:     [Status.QUALITY_CHECK],
        Status.QUALITY_CHECK:     [Status.SHIPPING, Status.IN_PRODUCTION],  # can send back
        Status.SHIPPING:          [Status.OUT_FOR_DELIVERY],
        Status.OUT_FOR_DELIVERY:  [Status.DELIVERED],
        Status.DELIVERED:         [Status.REFUND_REQUESTED],
        Status.REFUND_REQUESTED:  [Status.REFUNDED, Status.DELIVERED],
        Status.CANCELLED:         [],
        Status.REFUNDED:          [],
    }

    id               = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user             = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="orders")
    foot_model       = models.ForeignKey("models3d.FootModel", on_delete=models.PROTECT, related_name="orders")
    customization    = models.ForeignKey("models3d.Customization", on_delete=models.SET_NULL, null=True, blank=True)
    shipping_address = models.ForeignKey("users.Address", on_delete=models.PROTECT, null=True, blank=True)
    status           = models.CharField(max_length=25, choices=Status.choices, default=Status.RECEIVED)
    price            = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    currency         = models.CharField(max_length=3, default="USD")
    notes            = models.TextField(blank=True)    # user notes for manufacturer
    tracking_number  = models.CharField(max_length=100, blank=True)
    tracking_url     = models.URLField(blank=True)
    created_at       = models.DateTimeField(default=timezone.now)
    updated_at       = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "orders"
        indexes  = [
            models.Index(fields=["user", "status"]),
            models.Index(fields=["created_at"]),
        ]

    def __str__(self):
        return f"Order {self.id} — {self.user} — {self.status}"

    def can_transition_to(self, new_status: str) -> bool:
        return new_status in self.VALID_TRANSITIONS.get(self.status, [])

    def transition_to(self, new_status: str, updated_by, note: str = ""):
        if not self.can_transition_to(new_status):
            from utils.exceptions import InvalidStatusTransition
            raise InvalidStatusTransition(
                f"Cannot transition from {self.status} to {new_status}"
            )
        old_status  = self.status
        self.status = new_status
        self.save(update_fields=["status", "updated_at"])

        # Record in history
        OrderStatusLog.objects.create(
            order=self,
            from_status=old_status,
            to_status=new_status,
            updated_by=updated_by,
            note=note,
        )
        return self


class OrderStatusLog(models.Model):
    id          = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    order       = models.ForeignKey(Order, on_delete=models.CASCADE, related_name="status_logs")
    from_status = models.CharField(max_length=25)
    to_status   = models.CharField(max_length=25)
    updated_by  = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True)
    note        = models.TextField(blank=True)
    created_at  = models.DateTimeField(default=timezone.now)

    class Meta:
        db_table = "order_status_logs"
        ordering = ["created_at"]

    def __str__(self):
        return f"Order {self.order_id}: {self.from_status} → {self.to_status}"