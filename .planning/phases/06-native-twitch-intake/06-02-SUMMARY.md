---
phase: 06-native-twitch-intake
plan: 02
subsystem: twitch-intake
tags: [twitch, dedupe, ledger, intake, counting-once]

requires:
  - phase: 06-01
    provides: TwitchMapper, mapNotification, TwitchSettings switches, sameUserWindowSeconds and crossSourceWindowSeconds
provides:
  - SubMemory in twitchmap.py (same-viewer window, the decision table, bounded by age and 5000 entries)
  - CrossSourceLedger in events.py (native Twitch against any other source, one-to-one credit, bounded)
  - EventIntake.receive split into small helpers (recordBombBudget, route, eatenByBomb, addToBatch)
affects: [06-03, 06-04, 06-05, 06-06, 06-07]

actuals:
  tokens: 8500
  tasks: 3
  commits: 5

plan_head_before: aa6dc1b327d32c408bb0e29512fbef189cad341a
plan_head_after: ad89088e1e9d0bd2c149ee283f13e5b77a10b831

tech-stack:
  added: []
  patterns:
    - "Same-viewer memory keyed by Twitch user_id inside the pure mapper, with an explicit now argument"
    - "Credit ledger inside EventIntake: first report leaves credit, the opposite side uses it up one to one"

key-files:
  created:
    - tests/test_ledger.py
  modified:
    - plinkathon/twitchmap.py
    - plinkathon/events.py
    - tests/test_twitchmap.py
    - tests/test_twitch.py

key-decisions:
  - "Gift recipient subscribes still pass through the same-viewer memory (as giftRecipient) even though the mapper returns nothing for them, so a gifted sub turning paid is recognised"
  - "Bomb versus single is decided on the original event count, not the reduced count, so a bomb that Twitch already covered most of never eats itself"

requirements-completed: [TWI-03]

coverage:
  - id: D1
    description: "A returning subscriber's subscribe and message events drop one ball in either order, also with Resubs drop a ball off"
    requirement: TWI-03
    verification:
      - kind: integration
        ref: "tests/test_twitchmap.py#testSubscribeThenMessageIsOneBall"
        status: pass
      - kind: integration
        ref: "tests/test_twitchmap.py#testMessageThenSubscribeIsOneBall"
        status: pass
    human_judgment: false
  - id: D2
    description: "Tier upgrades and gifted or Prime subs turning paid add a ball only with the matching switch and only inside the 10 minute window"
    requirement: TWI-03
    verification:
      - kind: unit
        ref: "tests/test_twitchmap.py (decision table tests)"
        status: pass
    human_judgment: false
  - id: D3
    description: "A bot and native Twitch reporting the same sub, resub or gift count once in either order, including partial credit; two anonymous gifts both count; non-Twitch sources never match each other"
    requirement: TWI-03
    verification:
      - kind: unit
        ref: "tests/test_ledger.py"
        status: pass
    human_judgment: false
  - id: D4
    description: "Same-viewer memory and the ledger stay bounded by age and 5000 entries"
    requirement: TWI-03
    verification:
      - kind: unit
        ref: "tests/test_twitchmap.py#testMemoryIsBoundedByAgeAndSize and tests/test_ledger.py#testLedgerIsBoundedByViewers"
        status: pass
    human_judgment: false

duration: 14min
completed: 2026-12-10
status: complete
---

# Phase 6 Plan 02: Counting once Summary

**One real sub, resub or gift bomb now drops one ball whether Twitch reports it twice, resends it, or a bot reports it as well, through a same-viewer memory in the Twitch mapper and a cross-source credit ledger in the intake.**

## Performance

- **Duration:** about 14 min
- **Tasks:** 3 (one tracer, two TDD)
- **Files:** 5 changed, 490 insertions, 26 deletions
- **Suite:** 499 passed, 2 skipped (458 before; 41 tests added). `tests/test_core.py` is unchanged.

## Accomplishments

- Tracer: a subscribe and a message from one returning subscriber give one ball in either order, and a bot report of the same sub within 60 s is a duplicate in either order (sub and resub share the paid family).
- `SubMemory`: the full decision table, with `extraBallOnTierUpgrade` and `extraBallOnPaidSwitch` acting only inside the 10 minute window, a lower tier never adding a ball, a gift recipient never adding a ball itself, and bounded by age and 5000 viewers.
- `CrossSourceLedger`: one-to-one, oldest-first credit with partial credit (a bot's 3 singles then Twitch's gift of 5 leaves 2). Anonymous viewers and custom events never match. Native Twitch gifts add no `bombBudget` and are never suppressed by it, and a non-Twitch bomb always records its full budget.
- `EventIntake.receive` now reads as a short sequence with four small helpers instead of nested branches.

## Task Commits

1. Task 1 (tracer): `0eec654` feat: count a returning subscriber once across Twitch and bots
2. Task 2 RED: `9127145` test: failing tests for upgrades and paid switches
3. Task 2 GREEN: `f3f86b7` feat: apply the tier upgrade and paid switch rules
4. Task 3 RED: `6caaceb` test: failing tests for gifts seen by a bot and by Twitch
5. Task 3 GREEN: `ad89088` feat: count gifts once across a bot and Twitch

Tracer feedback gate: the plan's `<verify>` (task test files plus `tests/test_core.py`) re-ran end to end and passed, and the full suite ran before Task 2 started, so expansion proceeded.

## Deviations from Plan

**1. [Rule 1 - Bug] The recipient sentinel in `tests/test_twitch.py` used the recipient's own viewer id**
- **Found during:** Task 1 full suite run
- **Issue:** `testRecipientSubscribeAddsNothing` sent the gift-recipient fixture and then a paid subscribe for the same `user_id` 4242 as a "was the first handled" sentinel. With the same-viewer memory that paid subscribe is, correctly, a gifted sub turning paid inside the window and is not counted (switch off), so the test failed.
- **Fix:** the sentinel is now a different viewer (`Other_Viewer`, id 9001). The assertion (exactly one ball in total) is unchanged.
- **Files modified:** `tests/test_twitch.py`
- **Commit:** `0eec654`

**2. [Rule 1 - Design correction] Bomb versus single decided on the original count**
- **Found during:** Task 3 design
- **Issue:** the plan says to run the bomb branch, single gift and batching decisions on the reduced count. For a bot bomb of 5 when Twitch had already reported 4, the reduced count is 1, so it would take the single-gift path and be eaten by its own freshly recorded budget (a ball lost).
- **Fix:** the branch is chosen from the original `event.count > 1`; the unit still carries the reduced count. Covered by `testBombCoveredByAnotherSourceStillKeepsItsFullBudget`.
- **Files modified:** `plinkathon/events.py`
- **Commit:** `ad89088`

Task 2's three "off" rows of the decision table and the Task 3 `testTwoNonTwitchSourcesNeverMatch` and `testTheWindowExpires` tests were already green at their RED commit: they guard behavior that Task 1 or the existing code already provided.

## Assumptions (Tier 2)

| Decision | Why | How to reverse |
|----------|-----|----------------|
| The ledger matches native Twitch (`source == "twitch"`) against any other source, never two non-Twitch sources | Streamers without native Twitch see no change: a dashboard Try it and a bot naming the same viewer still both count, as today | Compare `source` instead of the side in `CrossSourceLedger.sideOf` and `consume` |
| `bombBudget` stays a non-Twitch mechanism: a native gift adds no budget and a native single gift is never suppressed; a non-Twitch bomb records its full budget even when the ledger finds it already counted | Native Twitch sends no per-recipient gift events (recipient subscribes are dropped in `twitchmap`), and the bot's own per-recipient events still follow; this replaces the research idea of incrementing with the reduced count and removes the double-budget problem | Restore budget for native gifts with the reduced count in `recordBombBudget` and `eatenByBomb` |
| Cross-source matching is by lowercased display name | Research open question 5; a bot may send a login or a display name | Let `TwitchMapper` pass the login as an alias to the intake and match on either |
| A `message` never adds a second ball inside the same-viewer window, and when the subscribe half arrives first the resub's chat text is not used | The subscribe and message pair are one real sub; Research Pattern 4 note | Make `decide` return True for a `message` whose prior is a same-tier `paid`, and merge the text into the earlier unit |
| The window test is `now - at < windowMs` (a record exactly 600 s old is expired), like `expiresAt > now` for `bombBudget` | Consistent with the existing expiry style | Change `<` to `<=` in `SubMemory.priorFor` and `prune` |
| The ledger cap counts viewers (keys), not credit entries | A key holds a few entries at most within 60 s | Count entries in `CrossSourceLedger.store` |
| `SubMemory` skips events with no string `user_id` (they pass straight through) | A payload without a stable viewer id cannot be remembered; better to count it than lose it | Return None for them in `TwitchMapper.interpret` |
| A reduced-count native gift (for example 2 left of 5) skips batching and is accepted straight away as a unit of that count | A gift total is already a unit; only genuine singles batch | Route it through `addToBatch` when `unit["count"] == 1` |

## Known limits (for the docs plan)

- A switch made after the window counts as a new sub. A gifted or Prime sub turning paid days later, or a tier upgrade after 10 minutes, arrives as a plain subscribe with no remembered prior event and drops a ball. The two switches only change what happens inside the window.
- Anonymous gifts double count when a bot and Twitch both report them (two separate anonymous gifts of the same size must both count, so anonymous gifts skip the ledger).
- Localized display names may not match a bot's login (a bot sending the ASCII login against Twitch's localized display name), so a bot plus native Twitch double counts that viewer. A viewer's genuine second single gift from the same gifter within 60 s of a bot-reported bomb that Twitch has not yet matched can also be swallowed by leftover credit.
- A resub's chat text is dropped when its subscribe half arrived first.

## Deferred

None new. (Carried from 06-01: the dashboard `placeholder` for the Client ID text input, and `config.py` and `engine.py` already past 300 lines.) `plinkathon/events.py` is 273 lines and `plinkathon/twitchmap.py` 161.

## Known Stubs

None.

## Threat Flags

None beyond the plan's register. Mitigations present: T-06-06 (message id dedupe, `SubMemory` by `user_id`, one-to-one ledger with a 60 s window, a test per Pitfall 5 case), T-06-07 (age pruning and a 5000 cap, tested with 6000 viewers). T-06-08 accepted as planned. No package was added.

## Self-Check: PASSED

- Created and modified files exist: tests/test_ledger.py, plinkathon/twitchmap.py, plinkathon/events.py, tests/test_twitchmap.py, tests/test_twitch.py.
- Commits `0eec654`, `9127145`, `f3f86b7`, `6caaceb`, `ad89088` are on the branch (measured with `git rev-list --count` from the ledger base: 5).
- `pytest -q -p no:cacheprovider`: 499 passed, 2 skipped. No em dashes in plinkathon or tests. `git diff aa6dc1b -- tests/test_core.py` is empty.
