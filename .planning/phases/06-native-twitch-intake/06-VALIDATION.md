---
phase: "06"
slug: "native-twitch-intake"
status: validated
nyquist_compliant: true
wave_0_complete: true
created: "2026-12-09"
---

# Phase 6: Native Twitch intake, validation strategy

Per-phase validation contract for feedback sampling during execution. Seeded from `06-RESEARCH.md` (Validation Architecture); the planner fills the per-task map.

## Test Infrastructure

| Property | Value |
|----------|-------|
| **Framework** | pytest (9.2.0 in `.venv`), plain `testSomething` functions, async scenarios via `asyncio.run` as in `tests/test_obs.py` |
| **Config file** | `pyproject.toml` (`testpaths = ["tests"]`), fixtures in `tests/conftest.py` |
| **Quick run command** | `.venv/Scripts/python -m pytest tests/test_twitchmap.py tests/test_tokens.py tests/test_twitchauth.py tests/test_eventsub.py tests/test_twitch.py -q` |
| **Full suite command** | `.venv/Scripts/python -m pytest -q` (baseline 423 passed, 2 skipped) |
| **Estimated runtime** | about 32 seconds (Twitch additions under 8 s) |

Note: use the project `.venv`. On this PC `rtk pytest` collects nothing and the bare `python` fails at `conftest.py` import (user-site FastAPI mismatch).

## Sampling Rate

- **After every task commit:** the quick run command for the module the task touched
- **After every plan wave:** the full suite, plus the em dash check from CLAUDE.md
- **Before `/gsd-verify-work`:** full suite green, `tests/checkTwitchCard.py` screenshots reviewed, frozen exe smoke run in PowerShell 5.1 and 7
- **Max feedback latency:** 40 seconds

## Per-Task Verification Map

Filled by the planner from the requirement map in `06-RESEARCH.md` (TWI-01 to TWI-06 plus UI and the guide page). Every task carries an `<automated>` verify with a `<fails_when>` signal. `tests/test_secrets.py` and `packaging/smokeTest.ps1` exist today, so their rows read "yes".

| Task ID | Plan | Wave | Requirement | Threat Ref | Secure Behavior | Test Type | Automated Command | File Exists | Status |
|---------|------|------|-------------|------------|-----------------|-----------|-------------------|-------------|--------|
| 06-01-01 | 01 | 1 | TWI-02, TWI-05 | T-06-01, T-06-03, T-06-04 | a sub from the fake EventSub becomes a ball; no token in repr or logs; only the five status words | tracer, async e2e | `.venv/Scripts/python.exe -m pytest -q -p no:cacheprovider tests/test_twitch.py` | yes | green |
| 06-01-02 | 01 | 1 | TWI-02 | T-06-04 | every documented payload maps; unknown or malformed payloads give None, never raise | unit (tdd) | `.venv/Scripts/python.exe -m pytest -q -p no:cacheprovider tests/test_twitchmap.py tests/test_twitch.py` | yes | green |
| 06-01-03 | 01 | 1 | TWI-05 | T-06-02, T-06-03, T-06-05 | tokens.json atomic with fsync, foreign or corrupt file deleted, Client ID letters and digits only | unit (tdd) | `.venv/Scripts/python.exe -m pytest -q -p no:cacheprovider tests/test_tokens.py tests/test_twitch.py` | yes | green |
| 06-02-01 | 02 | 2 | TWI-03 | T-06-06 | subscribe plus message of one returning subscriber, and a bot report, count once | tracer, unit | `.venv/Scripts/python.exe -m pytest -q -p no:cacheprovider tests/test_twitchmap.py tests/test_ledger.py tests/test_core.py` | yes | green |
| 06-02-02 | 02 | 2 | TWI-03 | T-06-06, T-06-07 | opt-in switches act only in the window; memory capped at 5000 | unit (tdd) | `.venv/Scripts/python.exe -m pytest -q -p no:cacheprovider tests/test_twitchmap.py` | yes | green |
| 06-02-03 | 02 | 2 | TWI-03 | T-06-06, T-06-08 | gifts from bot and Twitch count once; anonymous gifts never merge; non-Twitch counting unchanged | unit (tdd) | `.venv/Scripts/python.exe -m pytest -q -p no:cacheprovider tests/test_ledger.py tests/test_core.py` | yes | green |
| 06-03-01 | 03 | 2 | TWI-01 | T-06-09, T-06-10 | connect returns only code, link and expiry; approved login validated and saved | tracer, API e2e | `.venv/Scripts/python.exe -m pytest -q -p no:cacheprovider tests/test_twitchapi.py` | yes | green |
| 06-03-02 | 03 | 2 | TWI-01 | T-06-11 | one poll at a time; login kept only for the saved Client ID, a user id and the one scope; no client secret | unit (tdd) | `.venv/Scripts/python.exe -m pytest -q -p no:cacheprovider tests/test_twitchauth.py` | yes | green |
| 06-03-03 | 03 | 2 | TWI-01, TWI-06 | T-06-09, T-06-12 | routes need auth, refuse cross-site Origins, never answer 401 for Twitch; Disconnect deletes tokens.json | API (tdd) | `.venv/Scripts/python.exe -m pytest -q -p no:cacheprovider tests/test_twitchapi.py tests/test_twitch.py` | yes | green |
| 06-04-01 | 04 | 3 | TWI-04 | T-06-16 | silent socket reconnects and the status route shows the gap | tracer, async e2e | `.venv/Scripts/python.exe -m pytest -q -p no:cacheprovider tests/test_eventsub.py tests/test_twitchapi.py` | yes | green |
| 06-04-02 | 04 | 3 | TWI-04 | T-06-13, T-06-14, T-06-16, T-06-17 | hand-off, closes, revocation, 403 and 429 end in the right status; client never sends; TLS left on | async (tdd) | `.venv/Scripts/python.exe -m pytest -q -p no:cacheprovider tests/test_eventsub.py` | yes | green |
| 06-04-03 | 04 | 3 | TWI-04 | T-06-15 | one refresh behind a lock, saved before use; dead login vs network blip; hourly validate | async (tdd) | `.venv/Scripts/python.exe -m pytest -q -p no:cacheprovider tests/test_refresh.py tests/test_eventsub.py` | yes | green |
| 06-05-01 | 05 | 3 | TWI-01, TWI-06 | T-06-19 | Twitch tab reads the real status route; guide link only for https | tracer, browser | `python tests/checkTwitchCard.py --shots <scratch>` | yes | green |
| 06-05-02 | 05 | 3 | TWI-01 | T-06-18, T-06-19 | code kept in page memory only, set as text; every connect failure has fixed copy | browser | `python tests/checkTwitchCard.py --shots <scratch>` | yes | green |
| 06-05-03 | 05 | 3 | TWI-04, TWI-06 | T-06-20 | needs login, unreachable, gap note, Disconnect confirmation, pill, screenshots | browser | `python tests/checkTwitchCard.py --shots <scratch>` | yes | green |
| 06-06-01 | 06 | 4 | TWI-05 | T-06-21 | issued sentinels in no API answer, /ws frame or console output | tracer, API e2e | `.venv/Scripts/python.exe -m pytest -q -p no:cacheprovider tests/test_secrets.py tests/test_twitchapi.py` | yes | green |
| 06-06-02 | 06 | 4 | TWI-05, TWI-06 | T-06-21 | refresh, gap and Disconnect leak nothing; Disconnect removes tokens.json; reprs clean | API (tdd) | `.venv/Scripts/python.exe -m pytest -q -p no:cacheprovider tests/test_secrets.py` | yes | green |
| 06-06-03 | 06 | 4 | TWI-05 | T-06-22 | frozen exe discards a foreign tokens.json in its data folder; zip never ships one | smoke (exe) | `powershell -NoProfile -File packaging/smokeTest.ps1 -Build` and `pwsh -NoProfile -File packaging/smokeTest.ps1` | yes | green |
| 06-07-01 | 07 | 5 | TWI-01 | T-06-23 | guide warns to approve only Plinkathon's code; dashboard link target exists | docs check | `test -f docs/guide/twitch.md` and the em dash grep | yes | green |
| 06-07-02 | 07 | 5 | TWI-01 to TWI-06 | T-06-24, T-06-25 | docs claim no live check that did not run; no home paths | docs check | decision count grep, em dash grep, home path grep | yes | green |
| 06-07-03 | 07 | 5 | TWI-01 to TWI-06 | T-06-24, T-06-25 | phase gate at one commit | full gate | `.venv/Scripts/python.exe -m pytest -q -p no:cacheprovider`, every standalone `tests/check*.py`, smoke in 5.1 and 7, em dash grep, `git status --short` | yes | green |

## Wave 0 Requirements

- [x] `tests/faketwitch.py`: fake token, validate, revoke and Helix endpoints (MockTransport) and a fake EventSub server (`websockets.serve`)
- [x] `tests/fixtures/twitch/*.json` from Twitch's reference pages, with the record in `tests/fixtures/README.md` saying they are documentation shapes, not live captures
- [x] `tests/test_tokens.py`, `tests/test_twitchauth.py`, `tests/test_twitchmap.py`, `tests/test_eventsub.py`, `tests/test_twitch.py`, `tests/test_ledger.py`, `tests/test_refresh.py`, `tests/test_twitchapi.py`, `tests/checkTwitchCard.py` (each created by the plan whose task first needs it; "W0" in the map means the file does not exist yet)
- [x] Injectable endpoints and timings dataclass so tests run in milliseconds
- [x] Framework install: none

## Manual-Only Verifications

| Behavior | Requirement | Why Manual | Test Instructions |
|----------|-------------|------------|-------------------|
| Live device login on the owner's channel | TWI-01 | Needs a real Twitch account and the owner's own Public app | Follow `docs/guide/twitch.md`, paste the Client ID, Connect, approve on Twitch, see Connected |
| Refresh works for a Public client after 4 hours | TWI-04 | A 2025 forum report says Public client refresh may fail; a fake server cannot show it | Stay connected past 4 hours, confirm the status stays Connected and a test sub still drops |
| Real sub, resub and gift payloads | TWI-02 | Fixtures are documentation shapes | Record one real gift bomb if available and add it to the fixtures |
| Card looks and copy | UI | Taste | Review `checkTwitchCard.py` screenshots at 1280 and 560 px |

## Validation Sign-Off

- [x] All tasks have `<automated>` verify or Wave 0 dependencies
- [x] Sampling continuity: no 3 consecutive tasks without automated verify
- [x] Wave 0 covers all missing references
- [x] No watch-mode flags
- [ ] Feedback latency under 40 s (the full suite took 47 s on 2026-12-20)
- [x] `nyquist_compliant: true` set in frontmatter

## Audit Results (2026-12-20, at 6577193)

| Check | Result |
|-------|--------|
| Full pytest suite | 582 passed, 2 skipped |
| `checkTwitchCard.py` | 74 ok, all passed |
| `checkPresets.py`, `checkMomentsDashboard.py`, `checkSoundsDashboard.py` | all passed |
| `smokeTest.ps1 -Build` in 5.1, then 7 | 62 ok, 0 FAIL in each (built at 471423e) |
| Overlay browser checks | last run at 4fdc82a; no file under `static` changed since |

Gaps found: 0. TWI-01 to TWI-06 each have automated tests against fakes. The live Twitch rows stay manual only.

**Approval:** validated 2026-12-20
