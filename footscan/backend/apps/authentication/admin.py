from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from .models import User, OTPCode, AuditLog


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    list_display  = ["email", "role", "is_active", "is_restricted", "email_verified", "created_at"]
    list_filter   = ["role", "is_active", "is_restricted", "email_verified"]
    search_fields = ["email"]
    ordering      = ["-created_at"]
    fieldsets     = (
        (None, {"fields": ("email", "password")}),
        ("Role & Status", {"fields": ("role", "is_active", "is_restricted", "email_verified")}),
        ("Permissions", {"fields": ("is_staff", "is_superuser", "groups", "user_permissions")}),
        ("Metadata", {"fields": ("last_login", "last_login_ip", "created_at")}),
    )
    add_fieldsets = (
        (None, {"classes": ("wide",), "fields": ("email", "password1", "password2", "role")}),
    )
    readonly_fields = ["created_at", "last_login", "last_login_ip"]


@admin.register(OTPCode)
class OTPCodeAdmin(admin.ModelAdmin):
    list_display  = ["user", "purpose", "is_used", "expires_at", "created_at"]
    list_filter   = ["purpose", "is_used"]
    search_fields = ["user__email"]
    readonly_fields = ["created_at", "used_at"]


@admin.register(AuditLog)
class AuditLogAdmin(admin.ModelAdmin):
    list_display  = ["action", "user", "ip_address", "success", "created_at"]
    list_filter   = ["action", "success"]
    search_fields = ["user__email", "ip_address"]
    readonly_fields = [f.name for f in AuditLog._meta.fields]

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False