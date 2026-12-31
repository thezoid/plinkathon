---
phase: 03-slot-effects-and-sound-packs
plan: 03
subsystem: overlay
tags: [web-audio, decodeAudioData, chromium-103, playwright, sound-files]
status: complete

requires:
  - phase: 03-slot-effects-and-sound-packs
    provides: "GET /sounds/{name} (03-01) and the tick, landing and jackpot sound and volume settings (03-02)"
provides:
  - "plinkathon/static/sound.js: soundFiles, the shared fetch, check, decode, cache and play module (overlay now, dashboard Play sound in 03-05)"
  - "overlay sound.playKind(kind, fileName, volumePercent, synth): one gated path for tick, landing and jackpot"
  - "tuning.landGapMs, jackpotGapMs and maxFileVoices"
  - "tests/checkHarness.py shared helpers and tests/checkSounds.py, a scripted headless Chromium check"
affects: [03-04 overlay slot effects (slot landSound goes through playKind), 03-05 dashboard Play sound (reuses soundFiles), 03-07 smoke test]

estimate:
  tokens: 85000
  raw_tokens: 85000
  tasks: 2
  confidence: low
actuals:
  tokens: 5200
  tasks: 2
  commits: 2
plan_head_before: bc327e2c532042f8ecd7dfe611e300e3d2546f61
plan_head_after: ebe60420d3e361efc89a6d89c02816641f0adcf3
commits: 2

tech-stack:
  added: []
  patterns:
    - "Every overlay sound goes through sound.playKind: on, per-kind gap, level, a zero level returns before any node, then the file (voice cap, quiet when full) or the synthesized note at the same level"
    - "A file failure marks its entry failed, writes one console.warn naming the file and a reason in words, and puts nothing on the page"

key-files:
  created:
    - plinkathon/static/sound.js
    - tests/checkHarness.py
    - tests/checkSounds.py
  modified:
    - plinkathon/static/overlay.js
    - plinkathon/static/overlay.html
    - tests/test_sounds.py

key-decisions:
  - "sound.level(volumePercent) is the one place the master volume meets a per-sound volume; the master volume is read nowhere else except on()"
  - "A full voice cap stays quiet instead of stacking synthesized notes"

patterns-established:
  - "Browser checks that start their own server live in tests/check*.py on tests/checkHarness.py and are never collected by pytest"

requirements-completed: [SND-01, SND-02, SND-03]

coverage:
  - id: D1
    description: "A WAV or Ogg chosen as the tick, landing or jackpot sound plays in the overlay instead of the synthesized sound, for animated landings and instant results alike"
    requirement: SND-01
    verification:
      - kind: browser
        ref: "tests/checkSounds.py: landing file plays when a ball lands; tick file plays during an animated drop; jackpot file plays and the landing file does not; a replaced file plays after the next save with no reload"
        status: pass
  - id: D2
    description: "File and synthesized sound play at master volume times the sound's own volume; a per-sound volume of 0 is silent and never stops balls"
    requirement: SND-02
    verification:
      - kind: browser
        ref: "tests/checkSounds.py: soundVolume 40 and landVolume 100 play the file at 0.4; landVolume 50 at 0.2; volumes at 0: a normal drop and a jackpot land and nothing plays"
        status: pass
  - id: D3
    description: "A missing, refused, undecodable, empty or too long file, or one still loading, plays the synthesized sound with one console warning and nothing on screen"
    requirement: SND-03
    verification:
      - kind: browser
        ref: "tests/checkSounds.py: missing, big, fake, long, adpcm, empty, liar and NUL.wav cases; nothing on screen says a sound could not be loaded; no page errors"
        status: pass
  - id: D4
    description: "A flood of instant results starts at most a handful of sounds (land and jackpot gaps, file voice cap); every request goes to the overlay's own origin; the clip limit in sound.js equals the server's"
    requirement: SND-03
    verification:
      - kind: browser
        ref: "tests/checkSounds.py: a flood of 200 instant results starts only a few files and only a few built-in sounds; every request goes to the overlay's own origin"
        status: pass
      - kind: unit
        ref: "tests/test_sounds.py#testOverlayClipLimitMatchesServer"
        status: pass
---

# Phase 3 Plan 03: Overlay plays the streamer's sound files Summary

**A shared `static/sound.js` fetches, checks, decodes and caches every file the settings name, and the overlay routes tick, landing and jackpot through one gated `playKind` that plays the file or the synthesized sound at master volume times that sound's own volume, with per-kind gaps and a voice cap so a raid of instant results stays a few sounds.**

## Accomplishments

- `soundFiles` owns the page's one `AudioContext`, a `Map` of entries (loading, ok, failed), one fetch in flight per name, and the ETag skip (Starlette answers a matching `If-None-Match` with a full 200, so the skip is ours). Decode failures, a zero-length buffer and a decoded duration over 15 s all fail the entry with one `console.warn` in the UI-SPEC form.
- `sound.playKind` returns before any audio node exists when the level is not above 0, so a zero volume cannot throw inside the render loop (T-03-15). Gaps are per kind; file voices are capped.
- `note` takes the final level as an argument (peak `gain * level`); the old `land` and `jackpot` became `chime(ratio, level)` and `fanfare(level)`; `celebrate` no longer plays sound; `playLanding(drop)` serves both `landBall` and the instant branch of `handle`.
- `applyConfig` preloads `referencedSounds(config)` only when sound is on, so the dashboard preview fetches nothing while the streamer types.
- `tests/checkSounds.py` runs 22 reported lines against a real server and real Chromium. The checks were proven to be able to fail: with the zero-level guard and `landGapMs` removed, four of them failed (both zero-volume cases and both floods).

## Task Commits

1. Task 1 (tracer): `822de3d` feat(03-03): play a chosen landing sound file in the overlay
2. Task 2: `ebe6042` feat(03-03): sound volumes, quiet fallbacks and flood gates in the overlay

Tracer gate: `python tests/checkSounds.py` passed on the exact tree that was committed (landing file played), and the full 22-line script was re-run end to end after task 2 before the plan closed. No `gate="blocking-human"` was set.

## Test results

- Full suite: 181 passed, 2 skipped (03-02 ended at 180 passed, 2 skipped; 1 new test, `testOverlayClipLimitMatchesServer`). The two skips are the ones carried from 03-01.
- `python tests/checkExport.py` still exits 0 (15 ok lines, server stopped).
- `python tests/checkSounds.py` exits 0. Output, pasted as the acceptance criteria ask:

```
ok   landing file plays when a ball lands
ok   tick file plays during an animated drop
ok   jackpot file plays and the landing file does not
ok   soundVolume 40 and landVolume 100 play the file at 0.4
ok   soundVolume 40 and landVolume 50 play the file at 0.2
ok   volumes at 0: a normal drop lands and nothing plays
ok   volumes at 0: a jackpot lands and nothing plays
ok   missing.wav plays the built-in sound with one console warning
ok   big.wav plays the built-in sound with one console warning
ok   fake.wav plays the built-in sound with one console warning
ok   long.wav plays the built-in sound with one console warning
ok   adpcm.wav plays the built-in sound with one console warning
ok   empty.wav plays the built-in sound with one console warning
ok   liar.wav plays the built-in sound with one console warning
ok   NUL.wav is refused with one console warning
ok   a flood of 200 instant results starts only a few files
ok   a flood of 200 instant results starts only a few built-in sounds
ok   a replaced file plays after the next save with no reload
ok   every request goes to the overlay's own origin
ok   nothing on screen says a sound could not be loaded
ok   no page errors
ok   server stopped
all checks passed
```

- No skip line was printed: `NUL.wav` could be created through a `\\?\` path (and was removed by the script). Both runs of the script ended with the port closed.
- Em dash scan over `plinkathon` and `tests` (fonts excluded): nothing. Not run: `ruff`, `semgrep`, `gitleaks` (not installed, carried from 03-01); `pytest --collect-only` lists no test from `checkHarness.py` or `checkSounds.py`.
- Playback in real OBS was not verified. Everything above is headless Chromium with a fake audio device; what the check observes is which Web Audio nodes start and at what gain, not what is heard.

## Deviations from Plan

- **[Rule 3 - Blocking] `NUL.wav` as a landing sound cannot be saved.** Plan 03-02 refuses device names on save, so check 5's `NUL.wav` cannot be set as `landSound` through the settings API. The check instead calls `soundFiles.load('NUL.wav')` in the page (the server answers 404 for a bad name, with or without a file on disk) and asserts a failed entry and one warning. It does not assert a synthesized landing for that name; the other six cases do.
- **Task 2 touched no line of `sound.js`.** The failure handling (`failed` reasons, one warning, `maxClipSeconds`, refetch of a failed name) is part of one coherent module, so it went into the task 1 commit. Task 2's overlay change was the tick routing and the test and check additions.
- **One check added beyond the plan:** `liar.wav` (header claims 320000 bytes a second so the server lists it ok at 1 s; Chromium decodes 20 s) proves the decoded-duration backstop, which no other case reaches because the server already refuses long files by header.
- **Check 3 reads levels in the file path only** (`gain.value` of the gain node each buffer connects through); the synthesized path's level is not audited, since oscillators connect through their own envelope gain.

## Assumptions (Tier 2)

- **Module and ownership:** `plinkathon/static/sound.js` declares the one top-level `soundFiles`: the page's `AudioContext` (`audio()`), `entries`, `load`, `isReady`, `play`, `preload`, `voices` and `maxClipSeconds`. It holds no feel constants. Neither `overlay.js` nor `dashboard.js` declared that name. Reverse: inline back into `overlay.js` (not advised, it is over the line limit).
- **Tuning numbers (starting points, not measured on real OBS):** `landGapMs` 70, `jackpotGapMs` 400, `maxFileVoices` 6. With these a flood of 200 instant results started 1 to 3 files and, with built-in sounds, 2 to 6 oscillators in the checks.
- **A full voice cap stays quiet** rather than falling back to the synthesized note, so a burst never stacks notes on top of files (plan instruction). Reverse: in `playKind`, fall through to `synth(level)` when `soundFiles.play` returns null.
- **Reason words in the console line:** `not found` (fetch failed or answered non-ok), `not a readable WAV or Ogg file` (decode rejected or zero length), `longer than 15 seconds` (decoded duration over the limit), in `plinkathon: sound {name} could not be loaded ({reason}), playing the built-in sound`. The 15 comes from `soundFiles.maxClipSeconds`.
- **One warning per failure, not per save:** a name that is already failed with the same reason is retried on every save but does not warn again; a new reason, or a failure after a success, warns. Reverse: drop the `repeated` test in `fail`.
- **A failed or replaced file keeps its old buffer until the refetch settles:** an ok entry stays playable while a save refetches it; only a failed refetch clears it.
- **Level scales the synthesized sound too** (peak `gain * level`), as provisional in 03-CONTEXT; a missing `*Volume` in a config is treated as 100.
- **Ticks always use the global tick sound**, never a slot's.
- **Check scripts use the system temp folder for the scratch data folder** (the same way `checkExport.py` does); this session ran them with `TEMP` pointed at the scratchpad.
- **Chromium's own "Failed to load resource ... 404" console error** appears for each missing or refused file. It is the browser's network log, not ours, cannot be suppressed from the page, and is not shown on screen.

## Deferred

- `tests/checkExport.py` still carries its own copy of the server helpers (`freePort`, `call`, `startServer`, `stopServer`, `report`). Moving it onto `checkHarness.py` was out of scope (plan: leave it as it is).
- `soundFiles.entries` is never pruned: every file name ever referenced in a long OBS session keeps its decoded buffer (up to about 5.8 MB each at the 15 s limit). Pruning names no config references would be safe in the overlay, but plan 03-05 will reuse `soundFiles` for the dashboard's "Play sound", so it is left until that plan decides. File: `plinkathon/static/sound.js`, `preload`.
- Confetti and flash/shake/banner on a flood of instant jackpots (research Pitfall 10) are not part of this plan; they belong to plan 03-04.
- `drawBoard` still has no guard around audio errors: `soundFiles.play` could in theory throw (for example on a closed context) inside `landBall`. Not reachable today; noted because a throw there ends the render loop (`overlay.js`, `playKind`).

## Known Stubs

None.

## Threat Flags

None. The overlay now makes same-origin `GET /sounds/{name}` requests (already in the plan's threat model, T-03-19) and no new endpoint or write path exists.

## Self-Check: PASSED

- Created files exist: `plinkathon/static/sound.js`, `tests/checkHarness.py`, `tests/checkSounds.py`.
- Commits `822de3d` and `ebe6042` are ancestors of HEAD.
