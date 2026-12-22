# SPDX-License-Identifier: AGPL-3.0-or-later
"""REST CRUD against a real DB and the real API client (no mocks)."""

from __future__ import annotations

import unittest
from datetime import UTC, datetime
from typing import TYPE_CHECKING, Any, ClassVar

from utilities.testing import APIViewTestCases

from netbox_surveillance.choices import RecordingModeChoices, StreamRoleChoices, TriggerActionChoices
from netbox_surveillance.models import Camera, DoorRelay, DoorTrigger, RecordingSchedule, Stream

from .test_models import make_device

if TYPE_CHECKING:
    from django.db.models import Model


class _CRUD(
    APIViewTestCases.GetObjectViewTestCase,
    APIViewTestCases.ListObjectsViewTestCase,
    APIViewTestCases.CreateObjectViewTestCase,
    APIViewTestCases.UpdateObjectViewTestCase,
    APIViewTestCases.DeleteObjectViewTestCase,
):
    # Plugin API views register under the `plugins-api:<app_label>-api` namespace; without this
    # override the test base reverses `<app_label>-api:…` (no `plugins-api` prefix) and every test
    # fails with NoReverseMatch. See utilities/testing/api.py.
    view_namespace: ClassVar[str] = "plugins-api:netbox_surveillance"

    @classmethod
    def setUpClass(cls) -> None:
        if cls is _CRUD:
            raise unittest.SkipTest("abstract API test base")
        super().setUpClass()


class CameraAPITest(_CRUD):
    model: type[Model] = Camera
    brief_fields: ClassVar[Any] = ["device", "display", "id", "name", "url"]
    bulk_update_data: ClassVar[Any] = {"description": "updated"}
    create_data: ClassVar[list[dict[str, Any]]]

    @classmethod
    def setUpTestData(cls) -> None:
        nvr = make_device("nvr")
        for i in range(3):
            Camera.objects.create(name=f"cam{i}", device=nvr, recorder=nvr, channel=i)
        cls.create_data = [
            {"name": f"new{i}", "device": nvr.pk, "recorder": nvr.pk, "channel": 10 + i} for i in range(3)
        ]


class StreamAPITest(_CRUD):
    model: type[Model] = Stream
    brief_fields: ClassVar[Any] = ["camera", "display", "id", "role", "url"]
    bulk_update_data: ClassVar[Any] = {"fps": 15}
    create_data: ClassVar[list[dict[str, Any]]]

    @classmethod
    def setUpTestData(cls) -> None:
        dev = make_device("cam")
        cams = [Camera.objects.create(name=f"c{i}", device=dev) for i in range(6)]
        for c in cams[:3]:
            Stream.objects.create(camera=c, role=StreamRoleChoices.MAIN)
        cls.create_data = [{"camera": c.pk, "role": StreamRoleChoices.SUB, "frigate_detect": True} for c in cams[3:]]


class RecordingScheduleAPITest(_CRUD):
    model: type[Model] = RecordingSchedule
    brief_fields: ClassVar[Any] = ["camera", "display", "id", "mode", "url"]
    bulk_update_data: ClassVar[Any] = {"mode": RecordingModeChoices.OFF}
    create_data: ClassVar[list[dict[str, Any]]]

    @classmethod
    def setUpTestData(cls) -> None:
        dev = make_device("cam")
        cams = [Camera.objects.create(name=f"c{i}", device=dev) for i in range(6)]
        for c in cams[:3]:
            RecordingSchedule.objects.create(camera=c, mode=RecordingModeChoices.CONTINUOUS)
        cls.create_data = [
            {"camera": c.pk, "mode": RecordingModeChoices.MOTION, "week_table": "1" * 168} for c in cams[3:]
        ]


class DoorRelayAPITest(_CRUD):
    model: type[Model] = DoorRelay
    brief_fields: ClassVar[Any] = ["device", "display", "id", "number", "url"]
    bulk_update_data: ClassVar[Any] = {"name": "door"}
    create_data: ClassVar[list[dict[str, Any]]]

    @classmethod
    def setUpTestData(cls) -> None:
        dev = make_device("door")
        for n in (1, 2, 3):
            DoorRelay.objects.create(device=dev, number=n)
        cls.create_data = [
            {"device": dev.pk, "number": n, "passcode_ref": "prod/zephyrex/infra/shop/door/keypad"} for n in (4, 5, 6)
        ]


class DoorTriggerAPITest(_CRUD):
    model: type[Model] = DoorTrigger
    brief_fields: ClassVar[Any] = ["device", "display", "id", "input", "url"]
    bulk_update_data: ClassVar[Any] = {"enabled": False}
    create_data: ClassVar[list[dict[str, Any]]]

    @classmethod
    def setUpTestData(cls) -> None:
        dev = make_device("door")
        relay = DoorRelay.objects.create(device=dev, number=1)
        for i in range(3):
            DoorTrigger.objects.create(
                device=dev, input="doorbell", input_label=str(i), action=TriggerActionChoices.RELAY, relay=relay
            )
        cls.create_data = [
            {
                "device": dev.pk,
                "input": "keypad",
                "input_label": f"code{i}",
                "input_ref": "prod/zephyrex/infra/shop/door/keypad",
                "action": "relay",
                "relay": relay.pk,
                # a contractor's code that stops at the end of their job
                "valid_until": datetime(2027, 1, 31, 17, 0, tzinfo=UTC) if i == 0 else None,
            }
            for i in range(3)
        ]
