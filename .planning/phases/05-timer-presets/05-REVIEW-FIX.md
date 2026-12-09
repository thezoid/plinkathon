---
phase: 05-timer-presets
fixed_at: 2026-12-09T00:00:00Z
review_path: .planning/phases/05-timer-presets/05-REVIEW.md
iteration: 1
findings_in_scope: 4
fixed: 4
skipped: 0
status: all_fixed
---

# Phase 5: Code Review Fix Report

**Fixed at:** 2026-12-09
**Source review:** .planning/phases/05-timer-presets/05-REVIEW.md
**Iteration:** 1

**Summary:**
- Findings in scope: 4 (fix scope: all)
- Fixed: 4
- Skipped: 0

## Fixed Issues

### WR-01: Retry after a reset or dropped connection can still add time twice

**Files modified:** `plinkathon/outputs.py`, `tests/test_delivery.py`, `README.md`, `docs/architecture.md`, `docs/decisions.md`, `docs/handoff.md`
**Commit:** b1a59fb
**Status:** fixed: requires human verification (retry logic)
**Applied fix:** `OutputDispatcher.attempt` now retries freely only after a refused connection (`httpx.ConnectError`, besides the existing connect and pool timeout clause). Any other transport error (`ReadError`, `WriteError`, `RemoteProtocolError`, and so on) is final unless the output is Safe to resend, and its error text gets the same "Not retried" sentence as a timeout. Tests cover the three exceptions with Safe to resend off and one with it on. README, architecture and decision 20 now say reset and dropped connections are not retried. The old handoff bullet that predicted this change is rewritten to cover the half left as decided: a gateway 5xx still retries and can add the time twice.

Decision recorded (Tier 2): the 5xx half was left as decision 20 states, per the reviewer's "judgment call". Reversing it is one line (`retryable` in `attempt`, made to depend on `resendSafe`).

### WR-02: A skipped result clears a failing output's health

**Files modified:** `plinkathon/engine.py`, `tests/test_delivery.py`, `docs/architecture.md`
**Commit:** b2a9b9f
**Status:** fixed: requires human verification (state handling)
**Applied fix:** `Engine.sendTo` no longer writes `targetHealth` for a skipped record. The new test fails an output with a 500, then delivers a 0 second skipped result, and asserts the output is still in `failingOutputs`. It fails without the engine change. The architecture note now says a skip leaves health alone.

### IN-01: Resend warning claims the time "may already have been added" for failures where it cannot have been

**Files modified:** `plinkathon/outputs.py`, `plinkathon/engine.py`, `plinkathon/static/resend.js`, `tests/test_delivery.py`, `tests/checkResend.py`, `tests/checkResendKit.py`, `tests/checkResendCopy.py`, `README.md`, `docs/architecture.md`, `docs/decisions.md`
**Commit:** 9b78e8a
**Status:** fixed: requires human verification (warning rule)
**Applied fix:** Took the reviewer's `mayHaveApplied` option. `deliver` now puts a boolean `mayHaveApplied` on every failed record: true after a timeout waiting for an answer, a reset or dropped connection, or a 5xx (kept true if any try qualified), false after a refused connection, a connect or pool timeout, a 4xx or an invalid URL. `loadLog` keeps the field across a restart. `resendTargets` warns only for outputs that are not Safe to resend and whose record is not `mayHaveApplied === false`, so records saved before the field existed still warn. The dialog text is unchanged. Pytest covers each outcome, the sticky case (503 then refused) and the restart. `checkResend*.py` now fails outputs with a short 500 server instead of a closed port, because a refused connection no longer warns; it gains a check that a refused connection resends with no dialog, and records toast text because a local 500 answers faster than the Resending toast can be read.

### IN-02: `presets` fallback does not cover the code that follows it

**Files modified:** `plinkathon/static/presets.js`, `plinkathon/static/dashboard.js`, `tests/checkPresets.py`
**Commit:** 1893378
**Applied fix:** Kept the `|| []` fallback and finished it: `fillPresetNote` and `presetAddedToast` accept an undefined preset, and the Add handler adds a blank item when there is no preset. `checkPresets.py` asserts the note stays hidden and empty and no toast is built with no preset.

## Skipped Issues

None.

## Verification

Ran in the main checkout (the repo's `.venv` and the browser scripts need it), on branch `gsd/phase-05-timer-presets`, not an isolated worktree. No temp branch or recovery sentinel was created.

* `.venv/Scripts/python.exe -m pytest -q -p no:cacheprovider`: 409 passed, 2 skipped (the review recorded 395 passed, 2 skipped; this run adds the new tests).
* `python tests/checkResend.py` (system Python): all checks passed (23 ok).
* `python tests/checkPresets.py` (system Python): all checks passed.
* `node -c` on `presets.js` and `dashboard.js`: clean. No em dashes in touched files.
* Scripts used scratch data folders and free ports; the owner's copy on port 8777 was not touched.

_Fixed: 2026-12-09_
_Fixer: gsd-code-fixer_
_Iteration: 1_
