---
phase: 06-native-twitch-intake
plan: 04
subsystem: twitch-intake
tags: [twitch, eventsub, reconnect, refresh, validate, gap, backoff]

requires:
  - phase: 06-03
    provides: Device login, TwitchSource.startLogin and disconnect, FakeTwitchApi token and validate routes, ThreadedEventSub
provides:
  - Full EventSub session lifecycle in eventsub.py (watchdog, session_reconnect hand-off, revocation, close codes, backoffDelay)
  - refreshTokens in twitchauth.py (Public client, no secret, rejected vs unreachable)
  - TokenUpkeep mixin (twitchtokens.py): validate before a connect, one refresh behind refreshLock, save before use
  - TwitchSource status rules across retries, validateLoop, the in-memory gap, and statusView().gap
affects: [06-05, 06-06, 06-07]

actuals:
  tokens: 6500
  tasks: 3
  commits: 6

plan_head_before: 57281b9d16ebde8fc7f349461b8e3c3a26c9353f
plan_head_after: 143634dfefeb77477a030dca44fdb61f9281964f

tech-stack:
  added: []
  patterns:
    - "AsyncExitStack holds every socket of one session, so a hand-off to a new socket and the final close share one cleanup"
    - "The refresh itself runs shielded behind a lock: a cancel can never lose a rotation Twitch already made"
    - "A mixin (TokenUpkeep) keeps twitch.py under 300 lines while the source stays the owner of the state"

key-files:
  created:
    - plinkathon/twitchtokens.py
    - tests/test_eventsub.py
    - tests/test_refresh.py
  modified:
    - plinkathon/eventsub.py
    - plinkathon/twitch.py
    - plinkathon/twitchauth.py
    - tests/fakeeventsub.py
    - tests/faketwitch.py
    - tests/test_twitchapi.py
    - tests/test_twitch.py

key-decisions:
  - "A session that ends after being live is a drop (status connecting, gap starts); one that never got live is an error. The pill stays error across retries until one succeeds"
  - "A dead login (revocation, subscribe 403, refresh refused, second subscribe 401 after a good refresh) is handled in one place, TwitchSource.endLogin, which deletes tokens.json and waits for a login instead of retrying"
  - "A rotation that finishes after a Disconnect is dropped, never saved, so Disconnect can not bring tokens.json back"

requirements-completed: [TWI-04]

coverage:
  - id: D1
    description: "A silent socket is noticed by the watchdog, the source reconnects, creates the three subscriptions again, returns to connected, and the status route shows a gap with ISO 8601 start and end (UTC offset)"
    requirement: TWI-04
    verification:
      - kind: integration
        ref: "tests/test_eventsub.py#testSilentSocketReconnectsAndReportsGap"
        status: pass
      - kind: integration
        ref: "tests/test_twitchapi.py#testGapShowsInStatusRoute"
        status: pass
    human_judgment: false
  - id: D2
    description: "A session_reconnect hand-off keeps the old socket until the new welcome (and delivers from it meanwhile), creates no subscriptions, records no gap; a reconnect URL with another scheme is not followed; a new socket without a welcome ends as lost"
    requirement: TWI-04
    verification:
      - kind: integration
        ref: "tests/test_eventsub.py (hand-off, scheme and missing welcome tests)"
        status: pass
    human_judgment: false
  - id: D3
    description: "Close codes 4000, 4003, 4004 and 4007 each give a fresh connect to the base URL, and the client never sends a frame"
    requirement: TWI-04
    verification:
      - kind: integration
        ref: "tests/test_eventsub.py#testEveryCloseCodeLeadsToAFreshConnect and #testTheClientNeverSendsAFrame"
        status: pass
    human_judgment: false
  - id: D4
    description: "authorization_revoked, user_removed and a subscribe 403 end the login (needsLogin, tokens.json gone, no retry); version_removed, 429 and 400 keep the tokens, show error once and retry with backoff"
    requirement: TWI-04
    verification:
      - kind: integration
        ref: "tests/test_eventsub.py (revocation and subscribe answer tests)"
        status: pass
    human_judgment: false
  - id: D5
    description: "Two callers on one stale token make one refresh; rotated tokens are on disk before the next request; 400 or 401 on refresh is needsLogin, a 503 or transport error keeps the tokens and retries"
    requirement: TWI-04
    verification:
      - kind: integration
        ref: "tests/test_refresh.py"
        status: pass
    human_judgment: false
  - id: D6
    description: "The token is validated before each connect and every validateIntervalS while connected; a 401 refreshes without dropping the live socket; a subscribe 401 refreshes once and retries, a second 401 ends the login"
    requirement: TWI-04
    verification:
      - kind: integration
        ref: "tests/test_refresh.py#testAHourlyValidateRefreshesWithoutDroppingTheSocket and the subscribe 401 tests"
        status: pass
    human_judgment: false

duration: 40min
completed: 2026-12-10
status: complete
---

# Phase 6 Plan 04: Staying connected Summary

**The Twitch source now recovers from silent drops, planned hand-offs, closes, revocations and expired tokens on its own, backs off from 1 to 60 seconds with jitter, tells a dead login from a network blip, and reports a gap (start and end, ISO 8601) in the status route when subs may have been missed.**

## Performance

- **Duration:** about 40 min
- **Tasks:** 3 (one tracer, two TDD)
- **Files:** 10 changed (1 new source file, 2 new test files), 818 insertions, 80 deletions
- **Suite:** 571 passed, 2 skipped (540 before; 31 tests added)

## Accomplishments

- Tracer: a fake that goes silent trips the watchdog, the source reconnects, resubscribes (six subscription requests in total, the last three on the second welcome's session id) and `GET /api/sources/twitch/status` carries `gap: {start, end}`. A drop is `connecting`, not `error`.
- Session lifecycle in `eventsub.py`: `session_reconnect` is followed only for a URL with the base URL's scheme, the old socket keeps delivering until the new welcome and then closes, no resubscribe; a revocation ends the session as `revoked` or `versionRemoved`; every close code is a lost socket and the next connect uses the base URL.
- Status rules in `twitch.py`: `connecting` only for the first attempt after start, login or a drop; once an attempt fails the status stays `error` until one succeeds (a test with a refusing fake records exactly `connecting, error` over four attempts).
- Refresh: `refreshTokens` (form data, no secret), `freshTokens` behind `refreshLock`, saved before use, shielded from cancel, dropped when a Disconnect landed meanwhile. Validate before every connect and in `validateLoop` while connected; a subscribe 401 refreshes once and retries that subscription.
- Tracer feedback gate: the plan's `<verify>` (the two test files plus the full suite) re-ran end to end after Task 1 and passed, so expansion proceeded.

## Task Commits

1. Task 1 (tracer): `8182a0a` feat: a silent socket reconnects and the status shows the gap
2. Task 2 RED: `3222dc7` test: failing tests for hand-offs, closes, revocations and refusals
3. Task 2 GREEN: `14ecede` feat: hand-offs, closes, revocations and refusals end in the right state
4. Task 3 RED: `d1b27c6` test: failing tests for refresh, the lock and the hourly validate
5. Task 3 GREEN: `39943c5` feat: refresh once behind a lock, save before use, validate hourly
6. Test hardening: `143634d` test: the refresh answer takes time so the lock test proves the lock

## Deviations from Plan

**1. [Rule 3 - Blocking] `twitch.py` would have been 317 lines, over the plan's 300 line limit**
- **Found during:** Task 3
- **Issue:** the refresh, validate-before-connect and save-before-use methods did not fit.
- **Fix:** `checkedTokens`, `freshTokens`, `rotate` and `keep` moved into a `TokenUpkeep` mixin in the new `plinkathon/twitchtokens.py` (48 lines); `TwitchSource` inherits it and keeps `refreshLock`, `validateLoop`, the status rules and `endLogin`. `twitch.py` is 285 lines. The acceptance greps (`refreshLock`, `def validateLoop` in `twitch.py`) still hold.
- **Commit:** `39943c5`

**2. [Rule 1 - Stale test] `testTwitchSubBecomesABall` asserted a Bearer header on every request**
- **Found during:** Task 3 full suite run
- **Issue:** the new validate before each connect is a request with an `OAuth` header, so the loop over all requests failed.
- **Fix:** the loop covers the subscription requests only, and the test now also asserts one validate call happened.
- **Files modified:** `tests/test_twitch.py`
- **Commit:** `39943c5`

**3. [Rule 1 - Weak test] The two-callers lock test passed without the lock**
- **Found during:** a mutation check after Task 3 (the lock replaced by `if True:`)
- **Issue:** the fake refresh answer never yielded, so the first caller finished before the second started.
- **Fix:** the fake sleeps 5 ms on a refresh request; the mutated code now fails the test, the real code passes.
- **Commit:** `143634d`

**4. [Rule 1 - Windows] A refused localhost port takes about a second per attempt**
- **Found during:** Task 2 (the "Twitch is down" test could not reach four attempts in 2 s)
- **Fix:** the fake gained a `refuse` option (accept and close at once) instead of stopping the server. Test code only.
- **Commit:** `3222dc7`

Task 2's close-code tests and the 429 and 400 subscribe tests were already green at their RED commit (Task 1 already reconnected on any session end); the other seven were RED as intended. Task 3's RED state was a collection error (`refreshTokens` did not exist yet).

## Assumptions (Tier 2)

| Decision | Why | How to reverse |
|----------|-----|----------------|
| `version_removed` is treated as `error` with tokens kept and a fresh connect | `channel.*` version 1 has no successor yet, so it is a Twitch-side problem, not a dead login | Add `versionRemoved` to `deadLogin` in `twitch.py` |
| No minimum gap length: every fresh connect after a lost live socket records one | Even a short gap can hold a sub | In `markConnected` compare end minus start to a constant before storing the gap |
| A validate that cannot reach Twitch does not block a connect | The socket and the subscribe call are the real test; blocking would turn a Twitch id-host blip into a stall | In `checkedTokens` return None (and set `error`) when the state is `unreachable` |
| A second subscribe 401 right after a good refresh is a dead login (`forbidden`, then `needsLogin`, tokens removed) | Twitch just issued that token; a 401 on it means the login or the Client ID is not usable | Map it to `error` and retry with backoff |
| Backoff jitter is a factor of 0.5 to 1.0 on `min(cap, base * 2 ** attempt)`, so the first retry waits 0.5 to 1 s | Research Pattern 2 asks for jitter and a 1 to 60 s range; a floor of half keeps a tight loop impossible | Change the `0.5 + 0.5 * rand()` factor in `backoffDelay` |
| The first reconnect after a live drop also waits `backoffDelay(0)`, not zero | One code path; at most one second of extra gap | Skip the backoff in `cycle` when the session was live |
| A failed refresh because of the network sets `error` only when the status is not `connected` | A hourly validate refresh that fails while the socket is fine would show a red pill for a working connection; the next connect validates again anyway | Always `setStatus("error")` in `TokenUpkeep.rotate` |
| A hand-off keeps the first welcome's watchdog value and does not re-read `keepalive_timeout_seconds` from the new welcome | Both are the 10 s default and Twitch keeps it for a reconnect | Recompute the watchdog from the new welcome in `handOff` and return it |
| `rotate` drops a successful rotation when a Disconnect (or Client ID change) replaced the tokens meanwhile | Saving it would bring `tokens.json` back after Disconnect; the dropped token set is then unused and expires on Twitch's side | Save it anyway and let the next run loop find it |
| If saving the refreshed tokens fails with an `OSError`, a fixed line is logged and the new tokens are still used in memory | The old refresh token is already dead at Twitch; using the new pair keeps the session alive until a restart | Let the exception reach `runForever` (status `error`) |
| `TokenUpkeep` is a mixin, not a separate object | The methods read and set the source's own state; a composition would pass six attributes around | Pass the source into a small class and call it from `twitch.py` |
| `FakeEventSub.connections` is now a counter (the list of sockets is `sockets`) and `ThreadedEventSub` takes `keepaliveS` | The plan names the counter; `tests/test_twitchapi.py` builds a fake with keepalives through `twitchClientFactory` | Revert the rename; nothing outside the fakes used the list |

## Live checks this plan cannot make

- A refresh of a token obtained by the device flow on the real Twitch (research A6, the January 2025 report): if it still answers 400 "Invalid refresh token", the source goes to `needsLogin` about every 4 hours. Owner UAT for plan 06-07: leave a live connection past one access token lifetime.
- Whether existing WebSocket subscriptions survive the access token's 4 hour expiry (research A5). The design does not rely on it: the hourly validate refreshes before expiry is felt, and a revocation or a drop leads to a fresh connect with the refreshed token.
- Real `session_reconnect` hand-offs, real close codes and a real Twitch keepalive cadence: the fake follows the documented shapes only.

## Deferred

None new. Carried: the dashboard `placeholder` for the Client ID input (06-01), and `config.py` (694 lines) and `engine.py` (516) past 300 lines. `twitch.py` is 285 lines, `eventsub.py` 206, `twitchauth.py` 245, `twitchtokens.py` 48. Each Engine start costs about 0.35 s in tests, which is why every new async test takes at least that long (pre-existing, not changed here).

## Known Stubs

None.

## Threat Flags

None beyond the plan's register. Mitigations present: T-06-13 (`revoked` and `forbidden` delete tokens.json and set needsLogin, tested for both revocation words and a 403), T-06-14 (scheme check on `reconnect_url`, fresh connects always use the base URL, both tested), T-06-15 (one refresh behind a shielded lock, `store.save` with fsync before the token is used, tests for the lock, the on-disk check and a mutation of the lock), T-06-16 (`backoffDelay` 1 to 60 s with jitter, 429 maps to `error`, needsLogin waits on a login), T-06-17 (no switch that turns TLS checks off appears in `plinkathon`). No package was added.

## Self-Check: PASSED

- Created and modified files exist: twitchtokens.py, test_eventsub.py, test_refresh.py, eventsub.py, twitch.py, twitchauth.py, fakeeventsub.py, faketwitch.py, test_twitchapi.py, test_twitch.py.
- Commits `8182a0a`, `3222dc7`, `14ecede`, `d1b27c6`, `39943c5`, `143634d` are on the branch (measured with `git rev-list --count` from the ledger base: 6).
- `pytest -q -p no:cacheprovider`: 571 passed, 2 skipped. No em dashes in plinkathon or tests. All new source files under 300 lines. No `client_secret`, `verify=False`, `CERT_NONE` or `check_hostname` in `plinkathon`.
- Not verified (by design): anything against the real Twitch.
