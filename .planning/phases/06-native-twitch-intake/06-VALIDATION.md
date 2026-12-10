---
phase: "06"
slug: "native-twitch-intake"
status: draft
nyquist_compliant: false
wave_0_complete: false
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

Filled by the planner from the requirement map in `06-RESEARCH.md` (TWI-01 to TWI-06 plus UI and the guide page). Every task carries an `<automated>` verify.

| Task ID | Plan | Wave | Requirement | Threat Ref | Secure Behavior | Test Type | Automated Command | File Exists | Status |
|---------|------|------|-------------|------------|-----------------|-----------|-------------------|-------------|--------|
| 06-xx-xx | xx | x | TWI-xx | T-06-xx | see plan | see plan | see plan | W0 | pending |

## Wave 0 Requirements

- [ ] `tests/faketwitch.py`: fake token, validate, revoke and Helix endpoints (MockTransport) and a fake EventSub server (`websockets.serve`)
- [ ] `tests/fixtures/twitch/*.json` from Twitch's reference pages, with the record in `tests/fixtures/README.md` saying they are documentation shapes, not live captures
- [ ] `tests/test_tokens.py`, `tests/test_twitchauth.py`, `tests/test_twitchmap.py`, `tests/test_eventsub.py`, `tests/test_twitch.py`
- [ ] Injectable endpoints and timings dataclass so tests run in milliseconds
- [ ] Framework install: none

## Manual-Only Verifications

| Behavior | Requirement | Why Manual | Test Instructions |
|----------|-------------|------------|-------------------|
| Live device login on the owner's channel | TWI-01 | Needs a real Twitch account and the owner's own Public app | Follow `docs/guide/twitch.md`, paste the Client ID, Connect, approve on Twitch, see Connected |
| Refresh works for a Public client after 4 hours | TWI-04 | A 2025 forum report says Public client refresh may fail; a fake server cannot show it | Stay connected past 4 hours, confirm the status stays Connected and a test sub still drops |
| Real sub, resub and gift payloads | TWI-02 | Fixtures are documentation shapes | Record one real gift bomb if available and add it to the fixtures |
| Card looks and copy | UI | Taste | Review `checkTwitchCard.py` screenshots at 1280 and 560 px |

## Validation Sign-Off

- [ ] All tasks have `<automated>` verify or Wave 0 dependencies
- [ ] Sampling continuity: no 3 consecutive tasks without automated verify
- [ ] Wave 0 covers all missing references
- [ ] No watch-mode flags
- [ ] Feedback latency under 40 s
- [ ] `nyquist_compliant: true` set in frontmatter

**Approval:** pending
