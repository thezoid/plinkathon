---
phase: 05-timer-presets
reviewed: 2026-12-09T00:00:00Z
depth: standard
files_reviewed: 18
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
  - README.md
  - docs/architecture.md
  - docs/decisions.md
findings:
  critical: 0
  warning: 2
  info: 2
  total: 4
  necessity: 0
status: issues_found
---

# Phase 5: Code Review Report

**Reviewed:** 2026-12-09
**Depth:** standard
**Files Reviewed:** 18
**Status:** issues_found

## Summary

Scope was the files changed since the merge base with gsd/phase-04-bigger-moments, outside .planning. The preset data, the skip rule, the `{dropGuid}` template value, the schema-driven Add output list and the resend dialog are consistent with each other and with the documented invariants. Output text reaches the page through `el(...)` text and attributes, and the only link is gated to https. The suite passes (395 passed, 2 skipped).

The weak spot is the safe-delivery rule, the phase's headline feature. It guards only the timeout exceptions, so other "request went out, no answer" failures still retry and can add time twice. A skipped result also overwrites a target's failure state. No Critical issues.

## Warnings

### WR-01: Retry after a reset or dropped connection can still add time twice

**File:** `plinkathon/outputs.py:99-106`
**Issue:** `attempt` treats only `httpx.TimeoutException` as "the request may have been applied". Every other `httpx.HTTPError` falls into the last `except` and returns `final: False`, so it is retried even when Safe to resend is off. `httpx.ReadError`, `httpx.RemoteProtocolError` (server disconnected without a response) and `httpx.WriteError` happen after the request was sent or partly sent. A timer that applies the add and then resets the connection, or restarts, gets the same request again. The docs say "connection errors ... still retry", but that bundles refused connections, which are safe, with resets after send, which are not.

The same reasoning applies to 5xx. A cloud gateway answering 502 or 504 (Stagetimer is the one cloud preset) says nothing about whether the upstream applied the add. `retryable` treats every 5xx as retryable regardless of `resendSafe`. `docs/decisions.md` item 20 and the Retries field description state this as intended, so treat that half as a judgment call. The exception half contradicts the stated goal of the phase.
**Fix:** Retry freely only where nothing could have been sent, and make everything else final unless `resendSafe`:
```python
neverSent = (httpx.ConnectError, httpx.ConnectTimeout, httpx.PoolTimeout)
...
except neverSent as err:
    return {"ok": False, "error": describeHttpError(err), "final": False}
except httpx.HTTPError as err:
    # Request may have reached the timer (read/write error, dropped connection).
    return {"ok": False, "error": describeHttpError(err) + ("" if target.resendSafe else notRetriedText), "final": not target.resendSafe}
```
Add a test in `tests/test_delivery.py` next to the timeout cases that raises `httpx.ReadError` and `httpx.RemoteProtocolError` and asserts one call when `resendSafe` is false. Update the "Connection errors ... still retry" wording in `docs/architecture.md` and `README.md` to match. For 5xx, either leave it as decided or add a note that a gateway 5xx can double add.

### WR-02: A skipped result clears a failing output's health

**File:** `plinkathon/engine.py:353`
**Issue:** `sendTo` records `targetHealth[target.name] = {"ok": record["ok"], ...}` for every record. A skipped record is `ok: True, error: None`, so a 0 second result (for example a 0x slot) sets the target healthy without anything having been sent. `statusView` builds the failing list from `targetHealth[...]["ok"] is False`, so the dashboard's failing-outputs indicator disappears while the timer is still down. The next real delivery shows the failure again, but in between the streamer is told everything is fine. This breaks the documented claim in `docs/architecture.md` that a skipped record is not treated as anything that looks for failures: it counts as a success.
**Fix:** Leave health untouched when nothing was attempted:
```python
if not record.get("skipped"):
    self.targetHealth[target.name] = {"ok": record["ok"], "at": record["at"], "error": record["error"]}
```
Add an Engine test: fail a delivery, deliver a skipped one, and assert the target is still in `statusView()["failing"]`.

## Info

### IN-01: Resend warning claims the time "may already have been added" for failures where it cannot have been

**File:** `plinkathon/static/resend.js:25-28`
**Issue:** `resendText` says each caution output "may already have added this time, even though the send looked like it failed". `caution` is every failed, not Safe to resend record. That includes a refused connection ("could not connect"), a 4xx and a connect timeout, where nothing was applied. `tests/checkResend.py` bakes this in: its expected dialog shows the warning together with "last try: could not connect". Streamers will learn to click through the dialog, which weakens it for the real timeout case. The error text needed to tell them apart is already on the record.
**Fix:** Warn only for records whose error ends with `notRetriedText` or that carry an HTTP 5xx or a read error, or add a boolean such as `mayHaveApplied` to the delivery record in `Engine.sendTo` and have `resendTargets` filter on it. Keep the current text for those records only.

### IN-02: `presets` fallback does not cover the code that follows it

**File:** `plinkathon/static/dashboard.js:701-720` (with `plinkathon/static/presets.js:25-33`)
**Issue:** `const presets = prop.presets || []` suggests an objectList without presets is tolerated, but `fillPresetNote(presetNote, chosenPreset())` then runs with `undefined`, and `preset.check` throws a TypeError that aborts rendering the whole outputs form. The Add handler would fail the same way on `preset.target`. Today the server always sends the list and only the outputs list uses the widget, so it is not reachable. The guard is half done and gives false confidence if a second objectList is added.
**Fix:** Either drop the `|| []` and let a missing list fail loudly, or guard `chosenPreset()` in `fillPresetNote` and in the Add handler (`if (!preset) return;`).

_Reviewed: 2026-12-09_
_Reviewer: gsd-code-reviewer_
_Depth: standard_
