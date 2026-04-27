"""Device HTTP API: polling and inbound posts (for NAT-friendly access)."""

from __future__ import annotations

import json
from datetime import datetime, timezone

from django.http import HttpRequest, JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods

from devices.auth import machine_from_request
from devices.models import DeviceMessage, RemoteMachine


@csrf_exempt
@require_http_methods(["POST"])
def device_ingest(request: HttpRequest, device_id: str) -> JsonResponse:
    """Receive telemetry or events from a device over HTTP."""
    machine = machine_from_request(request, device_id)
    if machine is None:
        return JsonResponse({"error": "unauthorized"}, status=401)

    try:
        body = request.body.decode("utf-8") or "{}"
    except UnicodeDecodeError:
        return JsonResponse({"error": "invalid encoding"}, status=400)

    try:
        json.loads(body)
    except json.JSONDecodeError:
        pass

    DeviceMessage.objects.create(
        machine=machine,
        direction=DeviceMessage.DIRECTION_IN,
        payload=body,
        topic="http",
    )
    RemoteMachine.objects.filter(pk=machine.pk).update(
        last_seen_at=datetime.now(timezone.utc),
    )
    return JsonResponse({"status": "ok"})


@csrf_exempt
@require_http_methods(["GET"])
def device_poll(request: HttpRequest, device_id: str) -> JsonResponse:
    """Return pending outbound messages for HTTP-based devices (polling)."""
    machine = machine_from_request(request, device_id)
    if machine is None:
        return JsonResponse({"error": "unauthorized"}, status=401)

    pending = list(
        machine.messages.filter(
            direction=DeviceMessage.DIRECTION_OUT,
            fetched_via_http_at__isnull=True,
            delivery_mode__in=[DeviceMessage.DELIVERY_HTTP, DeviceMessage.DELIVERY_BOTH],
        ).order_by("created_at")[:20],
    )
    now = datetime.now(timezone.utc)
    ids = [m.id for m in pending]
    if ids:
        machine.messages.filter(pk__in=ids).update(fetched_via_http_at=now)

    items = [
        {
            "id": m.id,
            "payload": m.payload,
            "created_at": m.created_at.isoformat(),
            "delivery_mode": m.delivery_mode,
        }
        for m in pending
    ]
    return JsonResponse({"messages": items})


@csrf_exempt
@require_http_methods(["GET"])
def device_ping(request: HttpRequest, device_id: str) -> JsonResponse:
    """Lightweight heartbeat so the server can record last_seen_at."""
    machine = machine_from_request(request, device_id)
    if machine is None:
        return JsonResponse({"error": "unauthorized"}, status=401)

    RemoteMachine.objects.filter(pk=machine.pk).update(
        last_seen_at=datetime.now(timezone.utc),
    )
    return JsonResponse({"status": "ok"})
