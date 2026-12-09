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

Iteration 2 of the review of everything changed since the phase 3 branch point, outside `.planning`. I re-read the iteration 1 fixes against the source and re-ran the suite and the browser checks. `pytest` gives 351 passed and 2 skipped. `checkMoments`, `checkMomentsDashboard`, `checkZoom`, `checkGhosts` and `checkIdle` all pass on scratch servers (free ports, scratch data folders, stopped by handle). The tree stayed clean.

The iteration 1 engine fixes hold: a big ball that is not first is held when it reaches the front (also at spacing 0), the big entrance is chosen only when the big ball falls next, `presenceSequence` is gone, the replay exit cancels the sample banner, and the dashboard messages are pinned to the server's by a test. No Critical findings. The one Warning is a leftover from the iteration 1 WR-03 fix: it said every pattern in the validator reads ASCII whitespace only, and three patterns still use `\s`, which in Python's ASCII mode includes the vertical tab that CSS does not treat as whitespace. The two Info items are visual edges that only show with the jackpot zoom or custom CSS. No structural findings were provided.

## Warnings

### WR-01: The keyframe validator still accepts a vertical tab as whitespace, so some text passes the check and does not play

**File:** `plinkathon/keyframes.py:72` (`callPattern`), `plinkathon/keyframes.py:74` (`cubicPattern`), `plinkathon/keyframes.py:75` (`stepsPattern`)
**Issue:** The iteration 1 fix for WR-03 replaced every strip and split with `asciiSpace` (space, tab, CR, LF, FF) and added `re.ASCII`, but these three patterns still use `\s`. With `re.ASCII`, `\s` is `[ \t\n\r\f\v]`, so it also matches the vertical tab (U+000B), which the CSS tokenizer does not treat as whitespace. I reproduced both outcomes against the real validator and in Chromium (headless, `el.animate`):
* `"easing": "cubic-bezier(0,0,1,\u000b1)"` and `"easing": "steps(\u000b3)"` pass `problem()` (returns `None`), and `el.animate` throws `TypeError` for both. The owner sees "Looks good" in the dashboard and gets the fade fallback plus a console warning, which is the exact gap WR-03 was meant to close. A plain space in the same place is accepted by both sides.
* `"transform": "translateX(1px)\u000btranslateY(2px)"` passes `problem()` (the `\s*` in `callPattern` swallows the tab between calls). Chromium ignores the whole value without throwing: the animated transform ends at `matrix(1, 0, 0, 1, 0, 0)`, so the entrance silently does not move. The overlay's guard cannot catch this because no error is raised.
The same strip/pattern mismatch means `splitCalls` (which rstrips `asciiSpace`) and `callPattern` disagree about what counts as space.
**Fix:** Use the one whitespace definition everywhere. Replace `\s` in the three patterns with the same class the strips use, for example:
```python
ws = r"[ \t\r\n\f]"
callPattern = re.compile(rf"{ws}*([A-Za-z][A-Za-z0-9-]*)\(([^()]*)\)", re.ASCII)
cubicPattern = re.compile(rf"^cubic-bezier\({ws}*{numberText}{ws}*,{ws}*{numberText}{ws}*,{ws}*{numberText}{ws}*,{ws}*{numberText}{ws}*\)$", re.ASCII)
stepsPattern = re.compile(rf"^steps\({ws}*(\d+){ws}*(?:,{ws}*(?:start|end){ws}*)?\)$", re.ASCII)
```
Add rows to `tests/test_keyframes.py` for a `\u000b` inside an easing, between two transform calls and inside `steps(...)`, next to the existing no-break space rows.

## Info

### IN-01: Two jackpots between 0.4 s and 1.2 s apart make the zoom snap back to full size and restart

**File:** `plinkathon/static/overlay.js:407-416` (`zoomTo`), `plinkathon/static/overlay.js:422-424` (`celebrate` gap), `plinkathon/static/overlay.js:48-51` (`tuning`)
**Issue:** `celebrate` lets one jackpot through every `jackpotGapMs` (400 ms), but a zoom lasts `zoomMs` (1200 ms). A second jackpot 400 to 1200 ms after the first starts a second `canvas.animate` while the first is still running. The newer animation wins the transform and begins at `scale(1)`, so the board jumps from about 1.25 back to 1 and zooms again, and `zoomTo` also rewrites `transform-origin` on the canvas, so the running first zoom jumps to the new slot's origin. `checkZoom.py` pins only that a flood inside one gap zooms once and that one after the gap zooms again, so the overlap is not covered. Visual only, and only with Zoom toward the slot on a jackpot turned on (off by default).
**Fix:** Skip the zoom while one is running, or cancel it first. For example keep the animation on `state.zoom` and use `if (state.zoom && state.zoom.playState === "running") return;` before setting the origin, or `state.zoom?.cancel()` if the newest slot should win.

### IN-02: The new `.boardView` wrapper clips a glow a theme or custom CSS puts on the canvas

**File:** `plinkathon/static/overlay.css:56`, `plinkathon/static/overlay.html:29`
**Issue:** `.boardView { overflow: hidden }` is always on, not only when the zoom is on. A theme or custom CSS rule such as `.boardBlock canvas { filter: drop-shadow(...) }` paints outside the canvas box, and the wrapper now clips it to a rectangle. Before this phase the glow reached past the board. The bundled `neon.css` rule `.board canvas { ... }` (line 21) matches nothing, because no element has the class `board` (the canvas has id `board`), so the bundled themes are not affected today. `docs/customizing.md` says `.boardView` clips the zoom but not that it also clips glows on the canvas.
**Fix:** Say so in the `.boardView` line of `docs/customizing.md` ("also clips anything painted outside the canvas, such as a drop-shadow on it; put the glow on `.boardView` instead"), and optionally fix the dead `neon.css` selector to `.boardView` so the intended glow works.

_Reviewed: 2026-12-09T00:00:00Z_
_Reviewer: gsd-code-reviewer_
_Depth: standard_
