---
phase: 05-timer-presets
plan: 03
subsystem: dashboard-presets
tags: [dashboard, presets, schema-driven, check-note, toast, playwright]

requires:
  - phase: 05-timer-presets
    provides: presets on the targets schema property (plan 05-01) and the skipZero and resendSafe fields (plan 05-02)
provides:
  - plinkathon/static/presets.js with presetCheckSentence, presetShortCheck, fillPresetNote and presetAddedToast
  - the Add output select built from prop.presets, with a check note under it and a toast after adding a timer preset
  - the presets-aware empty output list line
  - tests/checkPresets.py, a headless Chromium check with screenshots for UAT
affects: [05-04, 05-05]

actuals:
  tokens: 3700
  tasks: 2
  commits: 2
plan_head_before: dc4c50b4e72fe15aea7a439e768f625bd2d7935a
plan_head_after: beabd2e5b0c11fdabc4dad449b52cbed63c465ae
commits: 2

tech-stack:
  added: []
  patterns:
    - "A classic helper script next to dashboard.js that calls el at call time and holds only text and attributes"
    - "The dashboard keeps no copy of server data: presets come from the schema, and Add output spreads preset.target only"

key-files:
  created:
    - plinkathon/static/presets.js
    - tests/checkPresets.py
  modified:
    - plinkathon/static/dashboard.js
    - plinkathon/static/dashboard.html
    - plinkathon/static/dashboard.css

key-decisions:
  - "Add output pushes preset.target only, so check info and help never reach the draft, the saved settings or an export"
  - "The docs link is drawn only for a source that starts with https://"

requirements-completed: [TMR-01, TMR-02, TMR-03]

coverage:
  - id: D1
    description: "The Add output select lists the seven schema presets in order with their labels, and dashboard.js keeps no preset list of its own"
    requirement: TMR-01
    verification:
      - kind: e2e
        ref: "tests/checkPresets.py#checkSelect"
        status: pass
    human_judgment: false
  - id: D2
    description: "Subathon Manager, Mix It Up and Stagetimer each show a note with the check sentence (product, version, how, date, not replayed), both help lines and an Open the product docs link; the other four presets show no note"
    requirement: TMR-03
    verification:
      - kind: e2e
        ref: "tests/checkPresets.py#checkTimerNote"
        status: pass
      - kind: e2e
        ref: "tests/checkPresets.py#checkNoNote"
        status: pass
    human_judgment: false
  - id: D3
    description: "Add output with a timer preset adds a filled card with Skip results of 0 seconds on and Safe to resend off; the draft and the saved settings hold no check or help keys"
    requirement: TMR-01
    verification:
      - kind: e2e
        ref: "tests/checkPresets.py#checkAddCard"
        status: pass
      - kind: e2e
        ref: "tests/checkPresets.py#saveAndCheck"
        status: pass
    human_judgment: false
  - id: D4
    description: "The toast after adding a timer preset repeats the check record for 7 seconds, the select keeps its preset, Streamer.bot shows no toast, and an empty list shows the new line"
    requirement: TMR-03
    verification:
      - kind: e2e
        ref: "tests/checkPresets.py#checkToast"
        status: pass
      - kind: e2e
        ref: "tests/checkPresets.py#checkEmptyList"
        status: pass
    human_judgment: false
  - id: D5
    description: "Preset text never becomes markup and an http source draws no link"
    requirement: TMR-03
    verification:
      - kind: e2e
        ref: "tests/checkPresets.py#checkPresetScripts"
        status: pass
    human_judgment: false
  - id: D6
    description: "How the notes and the toast look at 1280 and 560 px (wrapping, spacing, link color)"
    requirement: TMR-03
    verification: []
    human_judgment: true

duration: 25min
completed: 2026-12-09
status: complete
---

# Phase 5 Plan 03: Presets on the dashboard Summary

**The Add output select now reads the server's seven presets from the schema, shows how each timer preset was checked (product, version, how, date, "Not replayed on this PC") with its help lines and an https-only docs link, and toasts that record after adding one.**

## Performance

- **Duration:** about 25 min
- **Completed:** 2026-12-09
- **Tasks:** 2 of 2
- **Files modified:** 5 (2 created)
- **Tests:** 395 passed, 2 skipped (unchanged from the start of this plan; the new coverage is the browser check). `python tests/checkPresets.py`: all checks passed (25 reports). `python tests/checkExport.py`: no FAIL.

## Accomplishments

- `plinkathon/static/presets.js` (39 lines, SPDX first line): the four helpers, text and attributes only (no `innerHTML`), dates shown as stored.
- `dashboard.js`: the dashboard's own `outputPresets` object is gone. `renderObjectList` builds options from `prop.presets`, draws `p.hint.presetNote` after the `.slotTools` row, refills it on `change`, pushes `{ ...itemDefaults(def), ...clone(preset.target) }`, toasts after adding a timer preset (7000 ms) and shows the new empty line. The file grew by calls only (it shrank by 13 lines net).
- `dashboard.html`: `presets.js` tag after `timeline.js`. `dashboard.css`: `.presetNote`.
- `tests/checkPresets.py` (256 lines): fresh data folder, every output URL it saves points at a closed local port, never presses Send test, posts no event, stops its server by its own process handle.

## Task Commits

1. **Task 1: Picking Subathon Manager on the dashboard shows how it was checked and adds a ready card** - `33c8824` (feat)
2. **Task 2: Every timer preset's note, the toast and the empty list** - `beabd2e` (feat)

## Screenshots for UAT

Written by `python tests/checkPresets.py --shots <folder>` (the folder defaults to a new temporary one; the run prints it):

* `mixItUpNote1280.png` and `mixItUpNote560.png`: the Send results tab with the Mix It Up note
* `stagetimerNote1280.png` and `stagetimerNote560.png`: the same with the Stagetimer note
* `stagetimerToast560.png`: the toast right after adding Stagetimer at 560 px

I looked at `stagetimerNote560.png` and `stagetimerToast560.png`: the note wraps inside the column and the toast wraps inside its box. The remaining judgment (spacing, link color) is for the owner.

## Assumptions

Provisional owner decisions from the plan, each with the one place to change it.

* **Option labels "Mix It Up command" and "Stagetimer (cloud, paid plan)".** Change: `label` in `plinkathon/presets.py`.
* **An always-visible note under the select, not a details element.** Change: `fillPresetNote` in `presets.js` (and the `presetNote` element in `renderObjectList`).
* **The toast after Add output, 7000 ms, ending "Send test adds real time to your timer."** Change: `presetAddedToast` in `presets.js`; the duration is the third argument of `toast(...)` in `renderObjectList`.
* **The empty-list line "No outputs yet. Pick your timer or bot below, then press Add output."** Change: `renderObjectList` in `dashboard.js`.
* **Check sentence formats** from the 05-UI-SPEC copy table. Change: `presetCheckSentence` and `presetShortCheck` in `presets.js` (the check script rebuilds the same text in Python, so change `checkSentence` and `shortCheck` in `tests/checkPresets.py` too).
* **Tier 2:** an unknown `how` value falls back to the "documentation and source" sentence. Presets are server data tested in plan 05-01, so this is a default, not a guess about new values. Revert: make the last line of each helper explicit.
* **Tier 2:** the `change` handler and the first fill read the selected preset through one `chosenPreset()` closure in `renderObjectList`, which also serves Add output. A preset list that is missing from the schema (an older server) gives an empty select and no note rather than an error.

## Deviations from Plan

None - plan executed exactly as written. The plan put the toast and the empty-list line in task 2 and I kept that split.

## Issues Encountered

None.

## Known Stubs

None.

## Deferred

* Docs (`docs/architecture.md`, `docs/decisions.md`, `README.md`, `docs/handoff.md`) do not describe the dashboard presets note yet; plan 05-05 covers them.
* The skipped badge, skipped Send test copy and resend warning are plan 05-04. Until then a skipped delivery looks like an ordinary one on the dashboard.
* The check script screenshots only the Stagetimer toast; the Mix It Up toast is checked by text only.
* `ruff` is not installed in `.venv`, so no lint run (same as plans 05-01 and 05-02).

## Threat Flags

None beyond the plan's register. T-05-11 (a help line of `<b>x</b>` draws no element and an `http://` source draws no link), T-05-12 (draft and saved settings checked for check and help keys) and T-05-13 (no Send test, no event, closed port set on every saved card) are covered by `tests/checkPresets.py`.

## Verification

* `.venv/Scripts/python.exe -m pytest -q -p no:cacheprovider`: 395 passed, 2 skipped.
* `python tests/checkPresets.py`: all checks passed. `python tests/checkExport.py`: no FAIL.
* `node --check plinkathon/static/presets.js`: ok.
* Acceptance greps: `const outputPresets` in dashboard.js 0, `prop.presets` 1, `function fillPresetNote` 1, `/static/presets.js` in dashboard.html 1, `presetNote` in dashboard.css 1, `innerHTML` in presets.js 0, the old empty line 0, "Pick your timer or bot below" 1, `presetAddedToast` in dashboard.js 1, `checkPresets.py` 256 lines.
* No em dash in any changed file.
* Nothing was sent to a real Subathon Manager, Mix It Up or Stagetimer, and the owner's copy on port 8777 was never touched.

## Self-Check: PASSED

_Implementer: gsd-executor_
