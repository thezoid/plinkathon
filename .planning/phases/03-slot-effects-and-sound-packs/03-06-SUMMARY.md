---
phase: 03-slot-effects-and-sound-packs
plan: 06
subsystem: dashboard
tags: [dashboard, slot-table, playwright, confetti, sound-files]
status: complete

requires:
  - phase: 03-slot-effects-and-sound-packs
    provides: "PlinkoSlot landSound, confetti and floaterColor fields with titles and enumLabels (03-02), soundControl with isSlot and soundLevelOf (03-05)"
provides:
  - "plinkathon/static/slotdetail.js: slotEffectsText, slotToggleButton, slotDetailRow, slotConfettiField, slotColorField (plus slotLandField, slotPropOf, slotIsHex)"
  - "Board tab slot table: a Show effects toggle per row opening a detail row with landing sound, confetti and number color"
  - "tests/checkSlotTable.py, a scripted headless Chromium check"
affects: [03-07 smoke test]

estimate:
  tokens: 70000
  raw_tokens: 70000
  tasks: 2
  confidence: low
actuals:
  tokens: 9000
  tasks: 2
  commits: 2
plan_head_before: d2c12d2fc88853aab8585554bb2c204e47172d5b
plan_head_after: 6fc62fe62fdd843fb1e746d9a788035504e2e94b
commits: 2

tech-stack:
  added: []
  patterns:
    - "Detail rows are rebuilt from the draft slot on every redraw; the draft holds all state, so open rows lose nothing"
    - "Labels for the hand-built slot table detail row are read from ui.schema.$defs.PlinkoSlot.properties"

key-files:
  created:
    - plinkathon/static/slotdetail.js
    - tests/checkSlotTable.py
  modified:
    - plinkathon/static/dashboard.js
    - plinkathon/static/dashboard.html
    - plinkathon/static/dashboard.css

key-decisions:
  - "Open detail rows are tracked by slot index in a Set in the renderSlotEditor closure"

requirements-completed: [SLOT-01, SLOT-02, SLOT-03]

coverage:
  - id: D1
    description: "Each slot row has a Show effects toggle that opens a detail row with a landing sound control (same as the Look tab), a confetti select (Auto, Always, Never) and a number color with Use slot color; all three are saved on the slot"
    requirement: SLOT-01
    verification:
      - kind: browser
        ref: "tests/checkSlotTable.py: toggle; landing sound saved; confetti options and Never saved as off; number color empty state, Use slot color, saved"
        status: pass
  - id: D2
    description: "Detail edits mark settings unsaved, Discard undoes them; Add slot and Mirror left half keep open rows and carry effects; Remove and Load a preset close rows and preset slots start with default effects"
    requirement: SLOT-02
    verification:
      - kind: browser
        ref: "tests/checkSlotTable.py: Add slot and Mirror left half...; Discard puts the saved effects back"
        status: pass
  - id: D3
    description: "A draft with no effect keys (an imported 0.2.0 file) shows defaults and never the text undefined; the detail row shows the hint about waiting balls and the jackpot sound"
    requirement: SLOT-03
    verification:
      - kind: browser
        ref: "tests/checkSlotTable.py: a file with no effect keys...; the detail row shows the hint"
        status: pass
---

# Phase 3 Plan 06: Slot table effects row Summary

**Every row of the slot table has a Show effects toggle that opens a detail row with the slot's landing sound (the Look tab control), a confetti select and a number color picker, all driven by the PlinkoSlot schema and covered by a scripted headless Chromium check.**

## Accomplishments

- `slotdetail.js` builds the toggle and the detail row; `renderSlotEditor` only gained the `openEffects` set, the actions cell, detail rows in `redraw` and default effects on preset slots.
- The landing sound is `soundControl` with `isSlot` true, so an empty slot says "Uses the landing sound from the Look tab" and Play sound plays at `soundVolume * landVolume / 10000` from the unsaved draft.
- Focus returns to the toggle after it redraws the table, so keyboard users keep their place.
- The check script was shown able to fail: with the `?? ""` reads and the `openEffects.clear()` on Remove broken, two checks failed (one naming the text `undefined`).

## Task Commits

1. Task 1 (tracer): `be2006d` feat(03-06): show effects row with a landing sound per slot
2. Task 2: `6fc62fe` feat(03-06): confetti and number color in the slot effects row

Tracer gate: `python tests/checkSlotTable.py` passed on the exact tree committed in task 1 (4 ok lines), then work expanded. No `gate="blocking-human"` was set. The dashboard.js wiring for the whole plan landed in task 1, so task 2 touched no dashboard.js (the preset defaults were part of that same edit).

## Test results

- Full suite: 181 passed, 2 skipped (unchanged: no Python changed; the two skips are the carried ones).
- `python tests/checkSoundsDashboard.py`, `python tests/checkSlotEffects.py` and `python tests/checkExport.py` exit 0.
- `python tests/checkSlotTable.py --shots <folder>` exits 0. Output:

```
ok   Show effects opens the detail row and the button becomes Hide effects
ok   a landing sound typed in the detail row is found, marks the settings unsaved and is saved on the slot
ok   the confetti select offers Auto (jackpots only), Always and Never, and Never is saved as off
ok   the number color starts empty, Use slot color clears it, and a typed color is saved
ok   Add slot and Mirror left half keep rows open and copy effects; Remove and a preset close them and preset slots start plain
ok   Discard puts the saved effects back
ok   a file with no effect keys shows empty sound, Auto (jackpots only) and an empty color, never undefined
ok   the detail row shows the hint
ok   screenshots of the Board tab with two effects rows open at 1280 and 560 px saved for the owner
ok   no page errors
ok   server stopped
all checks passed
```

- Em dash scan of the changed files: nothing; no CR in the new files. Not run: `ruff`, `semgrep`, `gitleaks` (not installed, carried). Real OBS was not used.

## Deviations from Plan

- **[Rule 1 - Bug] Check script raced the previous save's toast.** `saveAndWait` first matched the stale "Settings saved" toast of an earlier save, so the page re-rendered under a later step. It now blanks the toast before clicking Save.
- **[Rule 1 - Bug] Remove was clipped on narrow screens.** With the added toggle the table squeezed its inputs at 560 px and cut "Remove". Added `min-width: 760px` to `.slotTable`, so the existing `overflow-x: auto` wrapper scrolls it as the UI-SPEC says. Also `white-space: nowrap` on `.slotActions button` and `.slotDetailBox .inline button`, because "Use slot color" wrapped to three lines.
- **Eleven reported ok lines, as the plan requires, but some checks are merged:** checks 4 and 5 each cover several assertions in one line; Add slot, Mirror left half, Remove and Load a preset are one line (check 6). The 1280 and 560 screenshots are one line.
- **Extra CSS beyond the plan:** `.slotDetailBox select { max-width: none; }` (the table's 160px select cap would clip "Auto (jackpots only)") and `.slotDetailBox .inline input:not([type="color"]) { min-width: 0; }`. No new spacing values.
- **Check 6 also asserts Mirror left half copies a slot's effects** (the last slot gets slot 1's tick.wav, off and #00FF00), since the plan relies on the spread copying them.

## Assumptions (Tier 2)

- **Module name** `slotdetail.js`; helper names `slotLandField`, `slotPropOf`, `slotIsHex`, constants `slotTableColumns` (7) and `slotConfettiDefault`. Reverse: rename in the file and in dashboard.js.
- **Toggle text** "Show effects" and "Hide effects" (UI-SPEC question 1, provisional), held in `slotEffectsText`.
- **Open state is kept by index and reset on save**, Discard and Import, because all three call `renderSettings`, which builds a new slot editor. Add slot and Mirror left half keep it; Remove and Load a preset clear it.
- **The picker shows the slot color at render time only**: changing the slot color while a row is open does not move the picker of an empty number color until the row is redrawn or "Use slot color" is clicked.
- **A confetti value outside the schema's options shows Auto** and is left unchanged in the draft until the streamer picks one.
- **Number color text is not marked invalid** on a bad value; the server's 422 sentence after "Not saved." tells the streamer (T-03-28).
- **Check script scratch folders:** like the other check scripts it uses the system temp folder; this session set `TEMP` to a scratchpad folder.

## For UAT

Screenshots from the last run (full page, rows 1 and 2 open, slot 1 landing sound tick.wav; in the scratchpad, not the repo):

- `C:\Users\brand\AppData\Local\Temp\claude\s\820066815443\scratchpad\s06\shots\boardSlots1280.png`
- `C:\Users\brand\AppData\Local\Temp\claude\s\820066815443\scratchpad\s06\shots\boardSlots560.png`

To regenerate: `python tests/checkSlotTable.py --shots <folder>`. Things only a person can judge: the look of the plum inset against the table, that Play sound sounds right for a slot, the 560 px layout (the table scrolls sideways; the detail grid sits inside that scroll), and the hint wording.

## Deferred

- `soundFiles.entries` is still never pruned (carried from 03-03 and 03-05). File: `plinkathon/static/sound.js`, `preload` and `load`.

## Known Stubs

None.

## Threat Flags

None. Slot text reaches the page only through `el()` attributes, `.value` and `textContent` (T-03-27); bad names and colors are refused by the server's validators and shown after "Not saved." (T-03-28). No package added, no endpoint added.

## Self-Check: PASSED

- Created files exist: `plinkathon/static/slotdetail.js`, `tests/checkSlotTable.py`.
- Commits `be2006d` and `6fc62fe` are ancestors of HEAD.
