---
phase: 07-kick-through-streamer-bot
plan: 01
subsystem: event-intake
tags: [kick, streamerbot, intake, gift-bomb, settings]

requires:
  - phase: 06
    provides: CrossSourceLedger, InboundEvent, EventIntake bomb rule
provides:
  - EventSettings.kickSecondsPerSub, "Base time per Kick sub", duration widget, default 60
  - isKickSource, InboundEvent.isTierless, InboundEvent.dropBlankTier, batchKey
  - EventIntake.absorbEarlyRecipients and the Kick branch of baseMsFor and CrossSourceLedger.keyFor
  - tests/test_kick.py (25 tests, pure and through FastAPI)
affects: [07-02, 07.1]

actuals:
  tokens: 3500
  tasks: 3
  commits: 3

plan_head_before: 9c157aa52b63b2ad3abe8a20bbab9842973b9ecd
plan_head_after: de80214617b87c127421d3205446516783926d0a

tech-stack:
  added: []
  patterns:
    - "A Kick event is recognised by its source word, then priced and batched in its own lane"
    - "A before-mode model validator drops a blank tier so model_fields_set tells not sent from tier 1"

key-files:
  created:
    - tests/test_kick.py
  modified:
    - plinkathon/config.py
    - plinkathon/events.py

key-decisions:
  - "The stored tier of a tierless Kick event stays 1, so the overlay, templates and queue.json keep their documented values"
  - "Kick never enters the cross-source ledger, and gift batches and bomb budgets carry a kick lane"
  - "A tierless Kick gift and a Kick gift sent as tier 1 are separate batches, so each keeps its price"

requirements-completed: [KICK-02, KICK-03]

coverage:
  - id: D1
    description: "A Kick event with no tier lands on the board with exactly kickSecondsPerSub times its count times the happy hour multiplier"
    requirement: KICK-02
    verification:
      - kind: integration
        ref: "tests/test_kick.py#testRecipeShapedKickEventsDropWithTheKickBase"
        status: pass
      - kind: unit
        ref: "tests/test_kick.py#testKickBaseTimesCountAndHappyHour"
        status: pass
    human_judgment: false
  - id: D2
    description: "The Subs and gifts tab offers Base time per Kick sub from the schema, and an old settings file loads it as 60"
    requirement: KICK-02
    verification:
      - kind: integration
        ref: "tests/test_kick.py#testOldSettingsAndTheSchemaOfferTheKickBase"
        status: pass
    human_judgment: true
    rationale: "The field is rendered by the dashboard from the schema; how it looks on the tab was not viewed in a browser"
  - id: D3
    description: "A Kick mass gift counts once with its recipient events before it, after it or on both sides, inside the grouping window"
    requirement: KICK-03
    verification:
      - kind: unit
        ref: "tests/test_kick.py#testMassGiftWithRecipientsInAnyOrderCountsOnce"
        status: pass
      - kind: unit
        ref: "tests/test_kick.py#testSinglesBeyondTheMassGiftStillCount"
        status: pass
    human_judgment: false
  - id: D4
    description: "Kick never merges with native Twitch and never shares another source's gift budget or batch"
    requirement: KICK-03
    verification:
      - kind: unit
        ref: "tests/test_kick.py#testKickNeverMatchesNativeTwitch"
        status: pass
      - kind: unit
        ref: "tests/test_kick.py#testKickKeepsItsOwnBudgetsAndBatches"
        status: pass
    human_judgment: false

duration: 25min
completed: 2026-12-20
status: complete
---

# Phase 7 Plan 01: Kick intake Summary

**A Kick event with no tier drops with its own base time, and a Kick mass gift counts once in every order the intake can repair, with Kick kept out of the Twitch ledger and every other source's gift state.**

## Performance

- **Duration:** about 25 min
- **Tasks:** 3 of 3
- **Files:** 3 (1 created, 2 modified), no existing test edited
- **Tests:** 607 passed, 2 skipped (582 passed, 2 skipped before the plan; 25 new tests)

## Accomplishments

- `EventSettings.kickSecondsPerSub` (default 60, duration widget). The dashboard shows it with no JS change, and a settings file from before the plan loads it as 60.
- `baseMsFor` prices a tierless Kick unit at `kickSecondsPerSub` times count times the happy hour multiplier. The tier multipliers and `secondsPerSub` do not apply. A Kick event that carries a tier uses the normal tier rules, and custom Kick events keep their own seconds.
- `InboundEvent.dropBlankTier` makes a tier of null, empty text or only spaces count as not sent. Other sources already read that as tier 1, so nothing else changes.
- `CrossSourceLedger.keyFor` returns None for Kick, so a Kick sub and a Twitch sub from one name both count.
- `batchKey` returns user, tier (or `none` for a tierless unit) and lane. `openBatches`, `bombBudget` and every hint on them use the three part key.
- `EventIntake.absorbEarlyRecipients` folds recipient gifts that came before their Kick mass gift into it, so 5 plus 5 recipients totals 5 as one unit of 5. Only Kick absorbs.

## Task Commits

| Task | Commit | What |
|------|--------|------|
| 1 | `9d5e3a8` | kickSecondsPerSub, isKickSource, isTierless, the Kick branch of baseMsFor, recipe-shaped API test |
| 2 | `e3ba786` | dropBlankTier and the edge tests (tier shapes, resubs switch, restart replay, old settings, schema) |
| 3 | `de80214` | ledger skip, batchKey, absorbEarlyRecipients and the mass gift and lane tests |

TDD evidence: the Task 1 test failed first with `[135000, 135000, 135000] != [90000, 90000, 90000]` (the field was ignored and tier 1 rules applied) and passed after the change. The three blank tier cases failed first with 270000 (tier rules) against 180000 and passed after `dropBlankTier`. Seven Task 3 tests failed first (reorder cases, ledger and lane cases, the tierless batch) and passed after.

## Deviations from Plan

None. The plan was executed as written. One note: the Task 1 test reads results as plain strings (`["accepted", ...]`) because `/api/events` returns `{"results": [status, ...]}`, not objects.

## Assumptions

| Decision | Why | How to reverse |
|----------|-----|----------------|
| The batch key carries `none` for a tierless unit | A tierless Kick gift and a Kick gift sent as tier 1 would otherwise merge and one would get the wrong price | Return `unit["tier"]` in `batchKey` |
| A blank tier (null, empty, spaces) counts as not sent (it only changes the price of Kick events) | Recipe authors may post `"tier": ""`; other sources already read it as tier 1, so no other result moves | Delete `dropBlankTier` |
| `absorbEarlyRecipients` is gated on `suppressBombChildren` | Turning the bomb rule off must turn off all recipient merging, as for other sources | Drop the gate in the method |
| Kick units are matched by source word with case and surrounding spaces ignored | CONTEXT decision (recognised by source) | Compare the exact word in `isKickSource` |
| `tests/test_kick.py` keeps its own small `Tally` rather than importing the one in `test_ledger.py` | No cross-module test imports in this suite | Move both to a shared helper module |

## Pinned limits

These are asserted so a change is noticed, not claimed as solved.

- Recipient events that arrive before a mass gift with `giftBatchWindowMs` at 0 are accepted at once, so 5 recipients then a mass gift of 5 totals 10.
- With `suppressBombChildren` off, a mass gift and its recipients total 10 in either order.
- Anonymous Kick gifters share one lane: an anonymous mass gift of 3 eats the next anonymous single.
- Streamer.bot does not document which Kick triggers fire together or in what order. If a gift recipient also fires Subscription, or a gift of one sub fires both gift triggers, those extras count. Plan 07-02 states it in the README.

## Known Stubs

None.

## Threat Flags

None. No route, field on the wire or key in `queue.json` was added. T-07-01 to T-07-05 are covered as planned: the auth and Origin tests ran in the full suite, `source` is only compared, `dropBlankTier` acts on dicts only and the `tierless` flag never reaches `makeDrop`.

## Not verified

- No live Kick or Streamer.bot event was run. Everything here is against payloads shaped like the planned recipe.
- The dashboard field was checked through the schema endpoint only, not looked at in a browser.
- `ruff` is not installed in this checkout's virtual environment, so no lint or format check ran. The file has no tabs, CRs or em dashes.
- `plinkathon/events.py` is now 323 lines, over the 300 line guideline. It was 274 before, and the growth is the Kick lane plus the validator.

## Self-Check: PASSED

- `tests/test_kick.py` exists. Commits `9d5e3a8`, `e3ba786`, `de80214` are on the branch (3 commits from the recorded base).
- `pytest -q -p no:cacheprovider`: 607 passed, 2 skipped. `git diff --name-only 9c157aa -- tests` lists only `tests/test_kick.py`.
- `absorbEarlyRecipients` appears twice in `events.py`, and no `tuple[str, str]` hint is left.
