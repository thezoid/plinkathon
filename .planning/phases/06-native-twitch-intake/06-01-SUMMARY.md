---
phase: 06-native-twitch-intake
plan: 01
subsystem: twitch-intake
tags: [twitch, eventsub, websockets, httpx, tokens, settings]

requires:
  - phase: 05
    provides: Engine intake, InboundEvent, settings schema, obs.py client pattern
provides:
  - TwitchSettings (clientId, extraBallOnTierUpgrade, extraBallOnPaidSwitch) and Settings.twitch
  - TokenSet and TokenStore (tokens.json, atomic with fsync, bound to the issuing Client ID)
  - twitchauth seam (TwitchEndpoints, TwitchTimings, scopes, makeClient)
  - mapNotification and TwitchMapper (every documented sub, resub and gift payload)
  - EventSubSession and createSubscription (one socket, three subscriptions, never sends a frame)
  - TwitchSource and statusWords, wired into Engine with the public "twitch" status word
  - FakeEventSub and FakeTwitchApi test fakes and eight documentation-shaped fixtures
affects: [06-02, 06-03, 06-04, 06-05, 06-06, 06-07]

actuals:
  tokens: 14900
  tasks: 3
  commits: 5

plan_head_before: ff18ce581be8439d77c54be4b74b866a85d26ede
plan_head_after: 4ff70c5ab14a152e161aa805bd6466f5e997b609

tech-stack:
  added: []
  patterns:
    - "Source modeled on ObsClient: status word, wake event, run loop that never raises into the engine"
    - "One injectable TwitchEndpoints and TwitchTimings seam so tests use fakes and millisecond timings"
    - "Pure mapping function that returns None for anything unknown or malformed"

key-files:
  created:
    - plinkathon/tokens.py
    - plinkathon/twitchauth.py
    - plinkathon/twitchmap.py
    - plinkathon/eventsub.py
    - plinkathon/twitch.py
    - tests/faketwitch.py
    - tests/fakeeventsub.py
    - tests/test_twitch.py
    - tests/test_twitchmap.py
    - tests/test_tokens.py
    - tests/fixtures/twitch/ (8 envelopes)
  modified:
    - plinkathon/config.py
    - plinkathon/engine.py
    - tests/fixtures/README.md

key-decisions:
  - "tokens.json carries version 1 from the first write, so a later move to encryption has a format marker to migrate from"
  - "Client ID validated in a before-validator so a bad hand-edited value is cleared on disk load instead of sending the whole settings.json to settings.broken.json"
  - "A corrupt tokens.json is deleted, never backed up (a backup is a second copy of a secret)"

requirements-completed: [TWI-02, TWI-05]

coverage:
  - id: D1
    description: "A Twitch sub on a fake EventSub server becomes a tier-correct ball for that viewer, with the three subscriptions created with Bearer and Client-Id headers"
    requirement: TWI-02
    verification:
      - kind: integration
        ref: "tests/test_twitch.py#testTwitchSubBecomesABall"
        status: pass
    human_judgment: false
  - id: D2
    description: "Sub, resub and gift (count N, fromBomb above 1, cap 10000) map correctly; recipient subscribes and malformed payloads map to nothing"
    requirement: TWI-02
    verification:
      - kind: unit
        ref: "tests/test_twitchmap.py"
        status: pass
      - kind: integration
        ref: "tests/test_twitch.py#testGiftOfFiveIsOneUnit"
        status: pass
    human_judgment: false
  - id: D3
    description: "tokens.json is atomic, bound to its Client ID, deleted when corrupt or foreign, and its tokens never appear in repr"
    requirement: TWI-05
    verification:
      - kind: unit
        ref: "tests/test_tokens.py"
        status: pass
    human_judgment: false
  - id: D4
    description: "Twitch settings load from older files, validate the Client ID, export it, render in schema order; a changed Client ID signs Twitch out"
    requirement: TWI-05
    verification:
      - kind: integration
        ref: "tests/test_tokens.py and tests/test_twitch.py#testNewClientIdSignsTwitchOut"
        status: pass
    human_judgment: false

duration: 12min
completed: 2026-12-10
status: complete
---

# Phase 6 Plan 01: Native Twitch intake foundation Summary

**A Twitch sub on a fake EventSub socket now drops a tier-correct ball through the real chain (settings, tokens.json, EventSub session, pure mapping, intake), with every documented payload mapped and the token file and Client ID safe at their edges.**

## Performance

- **Duration:** about 12 min
- **Tasks:** 3 (one tracer, two TDD)
- **Files:** 21 changed, 1358 insertions
- **Suite:** 458 passed, 2 skipped (baseline 423 passed, 2 skipped; 35 tests added)

## Accomplishments

- Tracer: `TwitchSource` runs one `EventSubSession` against the fake server, creates the three subscriptions right after the welcome and hands mapped events to `Engine.handleEvent`. The socket client never sends a frame (`ping_interval=None`, and the fake closes with 4001 if it ever receives one; the test asserts it received nothing).
- Mapping: eight documentation-shaped envelopes under `tests/fixtures/twitch/`, pure `mapNotification` with a per-type table, gift count from `total` only, anonymous and null-name gifts named `anonymous`, `cumulative_total` never read.
- Edges: `TokenStore` loads only for the issuing Client ID, deletes foreign or corrupt files, writes with fsync and `os.replace`; `TokenSet` hides both tokens from `repr`; the Client ID is trimmed, limited to letters and digits (64 max), refused on save and cleared on disk load; a changed Client ID deletes tokens and sets `needsLogin` (or `off` when no login existed).

## Task Commits

1. Task 1 (tracer): `b6797b7` feat: Twitch sub reaches the board through a fake EventSub session
2. Task 2 RED: `3219c3c` test: failing tests for sub, resub and gift mapping
3. Task 2 GREEN: `d5cecd6` feat: map every documented sub, resub and gift payload
4. Task 3 RED: `51980c7` test: failing tests for the token file and Twitch settings
5. Task 3 GREEN: `4ff70c5` feat: validate the Client ID and add the Twitch switches

Tracer feedback gate: the plan's `<verify>` (the new test file plus the full suite) re-ran end to end before Task 2 started and passed, so expansion proceeded.

## Deviations from Plan

None that changed behavior. Two small notes:

- Task 3's `twitch.py` adjustment was not needed: the Task 1 status logic already produced the required words, and all three engine-level Task 3 tests passed against it, so those tests were green at their RED commit (they guard behavior rather than drive new code).
- `tests/faketwitch.py` also holds `sampleTokens` and `waitFor`, shared by the three test files (the plan named only `FakeTwitchApi` there).

## Assumptions (Tier 2)

| Decision | Why | How to reverse |
|----------|-----|----------------|
| `sameUserWindowSeconds = 600` and `crossSourceWindowSeconds = 60` as module constants in `config.py` | Design choices with no source (research A2); the switch descriptions build "within 10 minutes" from the first, so one edit moves both | Edit the two constants |
| A corrupt tokens.json is deleted, not backed up | A backup is a second copy of a secret; the cost is one new login | Rename instead of unlink in `TokenStore.discard`, as `SettingsStore.load` does |
| A first Client ID paste with no tokens gives `off`, not `needsLogin` | A first paste must not raise a red pill | Return `needsLogin` whenever a Client ID is set and no tokens exist (`TwitchSource.cycle`, `clientIdChanged`) |
| Client ID is trimmed before validation | A paste often carries spaces (research A12) | Drop the `strip()` in `TwitchSettings.checkClientId` |
| fsync only for tokens.json, not for settings.json | A crash between refresh rotation and the write locks the streamer out | Remove the flush and fsync in `TokenStore.save` |
| Fixtures are documentation shapes, not captured payloads | No live channel yet; the README says so | A captured gift bomb joins them and the README paragraph is updated |
| `TokenStore.load` also deletes the file on an `OSError` read failure | Treats an unreadable file like a corrupt one | Catch `OSError` separately and keep the file |
| After a session ends the status is `error` and the loop waits a fixed `backoffBaseS` | Exponential backoff with jitter and the "stay in error" rule belong to plan 06-04 | Replaced by 06-04 |
| Client ID validation runs as a `before` validator | The 64 limit on the Field alone would send a whole hand-edited settings.json to settings.broken.json; the validator clears just the field | Switch to an `after` validator and accept the whole-file fallback |

## Deferred

- `plinkathon/static/dashboard.js` line 508: only the textarea branch reads `prop.placeholder`, so the Client ID placeholder ("Paste your Twitch app's Client ID") carried in the schema is not shown by the plain text branch yet. The dashboard plan (UI work) needs a one-line change there. The schema side is done and tested.
- `config.py` (now about 690 lines) and `engine.py` (about 520) were already past the 300 line guideline; they grew only by fields and calls as the plan allows.

## Known Stubs

None. `TwitchMapper.interpret` is a thin call to `mapNotification` by design; plan 06-02 puts the same-viewer memory in it.

## Threat Flags

None beyond the plan's register. Mitigations present: T-06-01 (`repr=False`, fixed log lines, repr test), T-06-02 (tmp, fsync, `os.replace`, corrupt file deleted), T-06-03 (load by Client ID, `clientIdChanged`), T-06-04 (`max_size=2**20`, guarded frame parsing, `mapNotification` never raises), T-06-05 (letters and digits only). No package was added.

## Self-Check: PASSED

- Created files exist: tokens.py, twitchauth.py, twitchmap.py, eventsub.py, twitch.py, faketwitch.py, fakeeventsub.py, test_twitch.py, test_twitchmap.py, test_tokens.py, eight fixtures, README paragraph.
- Commits `b6797b7`, `3219c3c`, `d5cecd6`, `51980c7`, `4ff70c5` are on the branch.
- `pytest -q -p no:cacheprovider`: 458 passed, 2 skipped. No em dashes in plinkathon or tests. New source files all under 300 lines (tokens 92, twitchauth 45, twitchmap 68, eventsub 124, twitch 147).
