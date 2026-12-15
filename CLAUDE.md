# netbox-surveillance — Agent Operating Guide

AGPL-3.0 NetBox 4.6 plugin, the vendor-neutral SoT for cameras, NVRs and door stations (Zephyrex
card 50). Sibling plugins (`../netbox-meshcore`, `../netbox-database`) set the conventions; the
Zephyrex SOP collective holds the cross-repo rules.

- **Depends on netbox-telephony** (`required_plugins = ["netbox_services", "netbox_telephony"]`, N7): `SipEndpoint.extension` is a
  one-to-one link (PROTECT) to the telephony Extension the station registers as; telephony owns SIP identity (the
  number is the SIP user, its `secret_ref` the password path). Everything else FKs core NetBox by string label.
- **Secret policy:** no password, passcode or keypad code is ever a field. `*_ref` fields are
  OpenBao paths checked by `validate_openbao_ref` (netbox-services', N8; re-exported from `models.py`).
- **Typed columns only:** no JSON blobs, no config_context.
- **Generated layers:** forms, tables, views, URLs, serializers and viewsets are built from
  `forms.FORM_FIELDS`; adding a model means adding it to `models.MODELS`, `FORM_FIELDS`,
  `filtersets.py`, `urls.SLUGS`, a migration and tests.
- **Migrations are hand-authored**; check with `makemigrations netbox_surveillance --check --dry-run`
  on a dev NetBox.
- **Tests:** real DB, no mocks: `manage.py test netbox_surveillance --keepdb`.
- **Gate:** `.githooks/pre-commit` (ruff format --check + py_compile; the full gate is the runner gate below); enable with `git config core.hooksPath .githooks`.
- SPDX header on every source file.

## Gate and ratchets

Never run lint, type checks or tests on the desktop. The gate runs on a build runner under a Chief of Staff GO, on an
ephemeral NetBox at prod's release with every SI 186 plugin loaded (SOP *Testing a NetBox Plugin on a Build Runner*),
in two tiers; the slow tier runs only once the fast tier is green at that SHA.

- **Fast:** `tools/test_ratchet.py`, `ruff format --check` (zero diff, hard), then the measured metrics: `ruff check`,
  `basedpyright --strict` (app and tests counted apart), `--verifytypes` (needs `netbox_surveillance/py.typed`), `vulture
  --min-confidence 80` and `tools/ratchet.py scan`; then `tools/ratchet.py check fast`.
- **Slow:** `makemigrations netbox_surveillance --check --dry-run`, the suite under coverage (`[tool.coverage]` in
  `pyproject.toml`), then `tools/ratchet.py check slow` and `final`.

`.ratchet-baseline.json` holds every metric; a metric may improve and never regress. The gate never writes the
baseline: a seed or an improvement fails the run with the whole baseline printed between `RATCHET_BASELINE_BEGIN` and
`RATCHET_BASELINE_END`, and that block is committed as the new baseline. `tools/ratchet.py` and `tools/test_ratchet.py`
are byte-identical copies of netbox-host's reference (checked by md5); change them there first.
