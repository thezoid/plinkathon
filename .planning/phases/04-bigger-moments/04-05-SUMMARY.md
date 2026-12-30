---
phase: 04-bigger-moments
plan: 05
subsystem: dashboard-moments
tags: [dashboard, keyframes, check-line, timeline, preview-gate, playwright]

requires:
  - phase: 04-bigger-moments
    provides: POST /api/keyframes/check and the check and placeholder schema hints (plan 04-01)
  - phase: 04-bigger-moments
    provides: bigEventAt, bigEnterEffect, bigEnterDurationMs, bigBeatMs, incomingText (plan 04-02)
  - phase: 04-bigger-moments
    provides: the preview replayEntrance hook that takes sequence big (plan 04-03)
provides:
  - plinkathon/static/keyframefield.js with renderKeyframeField, the debounced check, the used-by and empty rules, keyframePreviewText and refreshKeyframeLines
  - plinkathon/static/timeline.js with timelineBox, timelineSegments, updateTimeline (moved) and playBigEntrance
  - a Play big entrance button in the Animations box and in the preview panel
  - tests/checkMomentsDashboard.py (14 headless checks plus screenshots) with helpers in tests/checkMomentsKeyframes.py
affects: [04-06, 04-07]

actuals:
  tokens: 10000
  tasks: 3
  commits: 3
plan_head_before: e03c10b1326d7ca6cbd057f44e288d9e12daf231
plan_head_after: 8a5cea74f835375fe0da4346586ab7b4e6a7a2df
commits: 3

tech-stack:
  added: []
  patterns:
    - "A dashboard control chosen by a schema hint (check keyframes), not by field name"
    - "A gate function between the draft and the preview: only text a check passed goes out"
    - "A request ticket (counter) plus a text comparison drops answers for text that has changed"

key-files:
  created:
    - plinkathon/static/keyframefield.js
    - plinkathon/static/timeline.js
    - tests/checkMomentsDashboard.py
    - tests/checkMomentsKeyframes.py
  modified:
    - plinkathon/static/dashboard.js
    - plinkathon/static/dashboard.html
    - plinkathon/static/dashboard.css

key-decisions:
  - "The check state per field is (passed text, last answer, timer, counter); the line is derived from the current text on every paint, so effect changes and stale answers need no special cases"
  - "An answer is applied only if it carries the newest ticket and its text still equals the field's text; the ticket is bumped on every keystroke and every re-render"
  - "The rows of the timeline are rebuilt on every change inside one host, so the second row and the labels do not exist at all when big moments are off"

patterns-established:
  - "Browser-check helpers split into a second file when a script would pass 300 lines (checkMomentsKeyframes.py beside checkMomentsDashboard.py)"

requirements-completed: [MOM-01, MOM-04]

coverage:
  - id: D1
    description: "Typing keyframes shows the server's message with a problem dot and aria-invalid, or a Looks good line naming the button to press, 400 ms after the last keystroke"
    requirement: MOM-04
    verification:
      - kind: browser
        ref: "tests/checkMomentsKeyframes.py#checkPlaceholderAndRefusal"
        status: pass
      - kind: browser
        ref: "tests/checkMomentsKeyframes.py#checkUsedBy"
        status: pass
    human_judgment: false
  - id: D2
    description: "The preview receives keyframe text only after a check of exactly that text passed; a typed url( never reaches the preview page; saved text plays with no check"
    requirement: MOM-04
    verification:
      - kind: browser
        ref: "tests/checkMomentsKeyframes.py#checkUrlNeverReachesPreview"
        status: pass
      - kind: browser
        ref: "tests/checkMomentsKeyframes.py#checkSaveAndReload"
        status: pass
    human_judgment: false
  - id: D3
    description: "A stale answer is dropped, a failed check shows the check-failed copy and retries on the next keystroke, a 401 opens the token dialog"
    requirement: MOM-04
    verification:
      - kind: browser
        ref: "tests/checkMomentsKeyframes.py#checkStale"
        status: pass
      - kind: browser
        ref: "tests/checkMomentsKeyframes.py#checkFailure"
        status: pass
      - kind: browser
        ref: "tests/checkMomentsKeyframes.py#checkUnauthorised"
        status: pass
    human_judgment: false
  - id: D4
    description: "An empty field shows no line unless a Custom keyframes effect reads it; changing the effect selects re-runs the rules with no request"
    requirement: MOM-04
    verification:
      - kind: browser
        ref: "tests/checkMomentsKeyframes.py#checkEmpty"
        status: pass
    human_judgment: false
  - id: D5
    description: "The Animations box shows one row at 0 and two labelled rows above 0 with the already-shown note; Play big entrance plays the big entrance with the sample banner from both places, even with big moments off"
    requirement: MOM-01
    verification:
      - kind: browser
        ref: "tests/checkMomentsDashboard.py#checkTwoRows"
        status: pass
      - kind: browser
        ref: "tests/checkMomentsDashboard.py#checkPlayBig"
        status: pass
    human_judgment: false
  - id: D6
    description: "The check line and the timeline read well and wrap cleanly with the longest message, at 1280 and 560 px"
    requirement: MOM-04
    verification: []
    human_judgment: true

duration: 50min
completed: 2026-12-09
status: complete
---

# Phase 4 Plan 05: Dashboard half of big moments and custom keyframes Summary

**A keyframe text area with a debounced server check line, a preview that only plays text the server passed, a second timeline row for big moments and Play big entrance in both places, all pinned by 14 headless browser checks.**

## Performance

- **Duration:** about 50 min
- **Completed:** 2026-12-09
- **Tasks:** 3 of 3
- **Files:** 7 (4 created, 3 modified)
- **Tests:** pytest 338 passed, 2 skipped (no Python code changed; the checkout had 338 at the start, not the 199 the prompt named). `python tests/checkMomentsDashboard.py`: 14 ok. `checkSoundsDashboard.py`, `checkSlotTable.py` and `checkExport.py` still pass.

## Accomplishments

- `keyframefield.js` (129 lines, every function under 30): the control chosen by `prop.check === "keyframes"`, the 400 ms check through `apiFetch`, the used-by and empty copy from the 04-UI-SPEC, `keyframePreviewText` as the one gate to the preview, `seedKeyframeChecks` from the saved settings and `refreshKeyframeLines` called by `markDirty`.
- `timeline.js` (64 lines): `updateTimeline` moved out of `dashboard.js`, `timelineSegments` for the normal and big rows, `timelineBox` with the third button; `dashboard.js` shrank by about 28 lines and grew by calls only.
- Mutation checks: making the gate return its input made the `url(` check fail; removing the ticket and text comparison made the stale check fail (after the check was sharpened, see Assumptions); sending `sequence: "normal"` from the button made both Play big checks fail.

## Task Commits

1. **Task 1: check keyframes as you type and gate the preview** - `231f890` (feat)
2. **Task 2: keyframe check line follows the effect selects** - `35e5623` (feat)
3. **Task 3: big moment timeline row and Play big entrance** - `8a5cea7` (feat)

## Assumptions

Tier 2 decisions and the plan's provisional owner decisions, each with the one place to change it.

* **Live check with a 400 ms debounce** (04-CONTEXT open question 2, 04-UI-SPEC provisional 4). The narrower option: delete `scheduleKeyframeCheck` and `runKeyframeCheck` in `keyframefield.js`, and the calls in `renderKeyframeField`; the line then shows only after Save and the preview plays custom keyframes only after a save (the seeding from saved settings keeps that working).
* **Play big entrance in both places, always enabled** (provisional 3). Remove the `replayBig` button in `dashboard.html`, its line in `wire`, and the third button in `timelineBox`.
* **Timeline row labels** "Normal event" and "Big moment ({n} or more subs)" (provisional 6): the two strings in `updateTimeline`.
* **Copy**: every string is the 04-UI-SPEC row, in `keyframeReaders` and `keyframeCopy` (keyframefield.js) and `timelineSegments`, `timelineAlreadyShown` and `updateTimeline` (timeline.js).
* **`updateTimeline` moved to `timeline.js`** (Tier 2). Move it back to reverse; `markDirty` still calls it by name.
* **Stale and failed checks.** Every keystroke and every re-render bumps a per-field counter and clears the timer; an answer is applied only when it carries the newest ticket and the field's text still equals the checked text. A network error or a 5xx shows the lilac dot and the check-failed copy, keeps the previous passed text, and the next keystroke (or a re-render of the same text) asks again. While a request is in flight the line keeps its previous state.
* **Seeding of passed text.** `seedKeyframeChecks(ui.saved)` runs in `init` and after a successful `save`, so saved keyframes play in the preview with no check. Import and Reset do not seed: imported text is checked like typed text.
* **A 422 from the check route** (text over 65536 characters, the route's own cap) shows the validator's "are over 4 KB" copy with the problem dot instead of the check-failed copy. The 04-UI-SPEC has no row for it; this reuses its too-large row. Remove the `err.status === 422` branch in `runKeyframeCheck` to reverse.
* **Empty with a Custom keyframes effect also sets `aria-invalid="true"`** on the text area, since the line says it is a problem and save would refuse it. The spec only lists it for refused text. Change in `keyframeLineState`.
* **Timeline rows are rebuilt on every change** inside `#timelineRows`; the `#timeline` and `#timelineLegend` ids sit on the first row. When `bigEventAt` is 0 the label and the second row are not in the page at all. With auto-hide off the "Always on screen" note goes on the first row only; the big row ends with the already-shown note either way. `timelineSegments` takes the banner text as an optional fourth parameter (default: the draft's), because `incomingText` is in the text section, not the animation section the plan's signature takes.
* **The stale check asserts the observable effect.** An answer for changed text cannot show on the line anyway (the line compares text), so the check holds a request, types other text, lets the held request answer "ok", then types the first text again and requires a new request. Without the drop the first text would count as passed and no request would go out.
* **Checks split into two files** (`checkMomentsKeyframes.py` holds helpers and the keyframe checks, `checkMomentsDashboard.py` the timeline, replay and screenshots) to keep both under 300 lines (240 and 155). The plan names one file; reverse by pasting them together and accepting about 395 lines.
* **Task commit boundaries.** `keyframefield.js` was written whole before the first commit, so task 1's commit already holds the used-by and empty logic; task 2's commit adds the `markDirty` call and the tests for those states.

## Deviations from Plan

None - plan executed exactly as written, apart from the Tier 2 items above (the 422 branch, the file split and the optional `timelineSegments` parameter).

## Issues Encountered

None open. The first version of the stale check passed even with the stale guard removed (the line compares text, so a stale answer is already invisible); it was rewritten to pin the guard (see Assumptions).

## Known Stubs

None.

## Deferred

* The timeline still ignores Reduce motion for both rows (04-UI-SPEC deferred item, unchanged).
* `docs/customizing.md` still needs the keyframe rules, `.incoming` and `.boardView` (carried from 04-01 and 04-03): belongs with the docs plan.
* The page has no automated check of the layout at 560 px beyond the screenshots; wrapping of the longest message is for the owner's look.
* `ruff` is not installed in `.venv`, so no Python lint; the scripts were run and compile.

## Threat Flags

None beyond the plan's register. T-04-21: the recorder sees every preview message and the `url(` case fails if the gate is removed. T-04-22: every call goes through `apiFetch`; the 401 case opens the token dialog. T-04-23: `keyframefield.js` has no `innerHTML` (acceptance grep 0). T-04-24: 400 ms debounce, stale answers dropped, no retry loop.

## UAT list (visual, for end of phase)

Screenshots written by `python tests/checkMomentsDashboard.py --shots <folder>` (not judged):

* `timelineTwoRows1280.png` and `timelineTwoRows560.png`: the Animations box with the Normal event and Big moment rows
* `keyframeMessage1280.png` and `keyframeMessage560.png`: the entrance field with the longest validator message (function not allowed in transform)

Also for UAT: typing a real custom entrance and pressing Play entrance and Play big entrance; whether the check line reads well under the text area.

## Verification

* `.venv/Scripts/python.exe -m pytest -q -p no:cacheprovider`: 338 passed, 2 skipped.
* `python tests/checkMomentsDashboard.py`: 14 ok, "all checks passed", server stopped and port closed.
* Acceptance greps: `function renderKeyframeField` 1, `keyframefield.js` in the html 1, `keyframePreviewText` in dashboard.js 2, `keyframeStatus` in dashboard.css 2, `innerHTML` in keyframefield.js 0, `function refreshKeyframeLines` 1, `refreshKeyframeLines` in dashboard.js 1, `Press Play big entrance` 1, `keyframefield.js` 129 lines, `function updateTimeline` 1 in timeline.js and 0 in dashboard.js, `Play big entrance` in the html 1, `timeline.js` in the html 1.
* No em dash in any changed file. The tree was clean after each commit. Local branch is 133 commits ahead of origin/main (stacked phases); nothing pushed.

## Self-Check: PASSED

_Implementer: gsd-executor_
