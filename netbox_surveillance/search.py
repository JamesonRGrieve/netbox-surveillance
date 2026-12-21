# SPDX-License-Identifier: AGPL-3.0-or-later
"""Global search: NetBox's search box finds these records by name first, then by their other text."""

from __future__ import annotations

from netbox.search import SearchIndex

from .models import Camera, DoorRelay, DoorTrigger, Notification, SipEndpoint


class CameraIndex(SearchIndex):
    model = Camera
    fields: tuple[tuple[str, int], ...] = (("name", 100), ("description", 500))
    display_attrs: tuple[str, ...] = ("description",)


class DoorRelayIndex(SearchIndex):
    model = DoorRelay
    fields: tuple[tuple[str, int], ...] = (("name", 100),)
    display_attrs: tuple[str, ...] = ()


class DoorTriggerIndex(SearchIndex):
    model = DoorTrigger
    fields: tuple[tuple[str, int], ...] = (("input_label", 100),)
    display_attrs: tuple[str, ...] = ()


class NotificationIndex(SearchIndex):
    model = Notification
    fields: tuple[tuple[str, int], ...] = (("name", 100),)
    display_attrs: tuple[str, ...] = ()


class SipEndpointIndex(SearchIndex):
    model = SipEndpoint
    fields: tuple[tuple[str, int], ...] = (("incoming_call_user", 150),)
    display_attrs: tuple[str, ...] = ()


indexes: tuple[type[SearchIndex], ...] = (
    CameraIndex,
    DoorRelayIndex,
    DoorTriggerIndex,
    NotificationIndex,
    SipEndpointIndex,
)
