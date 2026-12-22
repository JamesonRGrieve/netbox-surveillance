# SPDX-License-Identifier: AGPL-3.0-or-later
from __future__ import annotations

from typing import TYPE_CHECKING, Any

import django_filters
from dcim.models import Device
from django.db.models import Q
from django.utils.timezone import now
from netbox.filtersets import NetBoxModelFilterSet

from . import choices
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
    from django.db.models import QuerySet

# django-filter does not derive `<fk>_id` from a bare FK in Meta.fields; NetBox convention is an
# explicit `<fk>_id` filter by PK.


def _fk(field: str, queryset: QuerySet[Any], label: str) -> django_filters.ModelMultipleChoiceFilter:
    return django_filters.ModelMultipleChoiceFilter(field_name=field, queryset=queryset, label=label)


def _device(field: str = "device") -> django_filters.ModelMultipleChoiceFilter:
    return _fk(field, Device.objects.all(), f"{field} (ID)")


class CameraFilterSet(NetBoxModelFilterSet):
    device_id: django_filters.ModelMultipleChoiceFilter = _device()
    recorder_id: django_filters.ModelMultipleChoiceFilter = _device("recorder")

    class Meta:
        model = Camera
        fields: tuple[str, ...] = ("id", "name", "channel")

    def search(self, queryset: QuerySet[Any], name: str, value: str) -> QuerySet[Any]:
        return queryset.filter(Q(name__icontains=value) | Q(description__icontains=value))


class StreamFilterSet(NetBoxModelFilterSet):
    camera_id: django_filters.ModelMultipleChoiceFilter = _fk("camera", Camera.objects.all(), "Camera (ID)")
    role: django_filters.MultipleChoiceFilter = django_filters.MultipleChoiceFilter(choices=choices.StreamRoleChoices)
    codec: django_filters.MultipleChoiceFilter = django_filters.MultipleChoiceFilter(choices=choices.CodecChoices)

    class Meta:
        model = Stream
        fields: tuple[str, ...] = ("id", "frigate_record", "frigate_detect")

    def search(self, queryset: QuerySet[Any], name: str, value: str) -> QuerySet[Any]:
        return queryset.filter(Q(camera__name__icontains=value) | Q(rtsp_path__icontains=value))


class RecordingScheduleFilterSet(NetBoxModelFilterSet):
    camera_id: django_filters.ModelMultipleChoiceFilter = _fk("camera", Camera.objects.all(), "Camera (ID)")
    mode: django_filters.MultipleChoiceFilter = django_filters.MultipleChoiceFilter(
        choices=choices.RecordingModeChoices
    )

    class Meta:
        model = RecordingSchedule
        fields: tuple[str, ...] = ("id",)

    def search(self, queryset: QuerySet[Any], name: str, value: str) -> QuerySet[Any]:
        return queryset.filter(camera__name__icontains=value)


class MotionDetectionFilterSet(NetBoxModelFilterSet):
    camera_id: django_filters.ModelMultipleChoiceFilter = _fk("camera", Camera.objects.all(), "Camera (ID)")

    class Meta:
        model = MotionDetection
        fields: tuple[str, ...] = ("id", "enabled")

    def search(self, queryset: QuerySet[Any], name: str, value: str) -> QuerySet[Any]:
        return queryset.filter(camera__name__icontains=value)


class NotificationFilterSet(NetBoxModelFilterSet):
    device_id: django_filters.ModelMultipleChoiceFilter = _device()
    camera_id: django_filters.ModelMultipleChoiceFilter = _fk("camera", Camera.objects.all(), "Camera (ID)")
    kind: django_filters.MultipleChoiceFilter = django_filters.MultipleChoiceFilter(
        choices=choices.NotificationKindChoices
    )

    class Meta:
        model = Notification
        fields: tuple[str, ...] = ("id", "name", "enabled")

    def search(self, queryset: QuerySet[Any], name: str, value: str) -> QuerySet[Any]:
        return queryset.filter(Q(name__icontains=value) | Q(target__icontains=value))


class DoorRelayFilterSet(NetBoxModelFilterSet):
    device_id: django_filters.ModelMultipleChoiceFilter = _device()

    class Meta:
        model = DoorRelay
        fields: tuple[str, ...] = ("id", "number", "name")

    def search(self, queryset: QuerySet[Any], name: str, value: str) -> QuerySet[Any]:
        return queryset.filter(Q(name__icontains=value) | Q(device__name__icontains=value))


class DoorTriggerFilterSet(NetBoxModelFilterSet):
    device_id: django_filters.ModelMultipleChoiceFilter = _device()
    relay_id: django_filters.ModelMultipleChoiceFilter = _fk("relay", DoorRelay.objects.all(), "Relay (ID)")
    notification_id: django_filters.ModelMultipleChoiceFilter = _fk(
        "notification", Notification.objects.all(), "Notification (ID)"
    )
    input: django_filters.MultipleChoiceFilter = django_filters.MultipleChoiceFilter(
        choices=choices.TriggerInputChoices
    )
    action: django_filters.MultipleChoiceFilter = django_filters.MultipleChoiceFilter(
        choices=choices.TriggerActionChoices
    )
    expired: django_filters.BooleanFilter = django_filters.BooleanFilter(method="filter_expired", label="Expired")

    class Meta:
        model = DoorTrigger
        fields: tuple[str, ...] = ("id", "input_label", "enabled", "valid_until")

    def filter_expired(self, queryset: QuerySet[Any], name: str, value: bool) -> QuerySet[Any]:
        """Yes: triggers whose end has passed. No: no end, or an end still ahead (what a station should get).

        django-filter never calls a method filter with an empty value, so value is always a bool here.
        """
        ended = Q(valid_until__lte=now())
        return queryset.filter(ended) if value else queryset.exclude(ended)

    def search(self, queryset: QuerySet[Any], name: str, value: str) -> QuerySet[Any]:
        return queryset.filter(Q(input_label__icontains=value) | Q(device__name__icontains=value))


class DoorTriggerWindowFilterSet(NetBoxModelFilterSet):
    trigger_id: django_filters.ModelMultipleChoiceFilter = _fk("trigger", DoorTrigger.objects.all(), "Trigger (ID)")

    class Meta:
        model = DoorTriggerWindow
        fields: tuple[str, ...] = ("id", "start_second", "end_second")

    def search(self, queryset: QuerySet[Any], name: str, value: str) -> QuerySet[Any]:
        return queryset.filter(trigger__input_label__icontains=value)


class SipEndpointFilterSet(NetBoxModelFilterSet):
    device_id: django_filters.ModelMultipleChoiceFilter = _device()

    class Meta:
        model = SipEndpoint
        fields: tuple[str, ...] = ("id", "enabled", "extension_id")

    def search(self, queryset: QuerySet[Any], name: str, value: str) -> QuerySet[Any]:
        return queryset.filter(Q(device__name__icontains=value) | Q(register_url__icontains=value))
