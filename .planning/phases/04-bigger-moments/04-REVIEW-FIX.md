---
phase: 04-bigger-moments
fixed_at: 2026-12-09T00:00:00Z
review_path: .planning/phases/04-bigger-moments/04-REVIEW.md
iteration: 1
findings_in_scope: 6
fixed: 6
skipped: 0
status: all_fixed
---

# Phase 4: Code Review Fix Report

**Fixed at:** 2026-12-09
**Source review:** .planning/phases/04-bigger-moments/04-REVIEW.md
**Iteration:** 1

**Summary:**
- Findings in scope: 6 (fix scope: all)
- Fixed: 6
- Skipped: 0

## Fixed Issues

### WR-01: A big ball behind another ball launches with no pause and no banner when the gap between balls is 0

**Status:** fixed: requires human verification (logic change in the launch loop)
**Files modified:** `plinkathon/engine.py`, `tests/test_moments.py`
**Commit:** c7053e6
**Applied fix:** `launchReady` now starts the hold for any big ball it reaches that has none, and announces it in the same tick, so a big ball behind a normal ball waits out its pause even with `dropSpacingMs` 0. New test `testBigBallBehindANormalBallIsHeldWithNoSpacingBetweenBalls` fails on the old engine and passes now. The `runTicks` helper yields to the loop after each tick so a launched ball's task starts and can be cancelled between runs.

### WR-02: The big entrance is chosen for a big ball that is not first

**Status:** fixed: requires human verification (logic change in the presence transition)
**Files modified:** `plinkathon/engine.py`, `plinkathon/moments.py`, `tests/test_moments.py`, `docs/architecture.md`, `docs/customizing.md`
**Commit:** eb21645
**Applied fix:** `updatePresence` picks the big sequence and the entrance hold only when the head of the queue (`nextQueued`) is the big drop. A big ball behind a normal one gets its hold at the front through the WR-01 path. `firstBigDrop` had no remaining caller, so it was removed from `moments.py` and from the two docs tables that listed it. New test `testBigGiftBehindANormalBallKeepsTheNormalEntranceAndIsAnnouncedWhenItIsNext`.

### WR-03: The keyframe validator accepts text the overlay cannot play

**Status:** fixed
**Files modified:** `plinkathon/keyframes.py`, `plinkathon/static/moments.js`, `tests/test_keyframes.py`, `tests/checkMoments.py`
**Commit:** 1ad9f56
**Applied fix:** The number, call, cubic-bezier and steps patterns compile with `re.ASCII`, and every strip and split in the validator uses ASCII whitespace only (`asciiSpace`, `spacePattern`), because CSS reads only those. This also closes the same gap for no-break spaces around a value, which the review did not name but which behaves the same way. The overlay's `customFrame` trims an easing name before it looks it up, so a padded `" smooth "` the server accepts plays as the named easing. New pytest rows cover non-ASCII digits, no-break spaces, padded easing names and a control character; eight of them fail on the old validator. `checkMoments.py` gained a browser check for a padded easing, which fails without the `moments.js` change.

### IN-01: `presenceSequence` is written but never read by the app

**Status:** fixed
**Files modified:** `plinkathon/engine.py`, `tests/test_moments.py`
**Commit:** 431f266
**Applied fix:** Removed the attribute. The two tests that read it already assert the sequence on the `widget` broadcast, so only the redundant assertions were dropped. A late joiner is still not told the sequence; that was left as is because the hello message carries presence only and nothing needs it.

### IN-02: Pressing Play exit during a big-entrance replay still shows the sample banner

**Status:** fixed
**Files modified:** `plinkathon/static/overlay.js`, `tests/checkMoments.py`
**Commit:** e5d58b5
**Applied fix:** Added `cancelReplay()` and call it from `replayEntrance` and from the `plinkathon:replayExit` branch. New browser check "Play exit during a big entrance replay cancels the sample banner" fails without the change.

### IN-03: The empty-keyframes and size messages are written twice

**Status:** fixed
**Files modified:** `tests/test_keyframes.py`
**Commit:** ab467eb
**Applied fix:** Took the review's first option. `testDashboardCheckLineSaysWhatTheServerSays` reads `keyframefield.js` and requires every `emptyCustomMessages` sentence and the size message (built from the server's own text) to appear in it. Changing either side alone now fails the test; confirmed by editing the JS wording and watching it fail.

## Skipped Issues

None.

## Verification

Run in the main checkout on `gsd/phase-04-bigger-moments`, not an isolated worktree: the repo's `.venv` and the editable install live there, and a worktree would have tested the wrong copy. No process was started on the owner's port or data folder; each browser script started its own server on a scratch data folder and free port and stopped it.

* `.venv/Scripts/python.exe -m pytest -q -p no:cacheprovider`: 351 passed, 2 skipped (338 passed, 2 skipped before the fixes, so 13 tests were added).
* `python tests/checkMoments.py` (34 ok), `checkMomentsDashboard.py`, `checkZoom.py`, `checkGhosts.py` and `checkIdle.py`: all passed in headless Chromium.
* `docs/handoff.md` phase 4 test row updated with these results.

Not verified: a real OBS 30 browser source. The overlay changes are small (an easing trim and a timer cancel in preview only), but neither was seen in OBS.

_Fixed: 2026-12-09_
_Fixer: gsd-code-fixer_
_Iteration: 1_


## Iteration 2

**Fixed at:** 2026-12-09
**Source review:** .planning/phases/04-bigger-moments/04-REVIEW.md (iteration 2)
**Iteration:** 2

**Summary:**
- Findings in scope: 3 (fix scope: all)
- Fixed: 3 (one in part)
- Skipped: 0 whole findings; one optional part of IN-02 skipped (below)

### WR-01: The keyframe validator still accepts a vertical tab as whitespace

**Status:** fixed
**Files modified:** `plinkathon/keyframes.py`, `tests/test_keyframes.py`
**Commit:** 76e7dba
**Applied fix:** One whitespace class (`ws`, the five ASCII characters CSS reads) now builds `callPattern`, `cubicPattern`, `stepsPattern` and `spacePattern`, so no `\s` is left in the file. New rows in `testBadNumbersAndUnitsAreRefused` (a vertical tab between two transform calls and inside `translateX(...)`) and `testBadEasingsAreRefused` (inside `cubic-bezier`, and before and after the comma in `steps`). Four of the five new rows fail on the old validator; the fifth already failed through the strip and is kept as a pin.

### IN-01: Two jackpots between 0.4 s and 1.2 s apart restart the zoom

**Status:** fixed
**Files modified:** `plinkathon/static/overlay.js`, `tests/checkZoom.py`
**Commit:** 3174b5b
**Applied fix:** `zoomTo` keeps its animation on `state.zoom` and returns early while it is running or pending, so the running zoom finishes undisturbed and its origin is not rewritten. Took the review's first option (skip) because cancel would also snap the board back to full size. `checkZoom.py` gained `checkOverlap` (a jackpot past the gap but inside the zoom adds no second zoom, one after the zoom ended zooms again); it fails on the old overlay. The existing flood check waited only for the gap, which now falls inside the zoom, so it waits for the zoom to end first.

### IN-02: The new `.boardView` wrapper clips a glow a theme or custom CSS puts on the canvas

**Status:** fixed in part
**Files modified:** `docs/customizing.md`
**Commit:** c7f0b92
**Applied fix:** The `.boardView` line in `docs/customizing.md` now says it also clips anything painted outside the canvas, such as a drop-shadow on it, and to put a glow on `.boardView` instead.
**Skipped part:** the optional change of the dead `.board canvas` selector in `plinkathon/themes/neon.css` to `.boardView`. It would turn on a cyan glow the bundled neon theme has never shown, which is a look decision for the owner (Tier 3), not a correctness fix. Left as is; the selector still matches nothing.

## Iteration 2 verification

Run in the main checkout on `gsd/phase-04-bigger-moments`, not an isolated worktree: the repo's `.venv` and editable install live there. Each browser script started its own server on a scratch data folder and free port and stopped it; nothing touched the owner's port, folder or OBS.

* `.venv/Scripts/python.exe -m pytest -q -p no:cacheprovider`: 356 passed, 2 skipped (351 before, so 5 rows added).
* `checkMoments.py`, `checkMomentsDashboard.py`, `checkGhosts.py`, `checkIdle.py` and `checkZoom.py`: all passed in headless Chromium.
* `docs/handoff.md` phase 4 test row updated.

Not verified: a real OBS 30 browser source.

_Fixed: 2026-12-09_
_Fixer: gsd-code-fixer_
_Iteration: 2_


## Iteration 3

**Fixed at:** 2026-12-09
**Source review:** .planning/phases/04-bigger-moments/04-REVIEW.md (iteration 3)
**Iteration:** 3

**Summary:**
- Findings in scope: 3 (fix scope: all)
- Fixed: 3
- Skipped: 0

### WR-01: Whitespace-only keyframe text shows "Looks good" in the dashboard, then the save is refused

**Status:** fixed
**Files modified:** `plinkathon/static/keyframefield.js`, `tests/checkMomentsKeyframes.py`
**Commit:** aaad559
**Applied fix:** `keyframefield.js` has one `isBlankKeyframeText` helper, used in `keyframeLineState`, `scheduleKeyframeCheck` and `keyframePreviewText`, so blank text gets the empty-box line, sends no check and gives the preview no text. The review suggested `trim()`, but JavaScript's `trim` and Python's `str.strip` differ at both ends (a byte order mark is blank to JavaScript only; control characters 0x1C to 0x1F and 0x85 are blank to Python only), so the helper is a regex that names the Python set exactly. New check `checkBlank` in `checkMomentsKeyframes.py` (run by `checkMomentsDashboard.py`) types a space and a line break, then 0x1C, with Entrance on Custom keyframes, and expects the empty copy, no request and no preview text; it fails on the old `keyframefield.js` (the line said "Looks good" and a check request went out).

### IN-01: The handoff still lists the "normal ball ahead of the first big ball" problem that iteration 1 fixed

**Status:** fixed
**Files modified:** `docs/handoff.md`
**Commit:** 2182aa3
**Applied fix:** The bullet now says what is still true: the big ball is held, and its banner shows, once the normal ball has launched and the big ball is next, so the banner shows a moment before the big ball launches. The phase 4 test row has the iteration 3 results.

### IN-02: Discard leaves the keyframe preview gate on the last passed text

**Status:** fixed
**Files modified:** `plinkathon/static/dashboard.js`, `tests/checkMomentsKeyframes.py`
**Commit:** 711496a
**Applied fix:** The Discard handler calls `seedKeyframeChecks(ui.saved)` before it renders, as the review suggested. New check `checkDiscard` types other valid keyframes, makes every check request fail, presses Discard and expects the saved keyframes in the preview and the "Looks good" line; it fails on the old `dashboard.js` (the preview kept a fade and the line said the check failed).

## Iteration 3 verification

Run in the main checkout on `gsd/phase-04-bigger-moments`, not an isolated worktree: the repo's `.venv` and editable install live there. Each browser script started its own server on a scratch data folder and free port and stopped it; nothing touched the owner's port, folder or OBS.

* `.venv/Scripts/python.exe -m pytest -q -p no:cacheprovider`: 356 passed, 2 skipped (no pytest rows added: both behaviour fixes are in dashboard JavaScript, which the repo tests in headless Chromium).
* `checkMomentsDashboard.py` (23 ok, was 21; it runs the keyframe checks) and `checkMoments.py` (34 ok): passed. No other script touches the changed files.
* `docs/handoff.md` phase 4 test row updated.

Not verified: a real OBS 30 browser source (the dashboard runs in a normal browser, so this iteration changed nothing the overlay plays).

_Fixed: 2026-12-09_
_Fixer: gsd-code-fixer_
_Iteration: 3_

## UI fixes

**Source review:** `.planning/phases/04-bigger-moments/04-UI-REVIEW.md` ("Top fixes", four WARNING items, no BLOCKER).
**Fixed at:** 2026-12-09
**Summary:** 3 fixed, 1 verified with no change needed.

### UI-01: The ghost balls description was longer than the contract row

**Status:** fixed
**Files modified:** `plinkathon/config.py`
**Commit:** 643fbc1
**Applied fix:** The `ghostBalls` description is the 04-UI-SPEC row again, without the auto-hide sentence. The sentence is not lost: the README's ghost balls paragraph already says that **Stay on screen after the last landing** has to be longer than the time between ghost balls plus one fall. This answers owner question 4 in the safe direction (out of the field, kept in the docs); if the owner wants it back in the field, it is one edit in `config.py` plus a spec row.

### UI-02: Timeline labels clipped in short segments at 560 px

**Status:** fixed
**Files modified:** `plinkathon/static/timeline.js`, `plinkathon/static/dashboard.css`, `tests/checkMomentsDashboard.py`
**Commit:** 94346ad
**Applied fix:** After every render, and whenever the rows change width (a `ResizeObserver`), `fitTimelineLabels` marks a segment `tight` when its text is wider than the segment, and `.timeline span.tight` makes the label transparent. The legend under the bar repeats every name, and each segment has a `title`. Segments are now block elements with a 34 px line height so `scrollWidth` reports overflow reliably; horizontal padding went from 6 to 8 px (on the 4, 8, 16 scale). New check `checkLabelsFit` in `checkMomentsDashboard.py` asserts that no visible label is clipped at 1280 and 560 px (at 560 px four labels are hidden, at 1280 px one). Screenshots looked at: no clipped word at either width.

### UI-03: The fixed save bar covered the field being edited at 560 px

**Status:** fixed
**Files modified:** `plinkathon/static/dashboard.css`, `tests/checkMomentsDashboard.py`
**Commit:** 8b246e1
**Applied fix:** The bar is `position: fixed` and was 76 px tall at 560 px, so a field scrolled or focused to the bottom edge sat under it (measured: the Exit keyframes text area ended at 800 px with the bar starting at 704 px). The review's suggestion was panel padding; the body already pads its end, so the gap was in how a field scrolls into view, not in the page length. `html { scroll-padding-bottom: 128px }` keeps a focused or scrolled-to field above the bar, with room for a check line. Measured after: the area ends at 672 px, the bar starts at 704 px, at 560 and 1280 px. New check `checkSaveBarClearance` asserts this at both widths. The 1280 px overlap in the full-page capture was a screenshot artifact (a fixed element drawn mid-page), as the review suspected.

### UI-04: Incoming banner with a long name at a 360 px board (unverified in the review)

**Status:** verified, no change
**Files modified:** none
**Evidence:** `python tests/checkMoments.py --shots <folder>` (34 ok) saves `incomingLong560.png` and `incomingLong360.png` with a 25 character name and a 4 digit count, and its check asserts the banner box is inside the board and in its top half. Looked at both images: at 560 px the banner wraps to two lines and shows the whole text; at 360 px it holds two lines inside the board, and because the unbroken 25 character name fills the second line the line clamp ellipsis cuts the end, so "gifted 1000" is not shown. That is the spec's backstop ("wraps to at most two lines inside the board") and it needs a name at the Twitch maximum length on the narrowest board, so it was left as specified. If the owner wants the count to survive, the options are a smaller banner font under a narrow board or a third line; both change the spec.

## UI fixes verification

Run in the main checkout on `gsd/phase-04-bigger-moments`, not an isolated worktree (the task said to stay on the branch; the repo's `.venv` and the frozen build are here). Every browser script and the smoke test started its own server or exe on a scratch data folder and a free port and stopped it by its own handle. The owner's own copy, its port, the repo data folder, the real `%LOCALAPPDATA%\Plinkathon` folder and OBS were not touched.

* `.venv/Scripts/python.exe -m pytest -q -p no:cacheprovider`: 356 passed, 2 skipped (the earlier count for this branch in the handoff; no pytest rows were added, the fixes are in the dashboard and are covered by the browser script).
* `tests/checkMomentsDashboard.py`: 27 ok, no FAIL (was 23; four new lines). `tests/checkMoments.py`: 34 ok. `tests/checkSoundsDashboard.py`: all checks passed (it shares the dashboard and the timeline).
* From a clean tree at `8b246e1`: `powershell -NoProfile -File packaging/smokeTest.ps1 -Build` (Windows PowerShell 5.1.26100.9818): 49 ok, no FAIL, `smoke ok: plinkathon-v0.2.0-windows.zip, commit 8b246e1`. `pwsh -NoProfile -File packaging/smokeTest.ps1` (PowerShell 7.6.10) on the same zip: 49 ok, no FAIL, same final line. Recorded in the phase 4 rows of `docs/handoff.md`.

Not verified: a real OBS 30 browser source (none of these fixes touch `overlay.*`; the dashboard runs in a normal browser).

_Fixed: 2026-12-09_
_Fixer: gsd-code-fixer_
