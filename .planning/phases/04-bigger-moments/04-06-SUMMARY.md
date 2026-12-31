---
phase: 04-bigger-moments
plan: 06
subsystem: jackpot-zoom
tags: [overlay, config, zoom, web-animations, reduce-motion, playwright]

requires:
  - phase: 04-bigger-moments
    provides: the moments helpers and the check harness for overlay scripts (plans 04-02, 04-03)
  - phase: 04-bigger-moments
    provides: the self-stopping render loop and the ghost-ball reduceMotion wording (plan 04-04)
provides:
  - AnimationSettings.jackpotZoom (off by default) and the longer Reduce motion description
  - .boardView, a clipping wrapper around the canvas
  - zoomTo(slotIndex) and tuning.zoomScale and tuning.zoomMs in overlay.js, called from celebrate
  - tests/checkZoom.py (35 headless checks plus three screenshots)
affects: [04-07]

actuals:
  tokens: 7000
  tasks: 2
  commits: 2
plan_head_before: f8735850455a07c95cf91efa5dcf22f3b6fe0322
plan_head_after: 077a9863dda0b3386996ce1437f8e70e237d1461
commits: 2

tech-stack:
  added: []
  patterns:
    - "A zoom is a Web Animation on the canvas inside an overflow:hidden wrapper, so the clip box does not scale with it"
    - "Browser checks record every animate call with the target id, frames, options and transform origin, and pause an animation at a fixed time for a rect or a screenshot"

key-files:
  created:
    - tests/checkZoom.py
  modified:
    - plinkathon/config.py
    - plinkathon/static/overlay.js
    - plinkathon/static/overlay.html
    - plinkathon/static/overlay.css

key-decisions:
  - "The zoom animates the canvas, not .boardView: a scale transform on an overflow:hidden element scales its clip box too, so the board would grow past its own box"
  - "One toggle, jackpotZoom, default off; scale and length live in tuning"

requirements-completed: [MOM-03]

coverage:
  - id: D1
    description: "With Zoom toward the slot on a jackpot on, a jackpot zooms the board toward the winning slot and back in 1200 ms (four frames, scale 1.25 held from 0.25 to 0.65, origin on the slot and the bucket row center)"
    requirement: MOM-03
    verification:
      - kind: browser
        ref: "tests/checkZoom.py#checkZoomRuns"
        status: pass
    human_judgment: false
  - id: D2
    description: "The zoom stays inside the board: the clip box keeps its size and place while the canvas grows, banners sit beside the box, the shake still runs on the board block"
    requirement: MOM-03
    verification:
      - kind: browser
        ref: "tests/checkZoom.py#checkClipsInsideTheBox"
        status: pass
      - kind: browser
        ref: "tests/checkZoom.py#checkStructure"
        status: pass
    human_judgment: false
  - id: D3
    description: "No zoom with Reduce motion on or the toggle off; Reduce motion also keeps no shake"
    requirement: MOM-03
    verification:
      - kind: browser
        ref: "tests/checkZoom.py#checkReduceMotion"
        status: pass
      - kind: browser
        ref: "tests/checkZoom.py#checkToggleOff"
        status: pass
    human_judgment: false
  - id: D4
    description: "Instant jackpots zoom, a flood of jackpots zooms once per jackpot gap and again after it"
    requirement: MOM-03
    verification:
      - kind: browser
        ref: "tests/checkZoom.py#checkInstant"
        status: pass
      - kind: browser
        ref: "tests/checkZoom.py#checkFlood"
        status: pass
    human_judgment: false
  - id: D5
    description: "After a zoom the canvas is at scale 1 with no animation, and the presence exit and a new entrance still animate the board block and end with it visible"
    requirement: MOM-03
    verification:
      - kind: browser
        ref: "tests/checkZoom.py#checkBoardRestored"
        status: pass
      - kind: browser
        ref: "tests/checkZoom.py#checkPresenceAfterZoom"
        status: pass
    human_judgment: false
  - id: D6
    description: "A jackpot in the first and the last slot zooms toward that slot and stays clipped to the board box"
    requirement: MOM-03
    verification:
      - kind: browser
        ref: "tests/checkZoom.py#checkEdgeSlots"
        status: pass
    human_judgment: false
  - id: D7
    description: "How the zoom feels on stream: 1.25 times in, a short hold, out; whether the square clip at the board corners looks right"
    requirement: MOM-03
    verification: []
    human_judgment: true

duration: 25min
completed: 2026-12-09
status: complete
---

# Phase 4 Plan 06: Jackpot zoom Summary

**With the new Zoom toward the slot on a jackpot toggle on, a jackpot pulls the canvas 1.25 times toward the winning slot and back in 1.2 s inside a clipping wrapper, off for Reduce motion, one per jackpot gap, and the banners, feed and shake do not move.**

## Performance

- **Duration:** about 25 min
- **Completed:** 2026-12-09
- **Tasks:** 2 of 2
- **Files:** 5 (1 created, 4 modified)
- **Tests:** pytest 338 passed, 2 skipped (unchanged: the generic old-settings test covers the new field's default). `python tests/checkZoom.py`: 35 ok, all checks passed. Rerun on the new wrapper: `checkSlotEffects.py` 22 ok, `checkMoments.py` 32 ok, `checkGhosts.py` 16 ok, each with no FAIL line.

## Accomplishments

- `config.py`: `jackpotZoom` right after `jackpotShake`, with the 04-UI-SPEC title and description, and the `reduceMotion` description from 04-UI-SPEC ("Plain fades only: no shake, zoom, ghost balls or confetti, and custom keyframes are skipped. Results still play out the same.").
- `overlay.html` and `overlay.css`: `<div class="boardView" id="boardView">` around `canvas#board` with `.boardView { overflow: hidden; }`; `.incoming` and `.banner` stay beside it in `boardBlock`; `.boardView` joins the stable class names comment in `overlay.css`.
- `overlay.js`: `tuning.zoomScale` 1.25 and `tuning.zoomMs` 1200, `zoomTo(slotIndex)` and one line in `celebrate` after the gap check: `if (a.jackpotZoom && motionOk()) zoomTo(drop.slotIndex);`. `state.dirty = true` still appears once (in `redraw`); the zoom needs no redraw because it is a compositor transform and the banner already keeps the loop alive.
- `tests/checkZoom.py` (296 lines): records every `animate` call with id, frames, options and the transform origin at that moment, pauses a running zoom at 500 ms for rects and screenshots. A mutation (dropping the `motionOk()` gate) made the Reduce motion check fail; the file was restored from git.

## Task Commits

1. **Task 1: zoom the board toward the winning slot on a jackpot** - `e2bd29b` (feat)
2. **Task 2: zoom gates, jackpot gap, edge slots and presence after zoom** - `077a986` (test)

## Assumptions

Tier 2 decisions and the plan's provisional owner decisions, each with the one place to change it.

* **The wrapper is `.boardView`, and the zoom animates the canvas inside it, not the wrapper** (a deviation from the plan's wording, see below). Change: in `zoomTo` swap `els.canvas` for the wrapper and the clip is lost.
* **`zoomScale` 1.25 and `zoomMs` 1200** in `tuning` (04-CONTEXT), not in settings. One edit each.
* **One toggle, `jackpotZoom`, default off** (04-CONTEXT, provisional). The field name is persisted in `settings.json` and exports, so renaming costs a migration; changing the default is one edit in `config.py`.
* **Instant jackpots zoom too**, through `celebrate` and its `jackpotGapMs` gate (04-CONTEXT, decided autonomously). To exclude them, add an animated-landing test around the `zoomTo` call.
* **Keyframe offsets 0, 0.25, 0.65, 1 with `ease-in-out`** (04-UI-SPEC, implementer's discretion). One edit in `zoomTo`.
* **The Reduce motion description** is the 04-UI-SPEC copy, still provisional until the owner confirms the UI copy. One edit in `config.py`.
* **No `els.boardView`:** the wrapper is only reached from CSS and the tests, so `els` has no entry for it (YAGNI); a later plan that needs it adds one line.
* **`checkZoom.py` runs with the widget always shown** (`autoHide` off) and uses a pause at 500 ms inside the hold for rects and screenshots, so the shots are deterministic. It is 296 lines, under the 300 limit, and not a pytest file.
* **No docs edits here:** `docs/customizing.md` still lists the old stable class names (see Deferred).

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 1 - Bug] The plan's wrapper cannot clip the zoom if the wrapper itself is animated**
- **Found during:** Task 1, while designing the clip check (confirmed with a bounding-rect check and a screenshot before the change was kept)
- **Issue:** The plan animates `els.boardView` and gives `.boardView` `overflow: hidden`. A scale transform applies to the element's own box as well as its content, so the clip box would grow to 1.25 times its size and spill over the feed and past the board, which breaks the plan's truth "the zoom scales only the board canvas inside its own box".
- **Fix:** `zoomTo` animates the canvas, which sits inside the untransformed `.boardView` that clips it. Transform origin is still in canvas CSS pixels (the canvas fills the wrapper), so the same `slotX` and bucket-row-center values apply. `checkClipsInsideTheBox` pins that the wrapper keeps its size and place while the canvas grows.
- **Files modified:** `plinkathon/static/overlay.js`, `tests/checkZoom.py`
- **Commit:** `e2bd29b`
- **Plan wording not met literally:** the task 1 check "one `animate` on `#boardView`" became "one four-frame `animate` on `#board`"; `els.boardView` is not in `els`.

### Process notes

- The first clip check compared the box to the screen and failed by 7 and 6 px, because the shake moves `boardBlock` while the zoom is paused. The check now compares the box to `boardBlock`, which is what the claim is about. No source change.
- Task 2 needed no fix to `overlay.js`: every gate check passed against the task 1 code.

## Issues Encountered

None open.

## Known Stubs

None.

## Deferred

* `docs/customizing.md` line 30 lists the stable class names without `.incoming` and `.boardView`, and the handoff, architecture and decisions docs need the zoom, the wrapper and the clip rationale. Docs belong to plan 04-07.
* `plinkathon/themes/neon.css` has a `.board canvas` selector that matches nothing today (04-RESEARCH noted it); not touched.
* The clip is a rectangle, so with a zoom near the board's rounded corners the corner radius reads slightly squarer mid-zoom. It is on the UAT list; rounding the wrapper (`border-radius: var(...)` with the canvas radius) is a one-line option if it looks wrong.
* `ruff` is not installed in `.venv`, so no Python lint; the script was run, and `node --check` passed on `overlay.js`.

## Threat Flags

None beyond the plan's register. T-04-19: the zoom runs on the canvas, not on the board block, with no `fill`; the checks pin scale 1 and no running animation 1.5 s after, and an exit and a new entrance after a zoom ending with the board visible. T-04-20: `motionOk()` and the jackpot gap gate the zoom; the checks pin no zoom with Reduce motion on and one zoom for a flood of six.

## UAT list (visual, for end of phase)

Screenshots written by `python tests/checkZoom.py --shots <folder>` (not judged):

* `zoomMidSlot3.png`: a jackpot mid-zoom toward slot 3, the board clipped to its box, the jackpot banner unscaled
* `zoomMidFirstSlot.png`: the same toward the first slot, at the left edge
* `zoomMidLastSlot.png`: the same toward the last slot, at the right edge

Also for UAT: does 1.25 times over 1.2 s feel like a camera move without hiding the other slots, and do the squarer corners mid-zoom matter (turn the toggle on in the Animations box to try it).

## Verification

* `.venv/Scripts/python.exe -m pytest -q -p no:cacheprovider`: 338 passed, 2 skipped.
* `python tests/checkZoom.py`: 35 ok, "all checks passed", server stopped and port closed (scratch data folder and free port, stopped by its handle).
* `python tests/checkSlotEffects.py` 22 ok, `python tests/checkMoments.py` 32 ok, `python tests/checkGhosts.py` 16 ok, none with a FAIL line.
* Acceptance greps: `jackpotZoom` in config.py 1, `id="boardView"` in overlay.html 1, `boardView` in overlay.css 2, `zoomScale` in overlay.js 2, `state.dirty = true` in overlay.js 1, `reduceMotion` in checkZoom.py 2, `--shots` in checkZoom.py 3.
* No em dash in any changed file. The tree was clean after each commit. Nothing pushed.

## Self-Check: PASSED

_Implementer: gsd-executor_
