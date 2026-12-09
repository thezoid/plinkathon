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

## Iteration 2

**Fixed at:** 2026-12-09
**Source review:** .planning/phases/05-timer-presets/05-REVIEW.md (iteration 2)
**Iteration:** 2

**Summary:**
- Findings in scope: 4 (fix scope: all)
- Fixed: 4
- Skipped: 0
- Status: all_fixed

### Fixed Issues

#### WR-01: A resend that fails before sending erases the "may have applied" flag from the earlier try

**Files modified:** `plinkathon/engine.py`, `tests/conftest.py`, `tests/test_delivery.py`, `docs/architecture.md`
**Commit:** 71eb90a
**Status:** fixed: requires human verification (state handling)
**Applied fix:** `Engine.sendTo` reads the record it is about to replace. When that record was a failure whose `mayHaveApplied` is not false (a missing flag counts as maybe) and the new record also failed, the new record keeps `mayHaveApplied` true. A success still clears everything. The `Receiver` test double gained a `raises` attribute so a test can switch from a 500 answer to a refused connection. Two new tests: a 500 followed by a refused resend keeps the flag (checked live and after a restart, and it fails without the engine change), and a refused try followed by a refused resend stays false.

#### WR-02: `deliver` raises for a bad URL or a non-ASCII header value, breaking "outputs never raise"

**Files modified:** `plinkathon/outputs.py`, `tests/test_delivery.py`, `docs/architecture.md`
**Commit:** 7265fa4
**Status:** fixed: requires human verification (error handling)
**Applied fix:** `attempt` now catches `httpx.InvalidURL` and `ValueError` (which covers `UnicodeError`) first and returns a final record with `mayHaveApplied` false and the text "the request could not be built: ... Check the URL and Headers." Tests cover `http://[::1/x`, `http://` and a header with an accented letter through `deliver`, plus `POST /api/outputs/test` with the accented header returning a record instead of a 500. All four fail without the change. The `http://` case fails only after `MockTransport` has answered (httpx extracts cookies afterwards), so that case does not assert the handler was never called.

#### IN-01: Failures raised before any byte is sent are classed as "may have applied"

**Files modified:** `plinkathon/outputs.py`, `tests/test_delivery.py`, `docs/architecture.md`
**Commit:** 872aae5
**Applied fix:** `httpx.LocalProtocolError` and `httpx.UnsupportedProtocol` get their own clause: final, `mayHaveApplied` false, and the text "the request was refused before it was sent. Check the URL and Headers for stray characters." The exception text is deliberately left out of the record because h11 can quote the offending header value, which may be a pasted key. Tests cover both classes and fail without the change.

#### IN-02: The Retries field description does not mention dropped connections

**Files modified:** `plinkathon/config.py`, `tests/test_delivery.py`, `.planning/phases/05-timer-presets/05-UI-SPEC.md`
**Commit:** e859622
**Applied fix:** Description now reads "After no answer in time, or a dropped or reset connection, it tries again only when Safe to resend is on, since the first try may have added the time." The pinned sentence in `testOutputCardFieldOrderAndCopy` and the copy row in the UI spec were updated to match. No check script pinned the old text.

### Skipped Issues

None. No Tier 3 finding was in this review.

### Verification

Ran in the main checkout (the repo's `.venv` and the browser scripts need it), on branch `gsd/phase-05-timer-presets`, not an isolated worktree. No temp branch or recovery sentinel was created.

* `.venv/Scripts/python.exe -m pytest -q -p no:cacheprovider`: 417 passed, 2 skipped (409 passed at the start of this iteration, plus 8 new test cases).
* `python tests/checkResend.py` (system Python, which also runs `checkResendKit.py` and `checkResendCopy.py`): all checks passed.
* `python tests/checkPresets.py` (system Python): all checks passed.
* No em dashes in touched files. Scripts used scratch data folders and free ports; the owner's copy on port 8777 was not touched.

_Fixed: 2026-12-09_
_Fixer: gsd-code-fixer_
_Iteration: 2_

## Iteration 3

**Fixed at:** 2026-12-09
**Source review:** .planning/phases/05-timer-presets/05-REVIEW.md (iteration 3)
**Iteration:** 3

**Summary:**
- Findings in scope: 3 (fix scope: all)
- Fixed: 3
- Skipped: 0
- Status: all_fixed

### Fixed Issues

#### WR-01: A viewer name with a lone surrogate kills the dispatch task, so `deliver` still raises and the result shows "sending" forever

**Files modified:** `plinkathon/outputs.py`, `plinkathon/events.py`, `tests/test_delivery.py`, `tests/test_api.py`, `docs/architecture.md`
**Commits:** 8696b40 (`deliver`), 3138196 (intake)
**Status:** fixed: requires human verification (error handling)
**Applied fix:** Both changes the reviewer suggested, as two commits. `deliver` now builds the request inside a `try` and returns a failed record (`attempts` 0, `mayHaveApplied` false, "the request could not be built: ... Check the URL, Headers and Body.") on a `ValueError`, which covers `UnicodeEncodeError`. Intake now passes `user` through `encodable` in `events.py`, which drops characters UTF-8 cannot hold. The same helper is applied to `source`, because `source` is a caller-supplied string that reaches the same entry, `/api/results` and `/ws`. Tests: `testANameThatCannotBeEncodedIsARecordNotAnException` (a GET URL template and a text body, both fail without the change) and `testViewerNameWithALoneSurrogateIsCleanedAtIntake` (a raw JSON body with `\ud800`, checks the output receives `u=ab` and `GET /api/results` answers 200 with user `ab`; fails without the change). The architecture note lists the new "cannot be built" case.

#### WR-02: Decision 20's "narrower option" for the timeout rule would now remove the catch-all and let `attempt` raise

**Files modified:** `docs/decisions.md`
**Commit:** 3a14d03
**Applied fix:** Option 3 now says to make the `httpx.TimeoutException` and `httpx.HTTPError` clauses return `final` false (keeping `maybeApplied` true) and give the three timer presets `retries: 0`, and states that the clauses must stay because `except httpx.HTTPError` is the only catch for read, write, protocol and decoding errors.

#### IN-01: Handoff status rows are pinned to a commit before the review fixes and one line still describes the old retry rule

**Files modified:** `docs/handoff.md`
**Commit:** 0bdfa30
**Applied fix:** The `resendSafe` sentence now names a timeout waiting for an answer, a reset and a dropped connection. The Phase 5 tests and browser rows name the review fix commit `3a14d03` with the current counts (420 passed, 2 skipped; `checkResend.py` 23 ok, `checkPresets.py` 26 ok). The exe row now says it was last run at `50d27b8`, before the review fixes, and that `packaging\smokeTest.ps1 -Build` should be rerun before a release. The exe smoke test was not rerun here: it builds a zip and is a release step, so the row says so instead.

### Skipped Issues

None. No Tier 3 finding was in this review.

### Verification

Ran in the main checkout (the repo's `.venv` and the browser scripts need it), on branch `gsd/phase-05-timer-presets`, not an isolated worktree. No temp branch or recovery sentinel was created.

* `.venv/Scripts/python.exe -m pytest -q -p no:cacheprovider`: 420 passed, 2 skipped (417 passed at the start of this iteration, plus 3 new test cases).
* `python tests/checkResend.py` and `python tests/checkPresets.py` (system Python): all checks passed.
* No em dashes in touched files. Scripts used scratch data folders and free ports; the owner's copy on port 8777 was not touched.

_Fixed: 2026-12-09_
_Fixer: gsd-code-fixer_
_Iteration: 3_
