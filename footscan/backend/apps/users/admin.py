from django.contrib import admin
from .models import Profile, Address, ConsentRecord


@admin.register(Profile)
class ProfileAdmin(admin.ModelAdmin):
    list_display  = ["user", "first_name", "last_name", "phone", "updated_at"]
    search_fields = ["user__email", "first_name", "last_name"]
    raw_id_fields = ["user"]


@admin.register(Address)
class AddressAdmin(admin.ModelAdmin):
    list_display  = ["user", "label", "city", "country", "is_default"]
    list_filter   = ["country", "is_default"]
    search_fields = ["user__email", "city", "postcode"]


@admin.register(ConsentRecord)
class ConsentRecordAdmin(admin.ModelAdmin):
    list_display  = ["user", "consent_type", "is_granted", "granted_at", "revoked_at"]
    list_filter   = ["consent_type", "is_granted"]
    search_fields = ["user__email"]
    readonly_fields = [f.name for f in ConsentRecord._meta.fields]

    def has_delete_permission(self, request, obj=None):
        return False   # Consent records must never be deleted (GDPR)