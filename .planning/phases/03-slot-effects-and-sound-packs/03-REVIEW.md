---
phase: 03-slot-effects-and-sound-packs
reviewed: 2026-12-09T00:00:00Z
depth: standard
iteration: 1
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
  warning: 1
  info: 5
  total: 6
  necessity: 0
status: issues_found
---

# Phase 3: Code Review Report

**Reviewed:** 2026-12-09
**Depth:** standard (iteration 1 of at most 3)
**Files Reviewed:** 32
**Status:** issues_found

## Summary

Reviewed the Phase 3 diff (5635f2c..HEAD, outside .planning): the sound file pipeline (filenames.py, sounds.py, /sounds and /api/sounds), the settings validators with the clear-on-load path, the overlay landing and sound changes, the dashboard sound field and slot effects row, packaging smoke test, docs and tests. The full pytest suite passes (181 passed, 2 skipped). No structural findings were supplied and no external reviewer evidence was provided. The necessity rubric was read; nothing in the diff guards against a state that cannot occur in this stack, so no necessity findings.

The security-sensitive parts hold up. Names are judged by `fileNameProblem` alone before any filesystem access, `findSound` only ever opens the directory listing's own entry, symlinks are skipped, floater colors are restricted to hex or a letters-only word before they reach the overlay, and the overlay never builds CSS from them. The invariants in CLAUDE.md (server decides results, `/ws` public and read only, local sounds) are intact.

One real defect: valid WAV files with a large metadata chunk are refused as "not audio". The rest is robustness and documentation drift.

## Warnings

### WR-01: Valid WAV files with more than about 4 KB of chunks before the data chunk are refused as notAudio

**File:** `plinkathon/sounds.py:36-48` (loop), `plinkathon/sounds.py:23` (`headBytes = 4096`), `plinkathon/sounds.py:84-92` (`clipSeconds`)
**Issue:** `wavSeconds` walks RIFF chunks inside the first 4096 bytes only. When the `data` chunk starts past byte 4096 the loop ends and returns `None`, which `soundStatus` reports as `notAudio`. Many DAW and field-recorder exports put a `bext`, `iXML`, `LIST` or `ID3 ` chunk of several KB ahead of the audio. I confirmed it with a probe: a valid 0.1 second mono WAV with a 6000 byte `LIST` chunk between `fmt ` and `data` returns `None` from `clipSeconds` (expected 0.1). The streamer then sees "Not a WAV or Ogg file ... Export it again as .wav or .ogg", which is wrong and gives them nothing to act on, and `/sounds/{name}` returns 404, so the file never plays. The tests only cover a header with `fmt ` directly followed by `data`.
**Fix:** Walk the chunk list from the open file instead of a fixed head buffer, capped by the 2 MB size limit that has already passed:
```python
def wavSecondsFromFile(stream, fileSize):
    head = stream.read(12)
    if head[:4] != b"RIFF" or head[8:12] != b"WAVE":
        return None
    byteRate = 0
    pos = 12
    while pos + 8 <= fileSize:
        stream.seek(pos)
        header = stream.read(8)
        if len(header) < 8:
            return None
        kind, size = header[:4], struct.unpack("<I", header[4:])[0]
        if kind == b"fmt " and size >= 16:
            byteRate = struct.unpack("<I", stream.read(16)[8:12])[0]
        if kind == b"data":
            return min(size, fileSize - pos - 8) / byteRate if byteRate else None
        pos += 8 + size + (size & 1)
    return None
```
Add a test with a padded `LIST` chunk before `data`.

## Info

### IN-01: findSound serves files the listing cuts off, so the 60 file limit is a display limit only

**File:** `plinkathon/sounds.py:113-125` (`findSound`), `plinkathon/sounds.py:101-108` (`listSounds`)
**Issue:** `listSounds` stops at `maxListed` (60) but `findSound` searches every entry, so file 61 onward plays fine if its name is typed. The dashboard, though, shows "Not found in data/sounds" plus the cut-off note for such a name, and the README and architecture doc describe 60 as a limit. The behavior and the copy disagree about whether it is a cap.
**Fix:** Decide one meaning. Either word the docs and limits as "only the first 60 are listed, any plain-named file can be typed", or make `findSound` apply `entries[:maxListed]` so what the dashboard shows is what the overlay plays.

### IN-02: A DirEntry stat or scandir failure in the listing becomes a 500

**File:** `plinkathon/sounds.py:105` (`e.stat`), `plinkathon/sounds.py:77` (`entry.stat`), `plinkathon/sounds.py:34` (`os.scandir`)
**Issue:** `clipSeconds` guards its `open` with `except OSError`, but the two `entry.stat(follow_symlinks=False)` calls and `os.scandir` do not. On Windows `DirEntry.stat(follow_symlinks=False)` is served from the scan, but on POSIX (run.sh is supported) it is a syscall, so a file deleted between the scan and the stat, or an unreadable folder, raises and `/api/sounds` and `/sounds/{name}` answer 500 instead of omitting the file. The dashboard handles the failed listing, but `/sounds/{name}` for the overlay would be a 500 with a traceback in the log.
**Fix:** Wrap the stat in `try/except OSError` and treat the entry as gone (skip it in `soundEntries`, or return `notAudio`), and return `[]` from `soundEntries` when `scandir` raises `OSError`.

### IN-03: Ogg files that are not Vorbis or Opus are reported as "Not a WAV or Ogg file"

**File:** `plinkathon/sounds.py:50-67` (`oggSeconds`), `plinkathon/static/soundfield.js:25` (`notAudio` copy)
**Issue:** `oggSeconds` returns `None` for any Ogg stream that is not Vorbis or Opus (Ogg FLAC, Speex), so a perfectly valid `.ogg` shows the copy "Not a WAV or Ogg file ... Export it again as .wav or .ogg". The README says "WAV and Ogg files" without saying Ogg means Vorbis or Opus. The streamer is told to export as the format they already have.
**Fix:** Say "Ogg Vorbis or Opus" in the `notAudio` copy and in README.md and docs/customizing.md.

### IN-04: The dashboard's copy of the file name rule has no drift test

**File:** `plinkathon/static/soundfield.js:11-12,70-75` (`soundNameMax`, `soundDeviceNames`, `soundNameProblem`)
**Issue:** The 64 character cap, the device name list and the regex are hand-copied from `plinkathon/filenames.py`. `testOverlayClipLimitMatchesServer` pins only `maxClipSeconds`. A later edit to `maxNameLength` or `deviceNames` would leave the dashboard hint and invalid border disagreeing with the server, which still decides, so it is cosmetic. The comment says it is a mirror but nothing enforces that.
**Fix:** Add a test beside `testOverlayClipLimitMatchesServer` that reads `soundNameMax` from `soundfield.js` and compares it to `maxNameLength`, and compares the JS device set to `deviceNames`.

### IN-05: Theme names are now slightly stricter than before, and docs/architecture.md describes a volume slider that does not exist

**File:** `plinkathon/filenames.py:17-29` (rule), `plinkathon/config.py:296-298` (`plainFileName`), `docs/architecture.md` (soundfield.js row)
**Issue:** Two small drifts. (1) The old theme regex allowed up to 65 characters including `.css`; the shared rule caps the whole name at 64 and refuses reserved device names. An existing `themeFile` at 65 characters, or named `NUL.css`, is now cleared on load with only a console line. Very unlikely, but a behavior change that decisions.md does not call out. (2) The architecture table says `soundfield.js` provides a "volume slider"; the volumes are separate range fields from `rangeFields` in dashboard.js, and soundfield.js only reads them in `soundLevelOf`.
**Fix:** Add one line to docs/decisions.md noting the theme name rule is now the shared one (64 characters, no device names), and drop "volume slider" from the soundfield.js row.

_Reviewed: 2026-12-09_
_Reviewer: gsd-code-reviewer_
_Depth: standard_
