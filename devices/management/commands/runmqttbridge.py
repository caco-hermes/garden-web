"""Subscribe to inbound MQTT topics and persist messages (run as a separate process)."""

from django.core.management.base import BaseCommand

from devices.mqtt_bridge import run_bridge


class Command(BaseCommand):
    help = "Run the MQTT subscriber bridge (connects to the broker and writes inbound messages to SQLite)."

    def handle(self, *args, **options) -> None:
        run_bridge()
