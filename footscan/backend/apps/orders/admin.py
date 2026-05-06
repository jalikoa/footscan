from django.contrib import admin
from .models import Order, OrderStatusLog


class OrderStatusLogInline(admin.TabularInline):
    model       = OrderStatusLog
    extra       = 0
    readonly_fields = [f.name for f in OrderStatusLog._meta.fields]
    can_delete  = False


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display  = ["id", "user", "status", "price", "currency", "created_at"]
    list_filter   = ["status", "currency"]
    search_fields = ["user__email", "tracking_number"]
    inlines       = [OrderStatusLogInline]
    readonly_fields = ["created_at", "updated_at"]