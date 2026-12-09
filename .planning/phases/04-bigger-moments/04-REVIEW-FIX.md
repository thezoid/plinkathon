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
