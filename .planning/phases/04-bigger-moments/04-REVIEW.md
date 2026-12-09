---
phase: 04-bigger-moments
reviewed: 2026-12-09T00:00:00Z
depth: standard
files_reviewed: 36
files_reviewed_list:
  - README.md
  - docs/architecture.md
  - docs/customizing.md
  - docs/decisions.md
  - docs/handoff.md
  - packaging/smokeTest.ps1
  - plinkathon/app.py
  - plinkathon/config.py
  - plinkathon/engine.py
  - plinkathon/keyframes.py
  - plinkathon/moments.py
  - plinkathon/static/dashboard.css
  - plinkathon/static/dashboard.html
  - plinkathon/static/dashboard.js
  - plinkathon/static/keyframefield.js
  - plinkathon/static/moments.js
  - plinkathon/static/overlay.css
  - plinkathon/static/overlay.html
  - plinkathon/static/overlay.js
  - plinkathon/static/timeline.js
  - tests/checkGhosts.py
  - tests/checkHarness.py
  - tests/checkIdle.py
  - tests/checkMoments.py
  - tests/checkMomentsDashboard.py
  - tests/checkMomentsKeyframes.py
  - tests/checkMomentsPage.py
  - tests/checkZoom.py
  - tests/conftest.py
  - tests/fixtures/README.md
  - tests/fixtures/settings-phase3.json
  - tests/test_api.py
  - tests/test_core.py
  - tests/test_keyframes.py
  - tests/test_moments.py
  - tests/test_sounds.py
findings:
  critical: 0
  warning: 1
  info: 2
  total: 3
  necessity: 0
status: issues_found
---

# Phase 4: Code Review Report

**Reviewed:** 2026-12-09T00:00:00Z
**Depth:** standard
**Files Reviewed:** 36
**Status:** issues_found

## Summary

Iteration 3 of the review of everything changed since the phase 3 branch point, outside `.planning`. I re-read the engine (presence, holds, launch loop, ghosts), the keyframe validator, the overlay, the dashboard keyframe field and timeline, the config validators, the new route and the docs against the source, and checked the two iteration 2 fixes (one whitespace class in every keyframe pattern, the zoom skip while a zoom runs). Both hold. I probed the validator for strings Chromium would refuse and found none that the current rules let through. `pytest` gives 356 passed and 2 skipped. `checkMoments.py` and `checkMomentsDashboard.py` pass on scratch servers (free ports, scratch data folders, stopped by handle). The tree stayed clean. No Critical findings and no structural findings were provided.

The one Warning is a mismatch between the server's idea of "empty" keyframe text and the dashboard's: a box holding only whitespace gets a green "Looks good" line and then refuses to save. The two Info items are a stale entry in the handoff and a Discard path that leaves the keyframe preview gate on the wrong text for a moment.

## Warnings

### WR-01: Whitespace-only keyframe text shows "Looks good" in the dashboard, then the save is refused

**File:** `plinkathon/static/keyframefield.js:58`, `plinkathon/static/keyframefield.js:114`, `plinkathon/keyframes.py:285`, `plinkathon/config.py:63`
**Issue:** The server treats blank text as empty everywhere. `problem()` returns `None` for it (`keyframes.py:285`, `if not text.strip()`), and `checkKeyframeText` turns it into `""` (`config.py:63`). The dashboard treats only the exact empty string as empty (`text === ""` in `keyframeLineState` and `scheduleKeyframeCheck`). So when Entrance (or Big entrance, or Exit) is Custom keyframes and the box holds a space or a trailing newline, for example after deleting a pasted list but leaving a line break:
* `POST /api/keyframes/check` answers `ok: true`, the text becomes `check.passed`, and the line says "Looks good. Press Play entrance to see it." instead of the "add keyframes here or pick another entrance" problem line that an empty box gets.
* Save then fails: the config model validator sees `""` with a custom effect and refuses with "Entrance is set to Custom keyframes, so add keyframes here or pick another entrance." I reproduced both ends against the real code: `keyframes.problem(" \n", "enter")` returns `None`, and `Settings.model_validate` with `enterEffect: "custom"` and `customEnterKeyframes: " \n"` raises that message.
* The preview gate lets the whitespace through (it equals `passed`), `readCustom` sees a non-empty string, `JSON.parse` fails, and the overlay logs a console warning and plays a fade, so the preview contradicts the "Looks good" line too.
The check line exists to say before saving what the save will say, and here it says the opposite.
**Fix:** Make the dashboard use the same definition as the server. In `keyframefield.js`, compare `text.trim() === ""` in `keyframeLineState` and in the early return of `scheduleKeyframeCheck`, and have `keyframePreviewText` return `""` for blank text:
```javascript
const isBlank = (text) => text.trim() === "";
// keyframeLineState:   if (isBlank(text)) { ...the empty-text branch... }
// scheduleKeyframeCheck: if (isBlank(text) || text === check.passed || isKnown) return;
// keyframePreviewText: return !isBlank(text) && text === keyframeChecks[field].passed ? text : "";
```
`String.prototype.trim` also strips no-break spaces that Python's `str.strip()` strips too, so the two agree. Add a row to `tests/checkMomentsDashboard.py` that types a single space into a custom entrance box and expects the problem line.

## Info

### IN-01: The handoff still lists the "normal ball ahead of the first big ball" problem that iteration 1 fixed

**File:** `docs/handoff.md:82`
**Issue:** The "From phase 4" list says that when a normal and a big event are queued together while the widget is hidden, "the big ball launches after the normal one with its hold already released, so the banner can show a ball earlier than the big ball", and offers a fix. That fix is in (`c7053e6` and `eb21645`): the big entrance is now chosen only when the big ball falls next, and a big ball that reaches the front is held individually (`engine.py:234-239`, `engine.py:280-285`), covered by `testBigGiftBehindANormalBallIsHeldWithNoSpacingBetweenBalls` and `testBigGiftBehindANormalBallKeepsTheNormalEntranceAndIsAnnouncedWhenItIsNext`. The test row at line 35 of the same file already lists the fix, so the document contradicts itself, and the next maintainer would plan work that is done.
**Fix:** Delete the bullet, or reword it to what is still true (the banner for a big ball behind a normal one shows when the big ball reaches the front, which can be while the normal ball is still falling).

### IN-02: Discard leaves the keyframe preview gate on the last passed text, so saved custom keyframes preview as a fade until a new check returns

**File:** `plinkathon/static/dashboard.js:898`, `plinkathon/static/keyframefield.js:35-42`
**Issue:** `seedKeyframeChecks` sets each field's `passed` text to the saved text on load and on save, because the saved text was validated by the server. The Discard handler (`ui.draft = clone(ui.saved); renderSettings(); pushPreview();`) does not. If the owner types different valid keyframes (which become `passed`) and then discards, the draft returns to the saved text, `keyframePreviewText` now compares it with the other text and sends `""`, and the preview plays a fade for a saved custom effect. The check line stays hidden until a debounced request (400 ms) comes back and calls `pushPreview()`. It heals itself while the server answers, but if the check fails the preview stays a fade with a "couldn't check" line for text the server already accepted.
**Fix:** Reseed in the handler: `$("discardBtn").addEventListener("click", () => { ui.draft = clone(ui.saved); seedKeyframeChecks(ui.saved); renderSettings(); pushPreview(); });`

_Reviewed: 2026-12-09T00:00:00Z_
_Reviewer: gsd-code-reviewer_
_Depth: standard_
