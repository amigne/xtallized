from django.contrib import admin

from .models import Device, Driver, Tenant, Vendor


@admin.register(Tenant)
class TenantAdmin(admin.ModelAdmin):
    prepopulated_fields = {"slug": ("name",)}
    search_fields = ("name",)


@admin.register(Vendor)
class VendorAdmin(admin.ModelAdmin):
    prepopulated_fields = {"slug": ("name",)}
    search_fields = ("name",)


@admin.register(Driver)
class DriverAdmin(admin.ModelAdmin):
    list_display = ("name", "vendor", "mode", "is_active", "updated_at")
    list_filter = ("mode", "vendor", "is_active")
    search_fields = ("name", "vendor__name")
    readonly_fields = ("created_at", "updated_at")
    fieldsets = (
        (None, {"fields": ("name", "vendor", "mode", "is_active")}),
        ("Code / DSL", {"fields": ("code",)}),
        ("Normalisation", {"fields": ("normalize_regex",)}),
        ("Meta", {"fields": ("created_at", "updated_at")}),
    )


@admin.register(Device)
class DeviceAdmin(admin.ModelAdmin):
    list_display = ("name", "tenant", "mgmt_ip", "vendor", "last_polled_at", "last_changed_at")
    list_filter = ("tenant", "vendor")
    search_fields = ("name", "mgmt_ip")
