---
phase: 04-bigger-moments
plan: 01
subsystem: settings-validation
tags: [pydantic, keyframes, validator, fastapi, settings-fallback]

requires:
  - phase: 03-sound-and-slot-effects
    provides: clearOrRefuse and the fromDisk load context, the settings-0.2.0 fixture method
provides:
  - plinkathon/keyframes.py with problem(text, kind), the one pure keyframe validator
  - the custom effect and the customEnterKeyframes and customExitKeyframes settings
  - POST /api/keyframes/check behind requireAuth
  - a disk fallback so bad keyframes never leave the board invisible
  - tests/fixtures/settings-phase3.json and a generic old-settings load test
affects: [04-02, 04-03, 04-05, 04-06]

actuals:
  tokens: 9900
  tasks: 3
  commits: 3
plan_head_before: af12de550ef04c738178ba0498f941a94ba060d1
plan_head_after: d52336cfb8b82ead439c62f2a0bfd9b33eba2c71
commits: 3

tech-stack:
  added: []
  patterns:
    - "One pure validator module that config.py (every load path) and an API route both call"
    - "field_validator clears or refuses, model_validator(mode=after) falls back, both keyed on the fromDisk context"

key-files:
  created:
    - plinkathon/keyframes.py
    - tests/test_keyframes.py
    - tests/fixtures/settings-phase3.json
  modified:
    - plinkathon/config.py
    - plinkathon/app.py
    - tests/test_api.py
    - tests/test_sounds.py
    - tests/fixtures/README.md

key-decisions:
  - "Keyframe text is validated on every path whenever it is not empty; a custom effect with empty text is refused on save and plays a fade from disk"
  - "The check route answers 200 with ok and message, so a refusal reads as a line under the field, not a 422"
  - "custom is the last entry of effectNames, so existing dropdown order is unchanged"

patterns-established:
  - "customPairs and emptyCustomMessages are module level in config.py, one place for plan 04-02 to add bigEnterEffect"

requirements-completed: [MOM-04]

coverage:
  - id: D1
    description: "A pasted entrance with a separate scale key is refused on save with the frame and the fix, and nothing is saved"
    requirement: MOM-04
    verification:
      - kind: unit
        ref: "tests/test_keyframes.py#testSeparateScaleIsRefusedOnSaveAndNothingChanges"
        status: pass
    human_judgment: false
  - id: D2
    description: "Every value in a frame is checked against the allowlist and caps; NaN, url(, var(, timing keys, unknown keys, bad easing, bad offsets and an invisible ending are refused"
    requirement: MOM-04
    verification:
      - kind: unit
        ref: "tests/test_keyframes.py (values inside a frame section)"
        status: pass
    human_judgment: false
  - id: D3
    description: "POST /api/keyframes/check answers from the same validator, needs the token from another machine and refuses a cross-site Origin"
    requirement: MOM-04
    verification:
      - kind: integration
        ref: "tests/test_api.py#testKeyframeCheckNeedsTheTokenAndASameSiteOrigin"
        status: pass
    human_judgment: false
  - id: D4
    description: "A settings.json with bad keyframes still loads: text cleared, effect falls back to fade, API token kept, no settings.broken.json"
    requirement: MOM-04
    verification:
      - kind: integration
        ref: "tests/test_keyframes.py#testBadKeyframesOnDiskAreClearedAndTheFileStillLoads"
        status: pass
    human_judgment: false
  - id: D5
    description: "The 0.2.0 and phase 3 settings files load unchanged and every missing animation and text field takes its default"
    requirement: MOM-04
    verification:
      - kind: integration
        ref: "tests/test_sounds.py#testOldSettingsKeepValuesAndTakeNewDefaults"
        status: pass
    human_judgment: false

duration: 35min
completed: 2026-12-09
status: complete
---

# Phase 4 Plan 01: Safe custom keyframes (server half) Summary

**One pure keyframe validator with an allowlist and caps, wired into save, import and startup, plus an authenticated check route and a fade fallback that keeps a hand-edited file loading with a visible board.**

## Performance

- **Duration:** about 35 min
- **Completed:** 2026-12-09
- **Tasks:** 3 of 3
- **Files modified:** 8 (3 created)
- **Tests:** 301 passed, 2 skipped (baseline 199 passed, 2 skipped; 102 new)

## Accomplishments

- `plinkathon/keyframes.py` (282 lines, every function under 30): `problem(text, kind)` checks size, JSON (NaN and Infinity refused), shape, frame count, separate `scale`/`rotate`/`translate`, timing keys, unknown keys, blocked tokens, opacity, offset order, easing, and the transform, filter and clipPath function tables with caps. An entrance may not end below opacity 1 and an exit may not start below it.
- `config.py`: `custom` effect ("Custom keyframes"), two textarea fields with the 04-UI-SPEC titles, descriptions and placeholders, `checkKeyframeText` and the `customNeedsKeyframes` model validator. Save and import refuse with the plain message; startup clears and falls back to fade with one console line per problem.
- `POST /api/keyframes/check` (`postKeyframeCheck`) behind `requireAuth`, which runs `checkOrigin` first.
- `tests/fixtures/settings-phase3.json` made from commit `5defcdc`, and a parametrized load test over both old fixtures that needs no edit when later plans add fields.

## Task Commits

1. **Task 1: separate scale refused on save, valid keyframes reach overlays** - `6031982` (feat)
2. **Task 2: every value checked, check route** - `ff8b336` (feat)
3. **Task 3: disk fallback, empty Custom keyframes refused, phase 3 fixture** - `d52336c` (feat)

## Decisions Made

See Assumptions. The plan's design was followed as written.

## Assumptions

Tier 2 decisions and provisional owner decisions, each with the place to change it.

* **Field and effect names** `customEnterKeyframes`, `customExitKeyframes`, effect value `custom`, one entrance field for Entrance and Big entrance. Persisted in settings.json and exports, so rename before the branch merges. Change in `config.py` (`effectNames`, `effectLabels`, the two Fields, `customPairs`) and `keyframes.fieldTitles` lookups in `checkKeyframeText`.
* **`custom` is the last entry of `effectNames`**, so the existing dropdown order is untouched. Move it in the `Literal` to reorder.
* **Validate whenever not empty; refuse `custom` with empty text on save.** One edit: delete `customNeedsKeyframes` in `config.py`.
* **Last entrance frame and first exit frame may not set opacity below 1.** Change or delete `visibleProblem` in `keyframes.py`.
* **The check route exists.** The narrower option is to delete `KeyframeCheck` and `postKeyframeCheck` in `app.py` and their three tests; the dashboard would then show errors on save only.
* **Messages are the 04-UI-SPEC copy.** Two had no row in the spec and are mine: "{key} with {n} functions is past the limit of 8. Use fewer functions." (more than 8 functions in one value) and a reuse of the bad number copy for a value that cannot be parsed at all (for example `scale(1`), with the value shortened to 40 characters.
* **Caps** (one table at the top of `keyframes.py`): translate 3000px or 300%; scale -4 to 4 unitless; rotate 3600deg, 62.83rad or 10turn; skew 80deg, 1.39rad or 0.22turn; perspective 100 to 10000px; blur 0 to 40px; brightness, contrast, saturate 0 to 4 or 400%; grayscale, invert, sepia, opacity 0 to 1 or 100%; hue-rotate 3600deg; clipPath edges 3000px or 100%. At most 8 functions per value, 4 KB total, 2 to 12 frames. Scale allows negatives (a mirror is a useful effect), unlike the research note of 0 to 4. Function names match case-insensitively; negatives on filters and perspective under 100px give the bad number copy.
* **The five timing keys** are `duration`, `delay`, `iterations`, `fill`, `direction`; any other key outside opacity, transform, filter, clipPath, offset and easing gets the "can't be animated here" copy.
* **Console wording** follows research F7: `[plinkathon] settings.json: customEnterKeyframes was cleared (<message>). Custom keyframes effects play a fade.` (no value, it can be kilobytes) and `[plinkathon] settings.json: enterEffect is Custom keyframes with no keyframes, so it plays a fade`. Both keep the `settings.json: {field} ` shape the phase 3 test counts.
* **Easing names are duplicated** in `keyframes.easingNames` and `config.easingNames`; `testEasingNamesMatchTheSettingsModel` fails if they drift. A circular import was the reason not to share one.
* **The phase 3 fixture** was made with `git archive 5defcdc plinkathon` into a scratch folder, that folder's `Settings` run in isolated mode with it first on the import path, the 0.2.0 fixture loaded into it, then `soundVolume` 40, `tickSound` `tick.wav`, slot 2 with `landSound` `land.wav`, `confetti` `on`, `floaterColor` `#FFD166`, fake secrets ending in `-phase3`, and `model_dump()` as indented JSON. README entry added.
* **`NaN` position** is the first occurrence of the token's text in the input, so a `"NaN"` inside an earlier string would point at that string instead. Cosmetic.

## Deviations from Plan

None - plan executed exactly as written. One process note: tasks 2 and 3 had their tests written first and seen failing (56 failed for task 2); for task 3 the model validator and the tests were written in the same step, so there was no recorded red run. The tests do depend on the validator (the fade result and the 422 copy can come from nowhere else).

## Issues Encountered

None. Tests compare `/api/public` through `["config"]["animation"]`, the hello message shape, not the top level the plan's wording implies.

## Known Stubs

None.

## Deferred

* `docs/customizing.md` line 46 still says a new effect needs `effectNames` and `frames()`; it does not mention Custom keyframes or the keyframe rules. The plan's description text points readers at `docs/customizing.md`, so a later plan in this phase (docs) must write it. Not in this plan's `files_modified`.
* Until plan 04-03, `overlay.js` has no `custom` case: `frames()` returns its default `[{opacity:1},{opacity:1}]`, so a Custom keyframes effect shows the board instantly rather than animating. It is never invisible. The dashboard also ignores the `check` and `placeholder` schema hints until 04-05 (as the plan states).
* `ruff` is not installed in `.venv`, so no lint run; style was kept to the surrounding code.

## Threat Flags

None beyond the plan's register. `POST /api/keyframes/check` is the planned new write-method route (T-04-05); it takes `requireAuth`, a 65536 character cap and a `kind` of `enter` or `exit`.

## Verification

* `.venv/Scripts/python.exe -m pytest -q -p no:cacheprovider`: 301 passed, 2 skipped.
* No em dash in any changed file; `keyframes.py` is 282 lines.
* Acceptance greps: `def problem` 1, `customEnterKeyframes` in config.py at least 2, `custom="Custom keyframes"` 1, `parse_constant` at least 1, `"/api/keyframes/check"` 1, `requireAuth` in app.py 13, `model_validator` in config.py 2, `settings-phase3.json` in the fixtures README 1, `fake-` in the fixture 4. `testSettingsFrom020LoadUnchanged` has no removed line.

## Self-Check: PASSED

_Implementer: gsd-executor_
