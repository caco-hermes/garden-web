from __future__ import annotations

import json

from django import forms
from django.http import HttpRequest, HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_http_methods

from devices.models import DeviceMessage, RemoteMachine
from devices.mqtt_publish import mark_mqtt_sent, publish_down, topic_down


class RemoteMachineForm(forms.ModelForm):
    class Meta:
        model = RemoteMachine
        fields = ["name", "device_id", "description", "is_active"]


class SendMessageForm(forms.Form):
    payload = forms.CharField(
        widget=forms.Textarea(attrs={"rows": 4}),
        help_text="JSON object or plain text sent to the device.",
    )
    delivery_mode = forms.ChoiceField(
        choices=[
            (DeviceMessage.DELIVERY_BOTH, "MQTT and HTTP queue"),
            (DeviceMessage.DELIVERY_MQTT, "MQTT only"),
            (DeviceMessage.DELIVERY_HTTP, "HTTP poll queue only"),
        ],
        initial=DeviceMessage.DELIVERY_BOTH,
    )


@require_http_methods(["GET", "POST"])
def dashboard(request: HttpRequest) -> HttpResponse:
    machines = RemoteMachine.objects.all()
    form = RemoteMachineForm(request.POST or None)
    if request.method == "POST" and "create_machine" in request.POST:
        if form.is_valid():
            machine = form.save()
            return redirect("machine_detail", device_id=machine.device_id)
    recent = DeviceMessage.objects.select_related("machine")[:50]
    return render(
        request,
        "devices/dashboard.html",
        {
            "machines": machines,
            "machine_form": form,
            "recent_messages": recent,
        },
    )


@require_http_methods(["GET", "POST"])
def machine_detail(request: HttpRequest, device_id: str) -> HttpResponse:
    machine = get_object_or_404(RemoteMachine, device_id=device_id)
    messages_qs = machine.messages.all()[:100]
    send_form = SendMessageForm(request.POST or None)
    if request.method == "POST" and "send_message" in request.POST:
        if send_form.is_valid():
            raw = send_form.cleaned_data["payload"].strip()
            mode = send_form.cleaned_data["delivery_mode"]
            try:
                parsed = json.loads(raw)
                stored = json.dumps(parsed)
            except json.JSONDecodeError:
                stored = raw

            dm = DeviceMessage.objects.create(
                machine=machine,
                direction=DeviceMessage.DIRECTION_OUT,
                payload=stored,
                delivery_mode=mode,
                topic=topic_down(machine.device_id),
            )

            if mode in (DeviceMessage.DELIVERY_MQTT, DeviceMessage.DELIVERY_BOTH):
                if publish_down(machine.device_id, stored):
                    mark_mqtt_sent(dm.pk)

            return redirect("machine_detail", device_id=device_id)

    return render(
        request,
        "devices/machine_detail.html",
        {
            "machine": machine,
            "messages": messages_qs,
            "send_form": send_form,
        },
    )
