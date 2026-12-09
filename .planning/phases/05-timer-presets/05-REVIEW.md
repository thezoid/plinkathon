---
phase: 05-timer-presets
reviewed: 2026-12-09T00:00:00Z
depth: standard
iteration: 3
files_reviewed: 20
files_reviewed_list:
  - plinkathon/presets.py
  - plinkathon/config.py
  - plinkathon/engine.py
  - plinkathon/outputs.py
  - plinkathon/templates.py
  - plinkathon/static/presets.js
  - plinkathon/static/resend.js
  - plinkathon/static/dashboard.js
  - plinkathon/static/dashboard.html
  - plinkathon/static/dashboard.css
  - packaging/smokeTest.ps1
  - tests/test_delivery.py
  - tests/test_presets.py
  - tests/checkPresets.py
  - tests/checkResend.py
  - tests/checkResendKit.py
  - tests/checkResendCopy.py
  - README.md
  - docs/architecture.md
  - docs/decisions.md
findings:
  critical: 0
  warning: 2
  info: 1
  total: 3
  necessity: 0
status: issues_found
---

# Phase 5: Code Review Report (iteration 3)

**Reviewed:** 2026-12-09
**Depth:** standard
**Files Reviewed:** 20 (source, tests, check scripts and docs changed since the merge base with gsd/phase-04-bigger-moments, outside .planning)
**Status:** issues_found

## Summary

Re-read after the iteration 2 fixes (71eb90a, 7265fa4, 872aae5, e859622). All four iteration 2 findings are fixed as described. The sticky `mayHaveApplied` flag now survives a refused resend, `attempt` turns unbuildable and locally refused requests into records, and the Retries text matches the README. Verified: `.venv/Scripts/python.exe -m pytest -q -p no:cacheprovider` gives 417 passed, 2 skipped; `tests/checkResend.py` and `tests/checkPresets.py` pass in headless Chromium. No em dashes, no personal paths and no AI attribution in the changed files, and every new source file carries the SPDX line. No Critical issues, no necessity findings.

Two warnings remain. One is a live path where `deliver` still raises (the iteration 2 fix closed the error classes it measured, but the request is built outside the `try`), measured end to end. The other is a decision record whose "narrower option" now describes a change that would break "outputs never raise". One Info item covers stale handoff numbers.

## Warnings

### WR-01: A viewer name with a lone surrogate kills the dispatch task, so `deliver` still raises and the result shows "sending" forever

**File:** `plinkathon/outputs.py:75` (`buildRequest` call outside the `try`), reached from `plinkathon/engine.py:351`; root cause at `plinkathon/events.py:124`
**Issue:** CLAUDE.md invariant 6 and the `deliver` docstring say outputs never raise. `deliver` calls `buildRequest(target, values, secret)` before any `try`, and `attempt`'s new `except (httpx.InvalidURL, ValueError)` only covers `client.request`. A text that cannot be encoded as UTF-8 raises from `buildRequest` itself, in `quote(...)` for a URL template and in `.encode()` for a non-JSON body template. Measured two ways:
* Directly through `OutputDispatcher.deliver` on a `MockTransport` with `user = "a\ud800b"`: the "Simple GET link" preset shape (`...?u={user}`) and a `text/plain` body (`u={user}`) both raise `UnicodeEncodeError`. A JSON body is safe because `json.dumps` escapes the surrogate.
* Through the app: `POST /api/events` with the raw JSON body `{"type":"sub","user":"a\ud800b"}` returns 200 `accepted` (`events.py` only strips the name). The next tick logs "Task exception was never retrieved" for `Engine.sendTo`, no delivery record, health entry or log line is written, and `GET /api/results` then returns a 500 because Starlette cannot encode the entry.
Reaching it needs the API token (or an intake path that passes a name through), so it is not a remote attack, but a single bad name also breaks the dashboard's results list until the entry ages out. The behavior predates the phase; it is reported here because this phase's two fix iterations were specifically about making `deliver` total, and the preset flow makes URL templates with `{user}` common.
**Fix:** Two small changes, either is worthwhile and the first is the safer one.
1. In `deliver`, build the request inside the guard:
```python
try:
    request = buildRequest(target, values, secret)
except ValueError as err:  # UnicodeError is a ValueError
    return {"ok": False, "status": None, "error": f"the request could not be built: {err}. Check the URL, Headers and Body.", "attempts": 0, "ms": 0, "mayHaveApplied": False}
```
2. At intake, drop what cannot be encoded: `event.user.encode("utf-8", "replace").decode("utf-8")` (or `errors="ignore"`) in `events.py:124`, so the name is clean for the log, `/api/results`, `/ws` and OBS as well.
Add a test next to `testARequestThatCannotBeBuiltIsARecordNotAnException` with a surrogate in `user` for a GET URL and a text body.

### WR-02: Decision 20's "narrower option" for the timeout rule would now remove the catch-all and let `attempt` raise

**File:** `docs/decisions.md` (decision 20, owner question 3)
**Issue:** The record says the narrower option is "to drop the `httpx.TimeoutException` and `httpx.HTTPError` clauses in `OutputDispatcher.attempt` and give the three timer presets `retries: 0`". After the iteration 1 and 2 fixes, `except httpx.HTTPError` (`outputs.py:116`) is the only clause that catches `ReadError`, `WriteError`, `RemoteProtocolError`, `DecodingError` and `ReadTimeout`/`WriteTimeout` (the `TimeoutException` clause sits above it and the ConnectTimeout/PoolTimeout/ConnectError clauses only cover the never-connected cases). Deleting both clauses as written leaves those errors uncaught, so `deliver` raises again and a dispatch task dies, which is the defect WR-02 of iteration 2 fixed. The owner is told this is a one-step reversal, so the instruction is a trap.
**Fix:** Reword option 3 so the catch-all stays: "make the `httpx.TimeoutException` and `httpx.HTTPError` clauses in `OutputDispatcher.attempt` return `final: False` (keep `maybeApplied: True`), and give the three timer presets `retries: 0`". Optionally add `resendSafe` into the `final` expression only, as the handoff already suggests for `retryable`.

## Info

### IN-01: Handoff status rows are pinned to a commit before the review fixes and one line still describes the old retry rule

**File:** `docs/handoff.md:13` and `docs/handoff.md:40-42`
**Issue:** Line 13 says `resendSafe` means "without it nothing retries after a read or write timeout". Since b1a59fb a reset or dropped connection is not retried either, and the README, architecture notes, decision 20 and the Retries field text all say so. The Verified rows name commit `50d27b8` with 395 passed and `checkResend.py` at 22 ok, while the tree now runs 417 passed and `checkResend.py` has more checks. The frozen exe smoke test (54 checks) was last run before `outputs.py`, `engine.py`, `resend.js` and `config.py` changed, and the row does not say so. CLAUDE.md "Done means" asks for the handoff status to be refreshed.
**Fix:** Change line 13 to "without it nothing retries after a timeout waiting for an answer, a reset or a dropped connection". Add a sentence to the three Phase 5 rows saying the review fixes landed after `50d27b8` and give the current counts (417 passed and 2 skipped; the `checkResend.py` and `checkPresets.py` runs at the final commit), or rerun `packaging\smokeTest.ps1 -Build` at the final commit and update the commit named in the exe row.

_Reviewed: 2026-12-09_
_Reviewer: gsd-code-reviewer_
_Depth: standard_
