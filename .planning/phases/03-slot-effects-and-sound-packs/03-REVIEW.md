---
phase: 03-slot-effects-and-sound-packs
reviewed: 2026-12-09T00:00:00Z
depth: standard
iteration: 2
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
**Depth:** standard (iteration 2 of at most 3)
**Files Reviewed:** 32
**Status:** issues_found

## Summary

Re-reviewed the full Phase 3 diff (5635f2c..HEAD, outside .planning) after the iteration 1 fixes (f665fbc, 981fcfd, 59c8fc8, 57c79d4, cddc611, 16ffec9). All six iteration 1 findings are closed and I found no regressions from the fixes. I re-read `sounds.py` and `filenames.py` line by line and checked each fix against its test: the chunk-walking `wavSeconds` reads from the open file, is bounded by 64 chunks, and returns `None` on a short read, a zero byte rate or a missing data chunk. `findSound` and `listSounds` now share `soundEntries(folder)[:maxListed]`, so the dashboard and the overlay agree. `scandir` and `stat` failures return an empty or skipped result. The Ogg header offsets (Vorbis sample rate at byte 40, Opus pre-skip at byte 38) are correct. The full pytest suite passes (185 passed, 2 skipped) and the tree has no em dashes.

The security posture holds. A client name is judged by `fileNameProblem` alone before any filesystem access, only the directory listing's own entry is opened, symlinks are skipped, the response carries `nosniff` and `same-origin` resource policy headers with a fixed audio type, and the settings validators plus the clear-on-load path run with the `fromDisk` context only for `settings.json` (the PUT path still refuses bad values). On the overlay side, the per-kind gaps, the voice cap, the confetti cap and the `level > 0` guard cover the flood and throw cases, and slot effects are looked up by index at landing time without touching the roll, the drop message or `queue.json`. No structural findings or external reviewer evidence were supplied. The necessity rubric was read and nothing in the diff guards against a state that cannot occur in this stack, so there are no necessity findings.

One remaining item, low severity and POSIX only.

## Info

### IN-01: A sound file name that is not valid text makes /api/sounds answer 500

**File:** `plinkathon/sounds.py:136-141` (`listSounds`), `plinkathon/sounds.py:39-46` (`soundEntries`)
**Issue:** `soundEntries` keeps every entry with a `.wav` or `.ogg` extension, including ones whose name breaks the plain name rule, so the dashboard can show them as `badName`. On POSIX (run.sh and the Docker image are supported) a file name with bytes that are not valid UTF-8 is decoded by `os.scandir` with surrogate escapes, so `entry.name` holds a lone surrogate. `listSounds` copies that name into the response, and the JSON encoder that FastAPI uses (`ensure_ascii=False`, then UTF-8 encode) raises `UnicodeEncodeError`. I confirmed that encoding step raises for `"\udc80.wav"`. One such file in `data/sounds` (for example from a zip extracted with the wrong code page) makes `/api/sounds` a 500 for as long as it sits there, so every sound field on the dashboard shows "Couldn't list data/sounds" and file checks stay paused. The overlay is unaffected, since `findSound` rejects the name first. Windows names are normally valid text, so this is rare on the daily driver.
**Fix:** Skip entries whose name cannot be encoded rather than listing them, in `soundEntries`:
```python
def hasSoundExtension(name: str) -> bool:
    return os.path.splitext(name)[1].lower() in soundTypes

def isEncodable(name: str) -> bool:
    try:
        name.encode("utf-8")
    except UnicodeEncodeError:
        return False
    return True
```
and add `and isEncodable(e.name)` to the comprehension, with a test that fakes a surrogate-named `DirEntry` the way `testUnreadableFolderOrVanishedFileIsNotA500` does.

_Reviewed: 2026-12-09_
_Reviewer: gsd-code-reviewer_
_Depth: standard_
