# SPDX-License-Identifier: AGPL-3.0-or-later
from __future__ import annotations

from typing import TYPE_CHECKING, Any

from netbox.views import generic
from netbox_services.detail import field_label

from . import filtersets
from .forms import FILTER_FORMS, FORM_FIELDS, MODEL_FORMS
from .tables import TABLES

if TYPE_CHECKING:
    from django.db.models import Model


def _shown(instance: Any, field: Any) -> tuple[str, Any]:
    """One detail row: the field's name and its value, a choice by its label rather than its stored key."""
    label = field_label(str(field.verbose_name))
    if field.choices:
        return label, getattr(instance, f"get_{field.name}_display")()
    return label, getattr(instance, field.name)


def _detail_fields(model: Any) -> Any:
    shown = [f for f in FORM_FIELDS[model] if f != "tags"]

    def get_extra_context(self: Any, request: Any, instance: Any) -> dict[str, Any]:
        del request
        return {"fields": [_shown(instance, model._meta.get_field(f)) for f in shown]}

    return get_extra_context


def _views(model: type[Model]):
    """The five generic views of one model: detail, list, edit, delete, bulk delete."""
    qs = model.objects.all()
    fs = getattr(filtersets, f"{model.__name__}FilterSet")
    return {
        "detail": type(
            f"{model.__name__}View",
            (generic.ObjectView,),
            {
                "queryset": qs,
                "template_name": "netbox_surveillance/object.html",
                "get_extra_context": _detail_fields(model),
            },
        ),
        "list": type(
            f"{model.__name__}ListView",
            (generic.ObjectListView,),
            {"queryset": qs, "table": TABLES[model], "filterset": fs, "filterset_form": FILTER_FORMS[model]},
        ),
        "edit": type(
            f"{model.__name__}EditView", (generic.ObjectEditView,), {"queryset": qs, "form": MODEL_FORMS[model]}
        ),
        "delete": type(f"{model.__name__}DeleteView", (generic.ObjectDeleteView,), {"queryset": qs}),
        "bulk_delete": type(
            f"{model.__name__}BulkDeleteView", (generic.BulkDeleteView,), {"queryset": qs, "table": TABLES[model]}
        ),
    }


VIEWS = {m: _views(m) for m in FORM_FIELDS}
