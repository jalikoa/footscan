from django.contrib import admin
from .models import FootModel, Customization


@admin.register(FootModel)
class FootModelAdmin(admin.ModelAdmin):
    list_display  = ["id", "user", "base_stl_template", "is_valid_for_manufacturing", "created_at"]
    list_filter   = ["is_valid_for_manufacturing", "base_stl_template"]
    search_fields = ["user__email"]
    readonly_fields = [f.name for f in FootModel._meta.fields]


@admin.register(Customization)
class CustomizationAdmin(admin.ModelAdmin):
    list_display  = ["name", "user", "foot_model", "is_active", "created_at"]
    list_filter   = ["is_active"]
    search_fields = ["user__email", "name"]