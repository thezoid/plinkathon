---
phase: 05-timer-presets
plan: 02
subsystem: output-delivery
tags: [outputs, skipZero, resendSafe, retries, timers, delivery-records]

requires:
  - phase: 05-timer-presets
    provides: presets.py with the three timer presets (plan 05-01)
provides:
  - OutputTarget.skipZero and OutputTarget.resendSafe, with the 05-UI-SPEC titles and descriptions
  - skippedRecord and the skip rule in OutputDispatcher.deliver, covering results, resends and Send test
  - the timeout rule: no retry after a read or write timeout unless Safe to resend is on
  - a boolean skipped on the /ws delivery message, kept by loadLog after a restart
affects: [05-03, 05-04, 05-05]

actuals:
  tokens: 9000
  tasks: 2
  commits: 2
plan_head_before: 9ca365f19f197be42ec40b6e572eda2830685255
plan_head_after: a3e97d89cb452a1a732b8ea75e73ec3d704766ed
commits: 2

tech-stack:
  added: []
  patterns:
    - "One rule in deliver covers dispatch, resend and Send test"
    - "A skipped delivery is ok true with skipped true, so every existing not-ok check ignores it"

key-files:
  created:
    - tests/test_delivery.py
  modified:
    - plinkathon/config.py
    - plinkathon/outputs.py
    - plinkathon/engine.py
    - plinkathon/presets.py
    - tests/test_sounds.py

key-decisions:
  - "deliver compares the rendered whole-second resultSeconds, so a 400 ms result is skipped as 0"
  - "Only httpx read and write timeouts stop the retry; connect and pool timeouts keep retrying"

requirements-completed: [TMR-01, TMR-04]

coverage:
  - id: D1
    description: "A ball that settles on 0 seconds sends nothing to a skipZero output; its record is ok and skipped, never failing, never resent, and the flag reaches /ws as a boolean and survives a restart"
    requirement: TMR-01
    verification:
      - kind: integration
        ref: "tests/test_delivery.py#testZeroSecondResultIsSkippedThroughTheApp"
        status: pass
      - kind: unit
        ref: "tests/test_delivery.py#testSkipComparesTheRenderedWholeSeconds"
        status: pass
    human_judgment: false
  - id: D2
    description: "With the switch off a 0 second result is sent as before, a result above 0 is sent with the switch on, and Send test follows the same rule"
    requirement: TMR-01
    verification:
      - kind: integration
        ref: "tests/test_delivery.py#testZeroSecondResultIsSentWhenSkipIsOff"
        status: pass
      - kind: integration
        ref: "tests/test_delivery.py#testResultAboveZeroIsSentWhenSkipIsOn"
        status: pass
      - kind: integration
        ref: "tests/test_delivery.py#testSendTestFollowsTheSkipRule"
        status: pass
    human_judgment: false
  - id: D3
    description: "After a read or write timeout an output with Safe to resend off is tried once with the not-retried error; with it on it retries; connect errors, connect timeouts, 5xx retry and 4xx stop as before"
    requirement: TMR-04
    verification:
      - kind: unit
        ref: "tests/test_delivery.py#testTimeoutAfterTheRequestWentOutIsNotRetriedByDefault"
        status: pass
      - kind: unit
        ref: "tests/test_delivery.py#testTimeoutIsRetriedWhenSafeToResend"
        status: pass
      - kind: unit
        ref: "tests/test_delivery.py#testNoConnectionIsStillRetried"
        status: pass
      - kind: unit
        ref: "tests/test_delivery.py#testServerErrorsRetryAndOtherClientErrorsDoNot"
        status: pass
    human_judgment: false
  - id: D4
    description: "The three timer presets have skipZero true and resendSafe false, the other presets set neither on, the card field order and copy match 05-UI-SPEC, and older settings files load with both off and retries unchanged"
    requirement: TMR-04
    verification:
      - kind: unit
        ref: "tests/test_delivery.py#testTimerPresetsSkipZeroAndTheOthersSetNothing"
        status: pass
      - kind: unit
        ref: "tests/test_delivery.py#testOutputCardFieldOrderAndCopy"
        status: pass
      - kind: integration
        ref: "tests/test_sounds.py#testOldSettingsKeepValuesAndTakeNewDefaults"
        status: pass
    human_judgment: false

duration: 25min
completed: 2026-12-09
status: complete
---

# Phase 5 Plan 02: Safe delivery for timers Summary

**Outputs can skip 0 second results (recorded as ok and skipped, never failed) and no longer retry after a read or write timeout unless marked Safe to resend, with both switches off by default and the skip on in the three timer presets.**

## Performance

- **Duration:** about 25 min
- **Completed:** 2026-12-09
- **Tasks:** 2 of 2
- **Files modified:** 6 (1 created)
- **Tests:** 395 passed, 2 skipped (380 passed, 2 skipped at the start of this plan; 15 new in `tests/test_delivery.py`, plus the extended old-settings test)

## Accomplishments

- `OutputTarget.skipZero` (after `sign`) and `resendSafe` (after `retries`), with the 05-UI-SPEC titles and descriptions and a description on `retries`; card field order is as specified.
- `OutputDispatcher.deliver` returns `skippedRecord()` first thing when `skipZero` is on and the rendered `resultSeconds` is 0, so `Engine.dispatch`, `Engine.resend` and Send test all follow one rule. `deliver` is now 21 lines; the per-attempt work moved into `OutputDispatcher.attempt` (18 lines).
- The timeout rule: `ConnectTimeout` and `PoolTimeout` retry as before; any other `httpx.TimeoutException` keeps "no answer within N ms", adds the not-retried sentence and stops with no sleep when Safe to resend is off.
- `engine.py`: the `delivery` broadcast gains `skipped` (boolean, exact key set tested) and `loadLog` keeps `skipped`, so a restart does not turn a skipped delivery into an ordinary one.
- `presets.py`: `skipZero: True` and `resendSafe: False` written out on the three timer presets.
- `tests/test_delivery.py` (207 lines) and a generic output-target check in the old-settings test that reads each key a fixture target lacks from `OutputTarget()`.

## Task Commits

1. **Task 1: A 0 second ball skips a timer output and shows as skipped** - `98e39d9` (feat)
2. **Task 2: Retry after a timeout only when safe to resend** - `a3e97d8` (feat)

## Assumptions

Provisional owner decisions from the plan, each with the one place to change it.

* **`skipZero`:** name, title "Skip results of 0 seconds", default off, on in the three timer presets. Change: the field in `config.py` and the preset flags in `presets.py`.
* **`resendSafe`:** name, title "Safe to resend", default off, off in every preset until an owner replay proves Subathon Manager ignores a repeated id. Change: the field and the preset flags.
* **The timeout rule applies to every output with Safe to resend off,** not only the presets (05-CONTEXT open question 3). The narrower option: drop the `httpx.TimeoutException` clause in `OutputDispatcher.attempt` and give the three timer presets `retries: 0`.
* **Only read and write timeouts stop the retry.** To make every timeout stop, catch `httpx.TimeoutException` in one clause in `attempt` (remove the `ConnectTimeout`/`PoolTimeout` clause).
* **The skipped record shape** `{"ok": True, "skipped": True, "status": None, "error": None, "attempts": 0, "ms": 0}`. Change: `skippedRecord` in `outputs.py`.
* **Copy** for the `skipZero`, `resendSafe` and `retries` descriptions and the not-retried sentence is the 05-UI-SPEC wording (provisional). Change: `config.py` and `notRetriedText` in `outputs.py` (a test pins both).
* **Tier 2:** the plan's wording "with `secondsPerSub` 0" cannot produce a drop (`planDrops` returns no balls for a base of 0), so the app-level tests use a base of 90 s with every slot set to 0x and `maxQueuedBalls` 0, which rolls the result at once. The Send test case does use a base of 0, since `testOutput` rolls it directly. Revert: nothing to revert, test-only.
* **Tier 2:** `skipped` is stored in `results.jsonl` only when true and `loadLog` adds it only then, so old and non-skipped records are unchanged on disk and in memory.

## Deviations from Plan

None - plan executed exactly as written, apart from the test setup noted under Tier 2 above.

## Issues Encountered

A first `pytest` run of the new file hung in the background because the first draft of the app-level test used a zero base time, which never creates a ball (the websocket loop then waited forever). Fixed by the setup above; the stale processes were stopped by exact PID.

## Known Stubs

None.

## Deferred

* A connection dropped after the request was sent (`httpx.ReadError`, `httpx.RemoteProtocolError`) is as unclear as a timeout but still retries, because 05-CONTEXT names only timeouts. If a replay shows a timer applying such requests, add those exceptions to the final clause in `OutputDispatcher.attempt`.
* Dashboard side (skipped badge, skipped Send test copy, resend warning) belongs to plan 05-04. Until then the two new switches render through the schema and a skipped delivery looks like any ok delivery.
* Docs (`docs/architecture.md`, `docs/decisions.md`, `README.md`, `docs/handoff.md`) do not yet describe `skipZero`, `resendSafe` or the timeout rule; the docs plan in this phase covers them.
* `ruff` is not installed in `.venv`, so no lint run.

## Threat Flags

None beyond the plan's register. T-05-06 (timeout tests for read, write, connect, refused, 5xx), T-05-07 (skip checked in `deliver`, Send test included), T-05-08 (exact `/ws` key set test), T-05-09 (restart test) and T-05-10 (old settings test, file bytes unchanged) are covered.

## Verification

* `.venv/Scripts/python.exe -m pytest -q -p no:cacheprovider`: 395 passed, 2 skipped.
* Acceptance greps: `skipZero` in config.py, `skippedRecord` 2 in outputs.py, `skipped` in engine.py, `"skipZero": True` 3 and `"resendSafe": False` 3 in presets.py, `target.resendSafe` and `ConnectTimeout` in outputs.py, `OutputTarget` in test_sounds.py; `deliver` is 21 lines; `tests/test_delivery.py` is 207 lines.
* No em dash in `plinkathon` or `tests` (`git grep` for the byte sequence prints nothing).
* No request went to a real timer; every delivery test uses `httpx.MockTransport` or the `Receiver`.

## Self-Check: PASSED

_Implementer: gsd-executor_
