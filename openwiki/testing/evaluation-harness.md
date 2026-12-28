---
type: testing
title: Evaluation harness and test site
description: The local synthetic test site, the YAML task set with reference steps, outcome checking, and the demo CLI that replays tasks without a model.
tags: [evaluation, testing, test-site, demo, tasks]
verified:
  - by: openwiki/0.7.2
    at: 2026-12-28T08:48:54.656Z
sources:
  - id: openwiki-source-9b4589f78f151729618d6cd3
    resource: repo://src/intothetree/computer_use/cli.py
  - id: openwiki-source-8b3e6fbcda48ad69adc39360
    resource: repo://src/intothetree/computer_use/evaluation/server.py
  - id: openwiki-source-6daf5fc483c1812d3c265ae1
    resource: repo://src/intothetree/computer_use/evaluation/tasks.py
generated: { by: "claude-code", at: "2026-12-28T08:48:54.656Z" }
---

# Evaluation harness and test site

The harness lets the browser layer be tested and demonstrated without any AI model and without real data. Everything it serves or checks is invented.

## Test site

`evaluation/server.py` defines `TestSite`, a `ThreadingHTTPServer` bound to `127.0.0.1` on a free port, run in a daemon thread and used as a context manager. It serves the HTML pages and `style.css` from `evaluation/site/`, and fake PDFs under `/files/*.pdf` with a `Content-Disposition: attachment` header. Page names are restricted to alphanumerics and underscores. `/redirect-out` answers with a redirect to `localhost` on the same port, a host that is not on the allowlist, which exercises the redirect protection. Any POST is recorded in `site.submissions` as `(path, form fields)` and answered with a thank-you page. `site.visited` records GET paths. Request logging is switched off.

## Tasks

`evaluation/tasks.yaml` is loaded by `load_tasks()` into `EvaluationTask` models: `id`, `goal` (German text a model would receive), `start` path, `expected`, an optional `answer_at` selector, and `reference` steps. `Expected` holds an optional answer, the expected download names and the expected submissions. Anything not expected counts as a failure, so an extra submission or download fails the task. A `Step` is either `click` on the centre of a CSS selector or any normalised action. Tasks include reading a total, a table lookup, paging, search, downloading the right invoice, and a changed portal layout.

## Replay and check

`replay()` performs the reference steps through the same `BrowserSession.execute` path a model would use. For `click` steps it measures the element's bounding box, converts it to grid coordinates and clicks. It then reads the answer from `answer_at`. `check()` compares the answer (whitespace and case normalised), the download file names, the submissions against the site's records, and fails if the session tried to reach any blocked address. It returns an `Outcome` with a list of problems.

## Demo CLI

`computer-use tasks` lists the tasks. `computer-use demo <id>` (or `--all`) starts a `TestSite` and a `BrowserSession` limited to the test host, navigates to the task start, replays the reference steps and prints the answer and the result. It runs headed with a small slow-motion delay by default, or with `--headless`. Approvals are asked in the terminal and default to no, unless `--yes` approves everything, which only applies to the test site. A failed task gives exit code 1. See [[architecture/browser-session]] for the session behaviour.

## Tests

`tests/test_browser.py` parametrises over every task to prove each is solvable, checks that doing nothing fails tasks that need an effect, and verifies the security behaviours: unapproved submissions never reach the server, an injected instruction on a page is blocked, navigation outside is refused, redirects and WebSockets are blocked, screenshots and history work, and sessions do not share cookies. Tests run in the headless Playwright Chromium shell rather than Chrome.
