---
phase: "01"
slug: "foundations-and-windows-download"
status: draft
nyquist_compliant: false
wave_0_complete: false
created: "2026-12-08"
---

# Phase 01: Validation Strategy

> Per-phase validation contract for feedback sampling during execution.

## Test Infrastructure

| Property | Value |
|----------|-------|
| **Framework** | pytest 9.2.0 in the project `.venv` |
| **Config file** | `pyproject.toml` |
| **Quick run command** | `.venv\Scripts\python.exe -m pytest -q` (the `pytest` on PATH is a different Python) |
| **Full suite command** | quick command, then `powershell -NoProfile -File packaging\smokeTest.ps1 -Build` once packaging exists |
| **Estimated runtime** | ~5 seconds quick, ~60 seconds full |

## Sampling Rate

- **After every task commit:** run the quick command
- **After every plan wave:** run the full suite command once `packaging/` exists
- **Before `/gsd-verify-work`:** full suite must be green
- **Max feedback latency:** 60 seconds for the quick command. The first zip build and the fresh clone check take a few minutes, because they install packages

## Per-Task Verification Map

A task ID is phase, plan, task. Commands run from the checkout root and use forward slashes, so they work in Git Bash and in PowerShell.

| Task ID | Plan | Wave | Requirement | Threat Ref | Secure Behavior | Test Type | Automated Command | File Exists | Status |
|---------|------|------|-------------|------------|-----------------|-----------|-------------------|-------------|--------|
| 01-01-01 | 01 | 1 | FND-03 | T-01-01, T-01-02, T-01-03 | The real server lets only a strict local request skip the token | end to end | `.venv/Scripts/python.exe -m pytest tests/test_trust.py -q` | ❌ W0 | ⬜ pending |
| 01-01-02 | 01 | 1 | FND-03 | T-01-01, T-01-02, T-01-03, T-01-05 | Each condition is checked alone, and normal local use stays token-free | API | `.venv/Scripts/python.exe -m pytest -q` | ❌ W0 | ⬜ pending |
| 01-02-01 | 02 | 1 | FND-02 | T-01-06, T-01-07, T-01-08, T-01-10 | Every field with the secret hint and every header value is stripped | unit, API | `.venv/Scripts/python.exe -m pytest tests/test_secrets.py -q` | ❌ W0 | ⬜ pending |
| 01-02-02 | 02 | 1 | FND-02 | T-01-07, T-01-08, T-01-09 | The dashboard export has no secrets, and import adds no saved header values | API, browser | `.venv/Scripts/python.exe -m pytest tests/test_secrets.py -q`, then `python tests/checkExport.py` | ❌ W0 | ⬜ pending |
| 01-02-03 | 02 | 1 | FND-02 | T-01-11 | The themes folder path needs access | API | `.venv/Scripts/python.exe -m pytest -q` | ✅ | ⬜ pending |
| 01-03-01 | 03 | 2 | FND-01 | T-01-14, T-01-15 | Data lands only in the resolved folder | unit, end to end | `.venv/Scripts/python.exe -m pytest tests/test_paths.py -q` | ❌ W0 | ⬜ pending |
| 01-03-02 | 03 | 2 | FND-01, REL-02 | T-01-12, T-01-13 | A second copy or an unwritable folder stops the start and changes no data | unit, end to end | `.venv/Scripts/python.exe -m pytest -q` | ❌ W0 | ⬜ pending |
| 01-04-01 | 04 | 3 | REL-02 | T-01-17, T-01-20, T-01-SC | The exe is built from pinned versions that pass the tests | smoke | `powershell -NoProfile -File packaging/smokeTest.ps1 -Build` | ❌ W0 | ⬜ pending |
| 01-04-02 | 04 | 3 | REL-04 | T-01-16, T-01-18, T-01-19 | The zip holds license, exact source and notices, and no user data | smoke | `powershell -NoProfile -File packaging/smokeTest.ps1 -Build` | ❌ W0 | ⬜ pending |
| 01-04-03 | 04 | 3 | REL-02, FND-01 | T-01-02, T-01-12, T-01-20 | The exe follows the folder order and the trust rule, and never touches real data | smoke | `powershell -NoProfile -File packaging/smokeTest.ps1 -Build`, then `pwsh -NoProfile -File packaging/smokeTest.ps1` | ❌ W0 | ⬜ pending |
| 01-05-01 | 05 | 4 | VER-05, FND-01 | T-01-23 | The check stops and deletes only what it made | script check | `powershell -NoProfile -File packaging/checkRunScripts.ps1`, then the same with `pwsh` | ❌ W0 | ⬜ pending |
| 01-05-02 | 05 | 4 | FND-01, FND-02, FND-03, REL-02, REL-04 | T-01-04, T-01-22 | The docs name what the trust rule can't see | text check | the `grep` chain in the plan, which ends with `docs ok` | ✅ | ⬜ pending |
| 01-05-03 | 05 | 4 | all six | T-01-21, T-01-22 | Recorded results hold no personal data and only what was run | full suite | test suite, `python tests/checkExport.py`, smoke test with `-Build`, Docker check, `gitleaks git --no-banner --redact .` | ✅ | ⬜ pending |

*Status: ⬜ pending · ✅ green · ❌ red · ⚠️ flaky*

## Wave 0 Requirements

There is no separate Wave 0. Each task below writes its test or check first and then the code.

- [ ] `tests/test_trust.py`, and the `startServer` and `localClient` fixtures in `tests/conftest.py` (FND-03): tasks 01-01-01 and 01-01-02
- [ ] `tests/test_secrets.py` and `tests/checkExport.py` (FND-02): tasks 01-02-01 and 01-02-02
- [ ] `tests/test_paths.py` (FND-01): task 01-03-01
- [ ] `packaging/smokeTest.ps1` (REL-02, REL-04): task 01-04-01
- [ ] `packaging/checkRunScripts.ps1` (VER-05): task 01-05-01

## Manual-Only Verifications

All phase behaviors have automated verification. A clean Windows 11 machine with Smart App Control is not claimed.

## Validation Sign-Off

- [x] All tasks have `<automated>` verify or Wave 0 dependencies
- [x] Sampling continuity: no 3 consecutive tasks without automated verify
- [x] Wave 0 covers all MISSING references (the plans have none)
- [x] No watch-mode flags
- [ ] Feedback latency < 60s
- [ ] `nyquist_compliant: true` set in frontmatter

**Approval:** pending
