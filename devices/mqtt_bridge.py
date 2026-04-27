"""Long-running MQTT subscriber: persists inbound device traffic into the database."""

from __future__ import annotations

import logging
import signal
import sys
from datetime import datetime, timezone

import django

logger = logging.getLogger(__name__)


def _on_message(client, userdata, msg):  # noqa: ARG001
    from devices.models import DeviceMessage, RemoteMachine

    parts = msg.topic.split("/")
    device_id = None
    if len(parts) >= 3 and parts[0] == "garden":
        device_id = parts[1]

    if not device_id:
        logger.warning("Could not resolve device_id from topic %s", msg.topic)
        return

    try:
        payload_text = msg.payload.decode("utf-8")
    except UnicodeDecodeError:
        payload_text = msg.payload.hex()

    try:
        machine = RemoteMachine.objects.get(device_id=device_id)
    except RemoteMachine.DoesNotExist:
        logger.info("Ignoring MQTT for unknown device_id=%s", device_id)
        return

    RemoteMachine.objects.filter(pk=machine.pk).update(
        last_seen_at=datetime.now(timezone.utc),
    )
    DeviceMessage.objects.create(
        machine=machine,
        direction=DeviceMessage.DIRECTION_IN,
        payload=payload_text,
        topic=msg.topic,
    )


def _on_connect(client, userdata, flags, reason_code, properties):  # noqa: ARG001
    from django.conf import settings

    try:
        ok = not getattr(reason_code, "is_failure", False)
    except Exception:
        ok = int(reason_code) == 0
    if not ok:
        logger.error("MQTT connect failed: %s", reason_code)
        return
    pattern = settings.MQTT_SUBSCRIBE_PATTERN
    client.subscribe(pattern, qos=settings.MQTT_PUBLISH_QOS)
    logger.info("Subscribed to %s", pattern)


def run_bridge() -> None:
    """Entry point for management command (blocking)."""
    logging.basicConfig(level=logging.INFO, format="[%(asctime)s] %(levelname)s %(message)s")

    import paho.mqtt.client as mqtt

    from django.conf import settings

    django.setup()

    client = mqtt.Client(
        mqtt.CallbackAPIVersion.VERSION2,
        client_id=settings.MQTT_BRIDGE_CLIENT_ID,
        protocol=mqtt.MQTTv311,
    )
    client.on_connect = _on_connect
    client.on_message = _on_message

    host = settings.MQTT_BROKER_HOST
    port = settings.MQTT_BROKER_PORT
    logger.info("Connecting MQTT bridge to %s:%s", host, port)

    def _stop(*_args):
        logger.info("Shutting down MQTT bridge")
        client.disconnect()
        sys.exit(0)

    signal.signal(signal.SIGINT, _stop)
    signal.signal(signal.SIGTERM, _stop)

    client.connect(host, port, keepalive=60)
    client.loop_forever()
