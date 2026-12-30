---
phase: 04-bigger-moments
plan: 02
subsystem: engine-timing
tags: [engine, fake-clock, websocket, big-moments, settings]

requires:
  - phase: 04-bigger-moments
    provides: customPairs and emptyCustomMessages in config.py, the custom effect and keyframe fields (plan 04-01)
provides:
  - AnimationSettings bigEventAt, bigEnterEffect, bigEnterDurationMs, bigEnterEasing, bigBeatMs, sequence(name) and entranceTotalMs(name)
  - TextSettings.incomingText
  - plinkathon/moments.py with isBigUnit, firstBigDrop, nextQueued, momentMessage
  - engine holds table, announceMoments, startHold, a sync tickOnce, presenceSequence
  - widget enter message with a sequence key and the new moment message on /ws
  - tests/test_moments.py (fake-clock) and FakeClock in tests/conftest.py
affects: [04-03, 04-04, 04-05, 04-07]

actuals:
  tokens: 4600
  tasks: 3
  commits: 3
plan_head_before: 644afe2fd6c43e7ad2ab2d415532227597ca4961
plan_head_after: 04c8df8b6b4289a0002c2a863f78fea5c98cc646
commits: 3

tech-stack:
  added: []
  patterns:
    - "One sequence resolver (sequence(name)) read by both the server's wait and, in later plans, the overlay"
    - "Pure helpers in moments.py, engine state and calls only in engine.py"
    - "Fake-clock tests drive the whole tick order through a sync tickOnce inside asyncio.run"

key-files:
  created:
    - plinkathon/moments.py
    - tests/test_moments.py
  modified:
    - plinkathon/config.py
    - plinkathon/engine.py
    - tests/conftest.py
    - tests/test_core.py
    - tests/test_api.py

key-decisions:
  - "A big unit is marked once, on its first queued ball, with unitCount so the banner shows the whole batch"
  - "The pause of a big entrance sits inside entranceTotalMs('big'), so it is not added twice; a big ball reaching the head of a shown widget gets its own hold of bigBeatMs"
  - "The moment message nests its fields under drop, like drop and landed"

patterns-established:
  - "holds: dict of dropId to announceAt, releaseAt, announced, memory only, rebuilt after a restart"

requirements-completed: [MOM-01]

coverage:
  - id: D1
    description: "With the threshold at 10 a 10 gift bomb enters with sequence big and no ball launches before entranceTotalMs('big'); a 9 gift bomb gets normal"
    requirement: MOM-01
    verification:
      - kind: unit
        ref: "tests/test_moments.py#testBigGiftOpensTheBigEntranceAndTheBallWaitsForAllOfIt"
        status: pass
      - kind: unit
        ref: "tests/test_moments.py#testSmallerGiftGetsTheNormalSequenceAndWait"
        status: pass
    human_judgment: false
  - id: D2
    description: "A big event arriving on a shown or always-on widget holds at the head of the queue for bigBeatMs with one moment message, and the balls behind wait"
    requirement: MOM-01
    verification:
      - kind: unit
        ref: "tests/test_moments.py#testBigGiftWhileShownHoldsItselfAndTheBallsBehindIt"
        status: pass
      - kind: unit
        ref: "tests/test_moments.py#testAlwaysOnBoardHoldsABigBallTheSameWay"
        status: pass
    human_judgment: false
  - id: D3
    description: "After a big entrance the pause is not added a second time; the moment is announced once at presenceUntil minus bigBeatMs"
    requirement: MOM-01
    verification:
      - kind: unit
        ref: "tests/test_moments.py#testBigEntrancePausesInsideItsOwnTimeAndAnnouncesOnce"
        status: pass
    human_judgment: false
  - id: D4
    description: "A split gift batch opens one moment on its first ball and the banner count is the whole batch"
    requirement: MOM-01
    verification:
      - kind: unit
        ref: "tests/test_moments.py#testSplitBatchOpensOneMomentCarryingTheWholeBatch"
        status: pass
    human_judgment: false
  - id: D5
    description: "The moment message on /ws carries only dropId, user, type, tier and count under drop, with no delivery detail"
    requirement: MOM-01
    verification:
      - kind: integration
        ref: "tests/test_api.py#testBigGiftSendsEnterBigThenOneMomentThenTheDrop"
        status: pass
      - kind: unit
        ref: "tests/test_moments.py#testMomentMessageHoldsPublicFieldsOnly"
        status: pass
    human_judgment: false
  - id: D6
    description: "Instant results, custom events, threshold 0 and a queue.json without the big key never get a big moment"
    requirement: MOM-01
    verification:
      - kind: unit
        ref: "tests/test_moments.py#testBoardOffAndFullQueueSettleInstantlyWithNoMoment"
        status: pass
      - kind: unit
        ref: "tests/test_moments.py#testCustomEventNeverCountsAsBig"
        status: pass
      - kind: unit
        ref: "tests/test_moments.py#testThresholdOffMeansNormalForAnySize"
        status: pass
      - kind: unit
        ref: "tests/test_moments.py#testQueueFileWithoutTheBigKeyLoadsAsNormalDrops"
        status: pass
    human_judgment: false
  - id: D7
    description: "An exit interrupted by a big event re-enters big, reduce motion shortens both sequences the same way, a restart replays the big moment"
    requirement: MOM-01
    verification:
      - kind: unit
        ref: "tests/test_moments.py#testExitInterruptedByABigEventReentersWithTheBigSequence"
        status: pass
      - kind: unit
        ref: "tests/test_moments.py#testReduceMotionShortensBothSequencesTheSameWay"
        status: pass
      - kind: unit
        ref: "tests/test_moments.py#testRestartReplaysTheBigMomentWithItsHold"
        status: pass
    human_judgment: false

duration: 30min
completed: 2026-12-09
status: complete
---

# Phase 4 Plan 02: Big moment timing on the server Summary

**A threshold setting, a big entrance sequence beside the normal one behind one resolver, a hold that keeps a big ball at the head of the queue for its pause, and a public `moment` message, all driven by a fake clock in tests.**

## Performance

- **Duration:** about 30 min
- **Completed:** 2026-12-09
- **Tasks:** 3 of 3
- **Files modified:** 7 (2 created)
- **Tests:** 327 passed, 2 skipped (301 passed, 2 skipped before this plan; 26 new)

## Accomplishments

- `AnimationSettings` gained the five big fields right after `beatMs`, `sequence(name)` and `entranceTotalMs(name="normal")`; every existing caller is unchanged. `TextSettings.incomingText` sits after `jackpotText`. `bigEnterEffect` joined `customPairs`, so Custom keyframes with empty text is refused on save and falls back to fade from disk, with the big entrance wording.
- `plinkathon/moments.py` (32 lines): `isBigUnit`, `firstBigDrop`, `nextQueued`, `momentMessage`.
- `engine.py` grows by calls: the first queued ball of a big unit gets `big` and `unitCount` (persisted in `queue.json`, kept out of `makeEntry`, so results, outputs and the `drop` and `landed` messages are unchanged); the entering transition picks the sequence and starts a hold from `presenceUntil - bigBeatMs` to `presenceUntil`; `announceMoments` holds a big ball that reaches the head of a shown widget for `bigBeatMs` and sends each `moment` once; `launchReady` waits out a hold and the queue behind it waits too; `tickOnce` is the whole tick body and `tickLoop` calls it.
- Wire change: `{"type": "widget", "state": "enter", "sequence": "normal" | "big"}` (always sent on enter), and `{"type": "moment", "kind": "incoming", "durationMs": n, "drop": {dropId, user, type, tier, count}}`.
- Mutation check: disabling the hold test in `launchReady` made three of the new tests fail, so the tests do pin the wait.

## Task Commits

1. **Task 1: big entrance sequence chosen at the entering transition** - `6891691` (feat)
2. **Task 2: hold a big ball for its pause and announce it once** - `b340678` (feat)
3. **Task 3: pin the wire format and what stays normal** - `04c8df8` (test)

## Decisions Made

See Assumptions. The plan's design was followed as written.

## Assumptions

Tier 2 decisions and provisional owner decisions, each with the one place to change it.

* **Test layout:** new fake-clock tests are in `tests/test_moments.py`, not `tests/test_core.py` (already past 300 lines), and `FakeClock` moved to `tests/conftest.py`, imported by both. Reverse by moving the class back and the tests into test_core.
* **Nested `moment` message** (research F1): fields under `drop`, matching `drop` and `landed`. Change in `moments.momentMessage`.
* **Custom events never count as big** (research F4): `isBigUnit` has one condition, `unit["type"] != "custom"`; delete it to count bits and tips.
* **`unitCount`** on the big drop carries the unit's total, and `momentMessage` sends it as `count`. Reverse by dropping `unitCount` in `enqueueUnit`; the banner then shows the ball's share.
* **`bigBeatMs` allows 0 to 10000** (implementer's discretion). Change `le=10000` in `config.py`.
* **`sequence` is always sent on `enter`**, including `normal`, so an overlay never has to guess. Change in `setPresence`.
* **Provisional defaults** (each a single edit in `AnimationSettings` or `TextSettings` in `config.py`): `bigEventAt` 0 (off, range 0 to 1000), `bigEnterEffect` `zoom`, `bigEnterDurationMs` 1200, `bigEnterEasing` `bounce`, `bigBeatMs` 1500, `incomingText` "Incoming: {user} gifted {count}" (threshold 1 stays allowed and reads "gifted 1").
* **`incomingText` and the `bigEnterEffect` custom pairing were added in task 1**, not task 2 as the plan orders them, because they are config-only and came with the other `config.py` edits. The task 2 tests still cover both.
* **Test helpers:** `bigEngine` sets `dropSpacingMs` 0 so balls behind a released one launch in the same tick; `runTicks` replaces `engine.fly` with a coroutine that sleeps and removes itself from `inFlight` when cancelled. The `/ws` tests read in a daemon thread with a 10 s limit, because a missing message would otherwise hang `receive_json`.

## Deviations from Plan

None to the design. Small process notes:

- Task 1's acceptance line `grep -c "bigEventAt" plinkathon/config.py` expects at least 2; it prints 1 because the field is declared across lines and nothing else in `config.py` names it. The field exists with the specified bounds and title.
- Task 3 needed no engine fix: every test written for it passed against the task 1 and 2 code.
- Task 2's RED run failed on `tickOnce` and `holds` missing; task 1's RED run failed on `big`, `presenceSequence` and the sequence key missing (the settings tests in task 1 passed at once because `config.py` was edited first, as the plan orders).

## Issues Encountered

None.

## Known Stubs

None.

## Deferred

* `tests/test_moments.py` is 341 lines, over the 300 line rule for files, because tasks 1 to 3 all land there per the plan. A split (helpers into `conftest.py`, the "what stays normal" group into its own file) is a later cleanup.
* If a normal ball sits ahead of the first big ball when the widget enters, the big entrance and its banner play on schedule but the big ball launches after the normal one with its hold already released, so the banner can show a ball earlier than the big ball. Rare (needs a normal and a big event queued together while hidden). A fix would hold the first big ball individually, not the first-queued position.
* The `{big}` template variable stays deferred, as the plan says.
* `ruff` is not installed in `.venv`, so no lint run.
* The overlay does not read `sequence` or `moment` yet (plans 04-03 and later), so on a live stream the overlay plays the normal entrance for 1.2 s plus the pause until then; the server waits the right time regardless.

## Threat Flags

None beyond the plan's register. T-04-07 is pinned by the exact key set test and the `/ws` test; T-04-08 by the `- 1` and `+ 0` boundary tests; T-04-09 by the instant, custom and threshold 0 tests; T-04-10 by the restart tests.

## Verification

* `.venv/Scripts/python.exe -m pytest -q -p no:cacheprovider`: 327 passed, 2 skipped.
* No em dash in any changed file. `moments.py` is 32 lines; new engine methods are under 30 lines.
* Acceptance greps: `def sequence` 1, `def isBigUnit` 1, `class FakeClock` in conftest 1 and 0 in test_core, `def tickOnce` 1, `self.holds` 7, `def momentMessage` 1, `incomingText` in config.py 1, `from conftest import` in test_core 1, `moment` in test_api.py at least 2.

## Self-Check: PASSED

_Implementer: gsd-executor_
