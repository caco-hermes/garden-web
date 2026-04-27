from django.contrib import admin

from devices.models import DeviceMessage, RemoteMachine


@admin.register(RemoteMachine)
class RemoteMachineAdmin(admin.ModelAdmin):
    list_display = ("name", "device_id", "is_active", "last_seen_at", "created_at")
    list_filter = ("is_active",)
    search_fields = ("name", "device_id")
    readonly_fields = ("api_key", "created_at")
    fields = ("name", "device_id", "description", "is_active", "api_key", "created_at", "last_seen_at")

    actions = ["rotate_api_keys"]

    @admin.action(description="Rotate API keys for selected machines")
    def rotate_api_keys(self, request, queryset):
        for m in queryset:
            m.rotate_api_key()
        self.message_user(request, f"Rotated keys for {queryset.count()} machine(s).")


@admin.register(DeviceMessage)
class DeviceMessageAdmin(admin.ModelAdmin):
    list_display = ("id", "machine", "direction", "delivery_mode", "created_at", "sent_via_mqtt_at", "fetched_via_http_at")
    list_filter = ("direction", "delivery_mode")
    search_fields = ("machine__device_id", "payload", "topic")
    readonly_fields = ("created_at",)

    def has_add_permission(self, request):
        return False
