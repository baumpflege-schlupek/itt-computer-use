# Session: Computer Use as an ITT service

> Live progress for [PLAN.md](PLAN.md).

## Task status

| ID | Status | Last update | Notes |
|----|--------|-------------|-------|
| S0 | done | 2026-12-19 | 10 tasks, synthetic pages, reference steps prove each is solvable |
| T3 | done | 2026-12-19 | Chrome, host allowlist, approvals; session reuse still open |
| T2 | in-progress | 2026-12-19 | loader and EU check done; JSON Schema export open |
| T0 | in-progress | 2026-12-19 | repo on GitHub (`baumpflege-schlupek/itt-computer-use`), branch `feat/initial-setup` pushed; no `main` yet, PR, OpenWiki secret and roadmap entry open |
| S1 | in-progress | 2026-12-19 | branch `spike/s1-gemini`; waiting for gcloud login (token expired, no ADC); cloud steps confirmed individually by the CIO |
| S3 | todo | – | CIO believes the Cloud DPA is accepted; verify in the account before real data |
| others | todo | – | |

## Current state / how to resume

- **Last completed step:** Chrome control, test set and tenant config with tests.
- **Next step:** S1 – run the test set with Gemini on `eu` in `itt-schlupek-prod`, for tenant `peter-privat`.
- **Known limits:** sites that change data on a plain GET are not caught by the approval rule.

## Decision log

- 2026-12-19 – first test tenant is `peter-privat` (`itt-tenant-peter-privat`), model runs in Schlupek's project `itt-schlupek-prod` – CIO.
- 2026-12-19 – Gemini first, EU is sufficient, command line first – CIO.
- 2026-12-19 – GitHub repo created by the CIO; `sloopec` needs Write on it explicitly (the org default was not enough).

## Proposed decisions (CIO records them)

See PLAN.md, section "Proposed decisions".
