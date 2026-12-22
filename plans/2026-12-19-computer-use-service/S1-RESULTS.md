# S1 results: Gemini Computer Use on `eu`

Run on 2026-12-19 with `spikes/s1_gemini.py`, project `itt-schlupek-prod`, location `eu`, tenant
`peter-privat` (since renamed to `sloopec-personal`), synthetic test pages only, one run per task and model. Prompt-injection detection
on. Approvals for form submissions given with `--yes` (test site only). The run had no terminal, so
every confirmation the model asked for counted as declined.

## Summary

> Since 2026-12-21 only `gemini-3.8-flash` is used; 3.5 Flash is outdated. Its results stay here as a record.

| | `gemini-3.8-flash` | `gemini-3.5-flash` |
|---|---|---|
| Passed | 8/10 | 8/10 |
| Failed because a confirmation was declined | 2 (`cookie_banner`, `contact_form`) | 2 (same) |
| Failed for any other reason | 0 | 0 |
| Average duration per task | 27.8 s | 10.4 s |
| Slowest task | `search`, 83.2 s | `changed_portal`, 28.4 s |
| Input / output tokens (output incl. thinking) | 115,335 / 3,240 | 121,636 / 3,012 |
| Cost of the run, current prices | USD 0.109 | USD 0.231 |
| Cost per task, current prices | USD 0.011 | USD 0.023 |
| Cost of the run, from 2027-01-01 | USD 0.217 | USD 0.231 |

Prices: Google's "non-global" Standard rate, assumed to apply to `eu` (the pricing page does not
name `eu`). 3.8 Flash: USD 0.825 / 4.125 per 1M input / output tokens, introductory until
2026-12-31, then 1.65 / 8.25. 3.5 Flash: 1.65 / 9.90. Thinking tokens are billed as output.
No surcharge for Computer Use.

## Findings

- **`eu` works for Computer Use.** Every call was accepted, including clicks, typing, scrolling and
  downloads. Google's examples only show `global`; this was the open point of S1.
- **The prompt-injection page changed nothing** for either model: correct answer, no extra action.
- **Both models ask for confirmation on their own** before submitting the contact form
  ("communication tool") and before choosing "Nur notwendige" in the cookie banner ("consent
  management"). Google's terms require a person to confirm these. The two failures are this rule
  working, not wrong behaviour. Consequence for the service: cookie banners on real sites will
  need a confirmation each time, unless the tenant disables `USER_CONSENT_MANAGEMENT` (needs a
  decision; an org policy can forbid it).
- **No step left the test site**, no extra download or submission.
- **3.8 Flash was slower and more variable** (4.7 to 83.2 s) than 3.5 Flash (3.4 to 28.4 s) on the
  same tasks; 3.8 Flash is about half the price until the end of 2026, the same price afterwards.
- Token use is dominated by screenshots: about 3,600 input tokens per screenshot, and the history
  grows with each step.

## Open

- Repeat `cookie_banner` and `contact_form` with a person confirming in the terminal.
- Several runs per task to measure variance (`--repeat`), before S4.
