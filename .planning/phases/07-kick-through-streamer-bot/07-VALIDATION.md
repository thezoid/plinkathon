---
phase: "07"
slug: "kick-through-streamer-bot"
status: draft
nyquist_compliant: false
wave_0_complete: false
created: "2026-12-20"
---

# Phase 07: Validation Strategy

> Per-phase validation contract for feedback sampling during execution.

## Test Infrastructure

| Property | Value |
|----------|-------|
| **Framework** | pytest 9.2 in the main checkout's venv |
| **Config file** | `tests/conftest.py` |
| **Quick run command** | `E:/repos/plinkathon/.venv/Scripts/python.exe -m pytest -q -p no:cacheprovider tests/test_kick.py tests/test_core.py tests/test_ledger.py` |
| **Full suite command** | `E:/repos/plinkathon/.venv/Scripts/python.exe -m pytest -q -p no:cacheprovider` |
| **Estimated runtime** | 10 s quick, about 60 s full |

## Sampling Rate

- **After every task commit:** the quick command
- **After every plan wave:** the full suite
- **Before phase verification:** full suite green, frozen exe smoke test in PowerShell 5.1 and 7
- **Max feedback latency:** 60 seconds

## Per-Requirement Verification Map

Task ids are filled in by the validation audit after execution.

| Requirement | Secure Behavior | Test Type | Automated Command | File Exists | Status |
|-------------|-----------------|-----------|-------------------|-------------|--------|
| KICK-01 | Viewer names are escaped by the sender; the shipped C# holds no token | unit and API | `pytest -q tests/test_kick.py` | no, Wave 0 | pending |
| KICK-02 | N/A | unit | `pytest -q tests/test_kick.py` | no, Wave 0 | pending |
| KICK-03 | Kick events cannot spend another source's gift budget | unit | `pytest -q tests/test_kick.py tests/test_ledger.py tests/test_core.py` | no, Wave 0 | pending |

## Wave 0 Requirements

- [ ] `tests/test_kick.py`, written with the behaviour it covers
- [ ] `examples/streamerbotKick.cs`, the source the README test compares against

## Manual-Only Verifications

| Behavior | Requirement | Why Manual | Test Instructions |
|----------|-------------|------------|-------------------|
| The C# action compiles and posts from a real Streamer.bot | KICK-01 | needs the desktop app | build the action from the README, use a Kick trigger's test option, read the Streamer.bot log and the Plinkathon feed |
| Which triggers a real Kick gift fires, and in what order | KICK-03 | needs a live Kick channel | send a gift of 3, read the action history |
| A real import string | KICK-01 | only a real export proves the trigger numbers | export the working action and hand over the string |

## Validation Sign-Off

- [ ] All tasks have an automated verify or a Wave 0 dependency
- [ ] No 3 consecutive tasks without automated verify
- [ ] No watch-mode flags
- [ ] `nyquist_compliant: true` set in frontmatter

**Approval:** pending
