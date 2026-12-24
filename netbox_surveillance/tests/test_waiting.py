# SPDX-License-Identifier: AGPL-3.0-or-later
"""This plugin's entries on netbox-services' "Waiting for me" dashboard tile (G5) name a real model and only filters
its list really has, so the tile's count and the list it links to agree."""

from __future__ import annotations

from typing import Any

from django.apps import apps
from django.test import TestCase
from django.urls import resolve
from utilities.views import get_action_url


class WaitingEntriesTest(TestCase):
    def test_entries_name_real_list_filters(self) -> None:
        config: Any = apps.get_app_config("netbox_surveillance")
        self.assertTrue(config.waiting)
        for label, model_label, params in config.waiting:
            model: Any = apps.get_model(model_label)
            view: Any = resolve(get_action_url(model, action="list")).func
            filterset: Any = view.view_class.filterset
            with self.subTest(label=str(label)):
                self.assertLessEqual(set(params), set(filterset.base_filters))
