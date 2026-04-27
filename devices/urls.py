from django.urls import path

from devices import api_views, views

urlpatterns = [
    path("", views.dashboard, name="dashboard"),
    path("devices/<slug:device_id>/", views.machine_detail, name="machine_detail"),
    path(
        "api/devices/<slug:device_id>/poll/",
        api_views.device_poll,
        name="api_device_poll",
    ),
    path(
        "api/devices/<slug:device_id>/ingest/",
        api_views.device_ingest,
        name="api_device_ingest",
    ),
    path(
        "api/devices/<slug:device_id>/ping/",
        api_views.device_ping,
        name="api_device_ping",
    ),
]
