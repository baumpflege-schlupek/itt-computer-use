# Session: Computer Use as an ITT service

> Live progress for [PLAN.md](PLAN.md).

## Task status

| ID | Status | Last update | Notes |
|----|--------|-------------|-------|
| S0 | done | 2026-12-19 | 10 tasks, synthetic pages, reference steps prove each is solvable |
| T3 | done | 2026-12-19 | Chrome, host allowlist, approvals; session reuse still open |
| T2 | in-progress | 2026-12-21 | loader, EU check and `data_protection` status with evidence paths done; JSON Schema export open |
| T0 | in-progress | 2026-12-20 | repo on GitHub with `main`, CI green on `main`; OpenWiki secret and roadmap entry open; registration in mission-control is PR #13 there |
| S1 | in-progress | 2026-12-20 | first run on `eu` done: 8/10 for both models, see [S1-RESULTS.md](S1-RESULTS.md); repeats and the two tasks needing a confirmation are open |
| S3 | in-progress | 2026-12-21 | Cloud DPA (version of 2026-06-08) accepted by the CIO on 2026-12-21; PDF, English transcript and unofficial German translation in both tenant repos. **Required before real data:** confirm that `gemini-3.8-flash` and `gemini-3.5-flash` are generally available – the DPA does not cover Pre-GA offerings, and Google's model pages state no launch stage. Also open: caching off, abuse logging assessed, need for a DPIA, record of processing |
| others | todo | – | |

## Current state / how to resume

- **Last completed step:** first S1 run on 2026-12-19, one run per task and model. Computer Use works on `eu`.
- **Next step:** finish S1 – repeat `cookie_banner` and `contact_form` with a person confirming in the terminal, then several runs per task (`--repeat`). After that S4, which also needs S3.
- **Known limits:** sites that change data on a plain GET are not caught by the approval rule.

## Decision log

- 2026-12-19 – first test tenant is `peter-privat` (`itt-tenant-peter-privat`), model runs in Schlupek's project `itt-schlupek-prod` – CIO.
- 2026-12-19 – Gemini first, EU is sufficient, command line first – CIO.
- 2026-12-19 – GitHub repo created by the CIO; `sloopec` needs Write on it explicitly (the org default was not enough).
- 2026-12-21 – Cloud DPA for Google Cloud accepted in the console (`tos?id=dpast`) – CIO.
- 2026-12-21 – private test tenant renamed from `peter-privat` to `sloopec-personal` (`itt-tenant-sloopec-personal`) – CIO.
- 2026-12-21 – GDPR status and evidence are documented per tenant in its repo; the service reports the status and does not block on it – CIO.

## Proposed decisions (CIO records them)

See PLAN.md, section "Proposed decisions".
