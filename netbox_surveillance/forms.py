# SPDX-License-Identifier: AGPL-3.0-or-later
from __future__ import annotations

from typing import TYPE_CHECKING, Any

from dcim.models import Device
from netbox.forms import NetBoxModelFilterSetForm, NetBoxModelForm
from utilities.forms.fields import DynamicModelChoiceField, TagFilterField
from utilities.forms.widgets import DateTimePicker

from .models import (
    Camera,
    DoorRelay,
    DoorTrigger,
    DoorTriggerWindow,
    MotionDetection,
    Notification,
    RecordingSchedule,
    SipEndpoint,
    Stream,
)

if TYPE_CHECKING:
    from collections.abc import Callable

    from django.db.models import Model, QuerySet

# Edit-form fields per model, and the FK fields that get a dynamic (API-backed) chooser.
FORM_FIELDS: dict[type[Model], list[str]] = {
    Camera: ["name", "device", "recorder", "channel", "description", "tags"],
    Stream: [
        "camera",
        "role",
        "codec",
        "width",
        "height",
        "fps",
        "bitrate_kbps",
        "gop",
        "rtsp_path",
        "frigate_record",
        "frigate_detect",
        "tags",
    ],
    RecordingSchedule: ["camera", "mode", "week_table", "tags"],
    MotionDetection: ["camera", "enabled", "sensitivity", "week_table", "tags"],
    Notification: ["device", "camera", "name", "kind", "target", "enabled", "week_table", "secret_ref", "tags"],
    DoorRelay: ["device", "number", "name", "passcode_ref", "tags"],
    DoorTrigger: [
        "device",
        "input",
        "input_label",
        "input_ref",
        "action",
        "relay",
        "notification",
        "enabled",
        "valid_until",
        "tags",
    ],
    DoorTriggerWindow: ["trigger", "start_second", "end_second", "tags"],
    SipEndpoint: [
        "device",
        "enabled",
        "register_url",
        "extension",
        "incoming_call_enable",
        "incoming_call_user",
        "dtmf",
        "anc",
        "mic_volume",
        "spk_volume",
        "ring_time_limit",
        "call_time_limit",
        "tags",
    ],
}
_FK_QUERYSETS: dict[str, Callable[[], QuerySet[Any]]] = {
    "device": Device.objects.all,
    "recorder": Device.objects.all,
    "camera": Camera.objects.all,
    "relay": DoorRelay.objects.all,
    "notification": Notification.objects.all,
    "trigger": DoorTrigger.objects.all,
}
_OPTIONAL_FKS = {"recorder", "relay", "notification"}
# Date-time fields get NetBox's own picker.
_WIDGETS: dict[str, Callable[[], Any]] = {"valid_until": DateTimePicker}


def _model_form(model: type[Model]):
    attrs: dict[str, Any] = {
        fk: DynamicModelChoiceField(
            queryset=_FK_QUERYSETS[fk](),
            required=not (fk in _OPTIONAL_FKS or (model is Notification and fk == "camera")),
        )
        for fk in FORM_FIELDS[model]
        if fk in _FK_QUERYSETS
    }
    widgets = {f: _WIDGETS[f]() for f in FORM_FIELDS[model] if f in _WIDGETS}
    attrs["Meta"] = type("Meta", (), {"model": model, "fields": FORM_FIELDS[model], "widgets": widgets})
    return type(f"{model.__name__}Form", (NetBoxModelForm,), attrs)


def _filter_form(model: type[Model]):
    return type(
        f"{model.__name__}FilterForm", (NetBoxModelFilterSetForm,), {"model": model, "tag": TagFilterField(model)}
    )


MODEL_FORMS = {m: _model_form(m) for m in FORM_FIELDS}
FILTER_FORMS = {m: _filter_form(m) for m in FORM_FIELDS}
