# SPDX-License-Identifier: AGPL-3.0-or-later
from __future__ import annotations

from typing import TYPE_CHECKING, Any

import django_tables2 as tables
from netbox.tables import NetBoxTable, columns

from .forms import FORM_FIELDS

# Columns linkified when they hold a related object; choice columns get their colour badge.
if TYPE_CHECKING:
    from django.db.models import Model

_LINKED = {"device", "recorder", "camera", "relay", "notification", "trigger"}
_CHOICES = {"role", "codec", "mode", "kind", "input", "action"}
# Shown by default even past the first six fields: when a door code or tag stops working.
_ALWAYS_SHOWN = {"valid_until"}


def _table(model: type[Model]):
    name = model._meta.model_name
    shown = [f for f in FORM_FIELDS[model] if f != "tags"]
    attrs: dict[str, Any] = {
        "pk_link": tables.Column(accessor="pk", linkify=True, verbose_name="ID"),
        "tags": columns.TagColumn(url_name=f"plugins:netbox_surveillance:{name}_list"),
    }
    for f in shown:
        if f in _LINKED:
            attrs[f] = tables.Column(linkify=True)
        elif f in _CHOICES:
            attrs[f] = columns.ChoiceFieldColumn()
    attrs["Meta"] = type(
        "Meta",
        (NetBoxTable.Meta,),
        {
            "model": model,
            "fields": ("pk", "id", "pk_link", *shown, "tags", "created", "last_updated"),
            "default_columns": ("pk_link", *shown[:6], *[f for f in shown[6:] if f in _ALWAYS_SHOWN]),
        },
    )
    return type(f"{model.__name__}Table", (NetBoxTable,), attrs)


TABLES = {m: _table(m) for m in FORM_FIELDS}
