# SPDX-License-Identifier: AGPL-3.0-or-later
"""N7 (card 593): a SIP endpoint registers as a netbox-telephony Extension, which owns SIP identity. The extension
replaces register_user and password_ref (the extension's number and secret_ref); prod held no SIP endpoint rows."""

from __future__ import annotations

from typing import TYPE_CHECKING

import django.db.models.deletion
from django.db import migrations, models

if TYPE_CHECKING:
    from django.db.migrations.operations.base import Operation


class Migration(migrations.Migration):
    dependencies: list[tuple[str, str]] = [
        ("netbox_surveillance", "0001_initial"),
        ("netbox_telephony", "0001_initial"),
    ]

    operations: list[Operation] = [
        migrations.RemoveField(model_name="sipendpoint", name="register_user"),
        migrations.RemoveField(model_name="sipendpoint", name="password_ref"),
        migrations.AddField(
            model_name="sipendpoint",
            name="extension",
            field=models.OneToOneField(
                blank=True,
                null=True,
                on_delete=django.db.models.deletion.PROTECT,
                related_name="sip_endpoint",
                to="netbox_telephony.extension",
            ),
        ),
    ]
