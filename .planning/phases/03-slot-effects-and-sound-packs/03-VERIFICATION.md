---
phase: 03-slot-effects-and-sound-packs
verified: 2026-12-09T00:00:00Z
status: human_needed
score: 4/5 must-haves verified
covered_files:
  - ".planning/phases/03-slot-effects-and-sound-packs/03-01-PLAN.md"
  - ".planning/phases/03-slot-effects-and-sound-packs/03-01-SUMMARY.md"
  - ".planning/phases/03-slot-effects-and-sound-packs/03-02-PLAN.md"
  - ".planning/phases/03-slot-effects-and-sound-packs/03-02-SUMMARY.md"
  - ".planning/phases/03-slot-effects-and-sound-packs/03-03-PLAN.md"
  - ".planning/phases/03-slot-effects-and-sound-packs/03-03-SUMMARY.md"
  - ".planning/phases/03-slot-effects-and-sound-packs/03-04-PLAN.md"
  - ".planning/phases/03-slot-effects-and-sound-packs/03-04-SUMMARY.md"
  - ".planning/phases/03-slot-effects-and-sound-packs/03-05-PLAN.md"
  - ".planning/phases/03-slot-effects-and-sound-packs/03-05-SUMMARY.md"
  - ".planning/phases/03-slot-effects-and-sound-packs/03-06-PLAN.md"
  - ".planning/phases/03-slot-effects-and-sound-packs/03-06-SUMMARY.md"
  - ".planning/phases/03-slot-effects-and-sound-packs/03-07-PLAN.md"
  - ".planning/phases/03-slot-effects-and-sound-packs/03-07-SUMMARY.md"
  - "packaging/smokeTest.ps1"
  - "plinkathon/app.py"
  - "plinkathon/config.py"
  - "plinkathon/filenames.py"
  - "plinkathon/sounds.py"
  - "plinkathon/static/dashboard.css"
  - "plinkathon/static/dashboard.js"
  - "plinkathon/static/landing.js"
  - "plinkathon/static/overlay.js"
  - "plinkathon/static/slotdetail.js"
  - "plinkathon/static/sound.js"
  - "plinkathon/static/soundfield.js"
  - "tests/test_sounds.py"
covered_digest: "v4:sha256:b0d682382a449534495fae4fa17a59c1bb7ca7e6f382a1e13c36d05888db8d26"
behavior_unverified: 0
overrides_applied: 0
human_verification:
  - test: "Play sound files, per-sound volume and per-slot landing sounds in an OBS 30 browser source with Control audio via OBS, then raid with a burst of instant jackpots"
    expected: "Chosen files are heard at the set volumes, a slot's own landing sound plays for that slot, a missing file falls back to the built-in sound, and the burst does not stack sounds or confetti"
    why_human: "Real OBS is not available (Phase 2 has not run). Headless Chromium used a fake audio device, so the checks saw which audio buffers started and at what gain, not what is heard"
  - test: "Run packaging\\smokeTest.ps1 -Build at the current HEAD in Windows PowerShell 5.1 and PowerShell 7"
    expected: "All checks pass, including checkSoundFiles (a WAV dropped into the scratch data folder is served as audio/wav, a missing name gives 404)"
    why_human: "The 43 check exe run was recorded at 67a60b0. sounds.py and soundfield.js changed afterwards in the review fixes and the exe was not rebuilt. A build takes minutes and writes a frozen exe, so it was not run unattended here"
  - test: "Owner decision on 03-SECURITY.md owner question 1: may GET /sounds/{name} stay readable without the token, like /themes/{name}"
    expected: "yes: add an Accepted Risks Log entry signed by the owner. no: serve only names the current settings reference (one extra condition around findSound)"
    why_human: "New public endpoint is a Tier 3 call. T-03-09 is open and non-blocking (medium)"
  - test: "Look at the Board tab at about 560 px wide with a slot's Show effects row open, and at the disabled Play sound and Use slot color buttons"
    expected: "The detail row fields (Confetti select, Landing sound, Play) are reachable and the disabled buttons are readable"
    why_human: "03-UI-REVIEW.md scored Experience Design 2/4 and flagged both. The 560 px screenshot from checkSlotTable.py shows the Confetti select cut off at the right edge of the table wrapper (reachable only by scrolling sideways) and the disabled buttons faint. Layout and taste judgement"
---

# Phase 3: Slot effects and sound packs Verification Report

**Phase Goal:** A streamer can make the board sound and look their own: audio files replace the synthesized sounds, and each slot can land with its own sound, confetti and floating number color
**Verified:** 2026-12-09
**Status:** human_needed
**Re-verification:** No, initial verification

All code level evidence is in place and every automated check passed on this run. The open items are the ones the phase was told it could not close: real OBS playback, a frozen exe run at the current HEAD, one owner decision and two UI warnings.

## Goal Achievement

### Observable Truths

| # | Truth | Status | Evidence |
|---|-------|--------|----------|
| 1 | A streamer can drop WAV or Ogg files into `data/sounds`, see them listed in the dashboard and choose them for tick, land and jackpot | VERIFIED | `plinkathon/sounds.py` `soundEntries`, `listSounds`, `findSound`; route `GET /sounds/{name}` and token-gated `/api/sounds` in `app.py`; `soundfield.js` and `dashboard.html:136` wire the Look tab. `tests/test_sounds.py` passes. `checkSoundsDashboard.py` (15 checks, run now) shows only usable files offered, found / not found status, a file copied in while the page is open appearing on focus. `checkSounds.py` (22 checks, run now) plays the chosen WAV for tick, land and jackpot |
| 2 | Each of the three sounds has its own volume, and changing it in the dashboard changes what the overlay plays | VERIFIED | Fields `soundVolume`, `landVolume`, `jackpotVolume` 0 to 100 in `config.py:239,253,260`. `overlay.js:208-216` `playKind` applies the level and returns before any audio node at zero. `checkSounds.py`: volumes 40 and 100 play at 0.4, 40 and 50 play at 0.2, volume 0 plays nothing. Bounds test added in the validation audit passes |
| 3 | A missing, corrupt, oversized or oddly named file (for example `NUL.wav`) leaves the board playing the synthesized sound with no error on stream, and a 0.2.0 `settings.json` still loads unchanged | VERIFIED | `filenames.py` allowlist plus device name set; names are judged before any stat or open (`soundStatus`). `checkSounds.py`: missing, oversized, fake, over-long, ADPCM, empty and header-lying files each fall back to the built-in sound with one console warning, `NUL.wav` is refused, nothing on screen mentions a failure, no page errors. `tests/test_sounds.py::testSettingsFrom020LoadUnchanged` uses the committed `settings-0.2.0.json` fixture and passes. Bad values on disk are cleared, not a factory reset (`testBadValuesOnDiskAreClearedAndNothingElseIsLost`) |
| 4 | In the slot table, an expandable row per slot lets the streamer pick a landing sound, set confetti to auto, on or off, and pick a floating number color; the next ball landing in that slot uses them, and a flood of instant results does not stack sounds | VERIFIED (UI warnings, see Human Verification) | `slotdetail.js` wired into `dashboard.js` and `dashboard.html:137`; per-slot fields in `config.py:102-106`; `landing.js` `slotFor` and `floaterColorFor`, used at `overlay.js:363,367`. `checkSlotTable.py` (11 checks, run now): open, edit, save and discard the row. `checkSlotEffects.py` (22 checks, run now): the slot's sound wins over the jackpot sound, confetti Auto / Always / Never, Reduce motion, the number color including invalid values, a color saved mid fall applies, a flood of 100 jackpots stays inside the confetti cap and the sound and shake gaps. Flood gates are `tuning.landGapMs`, `jackpotGapMs`, `maxFileVoices`, `maxConfetti` in `overlay.js` |
| 5 | The frozen exe serves a sound from its data folder and the overlay makes no third-party requests; playback inside real OBS is recorded by Phase 2 if it has run, otherwise this phase is checked in headless Chromium and the frozen exe only, and says so | UNCERTAIN (WARNING, routed to human) | Third-party clause VERIFIED: `checkSounds.py` "every request goes to the overlay's own origin" passes now; no `http(s)://` literal in `overlay.js`, `sound.js`, `landing.js`. Honest disclosure VERIFIED: `docs/handoff.md` item 7 and the Phase 3 rows say OBS was not tested and the exe row says it was not repeated after the review fixes. Exe clause: `smokeTest.ps1` `checkSoundFiles` exists (read) and was recorded as passing 43 checks at `67a60b0`, but was not re-run at HEAD in this verification |

**Score:** 4/5 truths verified (0 present, behavior-unverified; 1 uncertain and routed to human verification)

### Required Artifacts

| Artifact | Expected | Status | Details |
|----------|----------|--------|---------|
| `plinkathon/sounds.py` | Listing, status, safe lookup | VERIFIED | 169 lines, bounded WAV chunk walk, Ogg header check, size and clip caps, only the listing's own entry is opened |
| `plinkathon/filenames.py` | One shared name rule | VERIFIED | Allowlist regex, device names, 64 character cap; used by sounds and themes |
| `plinkathon/config.py` | Sound, volume and slot effect fields, load-time clearing | VERIFIED | Validators `checkSoundName`, `checkColor`; `fromDisk` context clears a bad value, save refuses with 422 |
| `plinkathon/app.py` | `/sounds/{name}`, `/api/sounds` | VERIFIED | Fixed content type, nosniff, same-origin resource policy; listing behind `requireAuth` |
| `plinkathon/static/sound.js`, `landing.js` | File playback, slot lookup | VERIFIED | Loaded by `overlay.html:35-36`, used by `overlay.js` |
| `plinkathon/static/soundfield.js`, `slotdetail.js` | Dashboard fields and detail row | VERIFIED | Loaded by `dashboard.html:136-137`, rendered through `el()` and `textContent` |
| `tests/test_sounds.py`, `tests/check*.py`, fixtures | Behavior evidence | VERIFIED | Exist, substantive, all pass |
| `packaging/smokeTest.ps1` `checkSoundFiles` | Exe serves a sound | VERIFIED (present), not re-run | See truth 5 |

### Key Link Verification

| From | To | Via | Status | Details |
|------|----|-----|--------|---------|
| `overlay.js` | `/sounds/{name}` | `soundFiles.load` fetch with `encodeURIComponent` (`sound.js`) | WIRED | Same origin; `checkSounds.py` proves a file plays |
| `overlay.js` landing | per-slot effects | `slotFor(state.config, drop)` at `overlay.js:363` | WIRED | `checkSlotEffects.py` |
| Look tab field | `/api/sounds` | `apiFetch` in `soundfield.js` | WIRED | `checkSoundsDashboard.py` |
| Slot detail row | settings save | `slotdetail.js` into `dashboard.js` Save | WIRED | `checkSlotTable.py` saves and discards |
| `PUT /api/settings` | validators | `Settings.model_validate` without `fromDisk` | WIRED | 422 tests pass |
| `/ws` and `/api/public` | overlay | public config carries file names and colors only | WIRED | Invariant 4 holds (file names only, no path or listing) |

### Data-Flow Trace (Level 4)

| Artifact | Data Variable | Source | Produces Real Data | Status |
|----------|---------------|--------|--------------------|--------|
| Look tab file list | listing `files` | `listSounds` over a real `scandir` | Yes | FLOWING |
| Overlay sound | buffer | fetch of `/sounds/{name}`, decode, play at gain | Yes (buffer start and gain observed by `checkSounds.py`) | FLOWING |
| Slot landing effects | `slot.landSound`, `confetti`, `floaterColor` | settings via `/api/public` and `/ws`, looked up by `slotIndex` at landing | Yes | FLOWING |

### Behavioral Spot-Checks

| Behavior | Command | Result | Status |
|----------|---------|--------|--------|
| Full unit and API suite | `.venv/Scripts/python.exe -m pytest -q -p no:cacheprovider` | 199 passed, 2 skipped (the 2 are the pre-phase skip and the case-sensitive folder test) | PASS |
| Sound playback, volumes, fallbacks, flood, same origin | `python tests/checkSounds.py` | all checks passed (22 lines) | PASS |
| Slot effects and flood caps | `python tests/checkSlotEffects.py` | all checks passed (22 lines) | PASS |
| Look tab sound fields | `python tests/checkSoundsDashboard.py` | all checks passed (15 lines) | PASS |
| Slot table detail row | `python tests/checkSlotTable.py` | all checks passed (11 lines) | PASS |
| Settings export and import (pre-phase, regression) | `python tests/checkExport.py` | all checks passed (14 lines, exit 0) | PASS |

The browser scripts need Playwright, which is not a project dependency, so they ran with the system Python 3.13 and a scratch data folder and port chosen by `checkHarness.py`. They are manual scripts, not part of pytest, and watch audio buffers and gain with a fake audio device. Temp output went to the session scratchpad. Port 8777, `E:/temp/plinkathon`, the repo data folder, LOCALAPPDATA Plinkathon and OBS were not touched.

### Probe Execution

Step 7c: SKIPPED. The phase declares no `probe-*.sh` scripts; its runnable checks are the `tests/check*.py` scripts above and `smokeTest.ps1` (see Human Verification).

### Requirements Coverage

| Requirement | Source Plan | Description | Status | Evidence |
|-------------|-------------|-------------|--------|----------|
| SND-01 | 03-01, 03-05 | Drop audio files into `data/sounds`, choose for tick, land, jackpot | SATISFIED | Truth 1 |
| SND-02 | 03-02, 03-03, 03-05 | Volume per sound | SATISFIED | Truth 2 |
| SND-03 | 03-01, 03-03 | Missing or unreadable file falls back to synth | SATISFIED | Truth 3 |
| SLOT-01 | 03-02, 03-04, 03-06 | Landing sound per slot | SATISFIED | Truth 4 |
| SLOT-02 | 03-02, 03-04, 03-06 | Confetti on or off per slot | SATISFIED | Truth 4 (auto, on, off) |
| SLOT-03 | 03-02, 03-04, 03-06 | Floating number color per slot | SATISFIED | Truth 4 |

No orphaned requirements: REQUIREMENTS.md maps exactly SND-01 to SND-03 and SLOT-01 to SLOT-03 to Phase 3, all claimed by plans. SND-04 (upload from the dashboard) is a v2 item, not this phase.

### Anti-Patterns Found

| File | Line | Pattern | Severity | Impact |
|------|------|---------|----------|--------|
| (phase diff, 32 files outside `.planning`) | | TBD, FIXME, XXX, TODO, HACK | none found | No debt markers |
| (repo) | | em dash outside the license and fonts | none found | CLAUDE.md done rule holds |
| `plinkathon/sounds.py` | 89-111 | Duration cap trusts the byte rate or Ogg granule the file declares | WARNING | 03-SECURITY.md O-1: a crafted WAV that lies about its byte rate passes the server cap, and only the overlay's post-decode backstop rejects it. Needs a file placed in the streamer's own folder, would be open only at ASVS L2. Candidate for a later phase, not a gate item at L1 |

### Review and audit documents

* **03-REVIEW.md** (iteration 3): 0 critical, 0 warning, 1 info (handoff rows predating the fixes). That info item was fixed in `83cfe37`, the handoff text now matches (read at `docs/handoff.md:30-32`). Earlier WR-01 and IN-01 to IN-05 are all fixed with tests per `03-REVIEW-FIX.md`.
* **03-SECURITY.md**: 31 of 32 threats closed, `threats_open: 0`. T-03-09 (new unauthenticated `/sounds/{name}`) is open, medium, non-blocking, waiting on the owner. I did not treat it as answered.
* **03-VALIDATION.md**: `nyquist_compliant: true`, requirement and success criteria maps all green. It says 188 tests; the suite is now 199 passed, which is a stale count in that document and not a defect.
* **03-UI-REVIEW.md**: 18/24, no blockers, three warnings: detail row clipped at 560 px (confirmed in the screenshot this run), very faint disabled buttons, and the notAudio copy drifting from the spec (the copy change was deliberate in review fix IN-03, so this is a spec text update, not a code fix).

### Human Verification Required

#### 1. Sound files in a real OBS browser source

**Test:** In OBS 30 with Control audio via OBS, drop a WAV into `data/sounds`, choose it for tick, land and jackpot, set a slot's own landing sound, then send a burst of instant jackpots.
**Expected:** Files are heard at the set volumes, the slot's sound plays for that slot, a missing file falls back to the built-in sound, and the burst does not stack sounds or confetti.
**Why human:** Real OBS is not available and Phase 2 has not run, so playback in OBS is unverified. Headless Chromium with a fake audio device only shows which buffers start and at what gain.

#### 2. Frozen exe at the current HEAD

**Test:** `packaging\smokeTest.ps1 -Build` in Windows PowerShell 5.1 and PowerShell 7.
**Expected:** All checks pass, including `checkSoundFiles`.
**Why human:** Last recorded at `67a60b0`; the review fixes to `sounds.py` and `soundfield.js` came after. The handoff says so. No new module or dependency was added since, so the risk is low, but it is unproven.

#### 3. Owner decision on the public `/sounds/{name}` route

**Test:** Answer 03-SECURITY.md owner question 1.
**Expected:** yes, then an Accepted Risks Log entry is added; no, then `findSound` also requires the name to be referenced by current settings.
**Why human:** New public endpoint, Tier 3.

#### 4. Narrow window and disabled button look

**Test:** Open the Board tab at about 560 px with Show effects open on a slot.
**Expected:** Confetti, Landing sound and Play are reachable without hunting; Play sound and Use slot color are readable when disabled.
**Why human:** Visual layout judgement. Confirmed in this run that the Confetti select is cut off at the right edge of the table wrapper at 560 px.

### Gaps Summary

No gaps. Every must-have has code, wiring and behavioral evidence, and the full suite plus all five browser check scripts passed on this run. The status is human_needed, not passed, because the phase's own contract leaves real OBS playback, the post-fix frozen exe run and the owner decision on the public sound route to a human, and the UI review left two layout warnings. Nothing here blocks the next phase from planning.

_Verified: 2026-12-09_
_Verifier: gsd-verifier_
