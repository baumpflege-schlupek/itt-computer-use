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

Checks: see `CLAUDE.md`.

## Safety rules in the browser

- Every session starts with an empty profile, without existing logins.
- Only allowed hosts are reachable. This is enforced twice: per request and in Chrome's name resolution, which also covers redirects.
- Requests that can change data (anything except GET, HEAD, OPTIONS) wait for approval. Without an approver they are blocked.
- WebSockets are blocked.

Limit: a site that changes data on a plain GET link is not caught by the approval rule.
