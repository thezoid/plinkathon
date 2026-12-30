---
phase: 04-bigger-moments
plan: 03
subsystem: overlay-moments
tags: [overlay, web-animations, keyframes, incoming-banner, preview-replay, playwright]

requires:
  - phase: 04-bigger-moments
    provides: customPairs and the custom effect fields, validated on the server (plan 04-01)
  - phase: 04-bigger-moments
    provides: widget enter with a sequence key and the moment message on /ws (plan 04-02)
provides:
  - plinkathon/static/moments.js with sequenceOf, entranceMs, fillIncoming, customFrameKeys, customKeyframes, sampleIncomingDrop
  - the .incoming banner element, styles and showIncoming in the overlay
  - playPresence(entering, name) and setPresence(next, animate, name) with the big sequence and the custom keyframes guard
  - a preview replayEntrance hook that takes a sequence, waits like the server and shows a sample banner
  - tests/checkMoments.py (32 headless checks) with tests/checkMomentsPage.py helpers
affects: [04-04, 04-05, 04-06, 04-07]

actuals:
  tokens: 6600
  tasks: 3
  commits: 3
plan_head_before: d8731bbb7b30ff6c74e76860d85bb83675d5f99b
plan_head_after: fef3fc381ee31219df999fd45a0f5ba60da750f9
commits: 3

tech-stack:
  added: []
  patterns:
    - "Pure overlay helpers in a classic script (moments.js) loaded before overlay.js; overlay.js grows by calls"
    - "Browser checks observe the page from inside: an Element.animate recorder plus wrapped showIncoming and spawnBall"
    - "One warning per play: custom frames are built once in the spec, so the board and the feed share one result"

key-files:
  created:
    - plinkathon/static/moments.js
    - tests/checkMoments.py
    - tests/checkMomentsPage.py
  modified:
    - plinkathon/static/overlay.js
    - plinkathon/static/overlay.html
    - plinkathon/static/overlay.css

key-decisions:
  - "Custom frames are validated once per play in presenceSpec, then each part animates them inside a try with a fade fallback and settle on every path"
  - "The banner's vertical padding is a transparent border so a two line clamp hides the third line"
  - "Check helpers split into checkMomentsPage.py to keep both scripts under 300 lines"

patterns-established:
  - "replayTimers and replayFrame on state, so a second preview replay cancels the first"

requirements-completed: [MOM-01, MOM-04]

coverage:
  - id: D1
    description: "A big gift bomb plays the big entrance (length, first frame), then the incoming banner during the pause, then the ball"
    requirement: MOM-01
    verification:
      - kind: browser
        ref: "tests/checkMoments.py#checkBigEntrance"
        status: pass
    human_judgment: false
  - id: D2
    description: "A single sub plays the normal fade and no banner"
    requirement: MOM-01
    verification:
      - kind: browser
        ref: "tests/checkMoments.py#checkNormalEntrance"
        status: pass
    human_judgment: false
  - id: D3
    description: "Saved custom entrance and exit keyframes play as written, app easing names mapped to CSS"
    requirement: MOM-04
    verification:
      - kind: browser
        ref: "tests/checkMoments.py#checkSavedCustom"
        status: pass
    human_judgment: false
  - id: D4
    description: "Unparsable, throwing and url( keyframes play a fade with one warning, leave the board on screen and make no foreign request"
    requirement: MOM-04
    verification:
      - kind: browser
        ref: "tests/checkMoments.py#checkGuard"
        status: pass
    human_judgment: false
  - id: D5
    description: "Reduce motion ignores custom keyframes; a second replay restarts a custom entrance from its first frame"
    requirement: MOM-04
    verification:
      - kind: browser
        ref: "tests/checkMoments.py#checkRestartAndReduce"
        status: pass
    human_judgment: false
  - id: D6
    description: "Play entrance and Play big entrance wait the server's total and show the sample banner when the pause starts"
    requirement: MOM-01
    verification:
      - kind: browser
        ref: "tests/checkMoments.py#checkReplayTiming"
        status: pass
    human_judgment: false
  - id: D7
    description: "Empty text, Reduce motion, a restarted banner with markup in a name, and the feed-only overlay"
    requirement: MOM-01
    verification:
      - kind: browser
        ref: "tests/checkMoments.py#checkBannerStates"
        status: pass
    human_judgment: false
  - id: D8
    description: "How the banner looks with a long name, and the entrance feel, read well on a real stream"
    requirement: MOM-01
    verification: []
    human_judgment: true

duration: 45min
completed: 2026-12-09
status: complete
---

# Phase 4 Plan 03: Overlay plays big moments and custom keyframes Summary

**The overlay now plays the big entrance the server names, shows an incoming banner during the pause, plays custom keyframes behind a guard that always leaves the board on screen, and the preview replay waits like the server does.**

## Performance

- **Duration:** about 45 min
- **Completed:** 2026-12-09
- **Tasks:** 3 of 3
- **Files:** 6 (3 created, 3 modified)
- **Tests:** pytest 327 passed, 2 skipped (unchanged: no Python code changed). `python tests/checkMoments.py`: 32 ok, 0 failed. Existing `checkSlotEffects.py` and `checkSounds.py` still pass.

## Accomplishments

- `moments.js` (69 lines): `sequenceOf` falls back to the entrance fields field by field, `fillIncoming` fills `{user}`, `{count}`, `{tier}` in one pass so a name holding `{count}` or `$&` stays as typed, `customKeyframes` keeps only allowlisted keys and maps app easing names, `entranceMs` mirrors the server's `entranceTotalMs`, `sampleIncomingDrop` gives the preview sample.
- Overlay: `showIncoming` (plain `textContent`, restart by remove, reflow, add), `presenceSpec`, `readCustom`, `playCustom`, `playPart`, `replayEntrance`. `handle` passes `msg.sequence` and reacts to `moment`.
- Guard: bad custom text is caught while the spec is built; a throw from `el.animate` is caught per part; either plays a fade with one `console.warn`; if the fade throws too the part settles at once. Nothing about a failure reaches the page.
- Preview: `plinkathon:replayEntrance` takes `sequence`, clears earlier timers and frame, waits `entranceMs`, and for big shows the sample banner at `total - beatMs`.
- A mutation check (forcing the normal sequence in `handle`) made two checks fail, so the big entrance tests pin the wiring.

## Task Commits

1. **Task 1: big entrance and incoming banner** - `3a86512` (feat)
2. **Task 2: custom keyframes behind a guard** - `39bf3cf` (feat)
3. **Task 3: preview replay timing and sample banner** - `fef3fc3` (feat)

## Assumptions

Tier 2 decisions and the plan's provisional owner decisions, each with the one place to change it.

* **Overlay key allowlist and backstop:** frame keys `opacity`, `transform`, `filter`, `clipPath`, `offset`, `easing` (`customFrameKeys`); values are refused when their JSON text matches `url(`, `image-set` or a backslash (`customBlocked`). The backslash and `image-set` are an addition to the plan's `url(`: a CSS escape could spell `url(` past a plain check, and the server's own validator blocks the same tokens. Change both constants in `moments.js`.
* **Warning once per play:** the board and the feed share one built result, so a bad entrance logs one warning, not one per part (the plan says one console warning). Change in `readCustom` and `warnCustom`.
* **`incomingMinMs` 1200** in `tuning` (implementer's discretion). The banner lasts `max(durationMs, 1200)`, so with the default pause of 1500 it matches the pause.
* **Sample banner:** `test_viewer`, gift, tier 1, count equal to `bigEventAt` when above 0, else 10. Change in `sampleIncomingDrop`.
* **Replay timers:** kept on `state` (`replayTimers`, `replayFrame`); a new replay cancels the old ones and hides a banner left by the last. `plinkathon:replayExit` is unchanged and does not cancel them (a leftover timer only flips presence from `entering`, so an exit wins).
* **Banner element and place:** own `.incoming` element, separate from the jackpot `.banner`, body font 700 at 24px, a pill 16px from the board top (04-UI-SPEC provisional questions 1 and 2). Change the `.incoming` rule in `overlay.css`.
* **Banner padding as a border:** `border: solid transparent; border-width: 8px 16px; padding: 0` replaces the spec's `padding: 8px 16px`. A line clamp shows the next line inside padding (seen in a first screenshot at 360px); the border looks the same and clips cleanly. Reverse by restoring the padding line and accepting the peeking line.
* **One entrance keyframes field** for Entrance and Big entrance; an interrupted custom entrance restarts from its first frame and a custom exit plays from its first frame too, with no blend (04-CONTEXT).
* **Check helpers split into a new file** `tests/checkMomentsPage.py` (not in the plan's file list) so `checkMoments.py` stays under 300 lines (243 and 91). Reverse by pasting the helpers back and accepting about 330 lines.
* **Screenshots** are taken through the preview page with `handle({type: 'moment', ...})`, not with a real 1000-sub gift, to avoid queueing a thousand balls.

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 1 - Bug] Banner clamp let a third line show inside the padding**
- **Found during:** Task 3 (long-name screenshot at 360px)
- **Issue:** `-webkit-line-clamp: 2` with `padding: 8px 16px` showed the top of "gifted 1000" under the second line.
- **Fix:** transparent border instead of padding (see Assumptions).
- **Files modified:** `plinkathon/static/overlay.css`
- **Commit:** `fef3fc3`

**2. [Rule 1 - Bug] Two warnings per bad entrance**
- **Found during:** Task 2 (first check run)
- **Issue:** the plan puts the guard in the per-part animation, so the board and the feed each warned.
- **Fix:** build the custom frames once in `presenceSpec`; `warnCustom` logs once per play.
- **Commit:** `39bf3cf`

**3. [Rule 1 - Bug] Regex typo from a shell heredoc**
- **Found during:** Task 2, before any run: `customBlocked` lost one backslash and was not a valid regex. Fixed and checked with node, then covered by the escape case in `checkGuard`.

### Process notes

- The prompt said 199 tests pass at the start; the checkout had 327 passed, 2 skipped (plan 04-02's count), and still has.
- `docs/customizing.md` (the stable class list, `.incoming`) is not in this plan's file list, so it is not updated here; see Deferred.

## Issues Encountered

None open.

## Known Stubs

None.

## Deferred

* `docs/customizing.md` should list `.incoming` (and later `.boardView`) as stable class names, per 04-UI-SPEC. Not in this plan's files; belongs with the docs plan.
* A long name loses the count in the banner: at 360px a 25 character name with a count of 1000 shows "Incoming: abcdefghijklmnopqrstuv..." and drops "gifted 1000" to the two line clamp. The spec asks for at most two lines; owner can judge in UAT whether `nameTagMaxChars` style shortening of `{user}` in the banner is wanted.
* An overlay page loaded before this phase keeps playing the normal entrance when it gets `sequence: "big"`, and shows nothing for a `moment`: it ignores both, as it ignores any unknown key. A custom effect on an old overlay falls to its `default` frames (no motion) and the board still appears. Not browser-tested (needs the old file).
* The preview's `Play entrance` and `Play big entrance` buttons are plan 04-05's; this plan only made the message hook accept `sequence`. The dashboard as it is today sends no sequence and now waits the pause as well.
* `ruff` is not installed in `.venv`, so no Python lint; the new check scripts were compiled with `ast.parse` and run.

## Threat Flags

None beyond the plan's register. T-04-11 is pinned by the guard checks (unparsable, throwing, `url(`, escape, empty text) and the "board ends on screen with no running animation" assertion. T-04-12: allowlist and `url(` refusal, with the foreign-request recorder empty. T-04-13: the `a&b <i>` name check reads `textContent` and `innerHTML`. T-04-14: the existing origin check still guards every message.

## UAT list (visual, for end of phase)

Screenshots written by `python tests/checkMoments.py --shots <folder>` (not judged):

* `incomingSample.png`: the sample banner "Incoming: test_viewer gifted 10" at the default 560px board
* `incomingLong560.png`: a 25 character name with a count of 1000 at 560px
* `incomingLong360.png`: the same at a 360px board

Also for UAT: the feel of the big zoom entrance and the banner timing on a real big gift, and a custom entrance of the owner's own.

## Verification

* `.venv/Scripts/python.exe -m pytest -q -p no:cacheprovider`: 327 passed, 2 skipped.
* `python tests/checkMoments.py`: 32 ok, "all checks passed", server stopped and port closed.
* Acceptance greps: `id="incoming"` 1, `moments.js` in the html 1, `function sequenceOf` 1, `incomingMinMs` 2, `sequence` in overlay.js 2 or more, `.incoming` in overlay.css 4, `function customKeyframes` 1, `custom keyframes could not play` 1, `function entranceMs` 1, `sampleIncomingDrop` in overlay.js 1, `--shots` in checkMoments.py 3. `moments.js` is 69 lines.
* No em dash in any changed file. The tree was clean after each commit.

## Self-Check: PASSED

_Implementer: gsd-executor_
