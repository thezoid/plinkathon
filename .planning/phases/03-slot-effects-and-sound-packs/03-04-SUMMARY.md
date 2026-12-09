---
phase: 03-slot-effects-and-sound-packs
plan: 04
subsystem: overlay
tags: [canvas, confetti, web-audio, chromium-103, playwright, slot-effects]
status: complete

requires:
  - phase: 03-slot-effects-and-sound-packs
    provides: "PlinkoSlot landSound, confetti and floaterColor (03-02); soundFiles and sound.playKind (03-03)"
provides:
  - "plinkathon/static/landing.js: slotFor, landingSound, wantsConfetti, isColor, floaterColorFor (no side effects)"
  - "overlay landingEffects(drop, now, withFloater), shared by animated landings and instant results"
  - "throwConfetti under tuning.maxConfetti; celebrate gated by tuning.jackpotGapMs"
  - "tests/checkSlotEffects.py, a scripted headless Chromium check"
affects: [03-05 dashboard slot table (the fields it edits now take effect), 03-07 smoke test]

estimate:
  tokens: 75000
  raw_tokens: 75000
  tasks: 2
  confidence: low
actuals:
  tokens: 5500
  tasks: 2
  commits: 2
plan_head_before: db53bd6c459ffceeecd53f80e3a4ade75c736643
plan_head_after: 40a6fd31fd5374067e6268769fcb50052508d873
commits: 2

tech-stack:
  added: []
  patterns:
    - "Per-slot effects are read from the overlay's current config by drop.slotIndex at landing time; nothing is stored in the roll, the drop message or queue.json"
    - "landingSound returns an ordered choice list (slot file, then global); the caller plays the first ready file, else the last choice, else the synthesized note"

key-files:
  created:
    - plinkathon/static/landing.js
    - tests/checkSlotEffects.py
  modified:
    - plinkathon/static/overlay.js
    - plinkathon/static/overlay.html

key-decisions:
  - "A slot's own landing sound wins over the jackpot sound on that slot and plays at the landing volume"
  - "isColor compares the canvas read-back after two different sentinels instead of testing against one"

patterns-established:
  - "Overlay choices that depend on config live in static/landing.js as pure functions; overlay.js only wires and draws"

requirements-completed: [SLOT-01, SLOT-02, SLOT-03]

coverage:
  - id: D1
    description: "A ball landing in a slot with its own landing sound plays that file, animated or instant, jackpots included; a slot without one plays the global landing or jackpot sound"
    requirement: SLOT-01
    verification:
      - kind: browser
        ref: "tests/checkSlotEffects.py: slot sound on an animated landing and an instant result; global sound when the slot has none; slot sound wins on a jackpot slot; jackpot sound when the slot has none"
        status: pass
  - id: D2
    description: "A slot file that cannot play falls back to the global choice for that landing, then the synthesized sound"
    requirement: SLOT-01
    verification:
      - kind: browser
        ref: "tests/checkSlotEffects.py: missing.wav on a jackpot slot plays the jackpot sound"
        status: pass
  - id: D3
    description: "Slot confetti Always, Never and Auto, and Reduce motion, decide confetti on every landing"
    requirement: SLOT-02
    verification:
      - kind: browser
        ref: "tests/checkSlotEffects.py: Always with the global toggle off; Never on a jackpot; Auto on a jackpot and on a normal landing; Always with Reduce motion"
        status: pass
  - id: D4
    description: "The floating number uses the slot's number color when the canvas accepts it, else the slot color"
    requirement: SLOT-03
    verification:
      - kind: browser
        ref: "tests/checkSlotEffects.py: #00FF00, notacolor and empty"
        status: pass
  - id: D5
    description: "An effect saved while a ball falls applies to that ball when it lands"
    requirement: SLOT-03
    verification:
      - kind: browser
        ref: "tests/checkSlotEffects.py: floaterColor saved 500 ms into a 3000 ms fall shows on landing"
        status: pass
  - id: D6
    description: "A flood of 100 instant jackpots keeps confetti under the cap and restarts the shake, and starts sounds, only a few times"
    requirement: SLOT-02
    verification:
      - kind: browser
        ref: "tests/checkSlotEffects.py: peak confetti at or under tuning.maxConfetti, 1 to 3 shakes, 1 to 3 buffers"
        status: pass
---

# Phase 3 Plan 04: Overlay slot effects Summary

**Every slot lands its own way in the overlay: its own landing sound, its confetti choice and its number color, all read from the current config when the ball lands (animated or instant), with jackpot floods held to a confetti cap and one flash, shake and banner per jackpot gap.**

## Accomplishments

- `static/landing.js` holds five side-effect-free functions. `slotFor` returns an empty slot for a null, non-integer or out-of-range `slotIndex` (pass-through results, a board that shrank while balls waited), so defaults apply. `landingSound` returns `{ kind, choices }` with the slot's file first and the global jackpot or landing choice last.
- `landingEffects(drop, now, withFloater)` in `overlay.js` is the one landing path: floater (animated only, as before), `celebrate` for a jackpot, `throwConfetti` when `wantsConfetti` says so, `playLanding(drop, slot)`. `landBall` and the instant branch of `handle` both call it.
- `throwConfetti` adds at most `confettiAmount` pieces and never more than `tuning.maxConfetti` on screen; `celebrate` keeps flash, shake and banner and returns early inside `tuning.jackpotGapMs` of the last one (`state.lastCelebrateAt`).
- `tests/checkSlotEffects.py` runs 22 reported lines against a real server and Chromium. The checks were shown able to fail: with the slot sound path removed, three sound lines failed; with `isColor` always true, the slot-confetti Always branch removed, the cap and the jackpot gap removed, five lines failed (Always confetti, both color fallbacks, the cap, the shake count).

## Task Commits

1. Task 1 (tracer): `330993e` feat(03-04): a slot's own landing sound plays when a ball lands there
2. Task 2: `40a6fd3` feat(03-04): per-slot confetti and number color, calmer jackpot floods

Tracer gate: `python tests/checkSlotEffects.py` passed on the exact tree committed for task 1 (and `checkSounds.py` still exited 0) before task 2 began. No `gate="blocking-human"` was set.

## Test results

- Full suite: 181 passed, 2 skipped (unchanged from 03-03; the plan adds browser checks, not pytest tests). `pytest --collect-only` lists nothing from `checkSlotEffects.py`.
- `python tests/checkSounds.py` (22 ok lines) and `python tests/checkExport.py` (15 ok lines) still exit 0, servers stopped.
- Em dash scan over `plinkathon` and `tests` (fonts excluded): nothing. Not run: `ruff`, `semgrep`, `gitleaks` (not installed in `.venv`, carried from 03-01).
- Playback in real OBS was not verified; the check observes which Web Audio buffers start in headless Chromium with a fake device, not what is heard.

`python tests/checkSlotEffects.py --shots <folder>` output:

```
ok   a slot's own landing sound plays on an animated landing
ok   a slot's own landing sound plays on an instant result
ok   a slot with no landing sound plays the global one
ok   a slot's own sound wins over the jackpot sound on that slot
ok   a jackpot in a slot with no sound plays the jackpot sound
ok   a slot file that cannot play falls back to the jackpot sound
ok   slot confetti Always throws confetti with the global toggle off
ok   slot confetti Never throws none on a jackpot with the global toggle on
ok   slot confetti Auto throws confetti on a jackpot
ok   slot confetti Auto throws none on a normal landing
ok   slot confetti Always throws none with Reduce motion on
ok   the number takes #00FF00 for a valid color
ok   the number takes #5BC0EB for a word the canvas refuses
ok   the number takes #5BC0EB for an empty color
ok   a color saved while a ball falls applies when it lands
ok   a flood of 100 jackpots keeps confetti under the cap
ok   a flood of 100 jackpots shakes the board a few times at most
ok   a flood of 100 jackpots starts a few sounds at most
ok   screenshot of the number in #FFF4E0 saved
ok   screenshot of the number in #1E1433 saved
ok   no page errors
ok   server stopped
all checks passed
```

## For UAT

Screenshots of `/overlay?bg` with the floating number showing (the script does not judge them; the owner should confirm the pale and the dark number stay readable on the board):

- `C:\Users\brand\AppData\Local\Temp\claude\s\820066815443\scratchpad\shots\floaterPale.png` (`#FFF4E0`)
- `C:\Users\brand\AppData\Local\Temp\claude\s\820066815443\scratchpad\shots\floaterDark.png` (`#1E1433`)

These live in the session scratchpad, which a reboot or cleanup can clear; re-create them with `python tests/checkSlotEffects.py --shots <folder>`. Also for UAT in real OBS: slot sound and confetti feel, and a raid of instant jackpots on the stream PC.

## Deviations from Plan

- **Task 1 script lines.** The plan's five task 1 lines were reported as six sound lines plus the page-error line (check 4 reports its three variants separately). Task 2's eleven lines became sixteen more lines (confetti 5, colors 3, queued edit 1, flood 3, screenshots 2 plus the same page-error line). All pass.
- **Imports from `checkSounds.py`.** `waitFor`, `audit`, `resetAudit`, `hasDuration` and `waitForFiles` are imported instead of copied, because `checkHarness.py` is not in this plan's `files_modified`. Moving them into the harness is deferred.

## Assumptions (Tier 2)

- **Fallback order for a failed slot file:** slot file, then the global choice for that landing (jackpot sound on a jackpot, landing sound otherwise), then the synthesized note at the global choice's volume. `soundFiles.isReady` decides; a file still loading is treated like a failed one for that landing. Reverse: change the `choices` list in `landingSound` and the `find` in `playLanding`.
- **Confetti cap:** `tuning.maxConfetti` 600, a starting point (the default `confettiAmount` is 110, so about five jackpots' worth), not measured on real OBS. Reverse: one number in `tuning`.
- **Flash, shake and banner skipped inside the jackpot gap:** `celebrate` returns early when the last celebration was less than `tuning.jackpotGapMs` (400 ms) ago, so a close second jackpot shows no banner restart and no second flash. Confetti is not gated by the gap, only capped. Reverse: remove the early return in `celebrate`.
- **`state.config.slots`, not the UI-SPEC's `board.slots`:** `publicView` ships slots at the top level; `board.slots` is the dashboard's shape.
- **`isColor` rule:** a value is a color when the canvas read-back is identical after two different sentinels (`#000000`, `#ffffff`). A refused value leaves each sentinel standing, so the two differ. `#000` passes.
- **Confetti uses `keepAnimating(confettiMs + 300)` itself,** because instant results no longer pass through `celebrate`'s keepAnimating when the slot, not the jackpot, asks for confetti.
- **Slot sound uses the landing volume (`landVolume`)** for jackpots too, per 03-UI-SPEC question 6 (provisional decision in the plan).
- **Check script scratch location:** like 03-03, the scratch data folder and the default `--shots` folder follow the process's `TEMP`; this session pointed it at the scratchpad.

## Deferred

- Move the stateless helpers (`waitFor`, `audit`, `resetAudit`, `hasDuration`, `waitForFiles`) from `tests/checkSounds.py` into `tests/checkHarness.py` and make `checkExport.py` use the harness (`tests/checkSounds.py`, `tests/checkExport.py`).
- `overlay.js` is 825 lines, past the 300-line guideline (it was 810 before this plan, `plinkathon/static/overlay.js`); splitting the sound object, the effects and the drawing into modules is a separate refactor.
- `landBall` still pushes the floater at `slotX(g, drop.slotIndex)`; a slot index past the end after a shrink would draw it off the board, but `spawnBall` refuses balls whose path length no longer matches the rows and `layoutBoard` drops them, so it is not reachable today (`plinkathon/static/overlay.js`, `landingEffects`).

## Known Stubs

None.

## Threat Flags

None. No new endpoint, network request or storage; effects are read from the existing public config. Threat register status: T-03-20 (confetti cap and jackpot gap, flood check), T-03-21 (`isColor` with two sentinels, color check), T-03-22 (lookup at landing time, queued-edit check), T-03-23 (`slotFor` empty slot), T-03-SC (no package added) are all mitigated as planned.

## Self-Check: PASSED

- `plinkathon/static/landing.js` and `tests/checkSlotEffects.py` exist; `function wantsConfetti` is in `landing.js`, `maxConfetti` appears 3 times in `overlay.js`, and the `celebrate` function body has no `state.confetti.push`.
- Commits `330993e` and `40a6fd3` are ancestors of HEAD.
