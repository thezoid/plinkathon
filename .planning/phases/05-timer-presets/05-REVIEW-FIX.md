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

## UI fixes

Source: `05-UI-REVIEW.md`, "Top 3 Priority Fixes" and the smaller items under them. The audit found no BLOCKER; all three top fixes are WARNING. Each fix is its own commit on `gsd/phase-05-timer-presets`.

**Summary:**
- In scope: 3 top fixes, 3 smaller items
- Fixed: 4 (the 3 top fixes and the Mix It Up link)
- Kept as the spec words them: 2 (the `retries` and `skipZero` descriptions)

### UI-1: Resend warning skipped refused connections and 4xx answers

**Files modified:** `plinkathon/static/resend.js`, `tests/checkResend.py`, `README.md`, `docs/architecture.md`, `docs/decisions.md`
**Commit:** a36e684
**Status:** fixed: requires human verification (behaviour change in a safety warning)
**Applied fix:** The contract was restored, not the deviation recorded. `resendTargets` now cautions every failed target with Safe to resend off, whatever the reason, as 05-UI-SPEC (Recent results, steps 1 and 2) and CONTEXT say. The dashboard no longer reads `mayHaveApplied`, so a saved or edited record cannot switch the warning off; the server still writes the flag and its sticky rule is untouched, and nothing in the dashboard consumes it now (a later cleanup could remove it, not done here to keep the fix narrow). `checkRefusedConnection` now expects the dialog, Don't resend sending nothing, and Resend result sending one request. README, the architecture note and decision 20 no longer say a refused connection resends without asking. Cost of this choice: one extra confirmation after a refused connection; the dialog text says "may already have added this time", which is cautious for that case, and the last-try line names the real error.

### UI-2: Add-output toast not dismissible and covers fields for 7 s

**Files modified:** `plinkathon/static/dashboard.js`, `plinkathon/static/dashboard.css`, `plinkathon/static/dashboard.html`, `tests/checkPresets.py`, `05-UI-SPEC.md`
**Commit:** 3224210
**Status:** fixed
**Applied fix:** A click on any toast hides it (`hideToast`, `pointer-events: auto` and a pointer cursor only while it shows, a hover title "Click to dismiss"). The 7000 ms length stays because the spec fixes it; the review allowed either shortening or moving. `checkPresets.py` checks the click. The spec records the click. Screenshots at 1280 px before and after the click were looked at.

### UI-3: Output cards read as long, gappy forms

**Files modified:** `plinkathon/static/dashboard.css`, `05-UI-SPEC.md`
**Commit:** 9d9b44b
**Status:** fixed
**Applied fix:** `.outputCard .fieldGrid` uses 220px minimum columns (other tabs keep 280px). The review's alternative, a shared row for the two switches, was not taken because the schema field order is fixed by the spec and a test. At 1280 px Name, On, Send when and Method now share a row and the four settings from Sign with HMAC to Retries share the next; only Safe to resend sits alone. A Subathon Manager card went from about 1104 px to about 1038 px; the rest of the height is the Body box and the variable chips, which are existing. The spec records the choice. Headers still sits alone in its row.

### UI-4: Mix It Up id hint printed the address as plain text

**Files modified:** `plinkathon/static/presets.js`, `tests/checkPresets.py`
**Commit:** 03faff7
**Status:** fixed
**Applied fix:** Help lines now draw an `http://localhost:port/...` address as a link (`target="_blank"`, `rel="noopener"`), so it can be clicked or selected whole. Only that one pattern becomes a link; everything else stays text, and the docs link rule (https only) is unchanged. `checkPresets.py` checks the link for each preset (one for Mix It Up, none for the others).

### Skipped Issues

**`retries` description runs four lines at 560 px.** Kept. The second sentence explains why Safe to resend changes what retries do, and 05-UI-SPEC (open question 3) says to drop it only if the narrower retry rule is chosen. Shortening it now would make the field misleading.

**`skipZero` description names Subathon Manager on a Stagetimer card.** Kept. The sentence is the spec's and a test's wording, and Subathon Manager is given as the example of a timer that turns 0 into a default amount, which is the reason to turn the switch on.

### UI fixes verification

Ran in the main checkout (the repo's `.venv` and the browser scripts need it), not an isolated worktree, on `gsd/phase-05-timer-presets`.

* `.venv/Scripts/python.exe -m pytest -q -p no:cacheprovider`: 423 passed, 2 skipped, after each commit.
* `python tests/checkPresets.py` (30 ok) and `python tests/checkResend.py` (25 ok) pass; every other stand-alone `tests/check*.py` script also passes (`checkExport`, `checkGhosts`, `checkIdle`, `checkMoments`, `checkMomentsDashboard`, `checkSlotEffects`, `checkSlotTable`, `checkSounds`, `checkSoundsDashboard`, `checkZoom`).
* `packaging\smokeTest.ps1 -Build` in Windows PowerShell 5.1.26100.9818 and `pwsh -NoProfile -File packaging\smokeTest.ps1` in PowerShell 7.6.10, from a clean tree at `03faff7`: 54 ok and 0 FAIL each, ending `smoke ok: plinkathon-v0.2.0-windows.zip, commit 03faff7`.
* Screenshots of the toast, the Subathon Manager card at 1280 and 560 px and the Mix It Up note were looked at by the agent. Scripts used scratch data folders and free ports, stopped by exact PID; the owner's copy on port 8777, its folder, the repo's data folder, the real `%LOCALAPPDATA%\Plinkathon` folder and OBS were not touched.

_Fixed: 2026-12-09_
_Fixer: gsd-code-fixer_
_Iteration: UI fixes_

