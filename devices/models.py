import secrets

from django.db import models


class RemoteMachine(models.Model):
    """A Raspberry Pi or other remote device registered with this server."""

    name = models.CharField(max_length=200)
    device_id = models.SlugField(
        max_length=80,
        unique=True,
        help_text="Stable id used in MQTT topics and API paths (e.g. greenhouse-1).",
    )
    description = models.TextField(blank=True)
    is_active = models.BooleanField(default=True)
    api_key = models.CharField(
        max_length=64,
        editable=False,
        help_text="Secret used for HTTP device APIs (sent once at creation).",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    last_seen_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["name"]

    def __str__(self) -> str:
        return f"{self.name} ({self.device_id})"

    def save(self, *args, **kwargs) -> None:
        if not self.api_key:
            self.api_key = secrets.token_urlsafe(32)
        super().save(*args, **kwargs)

    def rotate_api_key(self) -> None:
        self.api_key = secrets.token_urlsafe(32)
        self.save(update_fields=["api_key"])


class DeviceMessage(models.Model):
    """Messages between the server and a remote machine (MQTT and/or HTTP)."""

    DIRECTION_IN = "in"
    DIRECTION_OUT = "out"

    DELIVERY_MQTT = "mqtt"
    DELIVERY_HTTP = "http"
    DELIVERY_BOTH = "both"

    machine = models.ForeignKey(
        RemoteMachine,
        on_delete=models.CASCADE,
        related_name="messages",
    )
    direction = models.CharField(max_length=3)
    payload = models.TextField(help_text="JSON or plain text body.")
    delivery_mode = models.CharField(
        max_length=8,
        default=DELIVERY_BOTH,
        help_text="out: mqtt/http/both — how the server tries to deliver to the device.",
    )
    sent_via_mqtt_at = models.DateTimeField(null=True, blank=True)
    fetched_via_http_at = models.DateTimeField(null=True, blank=True)
    topic = models.CharField(max_length=500, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return f"{self.direction} {self.machine.device_id} @ {self.created_at}"
