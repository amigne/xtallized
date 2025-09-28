from django.contrib import admin

from .models import BackupSnapshot


@admin.register(BackupSnapshot)
class BackupSnapshotAdmin(admin.ModelAdmin):
    list_display = ("device", "created_at", "is_change")
    list_filter = ("device__tenant", "device__vendor", "is_change")
    search_fields = ("device__name", "device__mgmt_ip", "config_hash")
    readonly_fields = ("config_hash", "created_at")
