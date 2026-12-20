# SPDX-License-Identifier: AGPL-3.0-or-later
"""UI view tests (list, add, detail, edit, delete) against real DB rows (no mocks)."""

from __future__ import annotations

from importlib import import_module
from typing import Any

from netbox_services.orm import manager
from netbox_telephony.models import Extension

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
)

_django_test: Any = import_module("django.test")
_django_urls: Any = import_module("django.urls")
_TestCase: Any = _django_test.TestCase
_reverse: Any = _django_urls.reverse


class SurveillanceViewsTest(_TestCase):
    user: Any
    objects: dict[str, Any]

    @classmethod
    def setUpTestData(cls) -> None:
        users_mod: Any = import_module("users.models")
        cls.user = users_mod.User.objects.create_superuser("surveillance-viewer", "viewer@example.com", "pass")
        helpers: Any = import_module("netbox_surveillance.tests.test_models")
        device = helpers.make_device("view-device")
        extension = manager(Extension).create(pbx=helpers.make_pbx("pbx-view"), number="101", name="Door")
        camera = manager(Camera).create(name="view-camera", device=device, recorder=device, channel=1)
        relay = manager(DoorRelay).create(device=device, number=1)
        trigger = manager(DoorTrigger).create(device=device, input="doorbell", action="relay", relay=relay)
        cls.objects = {
            "camera": camera,
            "stream": manager(Stream).create(camera=camera, role="main"),
            "recordingschedule": manager(RecordingSchedule).create(camera=camera, mode="continuous"),
            "motiondetection": manager(MotionDetection).create(camera=camera, sensitivity=50),
            "notification": manager(Notification).create(
                device=device, name="motion-email", kind="email", target="alerts@example.com"
            ),
            "doorrelay": relay,
            "doortrigger": trigger,
            "doortriggerwindow": manager(DoorTriggerWindow).create(
                trigger=trigger, start_second=28800, end_second=64800
            ),
            "sipendpoint": manager(SipEndpoint).create(
                device=device, register_url="sip.example.com", extension=extension
            ),
        }

    def test_detail_lists_the_model_fields(self) -> None:
        resp = self.client.get(self.objects["sipendpoint"].get_absolute_url())
        self.assertContains(resp, "sip.example.com")

    def test_detail_shows_names_and_choice_labels(self) -> None:
        stream = self.objects["stream"]
        resp = self.client.get(stream.get_absolute_url())
        self.assertContains(resp, "Role")
        self.assertContains(resp, f"<td>{stream.get_role_display()}</td>")
        self.assertNotContains(resp, f"<td>{stream.role}</td>")

    def test_detail_shows_ticks_and_initialisms(self) -> None:
        resp = self.client.get(self.objects["sipendpoint"].get_absolute_url())
        self.assertContains(resp, "DTMF")
        for text in ("<td>True</td>", "<td>False</td>"):
            self.assertNotContains(resp, text)

    def test_api_returns_the_sip_extension_as_an_object(self) -> None:
        endpoint, extension = self.objects["sipendpoint"], self.objects["sipendpoint"].extension
        url = _reverse("plugins-api:netbox_surveillance-api:sipendpoint-detail", kwargs={"pk": endpoint.pk})
        nested = self.client.get(url).json()["extension"]
        self.assertEqual((nested["id"], nested["number"]), (extension.pk, "101"))
        self.assertNotIn("secret_ref", nested)
        refused = self.client.patch(url, {"extension": None}, content_type="application/json")
        self.assertEqual(refused.status_code, 400, refused.content)
        saved = self.client.patch(url, {"extension": extension.pk}, content_type="application/json")
        self.assertEqual(saved.status_code, 200, saved.content)
        self.assertEqual(saved.json()["extension"]["number"], "101")

    def setUp(self) -> None:
        self.client.force_login(self.user)

    def test_all_crud_views_render(self) -> None:
        for name, obj in self.objects.items():
            for route, kwargs in (
                (f"plugins:netbox_surveillance:{name}_list", {}),
                (f"plugins:netbox_surveillance:{name}_add", {}),
                (f"plugins:netbox_surveillance:{name}", {"pk": obj.pk}),
                (f"plugins:netbox_surveillance:{name}_edit", {"pk": obj.pk}),
                (f"plugins:netbox_surveillance:{name}_delete", {"pk": obj.pk}),
            ):
                with self.subTest(route=route):
                    resp = self.client.get(_reverse(route, kwargs=kwargs))
                    expected = (200, 302) if route.endswith("_delete") else (200,)
                    self.assertIn(resp.status_code, expected)
