---
phase: 06-native-twitch-intake
plan: 06
subsystem: twitch-secrets
tags: [twitch, secrets, sentinel-sweep, smoke-test, frozen-exe, tokens]

requires:
  - phase: 06-02
    provides: TokenSet and TokenStore (tokens.json, discard for another Client ID), repr hiding
  - phase: 06-04
    provides: refresh and validate, the gap object, FakeTwitchApi refresh scripts
  - phase: 06-05
    provides: the Twitch card files served by the app
provides:
  - twitchClient and twitchClientFactory fixtures in tests/conftest.py
  - FakeTwitchApi.issuedSecrets and issuedUserCodes (every device code, token and user code the fake hands out)
  - Exact-value sentinel sweep over every channel across a whole Twitch lifecycle (tests/test_secrets.py)
  - Frozen exe checks: Twitch files served, schema leads with clientId, a foreign tokens.json discarded, tokens.json banned from the zip
affects: [06-07]

actuals:
  tokens: 5500
  tasks: 3
  commits: 4

plan_head_before: 0c73626b2ebdb6371d3125c58a656bd4bcd9933c
plan_head_after: 0eaa62ef5084f71e0f04286c48cf7c4dd2018d77

tech-stack:
  added: []
  patterns:
    - "A sweep looks for the exact values a fake issued, not a guessed pattern, and a mutation that leaks one must fail it"
    - "A WebSocket tap that reads frames on a thread, because TestClient reads block"

key-files:
  created: []
  modified:
    - tests/conftest.py
    - tests/faketwitch.py
    - tests/test_secrets.py
    - tests/test_twitchapi.py
    - packaging/smokeTest.ps1

key-decisions:
  - "The sweep scans every file in the data folder except tokens.json, so settings.json, queue.json and results.jsonl are all covered, and asserts tokens.json is gone after Disconnect"
  - "The user code (FAKECODE) is swept too: it may appear in the connect answer only, nowhere else"
  - "The exe check seeds a token file whose Client ID differs from the empty saved one, which needs no Twitch traffic and proves both the read location and the discard rule"

requirements-completed: [TWI-05, TWI-06]

coverage:
  - id: D1
    description: "A full login, a sub, a forced refresh, a silent drop with its gap and Disconnect leave no device code, access token, refresh token or user code in /api/settings, defaults, /api/public, /api/results, /api/stats, /api/health, the status route, the export, any /ws frame, captured stdout and stderr, or any data file other than tokens.json; every hello and status frame carries one of the five status words"
    requirement: TWI-05
    verification:
      - kind: unit
        ref: "tests/test_secrets.py#testTwitchSecretsReachNoChannel and #testTwitchSecretsStayOutOfExportsAndResults"
        status: pass
    human_judgment: false
  - id: D2
    description: "The connect answer carries only userCode, verificationUri and expiresIn; Disconnect deletes tokens.json and returns the status to off; the gap object holds only start and end"
    requirement: TWI-05
    verification:
      - kind: unit
        ref: "tests/test_secrets.py#testTwitchSecretsReachNoChannel and #testTwitchSecretsStayOutOfExportsAndResults"
        status: pass
    human_judgment: false
  - id: D3
    description: "repr() and str() of TokenSet, DeviceStart and a TwitchSource holding tokens show no secret"
    requirement: TWI-05
    verification:
      - kind: unit
        ref: "tests/test_secrets.py#testTwitchObjectsHideSecretsInRepr"
        status: pass
    human_judgment: false
  - id: D4
    description: "The frozen exe reads tokens.json from its own data folder and deletes one issued for another Client ID, answers status off, and the seeded sentinel is in no API answer, export or log line; the zip never contains tokens.json; the exe serves twitchcard.js, twitchcopy.js, twitchcard.css and its schema lists TwitchSettings.clientId first"
    requirement: TWI-06
    verification:
      - kind: other
        ref: "powershell -NoProfile -File packaging/smokeTest.ps1 -Build (5.1) and pwsh -NoProfile -File packaging/smokeTest.ps1 (7)"
        status: pass
    human_judgment: false

duration: 45min
completed: 2026-12-10
status: complete
---

# Phase 6 Plan 06: Secret sweep and frozen exe check Summary

**An exact-value sentinel sweep proves no Twitch device code, token or user code reaches any API answer, /ws frame, log line, export or data file across login, sub, refresh, gap and Disconnect, and the frozen exe is shown to read and discard `tokens.json` in its own data folder; both PowerShell versions pass the smoke script.**

## Performance

- **Duration:** about 45 min
- **Tasks:** 3 (one tracer, two auto)
- **Files:** 5 changed in 4 commits
- **Suite:** 574 passed, 2 skipped (was 571 passed, 2 skipped)
- **Smoke:** 62 `ok` and 0 `FAIL` in Windows PowerShell 5.1 (with `-Build`) and 62 `ok`, 0 `FAIL` in PowerShell 7, each ending `smoke ok: plinkathon-v0.2.0-windows.zip`; eight checks are new (three static files, schema, status, discard, no leak in answers, no leak in logs) and the zip-contents check now also bans tokens.json

## Accomplishments

- The fake Twitch records every secret it issues, so the sweep checks exact values: the device code, the first login's tokens and the rotated tokens from a refresh.
- `TwitchSweep` gathers 7 GET answers, the export, every `/ws` frame (read on a thread by `WsTap`), console output and every data file, and fails with the name of the channel but never the value.
- Mutation checks: a `print` of the access token after login failed the sweep ("leaked into console"); removing `repr=False` from `refreshToken` failed the repr test. Both mutations were reverted.
- The lifecycle test drives a real refresh (a validate 401 after connect), a landed sub (so `queue.json` and `results.jsonl` exist and are scanned), a silent drop with a gap, and Disconnect.
- The smoke script bans `tokens.json` from the zip, checks the Twitch files and schema, and starts the exe on a scratch data folder seeded with a token file for another Client ID.

## Task Commits

1. Task 1 (tracer): `09dd273` test: a full Twitch login leaks no token or code to any channel
2. Task 2: `8501f04` test: refresh, gap and Disconnect leak nothing and clear the file
3. Task 3: `3b8b6e2` test: the frozen exe handles tokens.json in its own data folder
4. Follow-up: `0eaa62e` test: name the disconnect route in the lifecycle sweep

Tracer feedback gate: the plan's `<verify>` (`tests/test_secrets.py` and `tests/test_twitchapi.py`) passed end to end after Task 1 (34 passed), so expansion proceeded.

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 3 - Blocking] The fake's refresh chain did not follow its own login**
- **Found during:** Task 2
- **Issue:** `FakeTwitchApi.currentRefresh` stayed `fake-refresh-token` after a login issued `fake-refresh-sentinel`, so a refresh after a real login was refused and the status went to needsLogin. Earlier tests only refreshed from seeded files.
- **Fix:** an approved poll answer now sets `currentRefresh` to the refresh token it issued, like Twitch accepting the newest one.
- **Files modified:** tests/faketwitch.py
- **Commit:** 8501f04

**2. [Plan wording] Shared helpers moved to faketwitch.py, not only the two fixtures**
- **Issue:** the sweep needs `waitUntil`, `saveClientId`, `statusOf`, `connected` and the three route paths, which lived in `tests/test_twitchapi.py`. The plan only names the fixtures.
- **Fix:** the fixtures moved unchanged to `tests/conftest.py`; the helpers and paths moved to `tests/faketwitch.py` (its stated purpose is helpers shared by the Twitch tests), and `test_twitchapi.py` imports them. All 20 of its tests still pass.
- **Commit:** 09dd273

**3. [Rule 2 - Scope] The user code is swept as well**
- **Issue:** the plan lists tokens and device codes. The user code is meant for the streamer's eyes but only in the connect answer.
- **Fix:** `issuedUserCodes` is recorded and swept across every other channel.

No leak was found by the sweep: no `plinkathon` module needed a fix.

## Auth gates

None.

## Assumptions

| Assumption | Why | How to reverse |
| :-- | :-- | :-- |
| The data-folder scan skips only `tokens.json` | The token file is the one place a token may live; anything else holding a secret is a leak | Add a name to the filter in `TwitchSweep.dataFiles` |
| A refresh is forced by setting `validateAnswers=[401, 200]` and `validations=0` after connect, with `validateIntervalS=0.2` | It drives the real `validateLoop` path without a clock fake | Use a longer interval and a fake clock |
| The smoke script's seed file is written as a literal JSON string | Avoids `ConvertTo-Json` array and depth differences between 5.1 and 7 | Build it with `ConvertTo-Json -Depth 3` |
| `packaging/smokeTest.ps1` keeps its working-tree line endings (LF here, `autocrlf` true) | The index stores LF for every file and Git applies `eol=crlf` on checkout | None needed |

## Known Stubs

None.

## Not proven here

- Research A10: that the frozen exe verifies the certificate of `wss://eventsub.wss.twitch.tv` and `https://id.twitch.tv` is not proven by this plan. Nothing here contacts Twitch. It stays on the owner UAT list (plan 06-07).
- The check of the exe's token read uses a file for another Client ID (discarded). A token file for the same Client ID would start a connection to the real Twitch, which the smoke test must never do.

## Deferred

None.

## Threat Flags

None. No new endpoints, auth paths or file access were added; only tests and the smoke script changed.

## Self-Check: PASSED

- FOUND: tests/conftest.py (twitchClient), tests/faketwitch.py (issuedSecrets), tests/test_secrets.py (testTwitchSecretsReachNoChannel, testTwitchSecretsStayOutOfExportsAndResults, testTwitchObjectsHideSecretsInRepr), packaging/smokeTest.ps1 (checkTwitchFiles, checkTwitchSeed, tokens.json)
- FOUND commits: 09dd273, 8501f04, 3b8b6e2, 0eaa62e
