---
phase: 03-slot-effects-and-sound-packs
plan: 02
subsystem: config
tags: [pydantic, settings, validation, windows, compat]
status: complete

requires:
  - phase: 03-slot-effects-and-sound-packs
    provides: "fileNameProblem and soundTypes from plan 03-01"
provides:
  - "LookSettings tickSound, tickVolume, landSound, landVolume, jackpotSound, jackpotVolume (pairs, after soundVolume)"
  - "PlinkoSlot landSound, confetti (auto, on, off) and floaterColor"
  - "filenames.problemMessage(problem, endings, example)"
  - "config.checkFileName and config.checkColor, strict on save and lenient on load (fromDisk context)"
  - "tests/fixtures/settings-0.2.0.json, a 0.2.0 settings file with fake secrets"
affects: [03-03 overlay playback, 03-04 overlay slot effects, 03-05 dashboard soundFile widget, 03-07 smoke test]

estimate:
  tokens: 60000
  raw_tokens: 60000
  tasks: 3
  confidence: low
actuals:
  tokens: 6500
  tasks: 3
  commits: 3
plan_head_before: d1b2ac5f0b2fab5cea324d9847fc227ef8510186
plan_head_after: 2b77261d3ce76a53d8387de938d27bae1569274d
commits: 3

tech-stack:
  added: []
  patterns:
    - "A validator that takes ValidationInfo clears a bad value when context fromDisk is true (one console line) and raises PydanticCustomError on every other path"

key-files:
  created:
    - tests/fixtures/settings-0.2.0.json
  modified:
    - plinkathon/config.py
    - plinkathon/filenames.py
    - tests/test_core.py
    - tests/test_sounds.py
    - tests/fixtures/README.md

key-decisions:
  - "Bad names and colors are cleared on disk load and refused everywhere else, so one hand edit never resets settings or the API token"
  - "The theme file uses the same name rule and the same plain sentences as sounds"

patterns-established:
  - "clearOrRefuse(value, info, kind, message) is the one place that decides between clearing and refusing"

requirements-completed: [SND-01, SND-02, SND-03, SLOT-01, SLOT-02, SLOT-03]

coverage:
  - id: D1
    description: "Six Look sound fields in pair order after soundVolume with UI-SPEC titles, soundFile widget, volumes 0 to 100 defaulting to 100, reaching overlays through the unchanged public config"
    requirement: SND-02
    verification:
      - kind: unit
        ref: "tests/test_core.py#testSoundFieldsFollowSoundVolumeInPairs, testSoundDefaultsAndVolumeBounds, testSchemaHasWidgetHints; tests/test_sounds.py#testSoundSettingReachesOverlaysThroughPublicConfig"
        status: pass
  - id: D2
    description: "A name that breaks the rule is refused on save with a plain sentence (plain, reserved, long); a valid name missing from data/sounds is accepted and trimmed"
    requirement: SND-03
    verification:
      - kind: unit
        ref: "tests/test_sounds.py#testBadSoundNameIsRefusedWithAPlainSentence, testSoundNameNotInFolderIsAcceptedAndTrimmed; tests/test_core.py#testProblemMessageNamesWhatToChange"
        status: pass
  - id: D3
    description: "Every slot holds landSound, confetti and floaterColor with defaults; confetti has the three labels; floaterColor accepts empty, hex and color words and refuses the rest with the planned sentence; slot landSound refusals carry the field path"
    requirement: SLOT-01
    verification:
      - kind: unit
        ref: "tests/test_core.py#testSlotEffectDefaults, testSlotConfettiChoicesAndLabels, testFloaterColorAcceptsHexAndWords, testFloaterColorRefusesEverythingElse, testConfettiToggleNotesTheSlotOverride; tests/test_sounds.py#testSlotEffectsAreSavedAndSentToOverlays, testSlotLandSoundIsRefusedWithPathToTheField"
        status: pass
  - id: D4
    description: "A settings.json with a bad sound, slot sound, floaterColor or theme file loads with those values cleared and a console line, keeps the token and everything else, and is not moved aside; the same values are refused on save"
    requirement: SND-03
    verification:
      - kind: unit
        ref: "tests/test_sounds.py#testBadValuesOnDiskAreClearedAndNothingElseIsLost, testSameBadValuesAreRefusedOnSave"
        status: pass
  - id: D5
    description: "A 0.2.0 settings.json loads unchanged: every value comes back equal, new fields take defaults, no settings.broken.json, file bytes untouched"
    requirement: SND-02
    verification:
      - kind: unit
        ref: "tests/test_sounds.py#testSettingsFrom020LoadUnchanged"
        status: pass
  - id: D6
    description: "The theme file uses the shared rule: NUL.css and con.css are reserved, ../x.css, a/b.css and x.js are not plain, neon.css and Neon.CSS are accepted"
    requirement: SND-03
    verification:
      - kind: unit
        ref: "tests/test_sounds.py#testReservedThemeNamesAreRefused, testNonPlainThemeNamesAreRefused, testPlainThemeNamesAreAccepted; tests/test_core.py#testThemeFileMustBePlainName"
        status: pass
---

# Phase 3 Plan 02: Settings fields for sounds and slot effects Summary

**Three sound files with volumes in the Look section, a landing sound, confetti choice and number color on every slot, names and colors checked strictly on save and leniently on disk load, the theme file on the shared name rule, and a 0.2.0 settings fixture proving old files load unchanged.**

## Accomplishments

- `problemMessage` turns a `fileNameProblem` result into the three plain sentences; `checkFileName` and `checkColor` call one `clearOrRefuse` that clears with a console line when the validation context says `fromDisk` and raises `PydanticCustomError` otherwise. The dashboard shows the sentence as written, with no "Value error," prefix.
- `SettingsStore.load` passes `context={"fromDisk": True}`. The test sets four bad values at once (sound, slot sound, slot color, theme) and finds all four cleared, one console line each, the API token and every other value intact, and no `settings.broken.json`.
- The 0.2.0 fixture was made by running the real 0.2.0 `Settings` class (`git archive 70cdadb`) with non-default values; all four secrets in it start with `fake-`. The load test compares every key in the fixture recursively and checks the file's bytes are unchanged afterwards.

## Task Commits

1. Task 1 (tracer): `de929f4` feat(03-02): sound file and volume settings in the Look section
2. Task 2: `8394dd4` feat(03-02): per-slot landing sound, confetti choice and number color
3. Task 3: `2b77261` feat(03-02): clear bad names on load, theme uses the shared rule

Tracer gate: after task 1 the full suite was re-run end to end (149 passed, 2 skipped) before expanding. No `gate="blocking-human"` was set.

## Test results

- Full suite: 180 passed, 2 skipped (03-01 ended at 140 passed, 2 skipped; 40 new tests). The 2 skips are the same two as in 03-01 (one pre-existing, one case-insensitive-folder test).
- Not run: `ruff`, `semgrep` and `gitleaks` are not available in `.venv`; the fixture was checked for secrets by grep (every secret value starts with `fake-`). Em dash check over `plinkathon` and `tests` (excluding fonts) printed nothing. No browser checks: no frontend change in this plan.

## Deviations from Plan

- **[Rule 3 - Minor] Task 3 acceptance wording.** `grep -c 'endswith(".css")' plinkathon/config.py` is 0 as asked. The plan's task 1 acceptance asks for "Share of Sound volume" on at least 3 lines, so the string is written out on each of the three volume fields rather than held in one constant. Reverse: lift it to a module constant.
- The theme validator keeps the method name `plainFileName` and now takes `info`. Nothing else deviated.

## Assumptions (Tier 2)

- **Field order:** file then its volume, in pairs (tickSound, tickVolume, landSound, landVolume, jackpotSound, jackpotVolume), right after `soundVolume`. Reverse: move lines in `LookSettings`.
- **Confetti labels:** "Auto (jackpots only)", "Always", "Never", one `labels(...)` call on `PlinkoSlot.confetti`.
- **Color rule:** `floaterColor` takes empty, `#` plus 3, 4, 6 or 8 hex digits, or 3 to 20 ASCII letters; anything else is refused with "use a color like #FF5D8F or a color name, or leave it empty". Whether a letters-only word is a real CSS color is the overlay's job (plan 03-04), so `blue` and `bluish` both pass the setting. Not retrofitted onto any existing color field. Reverse: one regex and one string in `checkColor`.
- **Clearing on load:** a bad sound name, slot sound, `floaterColor` or theme name read from `settings.json` is set to empty with one console line (`[plinkathon] settings.json: <field> '<value>' was cleared (<reason>)`, value printed with `!r`). Everything else loads as written.
- **Saved theme names now cleared:** a theme name with a reserved stem (for example `NUL.css`) or over 64 characters, which 0.2.0 accepted, is now cleared on load with the console line. A theme named `Neon.CSS` is now accepted, where 0.2.0 required lowercase `.css`.
- **Theme message change:** the theme refusal on save changes from "Value error, use a plain file name ending in .css, like neon.css" to the plain sentence without the prefix, matching the sound messages.
- **Sound name length:** the three sound fields and the slot field have no `max_length`, so the 64-character sentence from the shared rule is what the streamer sees.
- **Slot sound rule:** `landSound` on a slot uses the same extensions and example as the Look sounds (`checkSoundName`).
- **Public config:** `publicView` is unchanged; it already ships the whole Look section and every slot.

## Deferred

- Strict load of every existing field: a hand-edited bad value in any 0.2.0 field still resets the file as before (`plinkathon/config.py`, `SettingsStore.load`, the `except Exception` branch).
- A `confetti` value on a slot outside auto, on and off, read from disk, also resets the file (`plinkathon/config.py`, `PlinkoSlot.confetti`). Kept strict as the plan says.
- `getThemes` still returns a folder path (`plinkathon/app.py`, carried over from 03-01).
- `ruff` is not in the dev extras (carried over from 03-01).

## Known Stubs

None.

## Threat Flags

None. No new endpoint or trust boundary; the existing `PUT /api/settings` and disk load gained validation only.

## Self-Check: PASSED

- `tests/fixtures/settings-0.2.0.json` exists and every secret in it starts with `fake-`.
- Commits `de929f4`, `8394dd4`, `2b77261` are ancestors of HEAD.
