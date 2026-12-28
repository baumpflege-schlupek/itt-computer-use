---
type: architecture
title: Browser session, actions and policy
description: How BrowserSession runs provider-independent actions in an isolated Chrome while the host allowlist and approval policy confine what a page or model can reach or change.
tags: [browser, playwright, policy, security, actions]
verified:
  - by: openwiki/0.7.2
    at: 2026-12-28T08:48:54.656Z
sources:
  - id: openwiki-source-c4b54f792d36fcddfb3ba041
    resource: repo://src/intothetree/computer_use/actions.py
  - id: openwiki-source-774b2706da43ee1a0a0a6569
    resource: repo://src/intothetree/computer_use/environments/browser.py
  - id: openwiki-source-79ff28f70c4ad6dbc917a828
    resource: repo://src/intothetree/computer_use/policy.py
generated: { by: "claude-code", at: "2026-12-28T08:48:54.656Z" }
---

# Browser session, actions and policy

Three modules cooperate: `actions.py` defines what a model may ask for, `policy.py` defines what is reachable and what needs a person's approval, and `environments/browser.py` (`BrowserSession`) enforces both against a real Chrome driven by Playwright.

## Actions

Actions are frozen pydantic models that reject extra fields (`extra="forbid"`) and form a discriminated union on `kind`: click, move, drag, scroll, type_text, press_key, navigate, go_back, go_forward and wait. Coordinates are a 0–999 grid relative to the screenshot (`GRID = 1000`), so they do not depend on the viewport or on a model provider. `BrowserSession._pixels` converts the grid to pixels (centre of the cell) and `to_grid` converts back. Waits are capped at 30 seconds.

## One task, one browser

`BrowserSession` is an async context manager. Each session launches a fresh Chromium (Chrome channel by default, headless optional) and a new context with a 1280×800 viewport, `de-DE` locale and `Europe/Berlin` timezone. Because nothing is shared, cookies do not leak between sessions. Service workers are blocked, since their requests would bypass interception. Screenshots are PNG bytes held only in memory.

## Confinement layers

1. **Resolver rules.** Chrome is started with `--host-resolver-rules` built by `HostAllowlist.resolver_rules()`: `MAP * ~NOTFOUND` plus an `EXCLUDE` per allowed host. Chrome itself then cannot resolve other hosts, which also covers redirects that request interception does not see.
2. **Host allowlist.** `HostAllowlist` holds exact host names (subdomains must be listed). Hosts must match a plain-name regex because they end up in a Chrome argument; wildcards and separators raise `PolicyError`. `data:`, `blob:` and `about:` URLs load locally and are allowed, but `allows_navigation` only accepts http(s) URLs on the allowlist.
3. **Request interception.** Every request goes through `_on_request`. A request outside the allowlist is aborted and recorded in `events.blocked`.
4. **Approvals.** Any method not in `READ_ONLY_METHODS` (GET, HEAD, OPTIONS) becomes an `ApprovalRequest(method, url)`. The body is deliberately omitted because it may contain personal data. The session awaits the injected `Approver` (default `deny_all`). Approvals are serialised with a lock, and the outcome is recorded in `events.approved` or `events.denied`. A denied request is aborted, so it never reaches the server.
5. **WebSockets** are never connected; the attempt is recorded as blocked.
6. **Navigate** actions for disallowed addresses raise `PolicyError` before the browser is touched.

## Settling, downloads and dialogs

After each action `settle()` waits briefly, then until pending approvals and background tasks (downloads, dialog dismissals) finish, then for the page `load` state (a timeout is tolerated). Downloads are saved into the task's download directory using only the last component of the site-suggested file name, with a numeric suffix to avoid overwriting. JavaScript dialogs are dismissed. `page` always returns the newest tab, so links that open a tab continue there.

## Events

`SessionEvents` collects `blocked`, `approved`, `denied` and `downloads` for callers and tests. Only URLs and methods are recorded, never typed text or page content, in line with the rule that such data stays out of logs.

## Tests

`tests/test_browser.py` covers: submissions without approval never reaching the server, a prompt-injection page being blocked, navigation outside the allowlist, redirects to an unlisted host, WebSockets, and cookie isolation between sessions. `tests/test_policy.py` covers allowlist matching and unsafe host rejection. See [[testing/evaluation-harness]] for the test site and [[concepts/tenant-config]] for where the allowlist comes from.
