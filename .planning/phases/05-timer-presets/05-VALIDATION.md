---
phase: "05"
slug: timer-presets
status: validated
nyquist_compliant: true
wave_0_complete: true
created: "2026-12-09"
---

# Phase 5: Timer presets, validation

Audit of the finished phase (State B: rebuilt from the plans and summaries). Every requirement and success criterion maps to an automated check that was run in this audit. One real gap was found (README check lines were not tied to the preset data) and filled with one parametrized test.

## Test Infrastructure

| Property | Value |
|----------|-------|
| Framework | pytest (server, contract tests against recorded requests in `tests/fixtures/presets/`) and scripted Playwright in headless Chromium (dashboard) |
| Config file | `pyproject.toml`; browser scripts are `tests/check*.py`, not collected by pytest |
| Quick run command | `.venv/Scripts/python.exe -m pytest -q -p no:cacheprovider tests/test_presets.py tests/test_delivery.py` |
| Full suite command | `.venv/Scripts/python.exe -m pytest -q -p no:cacheprovider` |
| Browser command | `python tests/<script>.py --shots <folder>` with the system Python that has Playwright |
| Estimated runtime | pytest about 22 s; each browser script under about 1 minute |

Browser scripts start their own server on a scratch data folder and a free port and stop it by handle. They save every output URL to a closed local port, so nothing reaches a real timer.

## Sampling Rate

- After every task commit: quick run command.
- After every plan wave: full suite command plus the browser script for that wave.
- Before verify-work: full suite green, `checkPresets.py` and `checkResend.py` passing.

## Per-Task Verification Map

| Task ID | Requirement | Behavior | Test type | Automated command | Status |
|---------|-------------|----------|-----------|-------------------|--------|
| 05-01 | TMR-01 | Subathon Manager request equals the recorded v2.0.5 shape: amount 1, numeric seconds, GUID id, same GUID on resend, new GUID per drop | contract, API | `pytest tests/test_presets.py -k "ecorded or Guid or SecondsIsANumber or Resend"` | green |
| 05-01 | TMR-02 | Mix It Up request equals its recorded shape; quotes in a name keep the body parseable | contract, API | `pytest tests/test_presets.py -k "ecorded or MixItUp"` | green |
| 05-01 | TMR-03 | Stagetimer request equals its recorded shape; sends nothing about the viewer; export drops the key | contract, API | `pytest tests/test_presets.py -k "ecorded or Stagetimer"` | green |
| 05-02 | TMR-01..03 | Results of 0 seconds are skipped when the switch is on (timer presets default on), sent when off; skipped is a record, not a failure; no retry after a read timeout unless Safe to resend | unit, API | `pytest tests/test_delivery.py` | green |
| 05-03 | TMR-01..03 | Add output select is built from the schema's presets; the note shows product, version, date and how; toast after adding; preset text never becomes markup | browser | `python tests/checkPresets.py` (26 ok) | green |
| 05-04 | TMR-04 | Resend failed asks first (confirm dialog) when a failed output is not Safe to resend and the try may have applied; the warning survives a later refused resend | unit, browser | `pytest tests/test_delivery.py -k "Resend or MayHaveApplied"`; `python tests/checkResend.py` (23 ok) | green |
| 05-05 | TMR-01..04 | README recipe and check line per preset match the preset's check data; frozen exe serves the presets | unit, build smoke | `pytest tests/test_presets.py -k Readme`; `packaging/smokeTest.ps1` | green (exe build not rerun in this audit) |

## Success Criteria Coverage

| Criterion | Covered by | Result |
|-----------|-----------|--------|
| 1. Subathon Manager preset sends exact seconds, amount 1, numeric seconds, fresh id per result, contract-tested against the recorded v2.0.5 shape | `testPresetBuildsItsRecordedRequest`, `testPresetSendsItsRecordedRequestThroughTheApp`, `testSubathonManagerSecondsIsANumberAndIdIsAGuid`, `testDropGuidIsStablePerDropAndDiffersBetweenDrops` | green |
| 2. Mix It Up and Stagetimer presets, each with an exact-shape contract test | same parametrized contract tests over `timerKeys`, plus `testMixItUpBodyKeepsQuotesInANameParseable`, `testStagetimerSendsNothingAboutTheViewer` | green |
| 3. README entry and dashboard note state product version, date and replayed or documentation only; no preset for a timer with no documented API | `testTimerPresetsCarryCheckInfoThatMatchesTheirFixture`, `testOnlyTimerPresetsCarryCheckInfoAndHelp`, new `testReadmeEntryStatesTheSameVersionDateAndNoReplayAsThePreset` (gap filled), `checkPresets.py` for the dashboard note; the "no documented API" rule is the README "Other timers" section and the fixed list in `testPresetOrderAndLabels` (no vendor outside the three) | green |
| 4. Warn and confirm before a resend that could add time twice | `testMayHaveAppliedStaysTrueWhenALaterTryIsRefused`, `testRefusedResendKeepsTheWarningFromAnEarlierTryThatMayHaveApplied`, `checkResend.py` | green |

## Gaps Found and Filled

| Gap | Requirement | Fill |
|-----|-------------|------|
| README check lines (version, date, "not replayed") were not compared with the preset's check data, so docs could drift from the dashboard note | SC 3 | `tests/test_presets.py::testReadmeEntryStatesTheSameVersionDateAndNoReplayAsThePreset` (3 cases), passing |

## Wave 0 Requirements

Existing infrastructure covers all phase requirements. No stubs were needed.

## Manual-Only Verifications

| Behavior | Requirement | Why manual | Test instructions |
|----------|-------------|------------|-------------------|
| Each preset against the real product (Subathon Manager, Mix It Up, Stagetimer) | TMR-01..03 | Products are not installed here and Stagetimer needs a paid plan; every check line says documentation only | Owner UAT list in `05-05-SUMMARY.md` |
| Look and copy of the preset note, toast and resend dialog | TMR-03, TMR-04 | Visual taste; scripts save screenshots but do not judge them | Owner UAT list in `05-05-SUMMARY.md` |

## Audit Results (2026-12-09)

| Check | Result |
|-------|--------|
| `pytest -q -p no:cacheprovider` | 423 passed, 2 skipped (was 420 passed before the new test) |
| `checkPresets.py` | 26 ok, all passed |
| `checkResend.py` | 23 ok, all passed |

Gaps found: 1. Filled: 1. Escalated: 0.

## Validation Sign-Off

- [x] All requirements and success criteria have an automated check that was run
- [x] No three consecutive tasks without an automated check
- [x] Wave 0 not needed
- [x] No watch-mode flags
- [x] `nyquist_compliant: true` set

**Approval:** approved 2026-12-09

_Auditor: gsd-nyquist-auditor_
