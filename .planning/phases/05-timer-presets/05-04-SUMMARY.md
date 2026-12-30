---
phase: 05-timer-presets
plan: 04
subsystem: dashboard-resend
tags: [dashboard, resend, confirm-dialog, skipped, playwright]

requires:
  - phase: 05-timer-presets
    provides: skipZero, resendSafe and the skipped delivery record (plan 05-02), the presets dashboard and helper script style (plan 05-03)
provides:
  - plinkathon/static/resend.js with isFailedRecord, resendTargets, joinNames, resendTitle, resendText and skippedCopy
  - Resend failed asks first, in the confirm dialog, when an output that failed is not marked Safe to resend
  - a neutral "{name} skipped" badge, the skipped Send test copy and no failure toast for a skip
  - confirmAction with a cancel label and a returnValue reset
  - tests/checkResend.py (with two helper modules), a headless Chromium check with screenshots for UAT
affects: [05-05]

actuals:
  tokens: 9000
  tasks: 2
  commits: 2
plan_head_before: fb9150bfec2815533d331c0e90519753f0613654
plan_head_after: 077d40e6f6554f69d935904b9ca483eceb7d6d97
commits: 2

tech-stack:
  added: []
  patterns:
    - "The dashboard decides alone from the saved settings what the server would resend; the resend route is unchanged"
    - "A classic helper script that builds strings only, never HTML, and shares dashboard.js's global scope"

key-files:
  created:
    - plinkathon/static/resend.js
    - tests/checkResend.py
    - tests/checkResendKit.py
    - tests/checkResendCopy.py
  modified:
    - plinkathon/static/dashboard.js
    - plinkathon/static/dashboard.html
    - plinkathon/static/dashboard.css

key-decisions:
  - "The warning set comes from ui.saved (never the draft), mirroring Engine.resend, which walks every saved target on or off"
  - "confirmAction clears returnValue before showModal, which also protects the Remove and Reset dialogs"

requirements-completed: [TMR-04, TMR-01]

coverage:
  - id: D1
    description: "Resend failed on a failed output that is not Safe to resend opens 'Resend to {name}?' with the may-have-added warning and the last error, Don't resend focused, and Resend result sends exactly one request"
    requirement: TMR-04
    verification:
      - kind: e2e
        ref: "tests/checkResend.py#checkDialog"
        status: pass
      - kind: e2e
        ref: "tests/checkResend.py#checkResendConfirmed"
        status: pass
    human_judgment: false
  - id: D2
    description: "Don't resend, Escape and a dialog closed with no choice send nothing, even after an earlier dialog was confirmed"
    requirement: TMR-04
    verification:
      - kind: e2e
        ref: "tests/checkResend.py#checkEscapeAfterConfirm"
        status: pass
      - kind: e2e
        ref: "tests/checkResend.py#checkStaleReturnValue"
        status: pass
    human_judgment: false
  - id: D3
    description: "The warning follows the saved settings: an unsaved Safe to resend switch still warns, and a saved one resends at once with no dialog"
    requirement: TMR-04
    verification:
      - kind: e2e
        ref: "tests/checkResend.py#checkUnsavedEdit"
        status: pass
      - kind: e2e
        ref: "tests/checkResend.py#checkSafeResend"
        status: pass
    human_judgment: false
  - id: D4
    description: "A skipped delivery shows a neutral '{name} skipped' badge with its reason, never a Resend failed button or the failure toast, also after a reload; a skipped Send test says why in the neutral card look"
    requirement: TMR-01
    verification:
      - kind: e2e
        ref: "tests/checkResendCopy.py#checkSkipped"
        status: pass
      - kind: e2e
        ref: "tests/checkResendCopy.py#checkSkippedTest"
        status: pass
      - kind: e2e
        ref: "tests/checkResendCopy.py#checkMixedRow"
        status: pass
    human_judgment: false
  - id: D5
    description: "The title names one output, two with 'and' and three or more as a count; the text names only the unsafe outputs; 40 character names and 160 character errors wrap inside the dialog at 560 px; the Remove dialog keeps Cancel"
    requirement: TMR-04
    verification:
      - kind: e2e
        ref: "tests/checkResendCopy.py#checkCopyHelpers"
        status: pass
      - kind: e2e
        ref: "tests/checkResendCopy.py#checkTwoOutputs"
        status: pass
      - kind: e2e
        ref: "tests/checkResendCopy.py#checkLongText"
        status: pass
      - kind: e2e
        ref: "tests/checkResend.py#checkRemoveDialog"
        status: pass
    human_judgment: false
  - id: D6
    description: "How the warning dialog and the skipped and failed badges look at 1280 and 560 px"
    requirement: TMR-04
    verification: []
    human_judgment: true

duration: 35min
completed: 2026-12-09
status: complete
---

# Phase 5 Plan 04: Resend warning and skipped results Summary

**Resend failed now works out what the server would resend from the saved settings and, when any of those outputs is not Safe to resend, asks first in the confirm dialog naming the outputs and their last errors; skipped deliveries read as a neutral "skipped" badge and are never offered for resend.**

## Performance

- **Duration:** about 35 min
- **Completed:** 2026-12-09
- **Tasks:** 2 of 2
- **Files modified:** 7 (4 created)
- **Tests:** pytest 395 passed, 2 skipped (unchanged; the new coverage is the browser check). `python tests/checkResend.py`, `python tests/checkPresets.py` and `python tests/checkExport.py`: all checks passed.

## Accomplishments

- `plinkathon/static/resend.js` (SPDX first line, no `innerHTML`): `isFailedRecord`, `resendTargets` (mirrors `Engine.resend`, returns `{ targets, caution }`), `joinNames`, `resendTitle`, `resendText` and `skippedCopy`.
- `dashboard.js`: `confirmAction(title, text, okLabel, cancelLabel)` sets the cancel label on every call and clears `returnValue` before `showModal`; `resend(entry)` asks only when the caution set is not empty ("Resend result" and "Don't resend"); Resend failed shows for `isFailedRecord` records only; both badge loops, the Send test result and the failure toast handle `skipped`. The file grew by calls only.
- `dashboard.html`: `id="confirmCancel"` (still first in the form, so it takes the focus) and the `resend.js` tag. `dashboard.css`: `#confirmText { white-space: pre-line; overflow-wrap: anywhere; }` and `#confirmTitle { overflow-wrap: anywhere; }`.
- `tests/checkResend.py` (177 lines) with `tests/checkResendKit.py` (90, shared helpers and the long-error server) and `tests/checkResendCopy.py` (81, the skipped, naming and wrapping checks), split because one file would pass 300 lines. The script's long-error server (`ThreadingHTTPServer` on a free port, a daemon thread, shut down in `finally`) is the only listener besides Plinkathon.

## Task Commits

1. **Task 1: Resend failed asks first when an output could add the time twice** - `07f8b8a` (feat)
2. **Task 2: Skipped results read as skipped, and the dialog names one, two or many outputs** - `077d40e` (feat)

## `returnValue` fix

`confirmAction` resolved with `dialog.returnValue === "ok"`, and a dialog closed without a button can keep the previous dialog's value on older Chromium (the OBS 30 era). It now sets `dialog.returnValue = ""` before `showModal()`. This also changes Remove and Reset: they now behave the same on a stale value. The Chromium used here (159) already resets the value on Escape, so the check proves the reset by closing the dialog with `close()` and no value after a confirmed one: that returns confirmed without the line and not confirmed with it (verified by removing the line once).

## Screenshots for UAT

Written by `python tests/checkResend.py --shots <folder>` (the folder defaults to a new temporary one; the run prints it):

* `resendDialogLong1280.png` and `resendDialogLong560.png`: the warning dialog for two outputs with 40 character names and a 160 character error
* `recentSkippedAndFailed1280.png`: the Recent results list with a skipped badge and a failed badge on one result

I looked at `resendDialogLong560.png` and `recentSkippedAndFailed1280.png`: names and errors wrap inside the dialog, and the skipped badge shows the neutral lilac dot beside the pink failed one. The remaining judgment (spacing, colors, copy tone) is for the owner.

## Assumptions

Provisional owner decisions from the plan, each with the one place to change it.

* **The warning is per output, not per failure reason:** a refused connection also asks (05-CONTEXT, provisional). Change: the `caution` filter in `resendTargets`.
* **The resend API resends without asking and has no confirm flag** (05-CONTEXT). The route is untouched; scripted callers are not warned (T-05-17, accepted; plan 05-05 says so in the README).
* **"Resend result" and "Don't resend"** through the optional `cancelLabel`. Change: the `confirmAction` call in `resend(entry)`.
* **One "{name}, last try: {error}" line per caution output.** Change: `resendText`.
* **Dialog text** "may already have added this time, even though the send looked like it failed. Resending could add it twice, so check your timer first." Change: `resendText`.
* **Skipped badge "{name} skipped"** with the neutral dot (the default `.badge` look; `skipped` is only a state hook) and the 05-UI-SPEC title, and the skipped Send test copy. Change: `skippedCopy` in `resend.js` and the badge text in the two loops of `renderResults`.
* **Tier 2:** the check scripts use a 5000 ms output timeout, because Windows takes about 2 seconds to refuse a connection to a closed local port and a 1000 ms timeout read as "no answer" instead of "could not connect". Revert: `target()` in `tests/checkResendKit.py`.
* **Tier 2:** a 0 second result in the check comes from every slot paying 0x with `maxQueuedBalls` 0 (a base of 0 never creates a ball), as plan 05-02 did.
* **Tier 2:** the check script is split into three files (`checkResend.py`, `checkResendKit.py`, `checkResendCopy.py`) to stay under 300 lines per file, as the plan allowed.

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 1 - Bug] The dialog title overflowed with 40 character output names**
- **Found during:** Task 2 (the 560 px wrapping check: scrollWidth 594, clientWidth 458)
- **Issue:** The plan's CSS rule covered only `#confirmText`; the h2 title ("Resend to {name} and {name}?") has no break points inside a 40 character name and pushed the dialog wider than its box.
- **Fix:** Added `#confirmTitle { overflow-wrap: anywhere; }` next to the `#confirmText` rule.
- **Files modified:** `plinkathon/static/dashboard.css`
- **Commit:** `077d40e`

Otherwise the plan ran as written. The skipped-handling edits to `dashboard.js` were made after task 1's commit so each commit holds only its own task.

## Issues Encountered

* A first run of the check failed because a failure toast from the previous test's resend landed after the skipped check began (a stale toast, not a bug). Fixed by letting that resend settle before the next test and reloading the page before each send.
* On Chromium 159 an Escape does not reproduce the stale `returnValue` bug the plan describes, so the first version of the check passed without the fix. Replaced by the `close()` form described above, which fails without the fix.

## Known Stubs

None.

## Deferred

* An output added or switched on after a result was sent shows "{name} sending" on that result for 12 seconds, though it never gets a record (existing behavior, seen in the screenshot). Not in this plan's scope.
* `ruff` is not installed in `.venv`, so no lint run (same as plans 05-01 to 05-03). `pyflakes` is not available either; the check scripts were run, which exercises every import.
* Docs (`README.md`, `docs/architecture.md`, `docs/decisions.md`, `docs/handoff.md`) do not describe the resend warning or the skipped badge yet; plan 05-05 covers them.

## Threat Flags

None beyond the plan's register. T-05-14 (text only: `textContent`, no `innerHTML` in `resend.js`, the long-error text renders as text), T-05-15 (`returnValue` reset, proved by the `close()` check) and T-05-16 (unsaved switch still warns) are covered by `tests/checkResend.py`.

## Verification

* `.venv/Scripts/python.exe -m pytest -q -p no:cacheprovider`: 395 passed, 2 skipped.
* `python tests/checkResend.py`, `python tests/checkPresets.py`, `python tests/checkExport.py`: all checks passed; `node --check` on `resend.js` and `dashboard.js` is clean.
* Acceptance greps: `function resendTargets` 1, `cancelLabel` 2, `returnValue = ""` 1, `isFailedRecord` in dashboard.js 1, `id="confirmCancel"` 1, `/static/resend.js` 1, `#confirmText` 1, `innerHTML` in resend.js 0, `skippedCopy` in dashboard.js 3, `msg.skipped` 1, `badge skipped` 2; no file is over 300 lines.
* No em dash in the changed files.
* Nothing was sent to a real timer; every output URL pointed at a closed local port or the script's own long-error server. The owner's copy on port 8777 was never touched.

## Self-Check: PASSED

_Implementer: gsd-executor_
