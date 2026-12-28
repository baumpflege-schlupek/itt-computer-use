---
type: concept
title: Tenant configuration and data protection
description: The tenant.yaml schema, how EU-only model locations are enforced, how allowed hosts are validated, and how the data_protection status is reported without blocking the service.
tags: [config, tenant, gdpr, eu, validation]
verified:
  - by: openwiki/0.7.2
    at: 2026-12-28T08:48:54.656Z
sources:
  - id: openwiki-source-9b4589f78f151729618d6cd3
    resource: repo://src/intothetree/computer_use/cli.py
  - id: openwiki-source-130c8e193e2d3278d18f4b3f
    resource: repo://src/intothetree/computer_use/config.py
generated: { by: "claude-code", at: "2026-12-28T08:48:54.656Z" }
---

# Tenant configuration and data protection

The service is tenant-neutral. Everything specific to a business lives in that business's `tenant.yaml`, which `config.py` loads into a `TenantConfig`. All models are frozen and forbid unknown fields, so typos fail loudly.

## Schema

- `schema_version`: must be `1`.
- `tenant`: `id` (lowercase, digits, hyphens, starting with a letter) and `name`.
- `locale`: defaults to `de`.
- `model`: a `GeminiCloud` entry (`provider: gemini_cloud`, `project`, `location`, `model`). Access uses Application Default Credentials, never an API key. The Google Cloud project may belong to a different tenant.
- `browser.allowed_hosts`: exact host names. Empty means only the built-in test pages. Each entry is validated through `HostAllowlist`, so wildcards or separators are rejected (see [[architecture/browser-session]]).
- `data_protection`: see below.

`examples/tenant.yaml` uses an invented business and is checked by `test_example_is_valid`.

## EU-only locations

The `location` validator accepts only the members of `EU_LOCATIONS`: the `eu` multi-region and a hand-picked list of single regions (central2, north1, southwest1, west1, west3, west4, west8, west9). Single regions are listed one by one because the `europe-*` prefix also covers London and Zurich. `global` gives no residency guarantee and is refused. There is no fallback to another provider.

## Data protection record

`DataProtection` holds the tenant's own record: `status` (`not_documented` by default, `incomplete`, `documented`), a list of `Evidence` items, and free-text `open_items`.

- `Evidence` needs a `kind`, a `title`, and at least one of a relative `path` (inside the tenant repo, absolute paths refused) or a `url`; `version` and `accepted_on` are optional.
- Status `documented` is only valid with evidence and no open items.
- The service never refuses to run on this status. It only reports it.

## `config validate`

`computer-use config validate <tenant.yaml>` calls `load_tenant`. Errors are reported as `field.path: message` lines without the offending input values, so they stay out of terminal logs. On success it prints the tenant, model and location and the data protection status plus open items. It warns on stderr when evidence files are missing next to the tenant file (`missing_evidence`), and when real hosts are allowed while the status is not `documented`. The exit code is non-zero only for an invalid configuration.

Tests are in `tests/test_config.py`. The compliance documentation itself belongs in the tenant repo, not here.
