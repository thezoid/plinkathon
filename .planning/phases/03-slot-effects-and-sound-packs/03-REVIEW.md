---
phase: 03-slot-effects-and-sound-packs
reviewed: 2026-12-09T00:00:00Z
depth: standard
iteration: 3
files_reviewed: 32
files_reviewed_list:
  - .gitattributes
  - README.md
  - docs/architecture.md
  - docs/customizing.md
  - docs/decisions.md
  - docs/handoff.md
  - packaging/smokeTest.ps1
  - plinkathon/app.py
  - plinkathon/config.py
  - plinkathon/engine.py
  - plinkathon/filenames.py
  - plinkathon/sounds.py
  - plinkathon/static/dashboard.css
  - plinkathon/static/dashboard.html
  - plinkathon/static/dashboard.js
  - plinkathon/static/landing.js
  - plinkathon/static/overlay.html
  - plinkathon/static/overlay.js
  - plinkathon/static/slotdetail.js
  - plinkathon/static/sound.js
  - plinkathon/static/soundfield.js
  - tests/checkHarness.py
  - tests/checkSlotEffects.py
  - tests/checkSlotTable.py
  - tests/checkSounds.py
  - tests/checkSoundsDashboard.py
  - tests/fixtures/README.md
  - tests/fixtures/beep.ogg
  - tests/fixtures/beepOpus.ogg
  - tests/fixtures/settings-0.2.0.json
  - tests/test_core.py
  - tests/test_sounds.py
findings:
  critical: 0
  warning: 0
  info: 1
  total: 1
  necessity: 0
status: issues_found
---

# Phase 3: Code Review Report

**Reviewed:** 2026-12-09
**Depth:** standard
**Files Reviewed:** 32
**Status:** issues_found

## Summary

Third pass over everything changed in `5635f2c..HEAD` outside `.planning`, with the iteration 2 finding (IN-01, a sound file name that is not valid text) re-checked against the fix in `5c4a8b4`. That fix holds: `soundEntries` now drops entries that fail `isEncodable`, `findSound` and `listSounds` both go through it, and `testNameThatIsNotValidTextIsSkippedNotA500` covers the surrogate case. The full suite runs at 186 passed, 2 skipped, the working tree is clean, `node --check` is clean for every changed script, and no em dash appears in any changed file.

I re-traced the areas most likely to hide a defect and found nothing new that is wrong in behavior. The WAV chunk walk (`wavSeconds`) is bounded by `maxWavChunks`, handles the streaming size of `0xFFFFFFFF` and a zero byte rate, and cannot read past the file. The Ogg offsets for the Vorbis and Opus identification headers are correct for a one-segment first page. A client name is judged by `fileNameProblem` before any filesystem access and only the directory listing's own entry is opened, so path traversal, device names and symlinks stay closed. The trailing newline that `$` lets through in `plainName` is still refused, because the extension check runs on the unstripped name. On the overlay side, `slotFor` guards a missing or out-of-range index, `playKind` guards a zero or NaN level before any ramp, `throwConfetti` cannot go negative, the jackpot gap gates only the flash, shake and banner (not the sound or the confetti), and `confetti` "auto" keeps the old jackpot rule including `reduceMotion`. `/ws` still carries only file names and colors, so invariant 4 holds. No structural findings or external reviewer evidence were supplied. The necessity rubric was read and nothing in the diff guards against a state that cannot occur in this stack, so there are no necessity findings.

One item remains, documentation only.

## Info

### IN-01: Handoff verification rows for phase 3 predate the review fixes that changed shipped code

**File:** `docs/handoff.md:30-32`
**Issue:** The three "Phase 3" rows state their results "at commit `67a60b0`": 181 tests, the four Playwright check scripts, and the frozen exe smoke test (43 checks). Since that commit the review fixes changed `plinkathon/sounds.py` (WAV chunk walk, `findSound` limited to the listed 60 files, scandir and stat failures, surrogate names), `plinkathon/static/soundfield.js` (copy) and `tests/test_sounds.py`. The suite is now 186 passed. The rows are honest about the commit they ran at, but a reader of the handoff cannot tell that the exe smoke test and the browser checks were not repeated at the current HEAD, and CLAUDE.md asks for the handoff status to be refreshed and for anything unverified to be listed. The affected paths are exercised only through pytest and the check scripts at fix time (per the fix report), not through the frozen exe.
**Fix:** Add one line to the phase 3 rows, for example: "Review fixes after `67a60b0` (sounds.py WAV walk, listing cut-off, surrogate names) were checked with `pytest` (186 passed, 2 skipped) and the three browser checks, not with a new `smokeTest.ps1 -Build`." Or re-run `packaging\smokeTest.ps1 -Build` at HEAD and update the commit hash and counts.

_Reviewed: 2026-12-09_
_Reviewer: gsd-code-reviewer_
_Depth: standard_
