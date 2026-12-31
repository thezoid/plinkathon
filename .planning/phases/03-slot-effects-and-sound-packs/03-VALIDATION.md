---
phase: 03
slug: slot-effects-and-sound-packs
status: validated
nyquist_compliant: true
created: 2026-12-09
---

# Phase 3: Validation

Quick run: `.venv/Scripts/python.exe -m pytest -q` (188 tests, 2 platform skips). Browser checks are scripted Playwright files run by hand with a Python that has Playwright (not a project dependency): `python tests/checkSounds.py`, `checkSlotEffects.py`, `checkSoundsDashboard.py --shots <dir>`, `checkSlotTable.py --shots <dir>`. All four passed on this run. Frozen exe: `packaging/smokeTest.ps1` (checkSoundFiles).

## Requirement map

| Req | Behavior | Automated check | Status |
|-----|----------|-----------------|--------|
| SND-01 | Files in data/sounds are listed and served, chosen for tick, land, jackpot | `tests/test_sounds.py` (folder created, listing, serving, headers, Ogg, 60 file cap); `checkSoundsDashboard.py`; `checkSounds.py` (chosen WAV plays for each) | green |
| SND-02 | Each sound has its own volume that reaches playback | `test_sounds.py::testEachSoundVolumeKeepsToZeroToOneHundred` (added in this audit: bounds); `checkSounds.py` (volume reaches what plays, 0 is silent) | green |
| SND-03 | Missing, corrupt, oversized, oddly named file falls back to synth | `test_sounds.py` (hostile names, device names, too big, not audio, vanished file, bad values on disk cleared); `checkSounds.py` (fallback, one console warning, nothing on screen) | green |
| SLOT-01 | Per-slot landing sound | `test_sounds.py::testSlotEffectsAreSavedAndSentToOverlays`, `testSlotLandSoundIsRefusedWithPathToTheField`; `checkSlotEffects.py`; `checkSlotTable.py` | green |
| SLOT-02 | Per-slot confetti auto, on, off | `test_sounds.py::testSlotConfettiOnlyTakesAutoOnOrOff` (added in this audit: enum); `checkSlotEffects.py` | green |
| SLOT-03 | Per-slot number color | `test_sounds.py` (saved, sent, `url(` refused); `checkSlotEffects.py` (color on landing) | green |

## Success criteria map

| # | Criterion | Check | Status |
|---|-----------|-------|--------|
| 1 | Drop WAV/Ogg, see listed, choose | `test_sounds.py`, `checkSoundsDashboard.py` | green |
| 2 | Per-sound volume changes playback | `checkSounds.py`, volume bounds test | green |
| 3 | Bad file falls back silently, 0.2.0 settings load unchanged | `testSettingsFrom020LoadUnchanged` (fixture `settings-0.2.0.json`), `checkSounds.py` | green |
| 4 | Expandable slot row, next landing uses it, flood does not stack | `checkSlotTable.py`, `checkSlotEffects.py` (flood stays inside confetti cap and jackpot gap), `checkSounds.py` (instant flood) | green |
| 5 | Frozen exe serves a sound, no third-party requests | `smokeTest.ps1` checkSoundFiles (recorded in 03-07-SUMMARY at 67a60b0; not re-run in this audit), `checkSounds.py` (own origin only) | green, exe not re-run |

## Gaps found and filled

Two server-side validation edges had no pytest: per-sound volume bounds (0 to 100) and the slot confetti enum. Both added to `tests/test_sounds.py` and passing.

## Not verified

* Playback inside real OBS (phase 2 has not run on this PC); covered in headless Chromium only.
* Frozen exe smoke test was not re-run in this audit.
* The browser check scripts are manual, not part of `pytest`; they need Playwright installed.
* Visual layout of the dashboard and slot table: screenshots exist for the owner's UAT, not judged here.

_Auditor: gsd-nyquist-auditor_
