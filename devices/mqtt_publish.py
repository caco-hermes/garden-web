"""One-shot MQTT publish helpers (used from Django views)."""

from __future__ import annotations

import json
import logging
from datetime import datetime, timezone
from typing import Any

from django.conf import settings

logger = logging.getLogger(__name__)


def topic_down(device_id: str) -> str:
    return settings.MQTT_TOPIC_DOWN.format(device_id=device_id)


def publish_down(device_id: str, payload: str | bytes | dict[str, Any]) -> bool:
    """Publish a server→device message on the configured MQTT topic."""
    try:
        import paho.mqtt.publish as mqtt_publish
    except ImportError as exc:  # pragma: no cover
        logger.exception("paho-mqtt missing: %s", exc)
        return False

    if isinstance(payload, dict):
        body = json.dumps(payload)
    elif isinstance(payload, bytes):
        body = payload
    else:
        body = str(payload)

    topic = topic_down(device_id)
    try:
        mqtt_publish.single(
            topic,
            payload=body,
            hostname=settings.MQTT_BROKER_HOST,
            port=settings.MQTT_BROKER_PORT,
            qos=settings.MQTT_PUBLISH_QOS,
        )
        return True
    except Exception:
        logger.exception("MQTT publish failed for topic %s", topic)
        return False


def mark_mqtt_sent(message_id: int) -> None:
    from devices.models import DeviceMessage

    DeviceMessage.objects.filter(pk=message_id).update(
        sent_via_mqtt_at=datetime.now(timezone.utc),
    )
