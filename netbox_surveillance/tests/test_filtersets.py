# SPDX-License-Identifier: AGPL-3.0-or-later
"""DoorTrigger's end time: the expired filter against a real DB (no mocks), and its column in the list."""

from __future__ import annotations

from datetime import timedelta
from typing import Any

from django.test import TestCase
from django.utils.timezone import now
from netbox_services.orm import manager

from netbox_surveillance.choices import TriggerActionChoices
from netbox_surveillance.filtersets import DoorTriggerFilterSet
from netbox_surveillance.models import DoorRelay, DoorTrigger
from netbox_surveillance.tables import TABLES

from .test_models import make_device


class DoorTriggerExpiryTest(TestCase):
    ended: Any
    current: Any
    open_ended: Any

    @classmethod
    def setUpTestData(cls) -> None:
        dev = make_device("door-expiry")
        relay: Any = manager(DoorRelay).create(device=dev, number=1)

        def code(label: str, valid_until: Any) -> Any:
            return manager(DoorTrigger).create(
                device=dev,
                input="keypad",
                input_label=label,
                input_ref=f"prod/zephyrex/infra/shop/door/{label}",
                action=TriggerActionChoices.RELAY,
                relay=relay,
                valid_until=valid_until,
            )

        cls.ended = code("contractor-done", now() - timedelta(hours=1))
        cls.current = code("contractor-on-site", now() + timedelta(days=7))
        cls.open_ended = code("staff", None)

    def _pks(self, params: dict[str, Any]) -> set[int]:
        return {t.pk for t in DoorTriggerFilterSet(params, manager(DoorTrigger).all()).qs}

    def test_expired_yes_is_only_the_ended_code(self) -> None:
        """A code whose end has passed is expired."""
        self.assertEqual(self._pks({"expired": True}), {self.ended.pk})

    def test_expired_no_is_what_a_station_gets(self) -> None:
        """A code with no end, or an end still ahead, is not expired."""
        self.assertEqual(self._pks({"expired": False}), {self.current.pk, self.open_ended.pk})

    def test_valid_until_lookup(self) -> None:
        """The end time also takes NetBox's date lookups."""
        self.assertEqual(self._pks({"valid_until__lt": [now().isoformat()]}), {self.ended.pk})


def _default_columns(meta: Any) -> tuple[str, ...]:
    return tuple(meta.default_columns)


class DoorTriggerListColumnsTest(TestCase):
    def test_end_time_is_a_default_column(self) -> None:
        """The door trigger list shows when a code stops working, although it is past the first six fields."""
        columns = _default_columns(TABLES[DoorTrigger].Meta)
        self.assertIn("valid_until", columns)
        self.assertEqual(columns[:2], ("pk_link", "device"))
