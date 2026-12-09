---
phase: 05-timer-presets
reviewed: 2026-12-09T00:00:00Z
depth: standard
iteration: 2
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
  info: 2
  total: 4
  necessity: 0
status: issues_found
---

# Phase 5: Code Review Report (iteration 2)

**Reviewed:** 2026-12-09
**Depth:** standard
**Files Reviewed:** 18 source files plus the resend check scripts and docs
**Status:** issues_found

## Summary

Scope was the files changed since the merge base with gsd/phase-04-bigger-moments, outside .planning, re-read after the iteration 1 fixes (commits b1a59fb, b2a9b9f, 9b78e8a, 1893378). The four iteration 1 findings are fixed as described: reset and dropped connections no longer retry for an output that is not Safe to resend, a skipped record no longer touches target health, the `mayHaveApplied` flag narrows the resend warning, and the preset fallback is complete. The suite passes (409 passed, 2 skipped). No Critical issues, no necessity findings.

The two remaining warnings are both about the safe-delivery rule, the phase's headline feature. The new `mayHaveApplied` flag is not carried across a resend, so a second failed try can erase the warning the first one earned. Separately, `OutputDispatcher.deliver` still raises for a malformed URL or a non-ASCII header value, which the two presets that ask the streamer to paste a value into the URL or a header make easier to hit.

## Warnings

### WR-01: A resend that fails before sending erases the "may have applied" flag from the earlier try

**File:** `plinkathon/engine.py:350-352` (with `plinkathon/outputs.py:84-86` and `plinkathon/static/resend.js:17-19`)
**Issue:** `Engine.sendTo` replaces `entry["deliveries"][target.name]` with the new record. `mayHaveApplied` is sticky only across the tries inside one `deliver` call. Trace: a Subathon Manager result times out waiting for an answer (`mayHaveApplied: True`, not retried). The streamer sees the warning, confirms the resend, and the timer is now down, so the resend gets a refused connection (`mayHaveApplied: False`). The record now says the timer cannot have acted. The next "Resend failed" click shows no warning and sends the same result a third time. The first try may already have added the time, so the time can still be added twice, which is the exact outcome the dialog exists to prevent. `loadLog` restores whatever the latest line says, so a restart does not bring the warning back.
**Fix:** Carry the flag forward when a previous failed record for the same target says it may have applied. In `Engine.sendTo`:
```python
previous = entry["deliveries"].get(target.name)
record = await self.outputs.deliver(...)
if previous and not previous.get("ok") and previous.get("mayHaveApplied") is not False and not record["ok"]:
    record["mayHaveApplied"] = True   # an earlier try may have been applied and this one does not change that
```
Treat a missing flag on the old record like the dashboard does (maybe). A success clears everything, so only failed-after-failed needs the rule. Add an Engine test: 500, then resend against a closed port, then assert `resendTargets` style state still carries `mayHaveApplied` true (or assert the record from `/api/results`).

### WR-02: `deliver` raises for a bad URL or a non-ASCII header value, breaking "outputs never raise"

**File:** `plinkathon/outputs.py:86-110` (`attempt`), reached from `plinkathon/engine.py:350` and `plinkathon/engine.py:386`
**Issue:** CLAUDE.md invariant 6 and the `deliver` docstring say `deliver` never raises. `attempt` only catches `httpx.HTTPError`. Two input classes raise something else, and both were measured through `OutputDispatcher.deliver` on a `MockTransport`:
* A URL that passes the `http://` prefix check but does not parse: `http://` raises `ValueError: unknown url type: '/'`, and `http://[::1/x` raises `httpx.InvalidURL`.
* A header value with a non-ASCII character, such as a smart quote or an accented letter inside a pasted key (`Authorization: Bearer k<e acute>y`), raises `UnicodeEncodeError`.

The Mix It Up and Stagetimer presets both tell the streamer to paste a value into the URL or the Headers box, so a copy from a web page that carries a stray character is the expected way to hit this. The effect: a dispatch task dies with no delivery record, no health update and no log line, so the result list shows "sending" forever and Python prints "Task exception was never retrieved". `POST /api/outputs/test` returns a 500 instead of a readable error. The behaviour predates this phase, but this phase rewrote `attempt` and the preset flow made the inputs more likely.
**Fix:** Catch the build errors in `attempt` and report them as a failure that nothing was sent for:
```python
except (httpx.InvalidURL, ValueError, UnicodeError) as err:
    return {"ok": False, "error": f"the request could not be built: {err}. Check the URL and Headers.", "final": True, "maybeApplied": False}
```
Place it before the `httpx.HTTPError` clause. Add tests next to the timeout cases for `http://[::1/x` and a header with a non-ASCII value, asserting a record with `ok: False` and `mayHaveApplied: False` comes back.

## Info

### IN-01: Failures raised before any byte is sent are classed as "may have applied"

**File:** `plinkathon/outputs.py:94-96`
**Issue:** The last `except httpx.HTTPError` clause treats every remaining transport error as sent. `httpx.LocalProtocolError` (h11 refuses a header value with a control character) and `httpx.UnsupportedProtocol` are raised locally before anything leaves the PC. For an output that is not Safe to resend they get final, `mayHaveApplied: True`, and the text "Not retried, because the first try may have added the time", which is wrong and sends the streamer to check a timer that was never contacted. It also shows the resend warning for a request that cannot have been applied.
**Fix:** Add `httpx.LocalProtocolError` and `httpx.UnsupportedProtocol` to the never-sent clause with `ConnectError`, and give them their own text (see WR-02). Low urgency because a control character in a header is rare.

### IN-02: The Retries field description does not mention dropped connections

**File:** `plinkathon/config.py:523-528`
**Issue:** The description says "Tries again after a refused connection or a server error. After no answer in time, it tries again only when Safe to resend is on". README, architecture and decision 20 were updated in iteration 1 to say a reset or dropped connection is also not retried, but the text the dashboard shows next to the field was not. The dashboard is where a streamer decides to turn Safe to resend on.
**Fix:** "After no answer in time, or a dropped or reset connection, it tries again only when Safe to resend is on, since the first try may have added the time." Update any test or check script that pins the old sentence.

_Reviewed: 2026-12-09_
_Reviewer: gsd-code-reviewer_
_Depth: standard_
