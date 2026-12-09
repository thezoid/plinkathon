---
phase: 04-bigger-moments
verified: 2026-12-09T00:00:00Z
status: human_needed
score: 4/4 must-haves verified
covered_files:
  - ".planning/phases/04-bigger-moments/04-01-PLAN.md"
  - ".planning/phases/04-bigger-moments/04-01-SUMMARY.md"
  - ".planning/phases/04-bigger-moments/04-02-PLAN.md"
  - ".planning/phases/04-bigger-moments/04-02-SUMMARY.md"
  - ".planning/phases/04-bigger-moments/04-03-PLAN.md"
  - ".planning/phases/04-bigger-moments/04-03-SUMMARY.md"
  - ".planning/phases/04-bigger-moments/04-04-PLAN.md"
  - ".planning/phases/04-bigger-moments/04-04-SUMMARY.md"
  - ".planning/phases/04-bigger-moments/04-05-PLAN.md"
  - ".planning/phases/04-bigger-moments/04-05-SUMMARY.md"
  - ".planning/phases/04-bigger-moments/04-06-PLAN.md"
  - ".planning/phases/04-bigger-moments/04-06-SUMMARY.md"
  - ".planning/phases/04-bigger-moments/04-07-PLAN.md"
  - ".planning/phases/04-bigger-moments/04-07-SUMMARY.md"
  - "packaging/smokeTest.ps1"
  - "plinkathon/app.py"
  - "plinkathon/config.py"
  - "plinkathon/engine.py"
  - "plinkathon/keyframes.py"
  - "plinkathon/moments.py"
  - "plinkathon/static/dashboard.js"
  - "plinkathon/static/keyframefield.js"
  - "plinkathon/static/moments.js"
  - "plinkathon/static/overlay.js"
  - "plinkathon/static/timeline.js"
covered_digest: "v4:sha256:abd961140eb5e02550530a6e42261dcbea4299121f4db61864e2522a953cd26b"
behavior_unverified: 0
overrides_applied: 0
human_verification:
  - test: "Open the overlay as an OBS 30 browser source (Chromium 103) on a PC with OBS installed. Send a sub event at or above the big threshold, then a small one, then turn ghost balls and jackpot zoom on and force a jackpot. Save custom entrance and exit keyframes from the example in docs/customizing.md."
    expected: "The big entrance, longer pause and incoming banner play for the big event only; the normal ones play for the small event; ghost balls roll with no name tag or sound; the jackpot zooms toward its slot and returns; the custom keyframes play and the board never stays invisible."
    why_human: "OBS is not installed on the test PC and Phase 2 owns real-OBS verification. Every browser check ran in headless Chromium 159, not Chromium 103."
  - test: "Run `python tests/checkIdle.py` logic (its measureWindow) against an OBS browser source, with ghost balls off and on at the default 8000 ms interval."
    expected: "Ghost balls off: renderer cost near zero (headless Chromium measured 0.04 to 0.08 ms/s and 0 frames in 20 s). Ghost balls on: a cost the owner accepts."
    why_human: "Success criterion 2 says idle cost is measured the same way as Phase 2, in OBS if it is installed. It is not, and Phase 2 has not run, so the record says headless Chromium. With ghost balls on at the 2000 ms floor the script measured 143.71 ms/s and 902 frames in 20 s in this run (a ball is almost always in the air at that setting; the 8000 ms default was not measured). Whether that is acceptable is the owner's call."
  - test: "Look at the screenshots the check scripts save (`python tests/checkMoments.py --shots <folder>`, `checkGhosts.py`, `checkZoom.py`, `checkMomentsDashboard.py`) and read the UAT list in 04-07-SUMMARY.md. Include the incoming banner with a 25 character name and a 4 digit count on the 360 px board, which 04-UI-REVIEW.md did not capture."
    expected: "Banner readable and smaller than a jackpot, ghost faint but still a ball, board stays inside its box mid-zoom with the banner unscaled, two timeline rows and the longest validator message wrap cleanly at 1280 and 560 px."
    why_human: "Look, feel and copy taste; no script judges them."
  - test: "Rebuild and smoke test the frozen exe: `packaging\\smokeTest.ps1 -Build` in Windows PowerShell 5.1 and in PowerShell 7."
    expected: "All checks pass, including checkMomentFiles (three new scripts served, bad keyframe refused with the plain message, example entrance accepted)."
    why_human: "The recorded exe smoke run (49 checks in both shells) was at commit 3a223ee. Review fixes and UI fixes to config, engine, keyframes, moments.js, overlay.js, keyframefield.js, dashboard.js and dashboard.css landed after it. The build was not rerun by the validation audit, the security audit or this verification (it builds an exe and writes into the repo's build folders). Every phase is required to end with the frozen-build smoke passing."
    resolved: "Rerun after verification at head a3210cf: smoke ok in Windows PowerShell 5.1 (-Build) and PowerShell 7."
  - test: "Answer the five one-word owner questions in 04-07-SUMMARY.md (ghost paths server or overlay, keep /api/keyframes/check, moment nested or flat, keep the auto-hide sentence in the ghost description, custom events never big)."
    expected: "Each answer matches the recommended default, or the affected tests and docs are changed."
    why_human: "Product decisions; the build behaves as the recommended answers."
---

# Phase 4: Bigger moments Verification Report

**Phase Goal:** Large events get bigger moments and the board stays alive while idle, with the server still deciding timing and results
**Verified:** 2026-12-09
**Status:** human_needed
**Re-verification:** No, initial verification

## Goal Achievement

### Observable Truths

| # | Truth | Status | Evidence |
|---|-------|--------|----------|
| 1 | A size threshold sends events at or above it to the alternate entrance, a longer pause and an incoming banner; smaller events keep the normal ones; no ball launches before the longer entrance finishes | VERIFIED | `moments.py:14` `isBigUnit` (threshold 0 is off, custom events never big). `engine.py:179-189` marks one big ball per unit and persists `big` in the queue. `engine.py:225-245` `updatePresence` picks the `big` sequence only when the head of the queue is big, sets the entrance time from `entranceTotalMs("big")` and starts a hold to `presenceUntil`. `launchReady` returns unless presence is `shown` and breaks while `now < releaseAt`. `announceMoments` sends the `moment` message once per hold. `tests/test_moments.py` passes under a fake clock (state at `presenceUntil - 1` and `+ 0`, holds behind a normal ball, zero spacing, restart replay). `checkMoments.py`: 34 ok (big entrance, banner before the ball, name stays text). |
| 2 | With ghost balls on, a ball rolls at the chosen interval while the widget is shown and idle, with no name tag, sound or output; results, outputs and auto-hide unchanged; idle cost near zero | VERIFIED (behavior); idle cost measured in headless Chromium, not OBS (see human items 1 and 2) | `moments.py:50-57` `ghostDue` requires shown, empty queue and nothing in flight, `ghostEveryMs` (floor 2000) since the last landing, and a landing before the widget would hide. `engine.py` `maybeGhost` only calls `broadcast` and sets `lastGhostLandsMs`; no `dispatch`, `notifyObs`, `writeLog` or activity change. The `attract` message carries `type`, `path`, `slotIndex`, `slotCount`, `durationMs` only. `test_moments.py` ghost tests (spies on dispatch, notifyObs, writeLog; same exit and launch ticks with ghosts on and off) pass; `checkGhosts.py`: 16 ok. `checkIdle.py` (run here, 5 ok): ghosts off gives -1.03 ms/s renderer, 0.04 ms/s page tasks and 0 frames in 20 s; ghosts on at 2 s gives 143.71 ms/s and 902 frames, an expected cost for a ball nearly always in the air at that setting. |
| 3 | With jackpot zoom on, a jackpot briefly zooms toward the winning slot and returns; with reduced motion on there is no zoom | VERIFIED | `overlay.js` `zoomTo` animates the canvas inside `.boardView` toward the slot's x, never restarts a running zoom; `celebrate` gates on `a.jackpotZoom && motionOk()` and a 400 ms gap. `checkZoom.py`: 38 ok (returns to scale 1, no zoom with Reduce motion or toggle off, one zoom per flood, edge slots stay inside the board). |
| 4 | A streamer can paste custom entrance or exit keyframes, preview them, and gets a plain message for invalid ones; a hand-edited or imported settings file with bad keyframes cannot leave the board invisible because it falls back and still appears | VERIFIED | `keyframes.py` validator (allowlist, `url(`/`var(`/`image-set` and escapes refused, size and frame caps, NaN refused, last frame must reach opacity 1). `POST /api/keyframes/check` behind `requireAuth`. Same validator on every load path: I ran `SettingsStore.load` on scratch files with a `backgroundImage: url(...)` frame, non-JSON exit text, Custom with no text, big Custom with no text, and an entrance ending at opacity 0. Each loaded, each bad text was cleared with a console line, and each effect became `fade` (big effect becomes `fade` too). Import fills the draft and save goes through `PUT /api/settings` (422 with the message). Overlay `readCustom`/`playCustom` fall back to a fade and settle on any throw. `test_keyframes.py` passes; `checkMomentsDashboard.py`: 27 ok (check line, stale and failed checks, preview gate, blank text, Discard reseed); `checkMoments.py` includes not-JSON, `url(` and escaped `url(` frames with an empty foreign-request recorder. |

**Score:** 4/4 truths verified (0 present, behavior-unverified). Status is `human_needed` because the OBS, owner-taste and frozen-exe items below cannot be closed by a tool here.

### Deferred Items

None. No later phase covers any of these items.

### Required Artifacts

| Artifact | Expected | Status | Details |
|----------|----------|--------|---------|
| `plinkathon/keyframes.py` | One keyframe validator | VERIFIED | `verify.artifacts` 04-01 passed 3/3; 291 lines, wired from `config.py` and `app.py` |
| `plinkathon/moments.py` | Pure big-moment and ghost helpers | VERIFIED | 57 lines, imported by `engine.py` |
| `plinkathon/static/moments.js` | Overlay keyframe guard and banner text | VERIFIED | Script tag in `overlay.html` before `overlay.js` |
| `plinkathon/static/keyframefield.js`, `timeline.js` | Dashboard check line, preview gate, timeline | VERIFIED | Wired from `dashboard.js` |
| `tests/test_keyframes.py`, `test_moments.py`, `checkMoments.py`, `checkGhosts.py`, `checkIdle.py`, `checkMomentsDashboard.py`, `checkZoom.py` | Automated coverage | VERIFIED | All run here and pass |
| `docs/decisions.md`, `docs/handoff.md` | Phase docs | VERIFIED | `verify.artifacts` 04-07 passed 2/2 |

All seven plans: `verify.artifacts` all_passed true, `verify.key-links` all_verified true.

### Key Link Verification

| From | To | Via | Status | Details |
|------|----|-----|--------|---------|
| `config.py` | `keyframes.py` | field validator calls `problem` | WIRED | Pattern found; load path uses `fromDisk` context |
| `app.py` | `keyframes.py` | `POST /api/keyframes/check` | WIRED | Behind `requireAuth` |
| `engine.py` | `moments.py` | `isBigUnit`, `nextQueued`, `momentMessage`, `ghostDue`, `attractMessage` | WIRED | `firstBigDrop` named in plan 02 was removed in review fix WR-02 as dead code; the head-of-queue rule replaced it |
| `overlay.js` | `moments.js` | sequence, custom keyframes, banner | WIRED | Classic script tag before `overlay.js` |
| `overlay.js` | `overlay.html` / `config.py` | zoom on `.boardView`, `jackpotZoom` and `motionOk()` | WIRED | Pattern found |
| `dashboard.js` | `keyframefield.js` | check line, `keyframePreviewText`, `seedKeyframeChecks` | WIRED | Includes Discard reseed (711496a) |
| `smokeTest.ps1` | `/api/keyframes/check` | `postJson` in `checkMomentFiles` | WIRED | Code present; exe build not rerun (human item 4) |

### Data-Flow Trace (Level 4)

| Artifact | Data Variable | Source | Produces Real Data | Status |
|----------|---------------|--------|--------------------|--------|
| Incoming banner | viewer name, count | `moment` message built from the queued drop (`unitCount`) | Yes | FLOWING |
| Ghost ball | path, slot | `attractMessage` using slot weights and the system rng | Yes, server-rolled | FLOWING |
| Custom keyframes | text | settings, then `customKeyframes()` in the overlay | Yes | FLOWING |
| Check line | `ok` and message | `POST /api/keyframes/check` | Yes | FLOWING |

### Behavioral Spot-Checks

| Behavior | Command | Result | Status |
|----------|---------|--------|--------|
| Full server suite | `.venv/Scripts/python.exe -m pytest -q -p no:cacheprovider` | 356 passed, 2 skipped | PASS (the task brief's 199 baseline is stale; the validation audit and review reach the same 356) |
| Bad on-disk keyframes fall back | `SettingsStore(path).settings` on five scratch files | All load; bad text cleared; effects become fade | PASS |

### Browser checks (every `tests/check*.py`, system Python, headless Chromium 159, scratch server and free port each, screenshots in a scratch folder)

| Script | Result |
|--------|--------|
| `checkMoments.py` | 34 ok, exit 0 |
| `checkMomentsDashboard.py` | 27 ok, exit 0 (runs `checkMomentsKeyframes.py` and `checkMomentsPage.py` helpers) |
| `checkGhosts.py` | 16 ok, exit 0 |
| `checkIdle.py` | 5 ok, exit 0 (measured in headless Chromium 159, not OBS) |
| `checkZoom.py` | 38 ok, exit 0 |
| `checkSounds.py`, `checkSoundsDashboard.py`, `checkSlotEffects.py`, `checkSlotTable.py`, `checkExport.py` (earlier phases, rerun on the new render loop) | all passed, exit 0 |
| `checkHarness.py`, `checkMomentsKeyframes.py`, `checkMomentsPage.py` | shared modules with no entry point; import cleanly, exit 0 |

### Probe Execution

SKIPPED: no `scripts/*/tests/probe-*.sh` and no probe declared in the plans.

### Requirements Coverage

| Requirement | Source Plan | Description | Status | Evidence |
|-------------|-------------|-------------|--------|----------|
| MOM-01 | 04-02, 04-03, 04-05, 04-07 | Threshold, alternate entrance, pause, banner | SATISFIED (headless Chromium; OBS pending) | Truth 1 |
| MOM-02 | 04-04, 04-07 | Ghost balls, no effect on results, outputs, hiding | SATISFIED (headless Chromium; OBS pending) | Truth 2 |
| MOM-03 | 04-06, 04-07 | Jackpot zoom, respects reduced motion | SATISFIED | Truth 3 |
| MOM-04 | 04-01, 04-03, 04-05, 04-07 | Paste, preview, clear message for invalid keyframes | SATISFIED | Truth 4 |

No orphaned requirements: REQUIREMENTS.md maps MOM-01 to MOM-04 to Phase 4 and every ID appears in a plan.

### Quality gates read

| Report | Result |
|--------|--------|
| `04-REVIEW.md` (iteration 3: 0 critical, 1 warning, 2 info) | All three fixed after the report: `aaad559` (blank keyframe text), `711496a` (Discard reseed), `2182aa3` (handoff). Their regressions are inside the 27 passing dashboard checks. `04-REVIEW-FIX.md` covers iteration 1 and its commit list. |
| `04-SECURITY.md` | `status: verified`, `threats_open: 0`, 34 of 34 closed, no unregistered surface. T-04-26 (frozen exe) rests on the code in `smokeTest.ps1`, not a rerun. |
| `04-VALIDATION.md` | `nyquist_compliant: true`, 0 gaps, 356 passed. |
| `04-UI-REVIEW.md` | 20/24, four warnings. The first three were fixed in `643fbc1`, `94346ad` and `8b246e1`. The fourth (long banner name on the 360 px board) was never captured; it is in human item 3. |

### Anti-Patterns Found

None blocking. Scans over the changed code found no `TBD`, `FIXME` or `XXX` debt markers, no em dash in code, docs or planning files for the phase, and no home path or user name in `plinkathon`, `docs`, `README.md` or the phase folder. The "brand" hits in `dashboard.css` and `dashboard.html` are a CSS class for the wordmark.

### Observations (not gaps)

* `incomingText` has no length cap (`config.py:481`); it is shown with `textContent` and set only through authenticated writes, so the exposure is cosmetic (also in the security report).
* With auto-hide off the widget is always shown, so a big event gets the longer pause and banner but no alternate entrance. This is the documented "already shown" behavior.
* The ghost-on cost is high at the 2000 ms floor (143.71 ms/s here). Ghosts are off by default and the Ghost balls description does not warn of the cost; the handoff logs it as a follow-up.

### Human Verification Required

See the `human_verification` list in the frontmatter. In short: OBS 30 playback of all four features (item 1), the OBS idle-cost measurement for criterion 2 (item 2), the visual and copy checks including the uncaptured long-name banner (item 3), a frozen-exe rebuild and smoke at the current head (item 4), and the five one-word owner questions (item 5).

### Gaps Summary

No gaps. Every roadmap success criterion is backed by passing tests that were run in this verification, and the code paths were read against them. The phase stays `human_needed` because OBS is not installed (Phase 2 owns it), the frozen-exe smoke predates the review and UI fixes, and several looks and decisions belong to the owner.

_Verified: 2026-12-09_
_Verifier: gsd-verifier_
