# itt-computer-use

Carries out tasks in a browser: a vision model looks at screenshots and decides the next step, this service executes it in an isolated Chrome. Plan: `plans/2026-12-19-computer-use-service/PLAN.md`.

**Status:** Chrome control, test set and tenant configuration. No model is connected yet, so there is no `run` command. `demo` replays prepared steps.

```
uv sync --extra dev
uv run computer-use tasks              # list the test tasks
uv run computer-use demo contact_form  # watch one in Chrome
uv run computer-use demo --all --headless --yes
```

Each business has its own `tenant.yaml` ([example](examples/tenant.yaml)), checked with `computer-use config validate`. Model locations outside the EU are refused.

`computer-use config schema` prints the JSON Schema of `tenant.yaml`, generated from the models in `config.py`; the committed copy is `src/intothetree/computer_use/schema/tenant_config.schema.json`. It helps editors and reviews. Rules that span several fields are only checked by `config validate`.

Checks: see `CLAUDE.md`.

## Safety rules in the browser

- Every session starts with an empty profile, without existing logins.
- Only allowed hosts are reachable. This is enforced twice: per request and in Chrome's name resolution, which also covers redirects.
- Requests that can change data (anything except GET, HEAD, OPTIONS) wait for approval. Without an approver they are blocked.
- WebSockets are blocked.

Limit: a site that changes data on a plain GET link is not caught by the approval rule.

## Data protection evidence in the tenant repo

Each business documents in its own tenant repo whether it uses this service in line with the GDPR (DSGVO). The service does not refuse to run without it, but it always knows the status and reports it.

- Store the evidence in the tenant repo, under `docs/external/<provider>/` for documents from a provider and under `docs/data-protection/` for the business's own documents. Examples: the provider's data processing agreement in the accepted version, the record of processing, a data protection impact assessment, or a note why none is needed.
- Many provider terms are part of the contract by reference and apply in their current version, not in the version once accepted. Record the link to the binding version, and keep a dated copy: the PDF if one was accepted, plus a Markdown copy of the current version. If the binding text is not German, add a German version, marked as unofficial unless the provider publishes it. When the provider changes the terms, renew the copies.
- In `docs/external/<provider>/README.md`, list which of the provider's contracts apply, with links, the contracting entity, and how each became part of the contract.
- List the evidence in `tenant.yaml` under `data_protection`: `status` (`not_documented`, `incomplete` or `documented`), each document with `kind`, `title`, `path` (relative to `tenant.yaml`) and/or `url`, and `version` and `accepted_on` where they apply, plus the `open_items`. `documented` needs at least one document and no open items. See the [example](examples/tenant.yaml).
- `computer-use config validate` shows the status and the open items. It warns when a listed document is missing, and when real sites are allowed while the use is not fully documented.
- No personal data in the evidence: no screenshots, no customer data, no signatures beyond what the document itself contains.
