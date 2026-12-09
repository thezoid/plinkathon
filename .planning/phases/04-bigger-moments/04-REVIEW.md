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
  warning: 3
  info: 3
  total: 6
  necessity: 0
status: issues_found
---

# Phase 4: Code Review Report

**Reviewed:** 2026-12-09T00:00:00Z
**Depth:** standard
**Files Reviewed:** 36
**Status:** issues_found

## Summary

Reviewed everything changed since the phase 3 branch point, outside `.planning`. The server side (moments, holds, ghost gating, keyframe validator, settings load paths) is careful: the public `/ws` messages carry no secrets, the overlay writes the banner with `textContent`, keyframe text only reaches the preview after the server checked it, and ghost balls touch no queue, result, output or OBS state. The suite passes (338 passed, 2 skipped), and the browser checks `checkMoments`, `checkMomentsDashboard`, `checkZoom` and `checkGhosts` pass on a scratch server (`checkMomentsKeyframes.py` is a helper module for `checkMomentsDashboard.py`, not a script).

No Critical findings. The three Warnings are behaviour gaps I reproduced: a big ball skips its pause when the gap between balls is 0 or when it sits behind another ball, and the keyframe validator accepts text the overlay cannot play. No structural findings were provided.

## Warnings

### WR-01: A big ball behind another ball launches with no pause and no banner when the gap between balls is 0

**File:** `plinkathon/engine.py:271-291` (hold lookup at 281), `plinkathon/engine.py:251-262`
**Issue:** `announceMoments` starts a hold only for the head of the queue, and runs before `launchReady`. `launchReady` then keeps looping after it launches a ball, and a big ball that is not yet in `self.holds` is launched in the same tick. With `board.dropSpacingMs = 0` (the schema allows `ge=0`, `config.py:173`) the spacing guard on line 277 never breaks the loop, so a big ball queued behind a normal ball is released at once. Reproduced on a shown widget with a sub then a 10 gift queued: with spacing 0 both drops go out at t=100 ms and no `moment` message is sent; with the default 350 ms spacing the moment is announced and the big drop waits 1.5 s. The test helper `bigEngine` sets spacing to 0 (`tests/test_moments.py:21`) and only covers the case where the big ball is first in the queue, so the gap is not tested. This breaks the documented behaviour ("The big ball and the balls behind it wait the pause").
**Fix:** Start the hold inside `launchReady` instead of relying on the tick-start head check, so any big ball that reaches the front of the loop is held before it can launch.
```python
for drop in self.queue:
    ...
    if drop["state"] != "queued":
        continue
    if drop.get("big") and drop["dropId"] not in self.holds:
        self.startHold(drop, now, now + self.settings.animation.bigBeatMs)
    hold = self.holds.get(drop["dropId"])
    if hold and now < hold["releaseAt"]:
        break
```
(Keep the `presence == "shown"` gate, which `launchReady` already has at its top.) Add a test with spacing 0 and a normal ball ahead of the big one.

### WR-02: The big entrance is chosen for a big ball that is not first, so the banner and pause are spent on the wrong ball

**File:** `plinkathon/engine.py:234-240`
**Issue:** `updatePresence` picks the big sequence when `firstBigDrop(self.queue)` finds a big drop anywhere in the queue, and starts its hold at the end of the entrance. If a normal sub is queued ahead of the big gift while the widget is hidden, the big entrance plays and the "Incoming: ..." banner is announced at the end of the entrance (reproduced: moment at t=1100 ms), but the ball that falls next is the normal one (t=2600 ms) and the big ball follows 400 ms after it with no pause of its own (t=3000 ms), about 1.9 s after its banner. The same ordering also makes the hold already expired by the time the big ball reaches the head. The banner promises a ball that is not the next one to fall.
**Fix:** Pick the big sequence, and start the entrance hold, only when the head of the queue (`nextQueued`) is the big drop. A big ball behind a normal one then gets the `announceMoments` hold when it reaches the head, which already handles it correctly (see WR-01 for the spacing 0 case).
```python
head = nextQueued(self.queue)
name = "big" if head and head.get("big") else "normal"
...
bigDrop = head if name == "big" else None
```

### WR-03: The keyframe validator accepts text the overlay cannot play, while the dashboard says "Looks good"

**File:** `plinkathon/keyframes.py:129-139` (easing), `plinkathon/keyframes.py:68` (numbers), `plinkathon/static/moments.js:41`
**Issue:** `easingFine` strips the text before comparing it with `easingNames`, so `"easing": " smooth "` passes the check. The overlay's `customFrame` only maps an exact key (`hasOwn(easingTable, value)`) and hands `" smooth "` to the browser untouched. I confirmed in Chromium that `el.animate([{opacity:0, easing:" smooth "},{opacity:1}], 100)` throws a `TypeError` (while `" linear "` is accepted because CSS tolerates the spaces). `playCustom` then falls back to a fade and logs a console warning, so the owner sees "Looks good. Press Play entrance to see it." and then gets a fade. The same kind of gap exists for numbers: `numberToken` uses `\d`, which matches non-ASCII digits in Python (`translateX(٣px)` passes, verified), but CSS ignores such a value and the property silently does not animate.
**Fix:** Make the two sides agree. In `keyframes.py` compare the unstripped value and compile the number patterns with `re.ASCII`; or in `moments.js` trim the easing before the lookup.
```python
numberToken = re.compile(r"^(-?(?:\d+(?:\.\d+)?|\.\d+))(px|%|deg|rad|turn)?$", re.ASCII)
...
text = value  # no strip: the overlay looks the name up as written
```
```js
const easing = typeof value === "string" ? value.trim() : value;
out[key] = key === "easing" && hasOwn(easingTable, easing) ? easingTable[easing] : value;
```
Add a test row for a padded easing name and a non-ASCII digit.

## Info

### IN-01: `presenceSequence` is written but never read by the app

**File:** `plinkathon/engine.py:68`, `plinkathon/engine.py:236`
**Issue:** `self.presenceSequence` is set on every entrance but nothing in `plinkathon/` reads it; the name goes out in the `widget` broadcast instead. Only two tests read it (`tests/test_moments.py:102`, `:299`). A late-joining overlay is also not told the sequence (`helloMessage` carries `presence` only), so the field looks like it was meant to serve that and does not.
**Fix:** Remove the attribute and assert on the broadcast message in those tests, or send it in `helloMessage` if a late joiner should know it.

### IN-02: Pressing Play exit during a big-entrance replay still shows the sample banner

**File:** `plinkathon/static/overlay.js:876-888` (replay), `plinkathon/static/overlay.js:894` (exit handler)
**Issue:** `replayEntrance` stores a timer that shows the sample banner at `total - beatMs`. The `plinkathon:replayExit` handler calls `setPresence("exiting", true)` without clearing `state.replayTimers` or `state.replayFrame`, so an exit pressed during the entrance still gets the banner drawn over the leaving board. Preview only, no effect on stream.
**Fix:** Move the cancel into a small `cancelReplay()` and call it from both `replayEntrance` and the `replayExit` branch.

### IN-03: The empty-keyframes and size messages are written twice

**File:** `plinkathon/static/keyframefield.js:14-18`, `plinkathon/static/keyframefield.js:26`, `plinkathon/config.py:317-319`, `plinkathon/keyframes.py:280`
**Issue:** The three "set to Custom keyframes, so add keyframes here" sentences and the "over 4 KB" sentence exist in both the JS and the Python. The Python copies are what save returns, the JS copies are what the check line shows, so a wording change in one place leaves the dashboard and the 422 saying different things. `checkMomentsKeyframes.py` pins the JS text but nothing ties the two sets together.
**Fix:** Add one pytest that reads the JS strings (or the check route's answers) and compares them with `emptyCustomMessages` and `keyframes.problem`, or have the check route return the empty-field message for a given effect so the dashboard does not carry its own copy.


_Reviewed: 2026-12-09T00:00:00Z_
_Reviewer: gsd-code-reviewer_
_Depth: standard_
