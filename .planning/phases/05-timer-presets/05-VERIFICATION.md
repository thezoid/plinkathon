---
phase: 05-timer-presets
verified: 2026-12-09T00:00:00Z
status: human_needed
score: 4/4 must-haves verified
covered_files:
  - .planning/phases/05-timer-presets/05-01-PLAN.md
  - .planning/phases/05-timer-presets/05-01-SUMMARY.md
  - .planning/phases/05-timer-presets/05-02-PLAN.md
  - .planning/phases/05-timer-presets/05-02-SUMMARY.md
  - .planning/phases/05-timer-presets/05-03-PLAN.md
  - .planning/phases/05-timer-presets/05-03-SUMMARY.md
  - .planning/phases/05-timer-presets/05-04-PLAN.md
  - .planning/phases/05-timer-presets/05-04-SUMMARY.md
  - .planning/phases/05-timer-presets/05-05-PLAN.md
  - .planning/phases/05-timer-presets/05-05-SUMMARY.md
  - README.md
  - docs/decisions.md
  - packaging/smokeTest.ps1
  - plinkathon/config.py
  - plinkathon/engine.py
  - plinkathon/events.py
  - plinkathon/outputs.py
  - plinkathon/presets.py
  - plinkathon/static/dashboard.css
  - plinkathon/static/dashboard.html
  - plinkathon/static/dashboard.js
  - plinkathon/static/presets.js
  - plinkathon/static/resend.js
  - plinkathon/templates.py
  - tests/checkPresets.py
  - tests/checkResend.py
  - tests/fixtures/presets/mixItUp.json
  - tests/fixtures/presets/stagetimer.json
  - tests/fixtures/presets/subathonManager.json
  - tests/test_delivery.py
  - tests/test_presets.py
covered_digest: "v4:sha256:f087e0ee55f80594dfd4a5aedfaf6477763c140d3a1ce2d522afdbe127d300fe"
behavior_unverified: 0
overrides_applied: 0
human_verification:
  - test: "Replay the Subathon Manager preset against a running Subathon Manager on the stream PC (Send test, then Resend a result)"
    expected: "The timer gains the sample seconds once per Send test; a resend shows whether the time is added a second time, which decides whether Safe to resend can ever be turned on for this preset"
    why_human: "The product is not installed here; every check line says documentation and source, never replayed"
  - test: "Replay the Mix It Up preset against a running Mix It Up with the Developer API on and a command that adds $arg1text seconds"
    expected: "Send test adds the sample seconds once; the command id pasted over PASTE_COMMAND_ID is accepted"
    why_human: "Product not installed here; the preset is documentation only"
  - test: "Look at the Send results tab: preset note under Add output at 1280 and 560 px, the add toast, the resend dialog with long names, the skipped badge beside a failed badge"
    expected: "Layout reads cleanly, nothing clipped, copy reads plain and sentence case"
    why_human: "Visual taste and copy tone; scripts check overflow and text but do not judge looks"
  - test: "Answer owner questions OQ-1 to OQ-5 in 05-05-SUMMARY.md and decision 20 (keep Stagetimer, keep Subathon Manager, wide or narrow timeout rule, skipZero on for Subathon Manager, Mix It Up IgnoreRequirements)"
    expected: "One word each; decision 20 stops being provisional"
    why_human: "Vendor, licensing and product-judgment decisions are Tier 3 for the owner"
  - test: "OBS 30 browser source: load /overlay and confirm a ball still drops and the widget still shows after this phase's dashboard and delivery changes"
    expected: "Overlay behaves as before (no overlay.* file changed in this phase)"
    why_human: "OBS is not installed on this PC; tracked with phase 2's OBS playback and idle-cost checks"
---

# Phase 5: Timer presets Verification Report

**Phase Goal:** A streamer can point the board at their subathon timer from a preset instead of hand-writing requests, and is warned before a resend could add time twice
**Verified:** 2026-12-09
**Status:** human_needed
**Re-verification:** No, initial verification
**Head commit:** b3d4442 on gsd/phase-05-timer-presets (tree clean before and after every run)

## Goal Achievement

### Observable Truths

| # | Truth | Status | Evidence |
|---|-------|--------|----------|
| 1 | Subathon Manager preset sends amount 1, a numeric seconds value, a fresh id per result, asserted by a contract test against a recorded v2.0.5 request shape | VERIFIED | `plinkathon/presets.py:24` body `{"type":"ExternalSub","amount":1,"seconds":{resultSeconds},...,"id":"{dropGuid}"}`; `templates.py:92` `dropGuid` is uuid5 of `dropId`. `tests/fixtures/presets/subathonManager.json` (v2.0.5, documentation and source). `test_presets.py` `testPresetBuildsItsRecordedRequest[subathonManager]`, `testPresetSendsItsRecordedRequestThroughTheApp`, `testSubathonManagerSecondsIsANumberAndIdIsAGuid` (`type(seconds) is int`, `amount == 1`), `testDropGuidIsStablePerDropAndDiffersBetweenDrops`, `testResendCarriesTheSameGuidAndTwoTestsCarryTwo`. All pass in the full run. |
| 2 | Mix It Up and Stagetimer presets each have an exact request-shape contract test | VERIFIED | `presets.py:57-94`; fixtures `mixItUp.json`, `stagetimer.json`; same parametrized contract tests over `timerKeys`, plus `testMixItUpBodyKeepsQuotesInANameParseable`, `testStagetimerSendsNothingAboutTheViewer`, `testStagetimerExportKeepsTheHeaderNameAndDropsTheKey`. Pass. |
| 3 | Each preset's README entry and dashboard note state product version, date and replayed vs documentation only; no preset for a timer with no documented API | VERIFIED | Each timer preset carries `check` (version, how, checkedOn, sourceUrl) tied to its fixture by `testTimerPresetsCarryCheckInfoThatMatchesTheirFixture`. README entries (`README.md` Timer presets, lines ~98-131) state version, 2026-12-09 and "Not yet replayed" or "Not replayed", pinned by `testReadmeEntryStatesTheSameVersionDateAndNoReplayAsThePreset`. Dashboard note rendered from the same record, checked by `checkPresets.py` (30 ok). README "Other timers" section lists none without a documented API; `testPresetOrderAndLabels` fixes the preset list. Wording for Subathon Manager is "documentation and source", which is still a not-replayed statement. |
| 4 | Before resending to a target where a resend could add time twice, the dashboard says so and asks the streamer to confirm | VERIFIED | `static/resend.js` `resendTargets` cautions every failed saved target with Safe to resend off; `dashboard.js:275-276` calls `confirmAction(... "Resend result", "Don't resend")` and returns without a request unless confirmed; `dashboard.js:154` clears `returnValue` so Escape never confirms. Server side `outputs.py:114-121` does not auto-retry after a timeout, reset or dropped connection unless `resendSafe`. Behavioral evidence: `checkResend.py` (25 ok: dialog content, Escape after an earlier confirm sends nothing, stale returnValue, unsaved Safe to resend edit still warns, refused connection warns, Safe to resend skips the dialog) and `test_delivery.py` (no retry after read, write, reset, protocol errors; skip, sticky `mayHaveApplied`). |

**Score:** 4/4 truths verified (0 present but behavior-unverified)

The state-transition and cleanup truths (Escape and stale dialog value, no retry after timeout, skipped records kept across restart) each have a passing test that exercises the transition, so none is left PRESENT_BEHAVIOR_UNVERIFIED.

### Required Artifacts

| Artifact | Expected | Status | Details |
|----------|----------|--------|---------|
| `plinkathon/presets.py` | Presets as data with check records | VERIFIED | Substantive, wired into `config.py` (`presets=outputPresets` on `targets`) |
| `plinkathon/templates.py` | `dropGuid` variable | VERIFIED | uuid5 with fixed namespace, listed in `/api/templates/variables` |
| `plinkathon/outputs.py` | `skipZero`, `resendSafe` handling, skipped record, never raises | VERIFIED | `deliver` builds the request inside its guard |
| `plinkathon/static/presets.js`, `resend.js` | Note, toast, resend rule and copy | VERIFIED | Loaded by `dashboard.html:141-142`, used by `dashboard.js` |
| `tests/fixtures/presets/*.json` | Recorded request shapes | VERIFIED | Three fixtures, loaded by key |
| `packaging/smokeTest.ps1` | Frozen exe serves presets | VERIFIED | `checkPresetFiles` passed in both runs |
| `README.md`, `docs/decisions.md` (item 20) | Honest check lines, decision record | VERIFIED | Present, tied to preset data by tests |

`verify.artifacts` and `verify.key-links` returned all_passed and all_verified for plans 05-01 to 05-05.

### Key Link Verification

| From | To | Via | Status |
|------|----|-----|--------|
| `config.py` | `presets.py` | `targets` hint carries the presets | WIRED |
| `templates.py` | `engine.py` | `dropGuid` reaches `deliver` | WIRED |
| `engine.py` | `outputs.py` | `skipped` in `/ws` delivery broadcast and `loadLog` | WIRED |
| `dashboard.js` | `resend.js` | `resendTargets`, `resendTitle`, `resendText`, `confirmAction` | WIRED |
| `dashboard.js` | `config.py` schema | Add output select built from `prop.presets` | WIRED |
| `smokeTest.ps1` | `app.py` schema | `checkPresetFiles` reads presets from the exe | WIRED |

### Data-Flow Trace (Level 4)

| Artifact | Data | Source | Real data | Status |
|----------|------|--------|-----------|--------|
| Add output select and note | `presets` | `GET /api/settings/schema` from `presets.py` | Yes | FLOWING |
| Resend dialog | saved targets and delivery records | `ui.saved.outputs.targets`, `entry.deliveries` from the results log | Yes | FLOWING |
| Skipped badge | `record.skipped` | `skippedRecord()` via `engine.sendTo`, restored by `loadLog` | Yes | FLOWING |

### Behavioral Spot-Checks and Test Runs

| Check | Command | Result | Status |
|-------|---------|--------|--------|
| Full suite | `.venv/Scripts/python.exe -m pytest -q -p no:cacheprovider` | 423 passed, 2 skipped | PASS |
| Browser checks | `python tests/<name>.py` for every `tests/check*.py` (checkExport, Ghosts, Idle, Moments, MomentsDashboard, MomentsKeyframes, MomentsPage, Presets, Resend, SlotEffects, SlotTable, Sounds, SoundsDashboard, Zoom) | All exit 0, zero FAIL lines; checkPresets 30 ok, checkResend 25 ok (Harness, ResendKit and ResendCopy are helpers run through checkResend) | PASS |
| Frozen exe, Windows PowerShell 5.1.26100.9818 | `powershell -NoProfile -File packaging/smokeTest.ps1 -Build` at b3d4442, clean tree | 54 ok, 0 FAIL, `smoke ok: plinkathon-v0.2.0-windows.zip, commit b3d4442` | PASS |
| Frozen exe, PowerShell 7.6.10 | `pwsh -NoProfile -File packaging/smokeTest.ps1` at b3d4442, clean tree | 54 ok, 0 FAIL, `smoke ok: plinkathon-v0.2.0-windows.zip, commit b3d4442` | PASS |

All processes used scratch data folders and free ports. The owner's copy on port 8777, its folder, the repo's data folder, the real local app data folder and OBS were not touched. The tree was clean after every run.

### Probe Execution

SKIPPED: the phase declares no `probe-*.sh` probes.

### Requirements Coverage

| Requirement | Source Plan | Description | Status | Evidence |
|-------------|-------------|-------------|--------|----------|
| TMR-01 | 05-01, 05-02, 05-03, 05-05 | Subathon Manager output from a preset that applies the exact seconds | SATISFIED | Truth 1 |
| TMR-02 | 05-01 to 05-05 | Mix It Up output from a preset | SATISFIED | Truth 2 |
| TMR-03 | 05-01 to 05-05 | Stagetimer output from a preset | SATISFIED | Truths 2 and 3 |
| TMR-04 | 05-02, 05-04 | Warned before resending where a resend could add the time twice | SATISFIED | Truth 4 |

No orphaned requirements: REQUIREMENTS.md maps TMR-01 to TMR-04 to Phase 5 and all four are claimed by plans.

### Anti-Patterns Found

| File | Line | Pattern | Severity | Impact |
|------|------|---------|----------|--------|
| none | | No TBD, FIXME, XXX, TODO or HACK in the 30 files changed since the phase 4 base outside `.planning`; no em dash anywhere outside LICENSE and fonts; no AI attribution or co-author line in the 48 phase commits; no personal paths in committed phase files | none | none |

### Prior Review and Audit Inputs

| Document | State | Notes |
|----------|-------|-------|
| `05-REVIEW.md` | iteration 3: 0 critical, 2 warnings, 1 info | All three fixed per `05-REVIEW-FIX.md` (8696b40, 3138196, 3a14d03, 0bdfa30); the surrogate-name path is covered by `testANameThatCannotBeEncodedIsARecordNotAnException` and `testViewerNameWithALoneSurrogateIsCleanedAtIntake`, both in the passing suite. There was no fourth review pass over the later UI-fix commits (a36e684, 3224210, 9d9b44b, 03faff7); those are covered by the green browser checks. |
| `05-SECURITY.md` | verified, 27 of 27 threats closed, 0 open | Includes T-05-15 (Escape as stale confirm), T-05-19 (frozen exe), both re-confirmed here by `checkResend.py` and the smoke runs. Its note that the exe smoke run was not repeated is now closed by the runs above. |
| `05-VALIDATION.md` | validated, nyquist_compliant | Counts match this run (423 passed, 2 skipped). |
| `05-UI-REVIEW.md` | 19/24, no blocker | Three warnings fixed by a36e684, 3224210, 9d9b44b and a Mix It Up link fix 03faff7; the smaller `retries` and `skipZero` copy items were kept as the spec words them. |

### Human Verification Required

1. **Subathon Manager replay.** Add the preset, set a base time above 0, press Send test, then Resend a result. Expected: time added once per test; the resend result decides whether Safe to resend may be turned on. Why human: product not installed, preset is documented only.
2. **Mix It Up replay.** Turn on the Developer API, make a command adding `$arg1text` seconds, paste its id, press Send test. Expected: the timer gains the sample seconds once. Why human: product not installed.
3. **Looks and copy.** Open the Send results tab at 1280 and 560 px and read the preset note, toast, resend dialog and skipped badge. Expected: clean layout, plain sentence-case copy. Why human: visual taste and tone.
4. **Owner questions OQ-1 to OQ-5** (Stagetimer cloud vendor, Subathon Manager AGPL, wide or narrow timeout rule, skipZero on, Mix It Up IgnoreRequirements). Why human: vendor, licensing and product judgment.
5. **OBS.** OBS is not installed here. Confirm in an OBS 30 browser source that the overlay still drops a ball. No `overlay.*` file changed in this phase, so the risk is low; track it with phase 2's OBS checks.

### Gaps Summary

No gaps. All four roadmap success criteria and all four requirements are met in the code and backed by passing automated checks run in this verification. The status is human_needed only because real-product replays, the owner's looks-and-copy pass, five owner decisions and OBS cannot be done by a tool on this PC.

Informational, not blocking: `mayHaveApplied` is still written by the server and kept across restarts, but since a36e684 the dashboard no longer reads it, so it has no consumer (the fix report notes a later cleanup could remove it). Decision 20 and the README describe this accurately.

_Verified: 2026-12-09_
_Verifier: gsd-verifier_
