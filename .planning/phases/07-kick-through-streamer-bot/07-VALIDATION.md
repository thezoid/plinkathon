---
phase: "07"
slug: "kick-through-streamer-bot"
status: validated
nyquist_compliant: true
wave_0_complete: true
created: "2026-12-20"
---

# Phase 07: Validation Strategy

> Per-phase validation contract for feedback sampling during execution.

## Test Infrastructure

| Property | Value |
|----------|-------|
| **Framework** | pytest 9.2 in the main checkout's venv |
| **Config file** | `tests/conftest.py` |
| **Quick run command** | `E:/repos/plinkathon/.venv/Scripts/python.exe -m pytest -q -p no:cacheprovider tests/test_kick.py tests/test_core.py tests/test_ledger.py` |
| **Full suite command** | `E:/repos/plinkathon/.venv/Scripts/python.exe -m pytest -q -p no:cacheprovider` |
| **Estimated runtime** | 10 s quick, about 60 s full |

## Sampling Rate

- **After every task commit:** the quick command
- **After every plan wave:** the full suite
- **Before phase verification:** full suite green, frozen exe smoke test in PowerShell 5.1 and 7
- **Max feedback latency:** 60 seconds

## Per-Requirement Verification Map

Every task of 07-01 and 07-02 has at least one automated command.

| Requirement | Secure Behavior | Test Type | Automated Command | File Exists | Status |
|-------------|-----------------|-----------|-------------------|-------------|--------|
| KICK-01 | Viewer names are escaped by the sender; the shipped C# holds no token | unit and API | `pytest -q tests/test_kick.py` | yes | green |
| KICK-02 | N/A | unit | `pytest -q tests/test_kick.py` | yes | green |
| KICK-03 | Kick events cannot spend another source's gift budget | unit | `pytest -q tests/test_kick.py tests/test_ledger.py tests/test_core.py` | yes | green |

## Wave 0 Requirements

- [x] `tests/test_kick.py`, written with the behaviour it covers
- [x] `examples/streamerbotKick.cs`, the source the README test compares against

## Manual-Only Verifications

| Behavior | Requirement | Why Manual | Test Instructions |
|----------|-------------|------------|-------------------|
| The C# action compiles and posts from a real Streamer.bot | KICK-01 | needs the desktop app | build the action from the README, use a Kick trigger's test option, read the Streamer.bot log and the Plinkathon feed |
| Which triggers a real Kick gift fires, and in what order | KICK-03 | needs a live Kick channel | send a gift of 3, read the action history |
| A real import string | KICK-01 | only a real export proves the trigger numbers | export the working action and hand over the string |

## Validation Sign-Off

- [x] All tasks have an automated verify or a Wave 0 dependency
- [x] No 3 consecutive tasks without automated verify
- [x] No watch-mode flags
- [x] `nyquist_compliant: true` set in frontmatter

**Approval:** validated 2026-12-20

## Audit Results (2026-12-20, at 207b56f)

| Requirement | Tests | Result |
|-------------|-------|--------|
| KICK-01 | `testRecipeShapedKickEventsDropWithTheKickBase`, `testKickActionSendsWhatTheIntakeReads`, `testReadmeKickRecipeNamesRealThings`, and the C# compile check against stand-in classes | green; the action inside Streamer.bot is manual |
| KICK-02 | `testKickBaseTimesCountAndHappyHour`, `testKickWithATierUsesTierRules`, `testBlankTierCountsAsNotSent`, `testOtherSourcesWithoutATierStayTierOne`, `testRestartKeepsTheKickBaseDecidedAtQueueTime`, `testOldSettingsAndTheSchemaOfferTheKickBase` | green |
| KICK-03 | `testMassGiftWithRecipientsInAnyOrderCountsOnce`, `testSinglesBeyondTheMassGiftStillCount`, `testTwoMassGiftsInARowKeepBothBudgets`, `testKickNeverMatchesNativeTwitch`, `testKickKeepsItsOwnBudgetsAndBatches` | green; the order of real triggers is manual |

Full suite 611 passed, 2 skipped. Frozen exe smoke 62 ok in PowerShell 5.1 (fresh build) and 7. No gap needed a new test. The three manual checks are in the owner queue.
