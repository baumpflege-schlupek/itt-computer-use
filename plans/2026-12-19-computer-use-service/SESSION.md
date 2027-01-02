# Session: Computer Use as an ITT service

> Live progress for [PLAN.md](PLAN.md).

## Task status

| ID | Status | Last update | Notes |
|----|--------|-------------|-------|
| S0 | done | 2026-12-19 | 10 tasks, synthetic pages, reference steps prove each is solvable |
| T3 | done | 2026-12-19 | Chrome, host allowlist, approvals; session reuse still open |
| T2 | in-progress | 2027-01-02 | loader, EU check and `data_protection` status with evidence paths merged (PR #2); JSON Schema export (`computer-use config schema`, committed file under `schema/`, drift test) is on branch `feat/tenant-config-schema`, done once that PR is merged |
| T0 | in-progress | 2027-01-02 | repo on GitHub with `main`, CI green on `main` (last push run 2026-12-28). Checked 2027-01-02: OpenWiki workflow fix merged (PR #4), first OpenWiki pages merged (PR #3), secret `CLAUDE_CODE_OAUTH_TOKEN` exists; `itt-computer-use` is in `workspace/repos.txt` on `main` of mission-control (PR #13 there, merged 2026-12-22). Open: the roadmap entry; the `OpenWiki update` workflow has failed on every run so far (4 runs, last one scheduled on 2026-12-28, at the step "Open pull request") |
| S1 | in-progress | 2026-12-20 | first run on `eu` done: 8/10 for both models, see [S1-RESULTS.md](S1-RESULTS.md); repeats and the two tasks needing a confirmation are open |
| S3 | in-progress | 2026-12-21 | Cloud DPA applies in its current version (2026-12-15) through the Google Cloud Terms of Service; contract list with links, PDF of the version shown at acceptance, English transcript and unofficial German translation of the current version in both tenant repos. `gemini-3.8-flash` is GA (model page, checked 2026-12-21); Computer Use is not marked preview. **Required before real data and on every model change:** check the launch stage again – the DPA does not cover Pre-GA offerings. Account check 2026-12-21: project and billing account are in the organisation `baumpflege-schlupek.de`; the payments profile is a business profile in the name of Baumpflege Schlupek, so the business is Google's contracting party. Still open: caching off, abuse logging assessed, need for a DPIA, record of processing |
| others | todo | – | |

## Current state / how to resume

- **Last completed step:** first S1 run on 2026-12-19, one run per task and model. Computer Use works on `eu`.
- **Next step:** finish S1 – repeat `cookie_banner` and `contact_form` with a person confirming in the terminal, then several runs per task (`--repeat`), with `gemini-3.8-flash` only. After that S4, which also needs S3.
- **T2:** the JSON Schema export is in review on `feat/tenant-config-schema`. After changing the models in `config.py`, run `uv run computer-use config schema --write`. The schema does not express rules that span several fields (evidence needs a path or a url, `documented` needs evidence and no open items) and not the host name rules; `config validate` stays the authority.
- **Known limits:** sites that change data on a plain GET are not caught by the approval rule.

## Decision log

- 2026-12-19 – first test tenant is `peter-privat` (`itt-tenant-peter-privat`), model runs in Schlupek's project `itt-schlupek-prod` – CIO.
- 2026-12-19 – Gemini first, EU is sufficient, command line first – CIO.
- 2026-12-19 – GitHub repo created by the CIO; `sloopec` needs Write on it explicitly (the org default was not enough).
- 2026-12-21 – Cloud DPA for Google Cloud accepted in the console (`tos?id=dpast`) – CIO.
- 2026-12-21 – private test tenant renamed from `peter-privat` to `sloopec-personal` (`itt-tenant-sloopec-personal`) – CIO.
- 2026-12-21 – GDPR status and evidence are documented per tenant in its repo; the service reports the status and does not block on it – CIO.
- 2026-12-21 – only `gemini-3.8-flash` from now on, 3.5 Flash is outdated – CIO.
- 2026-12-21 – `itt-tenant-sloopec-personal` stays a local repo, not on GitHub – CIO.

## Proposed decisions (CIO records them)

See PLAN.md, section "Proposed decisions".
