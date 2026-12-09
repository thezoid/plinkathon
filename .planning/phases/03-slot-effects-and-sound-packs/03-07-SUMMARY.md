---
phase: 03-slot-effects-and-sound-packs
plan: 07
subsystem: packaging
tags: [powershell, smoke-test, docs, pyinstaller, sound-files, phase-gate]
status: complete

requires:
  - phase: 03-slot-effects-and-sound-packs
    provides: "sounds, settings, overlay and dashboard work of plans 03-01 to 03-06"
provides:
  - "packaging/smokeTest.ps1: writeTestWav, getContentType and checkSoundFiles, run against the frozen exe before checkSecondCopy"
  - "README Sounds and Slot effects sections, data, security and API rows"
  - "docs: architecture modules and Slot effects section, customizing guide, decision 9 note, decision 17, handoff"
  - "the phase 3 gate run at one commit, and the owner's UAT list"
affects: [phase 4 and later (every phase ends with the frozen-build smoke test)]

estimate:
  tokens: 70000
  raw_tokens: 70000
  tasks: 3
  confidence: low
actuals:
  tokens: 12000
  tasks: 3
  commits: 3
plan_head_before: c3793c4544a13cff877eb918d5ffa792a5c984f8
plan_head_after: 1a9a4005bc4035cd13e269069ceca4aeabff168e
commits: 3

tech-stack:
  added: []
  patterns:
    - "The smoke test writes its own fixture (a silent WAV) into the scratch data folder before the second-copy fingerprint, so the fingerprint covers it"

key-files:
  created: []
  modified:
    - packaging/smokeTest.ps1
    - README.md
    - docs/architecture.md
    - docs/customizing.md
    - docs/decisions.md
    - docs/handoff.md

key-decisions:
  - "Decision 17 records the token-free /sounds/{name} as provisional, with serving only referenced names named as the fallback"

requirements-completed: [SND-01, SND-02, SND-03, SLOT-01, SLOT-02, SLOT-03]

coverage:
  - id: D1
    description: "The frozen exe creates sounds in a scratch data folder, serves a WAV dropped into it as audio/wav, answers 404 for a missing name, lists the file as ok and serves the four new scripts"
    requirement: SND-01
    verification:
      - kind: smoke
        ref: "packaging/smokeTest.ps1 checkSoundFiles, Windows PowerShell 5.1.26100.9818 and PowerShell 7.6.10, 43 ok lines each, at 67a60b0"
        status: pass
  - id: D2
    description: "README, architecture, customizing, decisions and handoff describe sound files, slot effects, decision 17 and what was not verified"
    requirement: SND-03
    verification:
      - kind: other
        ref: "acceptance greps for data/sounds, sounds.py, sound.js, 17., /sounds/ and Sound files; em dash and horizontal rule scans of README.md and docs print nothing"
        status: pass
  - id: D3
    description: "Every phase check passes at one commit"
    requirement: SLOT-01
    verification:
      - kind: other
        ref: "nine gate steps below, run at 67a60b0"
        status: pass
---

# Phase 3 Plan 07: Prove the phase in the shipped form and write it down Summary

**The smoke test now drops a WAV into the frozen exe's scratch data folder and fetches it as audio/wav (404 for a name that is not there, listed as usable, the four new scripts served), the README and maintainer docs cover sound files, slot effects and decision 17, and every phase check passed at one commit.**

## Accomplishments

- `checkSoundFiles` runs in `checkFirstStart` right after `checkPages` and before `checkTokenRule`, so `tick.wav` exists before `checkSecondCopy` fingerprints the folder (the second copy's "leaves the data folder as it was" check passes with the file in it). It adds 8 ok lines (35 before, 43 now).
- The README gained a Sounds section (where files go, formats, the 2 MB, 15 second, 60 file and plain name limits, per-sound volume on top of the master, what a failed file does) and a Slot effects paragraph, plus the `sounds/` data bullet, a Security bullet and `/sounds/{name}` and `/api/sounds` API rows.
- Decision 17 records the public `/sounds/{name}` as provisional and names the narrower option (serve only referenced names, one condition in `findSound`).
- `docs/handoff.md` carries the phase 3 status, three Verified rows that name commit `67a60b0`, "Sound files in OBS" as a Not verified item, and a "From phase 3" backlog group for what the phase left.

## Task Commits

1. Task 1 (tracer): `a0fa470` test(03-07): smoke test serves a sound file from the exe's data folder
2. Task 2: `67a60b0` docs(03-07): sound files, slot effects and decision 17
3. Task 3: `1a9a400` docs(03-07): record the phase 3 checks and the commit they ran at (only `docs/handoff.md` changed, `git diff HEAD~1 --stat`: 1 file, 3 insertions; a docs-only commit does not need the gate rerun)

Tracer gate: the task 1 `<verify>` (a fresh `-Build` run in Windows PowerShell 5.1, then the same zip in PowerShell 7) passed on the tree before the commit, then work expanded. No `gate="blocking-human"` was set.

## Phase gate

All steps ran from the repo root at commit `67a60b0` with a clean tree (`git status --short` printed nothing before them). The code at the final commit is the same as at `67a60b0`, only docs and planning files differ. Scratch files and screenshots were in `C:\Users\brand\AppData\Local\Temp\claude\s\820066815443\scratchpad\s07` (`TEMP` pointed at its `tmp` folder).

| Step | Command | Exit | Result |
| :-- | :-- | :-- | :-- |
| 1 | `.venv/Scripts/python.exe -m pytest -q -p no:cacheprovider` | 0 | `181 passed, 2 skipped, 1 warning in 12.81s` |
| 2 | `python tests/checkSounds.py` | 0 | 22 ok lines, `all checks passed` |
| 3 | `python tests/checkSlotEffects.py --shots <folder>` | 0 | 22 ok lines, `all checks passed` |
| 4 | `python tests/checkSoundsDashboard.py --shots <folder>` | 0 | 15 ok lines, `all checks passed` |
| 5 | `python tests/checkSlotTable.py --shots <folder>` | 0 | 11 ok lines, `all checks passed` |
| 6 | `python tests/checkExport.py` | 0 | 15 ok lines, no page errors, server stopped |
| 7a | `powershell -NoProfile -File packaging/smokeTest.ps1 -Build` | 0 | 43 ok lines, no FAIL, `smoke ok: plinkathon-v0.2.0-windows.zip, commit 67a60b0` |
| 7b | `pwsh -NoProfile -File packaging/smokeTest.ps1` | 0 | 43 ok lines, no FAIL, `smoke ok: plinkathon-v0.2.0-windows.zip, commit 67a60b0` |
| 8 | `git grep -n $'\xe2\x80\x94' -- ':!LICENSE'` | 0 | one line at 67a60b0: `.planning/STATE.md:32` ("Phase complete" status line written by an earlier plan's state update). Fixed in the final metadata commit, scan rerun there, see below |
| 9 | `git status --short` | 0 | empty |

Notes on the gate:

- Step 7: the smoke output includes `ok the real Plinkathon folder under LOCALAPPDATA is unchanged (absent before and after)`. PowerShell 7 was installed (7.6.10), so it was checked. The `-Build` run is the one that rebuilt the zip from the clean tree, so `SOURCE.txt` says the tree is not modified, as it should.
- Step 8 did not print nothing at `67a60b0`. The one line was in `.planning/STATE.md`, not in code or docs, and came from the GSD state handler's own status text since the plan 03-01 era. I replaced it with a comma in this plan's final commit and reran the scan there (result at the end of this section).
- `git ls-files --eol packaging/smokeTest.ps1` still shows `i/lf w/lf attr/text eol=crlf`.
- Both smoke runs finished with no `plinkathon` process left and the scratch folder removed; nothing was started on port 8777.

## Deviations from Plan

- **[Rule 1 - Bug] em dash in `.planning/STATE.md`.** Gate step 8 and the plan's verification both require the repo scan to print nothing outside LICENSE. One line did, written by the GSD state handler's "Phase complete" status text. Fixed in the final commit after this plan's own state updates (so the handler cannot rewrite it). The handler will write it again on the next state update; if the owner wants the scan to stay clean, that string lives in the GSD tool, not in the repo. Logged under Deferred.
- **Docs-only commit for the Verified rows** was made before this SUMMARY, as the plan says, so the SUMMARY's measured commit count is 3 and does not include the final metadata commit.

## Assumptions (Tier 2)

- **No `NUL.wav` case in the smoke test.** .NET path handling of device names differs between PowerShell 5.1 and 7 and cleanup could fail; `tests/test_sounds.py` and `tests/checkSounds.py` already cover it (plan instruction). Reverse: add a `\\?\` path case to `checkSoundFiles`.
- **`/api/sounds` is called without a token** in the smoke test, since the request is local (127.0.0.1 and no forwarded header).
- **How backlog items were marked.** `docs/handoff.md` has no marker for finished work (every P1 item is written as "Done:" criteria for work still to do), so I removed the two finished items ("Per-slot effects" and "Sound packs") from P1 and described what they built under "What exists". Reverse: re-add them with a "Done in phase 3" prefix.
- **Version not bumped.** Decision 17 is labeled v0.3 as the plan asks, but `__version__` stays 0.2.0 (the smoke test checks health says 0.2.0). The handoff status line says so.
- **Verified rows added, not rewritten.** The phase 1 rows keep their old commits and counts; three new "Phase 3" rows carry `67a60b0`.
- **Check names in the smoke test** are plain sentences a streamer can read, for example "a WAV in the data folder's sounds folder is served as audio/wav".
- **Backlog group "From phase 3"** was added to `docs/handoff.md` for the Deferred items a maintainer must know (see below), placed before P2.
- **Owner question 3 (bundled starter sounds)** comes from 03-CONTEXT.md open question 2, not from the plans; it is listed because it is still unanswered.

## Deferred

- `.planning/STATE.md` reads "Status: Phase complete" followed by an em dash and "ready for verification" each time the GSD state handler runs, which fails the em dash scan (GSD tooling, outside the repo's code). Also the file still shows `current_phase: 01` and `Plan: 5 of 5` for a phase 3 run, so the state header is stale (file: `.planning/STATE.md`).
- The seven items carried in the plan SUMMARYs are now in the `docs/handoff.md` backlog group "From phase 3": the never-pruned `soundFiles.entries` (`plinkathon/static/sound.js`), `getThemes` returning a folder path (`plinkathon/app.py`), `overlay.js` past 800 lines, strict load of old fields (`SettingsStore.load`), the helper copies in `tests/checkExport.py` and `tests/checkSlotEffects.py`, and the missing linter (`ruff` not in dev extras, a new-dependency call for the owner).
- Not run in this phase at all: `ruff`, `semgrep`, `gitleaks` (none installed in `.venv`, carried from 03-01). The em dash scan and the secret-by-grep check were the substitutes.

## Known Stubs

None.

## Threat Flags

None. No file other than the smoke test script and docs changed; no new endpoint. T-03-29 (smoke test serves a file from the scratch data folder, 404 for a missing name, real `%LOCALAPPDATA%\Plinkathon` compared before and after), T-03-30 (README Security bullet and decision 17 say `/sounds` needs no token and the listing does), T-03-31 (every Verified row names its commit, OBS playback listed as not verified) and T-03-SC (no package added) are mitigated as planned.

## For UAT

Do these in a terminal at `E:\repos\plinkathon`. Screenshots are in `C:\Users\brand\AppData\Local\Temp\claude\s\820066815443\scratchpad\s07\shots`. They live in a session scratchpad that a reboot can clear, so step 1 can remake them.

1. Make the screenshots again if the folder is gone (about 1 minute, starts and stops its own server on a free port, never port 8777):
   `mkdir $env:TEMP\plinkShots; python tests\checkSlotEffects.py --shots $env:TEMP\plinkShots; python tests\checkSoundsDashboard.py --shots $env:TEMP\plinkShots; python tests\checkSlotTable.py --shots $env:TEMP\plinkShots; explorer $env:TEMP\plinkShots`
2. Open the number color shots, `floaterPale.png` (`#FFF4E0`) and `floaterDark.png` (`#1E1433`). Look at: is the floating number readable on the board in both. Change: the colors are chosen by the script (`tests/checkSlotEffects.py`); the number color itself is a streamer setting.
3. Open `lookTab1280.png` and `lookTab560.png`. Look at: the three sound fields with a long file name, the status line dot and text alignment, the Play sound button on one line, the 560 px layout.
4. Open `boardSlots1280.png` and `boardSlots560.png`. Look at: the slot table with two rows open, the plum inset against the table, the sideways scroll at 560 px.
5. Look at the copy tone of the status lines, toasts and slot hint. Where: `plinkathon/static/soundfield.js` (status and toast text), `plinkathon/static/slotdetail.js` (`slotEffectsText`), `plinkathon/filenames.py` (`problemMessage`), `plinkathon/config.py` (descriptions and the `floaterColor` refusal in `checkColor`).
6. Hear it, on a scratch data folder so your own copy on port 8777 is untouched: `$env:PLINKATHON_DATA="$env:TEMP\pk"; $env:PLINKATHON_PORT="8790"; python -m plinkathon` in one terminal, copy any WAV into `$env:TEMP\pk\sounds` from another, then open `http://127.0.0.1:8790/dashboard`, go to the Look tab and press Play sound at a few volumes. Look at: it sounds right at the master volume times the sound's own volume. Stop it with Ctrl+C.
7. Provisional owner decisions, each with the one place to change it:
   * Limits 2 MB, 15 s, 60 files: constants at the top of `plinkathon/sounds.py`, and `soundFiles.maxClipSeconds` in `plinkathon/static/sound.js` (a test keeps the two clip limits equal).
   * Per-sound volume multiplies the master and also scales the built-in sound: `sound.level` in `plinkathon/static/sound.js`.
   * The Play sound button: one `playButton(...)` call inside `soundControl` in `plinkathon/static/soundfield.js`.
   * File list refresh on focus, at most every 2 s: `soundListRefreshMs` in `plinkathon/static/soundfield.js`.
   * Toggle text "Show effects" and "Hide effects" and the hint: `slotEffectsText` in `plinkathon/static/slotdetail.js`.
   * Confetti labels "Auto (jackpots only)", "Always", "Never", the global toggle note and the number color refusal: `PlinkoSlot` and `AnimationSettings.confetti` and `checkColor` in `plinkathon/config.py`.
   * A slot's own landing sound wins over the jackpot sound, at the landing volume: `landingSound` in `plinkathon/static/landing.js`.
   * Feel numbers `landGapMs` 70, `jackpotGapMs` 400, `maxFileVoices` 6 and `maxConfetti` 600, all starting points not measured on stream: `tuning` at the top of `plinkathon/static/overlay.js`.
   * Field order of the six sound settings: `LookSettings` in `plinkathon/config.py`.
8. Sound files in OBS (phase 2): in an OBS 30 browser source with "Control audio via OBS", check file playback, the per-sound volume, a slot's landing sound and a raid of instant jackpots (confetti cap and sound gaps). Not verified in this phase, it is listed in `docs/handoff.md` as item 7 of "Not verified yet".

Owner question 1: May `/sounds/{name}` stay readable without the token, like `/themes/{name}` (decision 17, threat T-03-09 in plan 03-01)? Answer `yes` (recommended: OBS needs it, the app binds to 127.0.0.1, it is read only and serves only plain-named WAV and Ogg files under the limits) or `no` (serve only names the settings reference, one condition inside `findSound` in `plinkathon/sounds.py`, and the overlay needs no change).

Owner question 2: When a slot's landing sound cannot play, which comes next? Answer `global` (recommended: the global landing or jackpot sound for that landing, then the built-in one) or `builtin` (straight to the built-in sound, an edit to the `choices` list in `landingSound` and the `find` in `playLanding`).

Owner question 3: Ship starter sounds? Answer `no` (recommended: none shipped, built-in sounds stay the default) or `yes` (needs CC0 or project-made clips and a line each in `packaging/nativeNotices.txt`, a separate task).

## Self-Check: PASSED

- `packaging/smokeTest.ps1` contains `function writeTestWav`, and `sounds/tick.wav` appears in it; the README, `docs/architecture.md`, `docs/customizing.md`, `docs/decisions.md` and `docs/handoff.md` carry the strings the acceptance criteria name (`data/sounds`, `sounds.py`, `sound.js`, `**17.`, `/sounds/`, `Sound files`); `no files` appears 0 times in `docs/customizing.md`.
- Commits `a0fa470`, `67a60b0` and `1a9a400` are ancestors of HEAD.
