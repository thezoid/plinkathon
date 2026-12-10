---
phase: 06-native-twitch-intake
plan: 03
subsystem: twitch-intake
tags: [twitch, device-login, oauth, routes, disconnect, requireAuth]

requires:
  - phase: 06-01
    provides: TwitchSource, TokenStore and TokenSet, TwitchEndpoints and TwitchTimings, FakeTwitchApi and FakeEventSub
provides:
  - Device login in twitchauth (DeviceStart, startDevice, pollOnce, validateToken, keepLogin, finishLogin, revokeToken)
  - TwitchSource.startLogin, completeLogin, stopLogin and disconnect, plus TwitchLoginError
  - Three routes in twitchapi.py (connect, disconnect, status), all behind requireAuth
  - FakeTwitchApi device, token, validate and revoke routes; ThreadedEventSub (runInThread)
affects: [06-04, 06-05, 06-06, 06-07]

actuals:
  tokens: 5400
  tasks: 3
  commits: 4

plan_head_before: 5d88443a4c27ccd32fb34adf0ab65200fa0f67e9
plan_head_after: 5a56b08eaa9269d601f9a0ccb72b84ebdf313dd4

tech-stack:
  added: []
  patterns:
    - "Device login polled strictly one request at a time with injected sleep, monotonic clock and epoch clock"
    - "Failures cross the API as HTTPException(status, detail={code}) with fixed codes, never Twitch text and never our 401"
    - "A router with dependencies=[Depends(requireAuth)] reading the engine from request.app.state, so no import of app.py"
    - "Fake EventSub on its own loop in a daemon thread so TestClient (which runs the app on another loop) can reach it"

key-files:
  created:
    - plinkathon/twitchapi.py
    - tests/test_twitchapi.py
    - tests/test_twitchauth.py
  modified:
    - plinkathon/twitchauth.py
    - plinkathon/twitch.py
    - plinkathon/app.py
    - tests/faketwitch.py
    - tests/fakeeventsub.py

key-decisions:
  - "A login is kept only when Twitch's validate names the saved Client ID, a non-empty user id and channel:read:subscriptions; anything else is rejected and nothing is saved"
  - "Disconnect deletes tokens.json and sets off before the best-effort revoke, so a slow or failing revoke can never leave a login behind"
  - "Twitch failures map to 409, 400 and 502 only, so the dashboard never opens its API token dialog for a Twitch problem"

requirements-completed: [TWI-01, TWI-06]

coverage:
  - id: D1
    description: "Connect with a saved Client ID returns only userCode, verificationUri and expiresIn; after the fake user approves, status goes connecting to connected with tokens.json written and no secret in any request"
    requirement: TWI-01
    verification:
      - kind: integration
        ref: "tests/test_twitchapi.py#testConnectShowsCodeAndGoesLive"
        status: pass
    human_judgment: false
  - id: D2
    description: "The device login polls one request at a time, waits longer after slow_down, retries 5xx and transport errors, ends on any other 4xx, and expires when expiresIn runs out"
    requirement: TWI-01
    verification:
      - kind: unit
        ref: "tests/test_twitchauth.py"
        status: pass
    human_judgment: false
  - id: D3
    description: "A login is kept only when validate names the saved Client ID, a user id and the one scope"
    requirement: TWI-01
    verification:
      - kind: unit
        ref: "tests/test_twitchauth.py#testALoginIsKeptOnlyWhenValidateNamesTheAppTheUserAndTheScope"
        status: pass
    human_judgment: false
  - id: D4
    description: "Connect answers 409 notConfigured, 400 clientRejected (even for a Twitch 401), 502 unreachable, with no Twitch text; all three routes refuse a missing token and a cross-site Origin"
    requirement: TWI-01
    verification:
      - kind: integration
        ref: "tests/test_twitchapi.py (failure code and auth tests)"
        status: pass
    human_judgment: false
  - id: D5
    description: "Disconnect (also Cancel login) stops a waiting login, closes the socket, deletes tokens.json, revokes best effort, ends at off, and is safe to repeat"
    requirement: TWI-06
    verification:
      - kind: integration
        ref: "tests/test_twitchapi.py (disconnect tests and testSavingANewClientIdCancelsAWaitingLogin)"
        status: pass
    human_judgment: false
  - id: D6
    description: "No device code, user code or token appears in status, settings, export, public status or captured output"
    requirement: TWI-06
    verification:
      - kind: integration
        ref: "tests/test_twitchapi.py#testNoCodeOrTokenLeavesTheApiOrTheLog"
        status: pass
    human_judgment: false

duration: 25min
completed: 2026-12-10
status: complete
---

# Phase 6 Plan 03: Connect and Disconnect Summary

**A streamer can now Connect Twitch from the API with their own Public app's Client ID (code and link out, polled device login, validated and saved, then live) and Disconnect undoes all of it, with every Twitch failure turned into a fixed code the dashboard can map to copy.**

## Performance

- **Duration:** about 25 min
- **Tasks:** 3 (one tracer, two TDD)
- **Files:** 8 (3 new, 5 modified), 831 lines added
- **Suite:** 540 passed, 2 skipped (499 before; 41 tests added)

## Accomplishments

- Tracer: `POST /api/sources/twitch/connect` starts the device login, returns only `userCode`, `verificationUri` and `expiresIn`, and a background task polls until the fake user approves, validates the login, saves `tokens.json` and wakes the run loop, which connects. Status goes `connecting` to `connected`.
- `finishLogin` polls strictly one request at a time, adds `slowDownStepS` after `slow_down`, retries a 5xx or transport error, ends on any other 4xx or when `expiresIn` passes, and keeps a login only when validate names the saved Client ID, a user id and `channel:read:subscriptions`. No request carries a secret.
- Routes: all three behind a router-level `requireAuth` (token from other machines, cross-site Origin refused); failures are `409 notConfigured`, `400 clientRejected` (a Twitch 401 included) and `502 unreachable`, with no Twitch text.
- Disconnect (also Cancel login) cancels and awaits a waiting login, deletes `tokens.json`, sets `off`, wakes the run loop so the socket closes, then tries a revoke that can never fail the call. Saving a new Client ID also cancels a waiting login.

## Task Commits

1. Task 1 (tracer): `80b3f35` feat: connect from the API returns a code and the login goes live
2. Task 2: `a1f9274` test: cover every answer the device login can get
3. Task 3 RED: `c5717be` test: failing tests for route failures, auth and disconnect
4. Task 3 GREEN: `5a56b08` feat: disconnect stops the login and always cleans up

Tracer feedback gate: the plan's `<verify>` (the new route test file plus the full suite) re-ran end to end before Task 2 and passed, so expansion proceeded.

## Deviations from Plan

**1. [Rule 1 - Bug] A stale `connected` word could override a Disconnect**
- **Found during:** Task 3 review of the run loop
- **Issue:** Disconnect sets `off` and wakes the run loop, but the loop only ends its session on the next iteration, so a welcome processed in between could set `connected` after `off`.
- **Fix:** the session's connected callback is now `markConnected`, which does nothing when no tokens are in memory.
- **Files modified:** `plinkathon/twitch.py`
- **Commit:** `5a56b08`

**2. [Rule 1 - Test noise] The fake EventSub logged an error for every client that dropped without a close frame**
- **Found during:** Task 3 (websockets logged "connection handler failed", 1011, whenever the app's session task was cancelled)
- **Fix:** `FakeEventSub.handle` now treats `ConnectionClosed` as a normal end. No production code involved.
- **Files modified:** `tests/fakeeventsub.py`
- **Commit:** `5a56b08`

Task 2's tests were green at their first run: the plan has Task 1 write all of `finishLogin`, so Task 2 had no code left to drive. Mutation checks confirm they guard it (removing the `slow_down` step or the scope check each fails 2 tests). Task 3's seven disconnect and auth tests were RED at `c5717be` as intended; the failure-code tests and the cancel-on-new-Client-ID test were already green because Task 1 had the codes and `clientIdChanged` already cancels a login.

## Assumptions (Tier 2)

| Decision | Why | How to reverse |
|----------|-----|----------------|
| A new Connect replaces a waiting login, but only after the new device code was obtained | A failed Connect should not kill a login that is still good; no await sits between cancelling the old task and creating the new one, so two quick Connects cannot orphan a task | In `TwitchSource.startLogin` move `stopLogin()` above `startDevice` or return a 409 while a login waits |
| Disconnect deletes the file and sets `off` before the best-effort revoke | A slow or failing revoke must never leave a login on disk | Move `revokeQuietly` above `store.clear()` in `TwitchSource.disconnect` |
| Cancel login reuses the disconnect route (UI-SPEC Provisional 4) | One route, safe to repeat, same cleanup | Add a separate cancel route that calls `stopLogin()` only |
| The three routes live in `twitchapi.py` as an `APIRouter`, `app.py` grows by two lines | `app.py` is 280 lines; the router reads `request.app.state.engine`, so no circular import | Move the three functions into `app.py` and use `Depends(getEngine)` |
| The undocumented poll strings (`slow_down`, `access_denied`, `expired_token`) are treated as assumed (research A3) and only `authorization_pending` and `slow_down` continue; any other 400 or other 4xx ends the login | Twitch documents `authorization_pending` and `invalid device code` only; ending on the unknown is the safe side because the device code is single use | Add the word to `pollState` if Twitch turns out to use another one for a case that should keep polling |
| A login only sets `connecting` when no tokens are in memory, and a failed login falls back to `needsLogin` when a login had been lost, else `off` | Connect while already connected must not drop the live status; losing the red pill because someone pressed Connect and walked away would hide a real problem. This refines the plan's plain `off` | Always `setStatus("off")` in `completeLogin`; always `connecting` in `startLogin` |
| A device answer without `interval` defaults to 5 s; `user_code` and `verification_uri` are also hidden in the `DeviceStart` repr | RFC 8628 makes `interval` optional; the link embeds the user code, so neither belongs in a log | Require `interval` in `readDevice`; set `repr=True` on those fields |
| A 200 token answer without both tokens, or any 3xx or 4xx other than the two continue words, ends the login (`ended`) | A consumed device code cannot be polled again | Treat the odd 200 as `retry` |
| Validate being unreachable after approval rejects the login (the device code is already used, so Connect must be pressed again) | One use device code; a retry loop on validate was not asked for | Retry `validateToken` once or twice inside `keepLogin` |
| `finishLogin` takes an extra injected `clock` argument for the epoch times | Deterministic `obtainedAt` and `expiresAt` in tests; `TwitchSource` passes its own clock | Drop the argument and call `epochMs()` directly |
| The fake handler is now async (an `asyncio.sleep(0)` on the token route) | Makes a polling overlap visible in `maxInFlight`; `httpx.MockTransport` supports async handlers | Make it sync and drop the in-flight check |

## Deferred

None new. Carried from earlier plans: the dashboard `placeholder` for the Client ID text input (06-01), and `config.py` and `engine.py` already past 300 lines. `plinkathon/twitch.py` is 218 lines, `twitchauth.py` 218, `twitchapi.py` 47, `app.py` 280.

## Known Stubs

None.

## Threat Flags

None beyond the plan's register. Mitigations present: T-06-09 (router-level `requireAuth`, tests for a missing token and a cross-site Origin on all three routes), T-06-10 (three keys only, device code `repr=False`, fixed failure codes, a sentinel sweep over status, settings, export, public status and stdout), T-06-11 (`belongsToLogin` with four rejection cases tested), T-06-12 (a Twitch 401 gives our 400, tested). No package was added.

## Self-Check: PASSED

- Created and modified files exist: twitchapi.py, twitchauth.py, twitch.py, app.py, faketwitch.py, fakeeventsub.py, test_twitchapi.py, test_twitchauth.py.
- Commits `80b3f35`, `a1f9274`, `c5717be`, `5a56b08` are on the branch (measured with `git rev-list --count` from the ledger base: 4).
- `pytest -q -p no:cacheprovider`: 540 passed, 2 skipped. No em dashes in plinkathon or tests. All source files under 300 lines.
- Not verified (by design): a live login against Twitch. That is owner UAT once a Public app exists.
