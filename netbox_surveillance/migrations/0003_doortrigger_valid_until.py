# SPDX-License-Identifier: AGPL-3.0-or-later
"""DoorTrigger.valid_until: a staff or contractor code or tag stops working at this time (batch 3, card 593)."""
from __future__ import annotations

from typing import TYPE_CHECKING

from django.db import migrations, models

if TYPE_CHECKING:
    from django.db.migrations.operations.base import Operation


class Migration(migrations.Migration):
    dependencies: list[tuple[str, str]] = [("netbox_surveillance", "0002_sipendpoint_extension")]

    operations: list[Operation] = [
        migrations.AddField(
            model_name="doortrigger",
            name="valid_until",
            field=models.DateTimeField(
                blank=True,
                help_text="A staff or contractor code or tag stops working at this time. Empty: no end.",
                null=True,
                verbose_name="valid until",
            ),
        ),
    ]
