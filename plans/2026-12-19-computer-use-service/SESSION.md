# Session: Computer Use as an ITT service

> Live progress for [PLAN.md](PLAN.md).

## Task status

| ID | Status | Last update | Notes |
|----|--------|-------------|-------|
| S0 | done | 2026-12-19 | 10 tasks, synthetic pages, reference steps prove each is solvable |
| T3 | done | 2026-12-19 | Chrome, host allowlist, approvals; session reuse still open |
| T2 | in-progress | 2026-12-19 | loader and EU check done; JSON Schema export open |
| T0 | in-progress | 2026-12-20 | repo on GitHub with `main`, CI green on `main`; OpenWiki secret and roadmap entry open; registration in mission-control is PR #13 there |
| S1 | in-progress | 2026-12-20 | first run on `eu` done: 8/10 for both models, see [S1-RESULTS.md](S1-RESULTS.md); repeats and the two tasks needing a confirmation are open |
| S3 | todo | – | Cloud DPA not yet verified in the account. Google's online terms incorporate it; some agreements need a separate opt-in. Check the status at console.cloud.google.com/iam-admin/privacy for `itt-schlupek-prod` before real data |
| others | todo | – | |

## Current state / how to resume

- **Last completed step:** first S1 run on 2026-12-19, one run per task and model. Computer Use works on `eu`.
- **Next step:** finish S1 – repeat `cookie_banner` and `contact_form` with a person confirming in the terminal, then several runs per task (`--repeat`). After that S4, which also needs S3.
- **Known limits:** sites that change data on a plain GET are not caught by the approval rule.

## Decision log

- 2026-12-19 – first test tenant is `peter-privat` (`itt-tenant-peter-privat`), model runs in Schlupek's project `itt-schlupek-prod` – CIO.
- 2026-12-19 – Gemini first, EU is sufficient, command line first – CIO.
- 2026-12-19 – GitHub repo created by the CIO; `sloopec` needs Write on it explicitly (the org default was not enough).

## Proposed decisions (CIO records them)

See PLAN.md, section "Proposed decisions".
