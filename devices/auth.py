"""HTTP authentication helpers for device-facing endpoints."""

from __future__ import annotations

from django.http import HttpRequest

from devices.models import RemoteMachine


def machine_from_request(request: HttpRequest, device_id: str) -> RemoteMachine | None:
    key = request.headers.get("X-Device-Key") or request.GET.get("key")
    if not key:
        return None
    try:
        m = RemoteMachine.objects.get(device_id=device_id, is_active=True)
    except RemoteMachine.DoesNotExist:
        return None
    if m.api_key != key:
        return None
    return m
