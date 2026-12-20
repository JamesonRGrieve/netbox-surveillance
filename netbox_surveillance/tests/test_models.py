# SPDX-License-Identifier: AGPL-3.0-or-later
"""Model validation against a real test database (no mocks)."""

from __future__ import annotations

from importlib import import_module
from typing import Any

from dcim.models import Device, DeviceRole, DeviceType, Manufacturer, Site
from django.core.exceptions import ValidationError
from django.db import IntegrityError, models, transaction
from django.test import TestCase
from netbox_services.orm import manager
from netbox_telephony.models import Extension
from virtualization.models import Cluster, ClusterType, VirtualMachine

from netbox_surveillance.choices import (
    RecordingModeChoices,
    StreamRoleChoices,
    TriggerActionChoices,
    TriggerInputChoices,
)
from netbox_surveillance.models import (
    Camera,
    DoorRelay,
    DoorTrigger,
    DoorTriggerWindow,
    MotionDetection,
    Notification,
    RecordingSchedule,
    SipEndpoint,
    Stream,
    validate_openbao_ref,
    validate_week_table,
)


def make_pbx(name: str) -> Any:
    ctype, _ = manager(ClusterType).get_or_create(name="PVE", slug="pve")
    cluster, _ = manager(Cluster).get_or_create(name="core", type=ctype)
    return manager(VirtualMachine).create(name=name, cluster=cluster)


def make_device(name: str) -> Device:
    site = manager(Site).get_or_create(name="Shop", slug="shop")[0]
    mfr = manager(Manufacturer).get_or_create(name="Generic", slug="generic")[0]
    dt = manager(DeviceType).get_or_create(manufacturer=mfr, model="Cam", slug="cam")[0]
    role = manager(DeviceRole).get_or_create(name="IP Camera", slug="ip-camera")[0]
    return manager(Device).create(name=name, site=site, device_type=dt, role=role)


class ValidatorTest(TestCase):
    def test_openbao_ref(self) -> None:
        validate_openbao_ref("")
        validate_openbao_ref("prod/zephyrex/infra/shop/shop-doorbird/keypad")
        for bad in ("hunter2", "https://bao/x", "user@host/x"):
            with self.assertRaises(ValidationError):
                validate_openbao_ref(bad)

    def test_week_table(self) -> None:
        validate_week_table("")
        validate_week_table("1" * 168)
        for bad in ("1" * 167, "2" * 168, "1" * 169):
            with self.assertRaises(ValidationError):
                validate_week_table(bad)


class CameraTest(TestCase):
    nvr: Device

    def setUp(self) -> None:
        self.nvr = make_device("nvr")

    def test_channel_needs_recorder(self) -> None:
        cam = Camera(name="garage", device=self.nvr, channel=3)
        with self.assertRaises(ValidationError):
            cam.full_clean()
        cam.recorder = self.nvr
        cam.full_clean()

    def test_one_camera_per_recorder_channel(self) -> None:
        manager(Camera).create(name="a", device=self.nvr, recorder=self.nvr, channel=0)
        with self.assertRaises(IntegrityError), transaction.atomic():
            manager(Camera).create(name="b", device=self.nvr, recorder=self.nvr, channel=0)

    def test_stream_role_unique_and_cascade(self) -> None:
        cam = manager(Camera).create(name="a", device=self.nvr)
        stream = manager(Stream).create(camera=cam, role=StreamRoleChoices.MAIN, frigate_record=True)
        with self.assertRaises(IntegrityError), transaction.atomic():
            manager(Stream).create(camera=cam, role=StreamRoleChoices.MAIN)
        schedule = manager(RecordingSchedule).create(camera=cam, mode=RecordingModeChoices.MOTION, week_table="1" * 168)
        motion = manager(MotionDetection).create(camera=cam)
        self.assertEqual(stream.get_role_color(), "blue")
        self.assertEqual(schedule.get_mode_color(), "blue")
        self.assertEqual(str(motion), "a motion")
        self.assertIn("/plugins/", cam.get_absolute_url())
        cam.delete()
        self.assertFalse(manager(Stream).exists())
        self.assertFalse(manager(RecordingSchedule).exists())


class NotificationTest(TestCase):
    def test_no_credentials_in_target_and_camera_on_device(self) -> None:
        dev, other = make_device("nvr"), make_device("other")
        n = Notification(device=dev, name="ha", kind="http", target="https://user:pw@ha.local/hook")
        with self.assertRaises(ValidationError):
            n.full_clean()
        n.target = "https://ha.local/hook"
        n.full_clean()
        self.assertEqual(str(n), "nvr http ha")
        n.camera = manager(Camera).create(name="elsewhere", device=other)
        with self.assertRaises(ValidationError):
            n.full_clean()


class DoorStationTest(TestCase):
    door: Device
    relay: DoorRelay

    def setUp(self) -> None:
        self.door = make_device("shop-doorbird")
        self.relay = manager(DoorRelay).create(device=self.door, number=1, name="shop door")

    def test_keypad_needs_ref_and_doorbell_has_none(self) -> None:
        t = DoorTrigger(
            device=self.door,
            input=TriggerInputChoices.KEYPAD,
            input_label="family",
            action=TriggerActionChoices.RELAY,
            relay=self.relay,
        )
        with self.assertRaises(ValidationError):
            t.full_clean()
        t.input_ref = "prod/zephyrex/infra/shop/shop-doorbird/keypad"
        t.full_clean()
        bell = DoorTrigger(
            device=self.door,
            input=TriggerInputChoices.DOORBELL,
            input_label="1",
            input_ref="prod/x/y",
            action=TriggerActionChoices.NOTIFY,
        )
        with self.assertRaises(ValidationError):
            bell.full_clean()

    def test_action_target_matches(self) -> None:
        t = DoorTrigger(
            device=self.door, input=TriggerInputChoices.DOORBELL, input_label="1", action=TriggerActionChoices.RELAY
        )
        with self.assertRaises(ValidationError):
            t.full_clean()
        other_relay = manager(DoorRelay).create(device=make_device("other"), number=1)
        t.relay = other_relay
        with self.assertRaises(ValidationError):
            t.full_clean()
        t.relay = self.relay
        t.full_clean()
        http = DoorTrigger(
            device=self.door, input=TriggerInputChoices.MOTION, input_label="", action=TriggerActionChoices.HTTP
        )
        with self.assertRaises(ValidationError):
            http.full_clean()

    def test_window_half_hour_and_order(self) -> None:
        t = manager(DoorTrigger).create(
            device=self.door,
            input=TriggerInputChoices.DOORBELL,
            input_label="1",
            action=TriggerActionChoices.RELAY,
            relay=self.relay,
        )
        week: Any = DoorTriggerWindow(trigger=t, start_second=0, end_second=604799)
        week.full_clean()
        self.assertEqual(str(week), f"{t} 0-604799")
        for start, end in ((900, 2000), (3600, 1800), (0, 604800)):
            with self.assertRaises(ValidationError):
                DoorTriggerWindow(trigger=t, start_second=start, end_second=end).full_clean()

    def test_sip_registration_needs_an_extension(self) -> None:
        """N7: a station registers as a telephony Extension, which owns the SIP user and password ref."""
        s: Any = SipEndpoint(device=self.door, register_url="pbx.example.com")
        with self.assertRaises(ValidationError):
            s.full_clean()
        pbx = make_pbx("pbx-sip")
        s.extension = manager(Extension).create(pbx=pbx, number="101", name="Door", secret_ref="prod/example/door/sip")
        s.full_clean()
        s.save()
        self.assertEqual(str(s), "shop-doorbird SIP")
        self.assertEqual(manager(Extension).get(number="101").sip_endpoint, s)
        with self.assertRaises(models.ProtectedError):
            s.extension.delete()
        s.mic_volume = 0
        with self.assertRaises(ValidationError):
            s.full_clean()


class FilterSetSearchTest(TestCase):
    """Every filterset's free-text ``q`` search runs against the database (each model's search fields exist)."""

    def test_every_filterset_searches(self) -> None:
        module: Any = import_module("netbox_surveillance.filtersets")
        found = 0
        for name in dir(module):
            filterset: Any = getattr(module, name)
            if name.endswith("FilterSet") and getattr(filterset, "__module__", "") == module.__name__:
                queryset = manager(filterset.Meta.model).all()
                self.assertEqual(filterset({"q": "no-such-name"}, queryset).qs.count(), 0)
                found += 1
        self.assertEqual(found, 9)
