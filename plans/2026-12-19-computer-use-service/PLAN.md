# Plan: Computer Use as an ITT service (draft v0.3)

> **Status:** draft, 19.12.2026, not approved as a whole. Set by the CIO on 19.12.2026: **Gemini first, EU is sufficient**; the local variant follows later (Phase 3). First test in the Google Cloud project `itt-schlupek-prod`, with `sloopec-personal` as first test tenant (`itt-tenant-sloopec-personal`, renamed from `itt-tenant-peter-privat` on 21.12.2026); Schlupek's project only runs the model. First use case: a task given on the command line, carried out in a visible Chrome; no UI of its own at first. S0 and T3 started locally on 19.12.2026. Open questions and proposed decisions are at the end.
> Foundation decisions (D-xx): `itt-mission-control/docs/decisions.md`. Schlupek decisions: `itt-tenant-schlupek/DECISIONS.md`.

## Context

Some software can only be operated through its user interface. `itt-computer-use` lets other ITT services and people hand over such a task: a vision model looks at screenshots and decides the next click or input, the service executes it in an isolated browser.

Screenshots can contain personal data. The service therefore enforces where inference happens:

- **Personal data never goes to a model provider outside the approved locations.** Claude is not used for inference in this service.
- **Provider 1:** Gemini on Google Cloud (Vertex AI, now "Gemini Enterprise Agent Platform"), EU endpoint, under a data processing agreement.
- **Provider 2 (later, Phase 3):** an open-weight model on a Mac in the business. No screenshot leaves the machine for inference.

### Vision check

| Question | Answer |
|---|---|
| Ontology slice | Reuses `itt.core` (`tenant`, `actor`, `action`, `document`); new module with few entities (see below) |
| Foundation vs. tenant | Service is generic and meant for many businesses; allowed provider, target sites, approval rules and retention live in `tenant.yaml` |
| Standalone value | Yes, via CLI and API, without other ITT services |
| Minimal mapping | One `tenant.yaml`: provider, allowed domains, approvers |
| Interfaces | CLI first, approvals in the terminal; REST, MCP and an approval UI only when needed |
| No lock-in | Model behind a provider interface; clients use only the API |
| Introduction | Local provider needs suitable hardware; Google provider needs a cloud project. Self-service later |
| Measurable benefit at Schlupek | First version is a general command-line tool; **concrete recurring task still open** |

## Findings (checked 19.12.2026)

**Gemini on Google Cloud**

- Google lists Computer Use as supported for `gemini-3.8-flash` and `gemini-3.5-flash`, and pay-as-you-go for both on the EU multi-region endpoint `eu` ([3.8 Flash][g38], [3.5 Flash][g35]).
- `eu` keeps data residency within EU member states. `global` gives no residency guarantee ([data residency][res]). Google's Computer Use examples all use `global`, so the combination with `eu` must be proven in spike S1.
- **Germany only** (`europe-west3`): listed for 3.5 Flash for ML processing and Provisioned Throughput, but not for pay-as-you-go. Frankfurt-only would mean reserved capacity.
- No training on customer data without permission. Caching is on by default for up to 24 hours and can be disabled per project ([zero data retention][zdr]).
- Flagged prompts may be stored for up to 90 days in the selected region and viewed by Google staff. The page describes no opt-out for standard customers; customers with a Cloud Master Agreement are exempt ([abuse monitoring][abuse]).
- Where the model asks for confirmation, a human must confirm. Google's terms forbid bypassing this ([Computer Use][cu]).
- Gemini here runs in a Google Cloud project, not under the Workspace subscription. Schlupek already has one: `itt-schlupek-prod` (D-33). Since late 2026 one agreement, the [Google Cloud Terms of Service][gtos], covers both Google Cloud and Workspace (for Workspace from its next renewal). It makes the [Cloud Data Processing Addendum][cdpa] part of the contract in its then-current version, so no separate acceptance is needed and changes to it apply at once (checked 21.12.2026).
- **Only `gemini-3.8-flash` from 21.12.2026** (CIO): launch stage GA, released 2.9.2026, retirement 2.9.2027 at the earliest ([3.8 Flash][g38]). 3.5 Flash is outdated and no longer used; S1 results for it remain as a record.

**Local model on a Mac**

| Model | Licence | Size | Assessment |
|---|---|---|---|
| [Qwen3.8-27B, 4-bit MLX][qwen] | Apache-2.0 | 16.1 GB | **First candidate.** MLX build exists; 84.3 on OSWorld-Verified, reported by Qwen itself |
| [Holo4-35B-A3B][holo35] | Apache-2.0 | about 20 GB at 4-bit (third-party figure) | Second candidate; specialised in computer use; GGUF exists, MLX build not confirmed |
| [Offstage 9B, 8-bit MLX][off9] | Apache-2.0 | 10.4 GB | For small Macs; only vendor benchmarks |
| [Holo4-27B][holo27] | CC-BY-NC-4.0 | – | **Excluded:** non-commercial |

Benchmarks are vendor-reported. Our own test set decides (S2, Phase 3).

**Runtime on the Mac.** Proposal: start with **LM Studio without its GUI** (`lms daemon up`, `lms server start`). It documents daemon mode, tool calling, JSON-schema output and MLX support ([headless][lmsh], [tools][lmst]). The Apple-specific command-line alternative is [`mlx_vlm.server`][mlxvlm] (MIT, built on Apple's MLX). Both offer an OpenAI-compatible endpoint, so one adapter covers both. LM Studio's terms for commercial use were not found on the pages read and must be checked in S2; if they do not fit, use `mlx-vlm`.

## Approach

### Structure

```
core/          task loop, policy, approvals, ComputerUseService
providers/     entry-point plugins: gemini_cloud, openai_compatible (LM Studio, mlx-vlm)
environments/  browser (Playwright); desktop later, only with a real use case
interfaces/    cli · rest (/v1) · mcp · web (approvals)
stores/        sqlite (local) · postgres (cloud) · blob (local, GCS)
telemetry/     OpenTelemetry as in itt-invoicer (D-22, D-23)
schema/        tenant-config JSON Schema
```

Python, FastAPI, Playwright and FastMCP as in `itt-invoicer`. Copy patterns, do not import from it. A shared library is a separate decision once the duplication is real.

### Task loop

1. A client submits a task: goal, start URL, allowed domains, expected result schema, limits.
2. The service opens a fresh, isolated browser context and takes a screenshot.
3. The provider returns one normalised action: click, type, scroll, navigate, done, or approval needed.
4. The policy checks the action. The browser executes it, or the task pauses for approval.
5. Repeat until done, failed, or a limit for steps, time or cost is reached.

Core and clients never see provider-specific formats.

### Safety and privacy rules (enforced in code)

- **Residency:** each provider declares its processing location; the tenant lists allowed locations. `global` and non-EU regions are rejected at startup. No automatic fallback to another provider, especially not from local to cloud.
- **Domains:** navigation outside the task's allowlist is blocked at the browser's network layer.
- **Approval:** sending, buying, paying, deleting, changing permissions and accepting terms always need a person. So does every confirmation the model requests. Read-only tasks are the default.
- **Credentials:** never shown to the model. A person logs in; the service reuses the session. No solving of CAPTCHAs or bypassing of 2FA.
- **Page content is data:** text on a page cannot change goal, allowlist or approval rules. Gemini's prompt-injection detection is switched on.
- **Screenshots:** held in memory by default. Storage only per tenant setting, with automatic deletion. Never in logs or telemetry.
- **Development:** synthetic pages and test accounts only. Real screenshots must not enter Claude Code sessions, tickets or CI.

### Ontology (proposal)

Module `itt.automation.computer_use@0.1`, display name „Automatisierung · Computer Use“: `computer_task` (Computer-Aufgabe), `task_step` (Schritt), `approval_request` (Freigabeanfrage). States of `computer_task`: `queued` → `running` → `awaiting_approval` → `running` → `succeeded` | `failed` | `cancelled`. Actions taken are recorded as `itt.core` `action`, with `trace_id`.

### Google access

A dedicated service account with the minimum role, without a key file: attached to the service on Cloud Run, via `gcloud` login locally. This replaces the API key originally considered. It matches the existing setup (D-34), and no long-lived key can leak.

## Task breakdown

**Phase 0 – Spikes (throwaway code, synthetic data only)**

| ID | Task | Depends on | Parallel? | Agent scope / notes |
|----|------|------------|-----------|---------------------|
| S0 | Test set of 10 browser tasks on synthetic pages, including one with a prompt injection; each with a machine-checked result | – | yes | used by S1, T9, S2 |
| S1 | Gemini spike: Computer Use with 3.8 Flash and 3.5 Flash on `eu`; measure success rate, duration, cost per task | S0 | yes | in `itt-schlupek-prod`, synthetic data only; cloud steps confirmed individually; if `eu` fails, stop and report, do not use `global` |
| S3 | Data protection check: Cloud DPA in force, models used are generally available (checked per model change) (no DPA for Pre-GA offerings), caching off, abuse logging assessed, need for a DPIA assessed, record of processing; evidence stored in the tenant repos | – | yes | CIO with data protection adviser; gate for real data |
| S4 | Go/no-go for Gemini; CIO records decisions | S1, S3 | no | |

**Phase 1 – Service core**

| ID | Task | Depends on | Parallel? | Agent scope / notes |
|----|------|------------|-----------|---------------------|
| T0 | Create repo: CI, CLAUDE.md, plugin, OpenWiki; add to `workspace/repos.txt` and roadmap | approval of this plan | no | PRs; D-31 |
| T1 | Ontology module and telemetry attributes in `itt-ontology` | S4 | yes | additive, minor version |
| T2 | Tenant config: schema, loader, residency check, data protection status with evidence in the tenant repo (reported, not enforced) | T0 | yes | `schema/`, config |
| T3 | Browser environment: visible Chrome with an empty profile, domain allowlist, action execution, approval before any writing request; session reuse later | – | yes | `environments/` |
| T4 | Provider interface and `gemini_cloud` | T0, S4 | yes | `providers/`; shared contract tests |
| T6 | Core: loop, policy, limits, approvals, ledger, telemetry incl. `gen_ai.*` without content | T1, T2, T3, T4 | no | central task |
| T7 | CLI: `computer-use run "<task>"`, approvals asked in the terminal | T6 | yes | first usable version |
| T8 | REST `/v1` and MCP (draft → confirm, D-17) | T6 | yes | scoped tokens |
| T9 | Evaluation: test set against the provider, report in the repo | T7 | yes | run before each model change |

**Phase 2 – Operation at Schlupek**

| ID | Task | Depends on | Parallel? | Agent scope / notes |
|----|------|------------|-----------|---------------------|
| T10 | Approval UI behind Cloudflare Access (D-16) | T8 | yes | shows the screenshot to be approved |
| T11 | Deployment on Cloud Run `europe-west3`, inference via `eu` | T8, S3 | no | config in `itt-tenant-schlupek`; each cloud step confirmed |
| T12 | First use case live, with approval on every writing step | T9, T10, T11 | no | compare with success measure from S0 |

**Phase 3 – Local variant (later)**

| ID | Task | Depends on | Parallel? | Agent scope / notes |
|----|------|------------|-----------|---------------------|
| S2 | Local spike: LM Studio and `mlx-vlm` with Qwen3.8-27B, then Holo4-35B-A3B; same measurements plus memory; check LM Studio terms | S0, Mac with enough memory | yes | |
| T5 | Provider `openai_compatible` for the Mac; run the test set against it | S2, T4, T9 | no | `providers/`; same contract tests as Gemini |

Critical path: S0 → S1 + S3 → S4 → T4 → T6 → T8 → T10/T11 → T12. Phase 3 blocks nothing; the provider interface (T4) keeps it possible without changes to the core.

## Verification

- `ruff check . && mypy src && pytest` after every task.
- Residency: config with `global` or a non-EU region does not start; an unavailable provider fails the task and triggers no call to another one.
- Policy: navigation outside the allowlist is blocked; a writing action without approval is not executed; the prompt-injection page changes nothing.
- Privacy: synthetic names, IBANs and passwords shown on a page appear in no log, span or ledger entry.
- The provider passes the contract tests; success rate, duration and cost are reported. Later providers must pass the same tests.
- End to end: a task pauses for approval, a person approves, the task finishes; ledger shows who, what, when and the trace.

## Proposed decisions (CIO records them)

1. New Foundation service `itt-computer-use`.
2. Inference in this service only in the EU or locally; no Claude; no automatic provider fallback. D-29 stays limited to development automation.
3. New tenant repo `itt-tenant-sloopec-personal`; it uses the model in Schlupek's Google Cloud project.
4. Gemini via EU endpoint and service account instead of an API key.
5. Local variant only in Phase 3: OpenAI-compatible adapter, LM Studio first, `mlx-vlm` as alternative.

## Open questions

1. **Recurring task:** which real task at Schlupek follows after the first tests, how often, how long does it take today? Needed before T12.
2. **Which Mac** runs the local model (only for Phase 3)? Proposal: at least 32 GB memory, to be confirmed in S2.

[g38]: https://docs.cloud.google.com/gemini/platform/models/gemini/3-8-flash.md.txt
[g35]: https://docs.cloud.google.com/gemini/platform/models/gemini/3-5-flash.md.txt
[res]: https://docs.cloud.google.com/vertex-ai/generative-ai/docs/learn/data-residency
[zdr]: https://docs.cloud.google.com/vertex-ai/generative-ai/docs/vertex-ai-zero-data-retention
[abuse]: https://docs.cloud.google.com/gemini/platform/models/safety/abuse-monitoring.md.txt
[cu]: https://docs.cloud.google.com/vertex-ai/generative-ai/docs/computer-use
[cdpa]: https://cloud.google.com/terms/data-processing-addendum
[gtos]: https://cloud.google.com/terms
[qwen]: https://huggingface.co/mlx-community/Qwen3.8-27B-4bit
[holo35]: https://huggingface.co/Hcompany/Holo4-35B-A3B
[holo27]: https://huggingface.co/Hcompany/Holo4-27B
[off9]: https://huggingface.co/exla-ai/offstage-macos-agent-9b-mlx-8bit
[lmsh]: https://lmstudio.ai/docs/developer/core/headless
[lmst]: https://lmstudio.ai/docs/developer/openai-compat/tools
[mlxvlm]: https://github.com/Blaizzy/mlx-vlm
