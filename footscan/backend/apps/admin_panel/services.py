from apps.authentication.models import User
from apps.orders.models import Order
from apps.scans.models import Scan


class AdminService:

    @staticmethod
    def get_dashboard_stats() -> dict:
        from django.db.models import Sum
        from apps.users.models import ConsentRecord

        return {
            "total_users":     User.objects.count(),
            "active_users":    User.objects.filter(is_active=True).count(),
            "total_scans":     Scan.objects.count(),
            "total_orders":    Order.objects.count(),
            "pending_orders":  Order.objects.filter(
                status__in=[Order.Status.RECEIVED, Order.Status.PRICED]
            ).count(),
            "revenue_total": Order.objects.filter(
                status__in=[
                    Order.Status.PAYMENT_CONFIRMED, Order.Status.IN_PRODUCTION,
                    Order.Status.DELIVERED,
                ]
            ).aggregate(t=Sum("price"))["t"] or 0,
            "ml_consent_users": ConsentRecord.objects.filter(
                consent_type="ml_training", is_granted=True
            ).values("user").distinct().count(),
        }