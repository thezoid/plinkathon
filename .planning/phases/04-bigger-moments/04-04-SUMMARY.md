---
phase: 04-bigger-moments
plan: 04
subsystem: ghost-balls
tags: [engine, overlay, websocket, render-loop, fake-clock, playwright, idle-cost]

requires:
  - phase: 04-bigger-moments
    provides: moments.py helpers, a sync tickOnce and the fake-clock test harness (plan 04-02)
  - phase: 04-bigger-moments
    provides: setPresence with sequences and the check harness for overlay scripts (plan 04-03)
provides:
  - AnimationSettings ghostBalls (off) and ghostEveryMs (8000, 2000 to 120000)
  - moments.py attractMessage, ghostDue, ghostFitsBeforeHide and ghostLandMarginMs
  - Engine.lastGhostLandsMs and Engine.maybeGhost, called last in tickOnce
  - the public attract message on /ws
  - overlay ghost balls (tuning.ghostAlpha, attract, dropGhosts) and a self-stopping render loop (requestDraw, redraw, state.framePending)
  - tests/checkGhosts.py, tests/checkIdle.py and frameCounterScript in tests/checkHarness.py
affects: [04-05, 04-06, 04-07]

actuals:
  tokens: 5900
  tasks: 3
  commits: 3
plan_head_before: 9cb58e871e72f9e478b9e6ac86c53fadf5a797a8
plan_head_after: b55e1cbf1162ec33e6b9a5972e3e5bdeb77e8b4e
commits: 3

tech-stack:
  added: []
  patterns:
    - "A ghost is only a broadcast: the engine keeps one extra timestamp and touches no result, queue, output, OBS or activity state"
    - "The render loop runs on demand: redraw() for a one-off change, keepAnimating() for lasting motion, both through requestDraw()"
    - "Browser checks count the overlay's own frame callbacks by function name, so Playwright's polling is not counted"

key-files:
  created:
    - tests/checkGhosts.py
    - tests/checkIdle.py
  modified:
    - plinkathon/config.py
    - plinkathon/moments.py
    - plinkathon/engine.py
    - plinkathon/static/overlay.js
    - tests/test_moments.py
    - tests/checkHarness.py

key-decisions:
  - "Ghost paths are picked on the server with the slot weights, so invariant 1 keeps its wording"
  - "A ghost counts its interval from the latest of the last landing, launch and ghost landing, and with auto-hide on is sent only when it lands before the widget wants to hide"
  - "The overlay's render loop schedules a frame only while something moves"

patterns-established:
  - "ghostDue reads engine state and returns a bool; maybeGhost is the only caller that writes lastGhostLandsMs"

requirements-completed: [MOM-02]

coverage:
  - id: D1
    description: "With ghost balls on and nothing queued the server sends an attract message after ghostEveryMs from the last landing, launch or ghost, and the overlay draws a faint ball along it"
    requirement: MOM-02
    verification:
      - kind: unit
        ref: "tests/test_moments.py#testFirstGhostComesAfterTheIntervalAndTheNextOneAfterItLands"
        status: pass
      - kind: browser
        ref: "tests/checkGhosts.py#checkGhostRolls"
        status: pass
    human_judgment: false
  - id: D2
    description: "A ghost makes no tick, landing effect, feed entry, slot pulse or floater and has no name or batch count"
    requirement: MOM-02
    verification:
      - kind: browser
        ref: "tests/checkGhosts.py#checkGhostRolls"
        status: pass
    human_judgment: false
  - id: D3
    description: "Ghosts never change results, stats, recent, outputs, OBS, activity or launch time, or when the widget hides, and a real sub during a ghost launches at the same tick as with ghosts off"
    requirement: MOM-02
    verification:
      - kind: unit
        ref: "tests/test_moments.py#testGhostsChangeNothingThatCounts"
        status: pass
      - kind: unit
        ref: "tests/test_moments.py#testASubDuringAGhostLaunchesAtTheSameTickAsWithoutGhosts"
        status: pass
      - kind: unit
        ref: "tests/test_moments.py#testAutoHideDefaultsGetNoGhostAndTheSameExit"
        status: pass
      - kind: browser
        ref: "tests/checkGhosts.py#checkNothingCounted"
        status: pass
    human_judgment: false
  - id: D4
    description: "No ghost with Reduce motion, the board off, a hidden, entering or exiting widget, a queued drop or a ball in flight; with auto-hide on only when it lands before the hide, and a peek widens the window"
    requirement: MOM-02
    verification:
      - kind: unit
        ref: "tests/test_moments.py#testNoGhostWhenSomethingBlocksIt"
        status: pass
      - kind: unit
        ref: "tests/test_moments.py#testAutoHideWithALongHoldGetsGhostsThatLandBeforeTheExit"
        status: pass
      - kind: unit
        ref: "tests/test_moments.py#testPeekWidensTheGhostWindowTheSameWay"
        status: pass
    human_judgment: false
  - id: D5
    description: "A ghost in the air when the exit starts is removed; an attract message while leaving or while the page is hidden is ignored"
    requirement: MOM-02
    verification:
      - kind: browser
        ref: "tests/checkGhosts.py#checkIgnoredWhenNotShown"
        status: pass
    human_judgment: false
  - id: D6
    description: "With ghost balls off the overlay runs no frame callback once nothing moves, measured in headless Chromium and not OBS"
    requirement: MOM-02
    verification:
      - kind: browser
        ref: "tests/checkIdle.py#runChecks"
        status: pass
      - kind: browser
        ref: "tests/checkGhosts.py#checkIdleFrames"
        status: pass
    human_judgment: false
  - id: D7
    description: "How faint the ghost reads next to a real ball on the stream, and whether ghosts feel alive or noisy"
    requirement: MOM-02
    verification: []
    human_judgment: true

duration: 40min
completed: 2026-12-09
status: complete
---

# Phase 4 Plan 04: Ghost balls and a self-stopping render loop Summary

**With ghost balls on, an idle shown widget gets a server-chosen faint ball now and then that skips every sound, result and effect, and the overlay no longer schedules a frame when nothing moves, so idle with ghosts off costs 0.09 ms/s of renderer CPU in headless Chromium.**

## Performance

- **Duration:** about 40 min
- **Completed:** 2026-12-09
- **Tasks:** 3 of 3
- **Files:** 8 (2 created, 6 modified)
- **Tests:** pytest 338 passed, 2 skipped (327 passed, 2 skipped before this plan; 11 new). `python tests/checkGhosts.py`: 15 ok, all checks passed. `python tests/checkIdle.py`: all checks passed. Earlier scripts rerun on the new loop: `checkMoments.py` 32 ok, `checkSlotEffects.py` 22, `checkSounds.py` 22, `checkSlotTable.py` 11, `checkSoundsDashboard.py` 15, `checkExport.py` 15, each with no FAIL line.

## Accomplishments

- `config.py`: `ghostBalls` (off) and `ghostEveryMs` (8000, 2000 to 120000) right after `bucketPulse`, with the 04-UI-SPEC copy and the F5 auto-hide sentence.
- `moments.py`: `attractMessage` (path from `buildPath`, slot from `pickSlot`, so ghosts land with the slot weights), `ghostDue` (every condition in the plan) and `ghostFitsBeforeHide`.
- `engine.py`: `lastGhostLandsMs` and `maybeGhost`, last in `tickOnce`. It sets one timestamp and broadcasts. A test with spies on `dispatch`, `notifyObs` and `writeLog` and a snapshot of `lastActivityMs`, `lastLaunchMs`, `presence`, `presenceUntil`, `recent`, `stats` and `queue` over 30 s pins that.
- `overlay.js`: the `attract` branch (`attract(msg)`), ghost branches in `spawnBall`, `ballPosition`, `landBall` and `drawBoard`, `dropGhosts` on exit, and the loop: `state.framePending`, `requestDraw`, `redraw`, a `frame` that reschedules only while `now < state.animateUntil`.
- A mutation check (a ghost setting `lastActivityMs`, and the auto-hide window always true) made four unit tests fail, so the tests pin both rules. Source was restored from copies and the tree was clean after.

## Idle cost, measured

Measured in headless Chromium 159.0.8154.6, not OBS, at commit `b55e1cb`, with `python tests/checkIdle.py` (windows of 20 s, sound off, auto-hide off, default 3500 ms fall):

```
measured in headless Chromium 159.0.8154.6, not OBS
ghost balls off: renderer 0.09 ms/s, page tasks 0.05 ms/s, gpu 0.00 ms/s, 0 frames in 20 s
ghost balls on, one every 2 s of waiting: renderer 136.83 ms/s, page tasks 118.66 ms/s, gpu 0.00 ms/s, 900 frames in 20 s
```

For comparison, 04-RESEARCH measured the overlay before this plan at 36.37 ms/s renderer plus 9.48 ms/s GPU idle and shown, and `?demo` at 203.11 ms/s. Phase 2 owns the OBS measurement and can reuse `measureWindow` against OBS. With ghosts on the overlay draws at about 45 frames per second over the window (a 3.5 s fall plus fade is animating about three quarters of each 5.5 s cycle), which is more than research assumption A5 expected (a third of `?demo`): see Deferred.

## Task Commits

1. **Task 1: ghost balls the server sends and the overlay draws faint** - `d2513f8` (feat)
2. **Task 2: pin that ghost balls never touch results, timing or the queue** - `3b7992b` (test)
3. **Task 3: stop the overlay render loop when nothing moves** - `b55e1cb` (perf)

## Assumptions

Tier 2 decisions and the plan's provisional owner decisions, each with the one place to change it.

* **Server-sent ghost paths** keep invariant 1 as written (04-CONTEXT open owner question 1 stays on the UAT list). The other option deletes `maybeGhost` and rolls in the overlay like `?demo`; invariant 1 would then change wording.
* **Defaults and message type:** `ghostBalls` off, `ghostEveryMs` 8000 with 2000 to 120000, message type `attract` with exactly type, path, slotIndex, slotCount and durationMs. Change in `config.py` and `moments.attractMessage`.
* **Overlay visibility test:** an attract message is drawn when `state.presence` is `shown` or `entering`, not `shown` alone (the overlay stays `entering` after an entrance; 04-RESEARCH Pattern 6 said `shown`). Ignored when `document.hidden` or the board block is hidden. Change in `attract` in `overlay.js`.
* **Interval rule:** counted from the latest of `lastActivityMs` (a landing), `lastLaunchMs` and `lastGhostLandsMs` (the previous ghost's landing, so ghosts never overlap). Change in `ghostDue`.
* **Lands-before-hide rule:** with auto-hide on, a ghost is sent only when `now + dropDurationMs + ghostLandMarginMs (700) <= max(lastActivityMs + holdAfterMs, peekUntil)`. With the defaults (hold 3500, fall 3500) that means no ghost after a landing. Change in `ghostFitsBeforeHide` or set `ghostLandMarginMs`.
* **F5 sentence** appended to the `ghostBalls` description about auto-hide and Stay on screen after the last landing. The owner confirms it with the rest of the UI-SPEC copy; one edit in `config.py`.
* **`tuning.ghostAlpha` 0.45** (implementer's discretion), applied to the ball and its trail. Change in `tuning`.
* **Self-stopping render loop** (Tier 2): reversed by restoring the unconditional `requestAnimationFrame(frame)` at the end of `frame`. It relies on every canvas change calling `redraw()` or `keepAnimating()`; the six earlier browser scripts all pass on it.
* **A ghost fires as soon as it is due after boot or after the setting is switched on.** `lastActivityMs` starts at 0, so with auto-hide off a first ghost can roll within a tick of the widget being shown. Reverse by seeding `lastActivityMs` at start (a result change, not done here).
* **`frameCounterScript` lives in `tests/checkHarness.py`**, not in a new file, because `checkGhosts.py` and `checkIdle.py` both need it (one source). `checkHarness.py` is not in the plan's file list.
* **Tests added to `tests/test_moments.py`** as the plan and its acceptance grep say, though the file is now past 300 lines (see Deferred).
* **`checkIdle.py --shots`** saves `idleGhostOn.png` (a ghost in the air during the ghosts-on window); nothing is saved without the flag.
* **Idle window figures** are one run each at 20 s; the check threshold is 5 ms/s renderer CPU and zero frames with ghosts off.

## Deviations from Plan

None to the design. Process notes:

- The prompt said 199 tests pass at the start; the checkout had 327 passed, 2 skipped (plan 04-03's count), and now has 338 passed, 2 skipped.
- Task 1's first draft of `checkGhosts.py` included the idle-frame check; it failed on the always-rescheduling loop (120 frames in 2 s), as expected before task 3, so the check moved to task 3 where the plan puts it.
- Task 2 needed no fix to `moments.py` or `engine.py`: every test written for it passed against the task 1 code.

## Issues Encountered

None open.

## Known Stubs

None.

## Deferred

* **Cost with ghosts on:** 137 ms/s of renderer CPU (about 14 percent of one core) over a window, in headless Chromium. It is a real cost for a stream PC if the owner leaves ghosts on. Options for a later pass: draw ghost-only motion at a capped rate, shorten the settle tail, or raise the default interval. Not done: the plan sets the target for ghosts off only.
* `tests/test_moments.py` is now about 490 lines, over the 300 line rule (it was 341 before). Split the ghost cases into `tests/test_ghosts.py` and the helpers into `conftest.py` in a cleanup. `tests/checkGhosts.py` is 176 lines and `checkIdle.py` 136.
* `docs/handoff.md` line 69 lists attract mode as done and the "render loop skips idle frames" wording is outdated (04-RESEARCH noted it); `docs/architecture.md` and `docs/decisions.md` need the `attract` message, invariant 1's wording note and the on-demand loop. Docs are a later plan's files.
* `docs/customizing.md` and the `reduceMotion` description (ghost balls off with Reduce motion) belong to plans 04-05 and 04-06.
* An overlay page opened before this phase ignores `attract` like any unknown message; not browser-tested (needs the old file).
* `ruff` is not installed in `.venv`, so no Python lint; new scripts were run, and `node --check` passed on `overlay.js`.

## Threat Flags

None beyond the plan's register. T-04-15: spies and unchanged state over 30 s, plus `/api/results` and `/api/stats` read in the browser. T-04-16: exit, launch and peek ticks compared with ghosts off. T-04-17: exact key set in a unit test and in the browser. T-04-18: loop stops (0 frames, 0.09 ms/s with ghosts off), interval at least 2000 ms and counted from the ghost's landing.

## UAT list (visual, for end of phase)

Screenshots written by `python tests/checkGhosts.py --shots <folder>` and `python tests/checkIdle.py --shots <folder>` (not judged):

* `ghostInAir.png`: one ghost about a third of the way down the default board, with its faint trail and the pegs it touched glowing
* `idleGhostOn.png`: a ghost in the air during the ghosts-on idle window

Also for UAT: do ghosts read as alive without pulling the eye from a real ball (`tuning.ghostAlpha`), is 8 s a good default interval, the F5 sentence, and owner question 1 (server versus overlay rolled ghost paths).

## Verification

* `.venv/Scripts/python.exe -m pytest -q -p no:cacheprovider`: 338 passed, 2 skipped.
* `python tests/checkGhosts.py`: 15 ok, "all checks passed", server stopped and port closed.
* `python tests/checkIdle.py`: first line "measured in headless Chromium 159.0.8154.6, not OBS", all checks passed.
* Acceptance greps: `ghostBalls` in config.py 1, `def attractMessage` 1, `def maybeGhost` 1, `ghostAlpha` in overlay.js 2, `"attract"` in overlay.js 1, `attract` in test_moments.py 15, `function requestDraw` 1, `requestAnimationFrame(frame)` 1, `state.dirty = true` 1 (inside `redraw`), `not OBS` in checkIdle.py 2.
* No em dash in any changed file. The tree was clean after each commit.

## Self-Check: PASSED

_Implementer: gsd-executor_
