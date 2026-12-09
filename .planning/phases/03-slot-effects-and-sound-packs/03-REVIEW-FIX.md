---
phase: 03-slot-effects-and-sound-packs
fixed_at: 2026-12-09T00:00:00Z
review_path: .planning/phases/03-slot-effects-and-sound-packs/03-REVIEW.md
iteration: 1
findings_in_scope: 6
fixed: 6
skipped: 0
status: all_fixed
---

# Phase 3: Code Review Fix Report

**Fixed at:** 2026-12-09
**Source review:** .planning/phases/03-slot-effects-and-sound-packs/03-REVIEW.md
**Iteration:** 1

**Summary:**
- Findings in scope: 6 (fix scope: all severities)
- Fixed: 6
- Skipped: 0

Ran in the main checkout on `gsd/phase-03-slot-effects-and-sound-packs` (no worktree, per the caller). Nothing pushed, no branch switch.

## Fixed Issues

### WR-01: Valid WAV files with more than about 4 KB of chunks before the data chunk are refused as notAudio

**Files modified:** `plinkathon/sounds.py`, `tests/test_sounds.py`
**Commit:** f665fbc
**Applied fix:** `wavSeconds` now takes the open file and walks RIFF chunks with seek and read instead of scanning a 4096 byte head, capped at 64 chunks (`maxWavChunks`) so a hostile file of tiny chunks cannot make the walk long. `clipSeconds` hands the stream over for RIFF files and keeps the head and tail read for Ogg. New test `testWavWithLargeMetadataChunkBeforeDataIsOk` (6000 byte `LIST` chunk before `data`, plus a WAVE file with no data chunk staying `notAudio`) fails on the old code and passes now.

### IN-02: A DirEntry stat or scandir failure in the listing becomes a 500

**Files modified:** `plinkathon/sounds.py`, `tests/test_sounds.py`
**Commit:** 981fcfd
**Applied fix:** `soundEntries` catches `OSError` from `os.scandir` and returns `[]`. A new `isPlainFile` helper does the `is_file` and `stat` once per entry inside a `try`, so a file that vanished mid-scan is skipped, and the stat is cached on the entry for the later size reads. Test `testUnreadableFolderOrVanishedFileIsNotA500` uses a fake scandir for both failures (fails on the old code).

### IN-01: findSound serves files the listing cuts off, so the 60 file limit is a display limit only

**Files modified:** `plinkathon/sounds.py`, `tests/test_sounds.py`, `README.md`
**Commit:** 59c8fc8 (the matching `docs/decisions.md` wording went in with the IN-05 commit, 16ffec9)
**Applied fix:** Chose the review's second option, because the dashboard copy ("Only the first 60 files are listed. Remove some to see the rest.") and 03-CONTEXT.md ("60 files listed at most") already treat 60 as a cap. `findSound` now searches `soundEntries(folder)[:maxListed]`, the same entries `listSounds` shows. README and decision 17 say "only the first 60 files, sorted by name, are listed and played". Test `testFilesPastTheListingCutOffAreNotServed`. Logged as a Tier 2 decision: reverse it by dropping the slice in `findSound` and rewording the README line.

### IN-03: Ogg files that are not Vorbis or Opus are reported as "Not a WAV or Ogg file"

**Files modified:** `plinkathon/static/soundfield.js`, `tests/checkSoundsDashboard.py`, `README.md`, `docs/customizing.md`
**Commit:** 57c79d4
**Applied fix:** The `notAudio` copy now says "Not a WAV or Ogg Vorbis or Opus file", and the README and customizing doc say Ogg means Vorbis or Opus. The same string in `tests/checkSoundsDashboard.py` was updated. Copy only, so no pytest test; the Playwright script `checkSoundsDashboard.py` covers the string and passes.

### IN-04: The dashboard's copy of the file name rule has no drift test

**Files modified:** `tests/test_sounds.py`
**Commit:** cddc611
**Applied fix:** Added `testDashboardNameRuleMirrorsServer`, which compares `soundNameMax`, the name regex source and the device name set in `soundfield.js` with `maxNameLength`, `plainName.pattern` and `deviceNames`. Checked by changing `soundNameMax` to 63 (test failed), then restored.

### IN-05: Theme names are now slightly stricter than before, and docs/architecture.md describes a volume slider that does not exist

**Files modified:** `docs/decisions.md`, `docs/architecture.md`
**Commit:** 16ffec9
**Applied fix:** Decision 17 now notes the theme file name follows the shared rule (64 characters, no device names) and that a saved `themeFile` that breaks it is cleared on load. The soundfield.js row in the architecture table no longer claims a volume slider.

## Skipped Issues

None. No finding needed a Tier 3 owner decision.

## Verification

Run in the main checkout, not a worktree, so the numbers are reproducible from the tree.

* `.venv/Scripts/python.exe -m pytest -q`: 185 passed, 2 skipped (was 181 passed, 2 skipped; four new tests).
* `python tests/checkSounds.py`, `tests/checkSlotTable.py`, `tests/checkSoundsDashboard.py`: all checks passed. Run with the system Python 3.13 because Playwright is not installed in `.venv`; temp files went to the session scratchpad.
* No em dashes in the changed docs. WR-01 and IN-02 are behaviour fixes with logic changes, so a human glance at `plinkathon/sounds.py` is worthwhile, though each has a test that fails without the fix.

_Fixed: 2026-12-09_
_Fixer: gsd-code-fixer_
_Iteration: 1_

## Iteration 2

**Fixed at:** 2026-12-09
**Source review:** .planning/phases/03-slot-effects-and-sound-packs/03-REVIEW.md (iteration 2)
**Iteration:** 2

**Summary:**
- Findings in scope: 1 (fix scope: all severities)
- Fixed: 1
- Skipped: 0
- Status: all_fixed

Ran in the main checkout on `gsd/phase-03-slot-effects-and-sound-packs` (no worktree, per the caller). Nothing pushed, no branch switch.

### Fixed Issues

#### IN-01: A sound file name that is not valid text makes /api/sounds answer 500

**Files modified:** `plinkathon/sounds.py`, `tests/test_sounds.py`
**Commit:** 5c4a8b4
**Applied fix:** Added `isEncodable(name)` and `soundEntries` now drops any entry whose name cannot be UTF-8 encoded (a POSIX surrogate escape), so neither the listing nor `findSound` sees it. This follows the review's suggestion, with the check placed between the extension test and `isPlainFile` so the cheap tests run first. New test `testNameThatIsNotValidTextIsSkippedNotA500` fakes a `"\udc80.wav"` `DirEntry` the way the iteration 1 scandir test does and asserts the listing answers 200 with only `tick.wav`. It fails on the old code with `UnicodeEncodeError` and passes now. The fake entry is needed because Windows will not create such a name.

### Skipped Issues

None. No finding needed a Tier 3 owner decision.

### Verification

Run in the main checkout, not a worktree, so the numbers are reproducible from the tree.

* `.venv/Scripts/python.exe -m pytest -q`: 186 passed, 2 skipped (was 185 passed, 2 skipped; one new test).
* `python tests/checkSounds.py` and `python tests/checkSoundsDashboard.py`: all checks passed. Run with the system Python because Playwright is not installed in `.venv`; temp files went to the session scratchpad.
* No em dashes in `plinkathon` or `tests`. The change is small and has a failing-before test, so no human verification is flagged.

_Fixed: 2026-12-09_
_Fixer: gsd-code-fixer_
_Iteration: 2_

## Iteration 3

**Fixed at:** 2026-12-09
**Source review:** .planning/phases/03-slot-effects-and-sound-packs/03-REVIEW.md (iteration 3)
**Iteration:** 3

**Summary:**
- Findings in scope: 1 (fix scope: all severities)
- Fixed: 1
- Skipped: 0
- Status: all_fixed

Ran in the main checkout on `gsd/phase-03-slot-effects-and-sound-packs` (no worktree, per the caller). Nothing pushed, no branch switch.

### Fixed Issues

#### IN-01: Handoff verification rows for phase 3 predate the review fixes that changed shipped code

**Files modified:** `docs/handoff.md`
**Commit:** 83cfe37
**Applied fix:** Took the review's first option. The "Phase 3 tests" row now says the review fixes after `67a60b0` were checked with pytest (186 passed, 2 skipped). The "Phase 3 in a browser" row says `checkSounds.py`, `checkSlotTable.py` and `checkSoundsDashboard.py` were run again after the fixes, and that `checkSlotEffects.py` was not because no fix touched slot effects. The "Phase 3 frozen exe" row says it was not repeated since the `sounds.py` and `soundfield.js` fixes and that a new `smokeTest.ps1 -Build` at HEAD is still to do. The second option (rebuild the exe and run the smoke test) was not taken: it builds and runs a frozen exe, which this run does not do unattended. Documentation only, so no test.

### Skipped Issues

None. No finding needed a Tier 3 owner decision.

### Verification

Run in the main checkout, not a worktree, so the numbers are reproducible from the tree.

* `.venv/Scripts/python.exe -m pytest -q`: 186 passed, 2 skipped.
* `python tests/checkSounds.py`, `tests/checkSlotTable.py` and `tests/checkSoundsDashboard.py`: all checks passed, run again to make the new handoff wording true. System Python, because Playwright is not installed in `.venv`; temp files went to the session scratchpad.
* No em dash in `docs/handoff.md`.

_Fixed: 2026-12-09_
_Fixer: gsd-code-fixer_
_Iteration: 3_

## UI fixes

**Fixed at:** 2026-12-09
**Source review:** .planning/phases/03-slot-effects-and-sound-packs/03-UI-REVIEW.md (Top 3 Priority Fixes, all WARNING)

**Summary:**
- Findings in scope: 3
- Fixed: 3
- Skipped: 0
- Status: all_fixed

Ran in the main checkout on `gsd/phase-03-slot-effects-and-sound-packs` (no worktree, per the caller). Nothing pushed, no branch switch. No `overlay.*` rule was touched.

### Fixed Issues

#### UI-1: Detail row hides its fields at 560px

**Files modified:** `plinkathon/static/dashboard.css`
**Commit:** ce1441b
**Applied fix:** The table has a 760px minimum width inside an `overflow-x: auto` wrapper, so the full-width detail cell was wider than the visible area at 560px. The wrapper that holds `.slotTable` is now a size container (`div:has(> .slotTable)`), and `.slotDetailBox` is `position: sticky; left: 0` with `width: min(100%, calc(100cqw - 16px))`. The box stays as wide as the visible wrapper, so its grid drops to one column when narrow and the Landing sound input, Play sound, Confetti and Number color controls are all on screen without sideways scrolling. At 1280px the box is the same width as before. Checked by looking at the before and after `boardSlots560.png` and `boardSlots1280.png` screenshots from `tests/checkSlotTable.py`. The dashboard is not bound to the OBS browser, so `:has()` and container units are allowed there.

#### UI-2: Disabled Play sound and Use slot color are barely readable

**Files modified:** `plinkathon/static/dashboard.css`
**Commit:** 351cb04
**Applied fix:** One rule, `.soundControl button:disabled, .slotDetailBox button:disabled { opacity: 0.65; }`, raises the disabled opacity from the global 0.45 for these two groups only. No new colors or tokens. Checked by eye on the 1280px screenshot: both disabled buttons read as present and clearly off.

#### UI-3: Not-audio status copy drifts from the spec

**Files modified:** `plinkathon/static/soundfield.js`, `tests/checkSoundsDashboard.py`
**Commit:** 01481d3
**Applied fix:** `soundCopy.notAudio` now reads "Not a WAV or Ogg file, so the built-in sound plays. Export it again as .wav or .ogg.", matching 03-UI-SPEC.md. The expected string in `tests/checkSoundsDashboard.py` was updated. The README and `docs/customizing.md` still say Ogg means Vorbis or Opus, which stays true as a statement of what is supported; only the status string went back to the contract wording. This reverses the copy part of iteration 1 IN-03 on purpose, because the approved spec wins over the reviewer's suggestion.

### Skipped Issues

None.

### Verification

Run in the main checkout, not a worktree, so the numbers are reproducible from the tree.

* `.venv/Scripts/python.exe -m pytest -q -p no:cacheprovider`: 199 passed, 2 skipped.
* `python tests/checkSlotTable.py` and `python tests/checkSoundsDashboard.py` (system Python, Playwright): all checks passed, run after each fix and once more at the end.
* `powershell -NoProfile -File packaging/smokeTest.ps1 -Build` in Windows PowerShell 5.1 from a clean tree at `01481d3`: 43 ok, no FAIL, `smoke ok: plinkathon-v0.2.0-windows.zip, commit 01481d3`. Recorded in `docs/handoff.md` (commit c50f0a9).
* No em dashes in the changed files.

_Fixed: 2026-12-09_
_Fixer: gsd-code-fixer_
