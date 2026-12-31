---
phase: 03-slot-effects-and-sound-packs
plan: 01
subsystem: api
tags: [fastapi, starlette, audio, wav, ogg, file-serving, path-safety, windows]
status: complete

requires:
  - phase: 01-foundations-and-windows-download
    provides: "paths.py data folder rule, requireAuth, the /themes/{name} route shape"
provides:
  - "plinkathon/filenames.py: fileNameProblem, the one plain file name rule for themes and sounds"
  - "plinkathon/sounds.py: listing, per-file status, header-derived clip length, findSound"
  - "GET /sounds/{name} (no token) and GET /api/sounds (token from another machine)"
  - "an empty data/sounds folder created at start in the resolved data folder"
affects: [03-02 config validators, 03-03 overlay playback, 03-05 dashboard soundFile widget, 03-07 smoke test]

estimate:
  tokens: 70000
  raw_tokens: 70000
  tasks: 3
  confidence: low
actuals:
  tokens: 6000
  tasks: 3
  commits: 3
plan_head_before: 4b6b1ebd3f5c16de03962d832b2efcb98a1eb1f4
plan_head_after: 19fcf43e19591a81ff41afaebb41b3a2197b4281
commits: 3

tech-stack:
  added: []
  patterns:
    - "A client supplied file name is judged by name alone, then matched against an os.scandir listing; it is never joined to a folder path"
    - "One module-level constant per limit, returned by the listing so dashboard copy follows it"

key-files:
  created:
    - plinkathon/filenames.py
    - plinkathon/sounds.py
    - tests/test_sounds.py
    - tests/fixtures/beep.ogg
    - tests/fixtures/beepOpus.ogg
    - tests/fixtures/README.md
  modified:
    - plinkathon/engine.py
    - plinkathon/app.py
    - .gitattributes

key-decisions:
  - "Everything /sounds/{name} may serve is decided in findSound, so open owner question 1 (public or referenced-only) is one edit"
  - "A file that cannot be read after listing reports notAudio instead of raising, so one unreadable file cannot break the listing"

patterns-established:
  - "fileNameProblem(name, extensions) returns None, plain, reserved or long with no filesystem access"
  - "Status order badName, tooBig, notAudio, tooLong, ok; each check runs only after the one before passed"

requirements-completed: [SND-01, SND-03]

coverage:
  - id: D1
    description: "data/sounds exists, empty, in the resolved data folder at start; GET /api/sounds lists at most 60 files with size and status, the limits and no folder path, behind the token"
    requirement: SND-01
    verification:
      - kind: unit
        ref: "tests/test_sounds.py#testEngineCreatesEmptySoundsFolder, testListingNeedsTokenAndCarriesLimits, testListingIsSortedAndOnlyShowsSoundFiles, testListingCutsOffAtSixtyFiles, testListingHoldsNoFolderPath"
        status: pass
  - id: D2
    description: "GET /sounds/{name} serves plainly named WAV and Ogg files with fixed Content-Type, nosniff, no-cache and CORP same-origin headers, case-insensitively, with no token"
    requirement: SND-01
    verification:
      - kind: unit
        ref: "tests/test_sounds.py#testServesWavWithoutTokenAndFixedHeaders, testOggFilesAreOkAndServed"
        status: pass
  - id: D3
    description: "Hostile names (separators, %5C, %00, leading dot, colon, trailing dot or space, device names, over 64 characters), symlinks, oversized, wrong-header, empty and too-long files get 404 and an explaining status"
    requirement: SND-03
    verification:
      - kind: unit
        ref: "tests/test_sounds.py#testHostileSoundNamesGet404, testFileNameRule*, testTooBigFileIsListedAndRefused, testNotAudioFilesAreListedAndRefused, testClipLengthLimitUsesHeaderDuration, testLongOggIsTooLong, testDeviceNamedFilesAreBadNames, testSymlinkIsNeitherListedNorServed"
        status: pass
  - id: D4
    description: "/themes/{name} uses the shared name rule: neon.css still served, NUL.css 404"
    requirement: SND-01
    verification:
      - kind: unit
        ref: "tests/test_sounds.py#testThemesUseSharedNameRule, tests/test_api.py#testPeekAndThemes"
        status: pass
---

# Phase 3 Plan 01: Sound files in data/sounds, listed and served safely Summary

**A plain-name rule shared by themes and sounds, a `data/sounds` folder created at start, a token-free `/sounds/{name}` that serves only WAV and Ogg files passing name, size, header and header-derived length checks, and a token-guarded `/api/sounds` listing with a status per file.**

## Accomplishments

- `fileNameProblem(name, extensions)` decides from the name alone (ASCII allowlist, 64 characters, Windows device names matched like `ntpath`), so a hostile name is refused before any stat or open.
- `findSound` matches the request against an `os.scandir` listing (exact case first, then case-insensitive) and returns the listing's own path only when the file is `ok`. The client string is never joined to a path.
- Clip length is read from the file headers (RIFF chunk walk for WAV, last-page granule position for Vorbis and Opus), so a small file that would decode to hundreds of MB is refused before the overlay fetches it.
- `/themes/{name}` now uses the same rule and its own regex is gone.
- Two project-made Ogg fixtures (Vorbis and Opus, 0.3 s sine) are committed with a README that carries the SPDX line for them.

## Task Commits

1. Task 1 (tracer): `efbf3f0` feat(03-01): serve plain-named WAV and Ogg files from data/sounds
2. Task 2: `16a4867` feat(03-01): list data/sounds with a status per file
3. Task 3: `19fcf43` test(03-01): Ogg fixtures and hostile file cases for data/sounds

The tracer gate: `<verify>` for task 1 was re-run end to end after the commit (8 passed) and again with the full suite before moving on; the slice held, so work expanded. No `gate="blocking-human"` was set.

## Test results

- Full suite: 140 passed, 2 skipped (baseline 115 passed, 1 skipped; 25 new tests in `tests/test_sounds.py`).
- Skips:
  - 1 pre-existing from before this plan (not touched).
  - `testExactCaseWinsOnCaseSensitiveFolder`: "this folder is case-insensitive, so Tick.wav and tick.wav are one file" (NTFS in the pytest temp folder). Expected by the plan.
- Device-named files (`NUL.wav`, `nul .wav`, `con.ogg`, `COM1.wav`, `AUX.tar.wav`) were created and tested for real on this Windows 11 build; none skipped. The symlink test also ran (symlink creation worked) and passed.
- Not run: `ruff` is not installed in `.venv`, so no lint pass; `semgrep`, `gitleaks` and browser checks were not run (no frontend change in this plan; the overlay and dashboard are plans 03-03 and 03-05).
- Em dash check over `plinkathon` and `tests` (excluding fonts) printed nothing. Fixture bytes were checked as `-text` by `git ls-files --eol`; both are under 8 KB (4033 and 2661 bytes).

## Deviations from Plan

None in behaviour. Notes:

- Task 3 asks to fix `sounds.py` "only if a test shows a real gap". No gap appeared. One authoring slip was caught before the task 2 commit: a raw 0x01 byte had landed in a source literal and was replaced with the `\x01` escape.
- A test helper bug (`wavHeader` overflowing a 4-byte field for the 0xFFFFFFFF streaming case) was fixed in the test, not the code.

## Assumptions (Tier 2)

- `os.scandir` with `follow_symlinks=False` in place of `iterdir()` (03-CONTEXT wording). Same intent: match against a listing, never join a client string; it also refuses symlinks without opening them. Reverse: swap `soundEntries` for an `iterdir()` version.
- "2 MB" is read as 2 MiB (`maxSoundBytes = 2 * 1024 * 1024`). Reverse: edit one constant at the top of `plinkathon/sounds.py`. Also `maxListed = 60` and `maxClipSeconds = 15`, all provisional.
- `tooLong` is a fifth listing status (research A4) and `Cross-Origin-Resource-Policy: same-origin` is added to the locked header list (research A5).
- Module names are `filenames.py` and `sounds.py` (single lowercase words).
- The listing returns its limits (`maxBytes`, `maxFiles`, `maxSeconds`) so dashboard copy in 03-05 follows them.
- Open owner question 1 (token-free `/sounds/{name}`) was planned around, not decided: the route is public, read only and 127.0.0.1-bound, and the whole serve decision sits in `findSound`. "Serve only names the current settings reference" would be one more condition there.
- An unreadable file (`OSError` on open) is reported as `notAudio` and never served; the listing does not raise.
- Ogg parsing assumes the identification header is the single segment on the first page (always true for Vorbis and Opus); other codecs in an `.ogg` are `notAudio`.
- A negative granule position (-1, no position on the last page) is `notAudio`.

## Deferred

- `getThemes` still returns a folder path (`plinkathon/app.py`, `getThemes`). The plan says to leave it (scope); raise with the owner as a minor information-disclosure cleanup when convenient.
- `ruff` is absent from `.venv`; no lint step exists in the project dev extras to run. Consider adding it to `[dev]` (Tier 3 for the owner if a new dependency is wanted).

## Known Stubs

None.

## Issues Encountered

None blocking.

## Self-Check: PASSED

- Created files exist: `plinkathon/filenames.py`, `plinkathon/sounds.py`, `tests/test_sounds.py`, `tests/fixtures/beep.ogg`, `tests/fixtures/beepOpus.ogg`, `tests/fixtures/README.md`.
- Commits `efbf3f0`, `16a4867`, `19fcf43` are ancestors of HEAD.
