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
- **Max feedback latency:** 60 seconds

## Per-Task Verification Map

Task IDs, plans and waves are filled in from the plans.

| Task ID | Plan | Wave | Requirement | Threat Ref | Secure Behavior | Test Type | Automated Command | File Exists | Status |
|---------|------|------|-------------|------------|-----------------|-----------|-------------------|-------------|--------|
| TBD | TBD | TBD | FND-01 | TBD | Data lands only in the resolved folder | unit | `.venv\Scripts\python.exe -m pytest tests/test_paths.py -q` | ❌ W0 | ⬜ pending |
| TBD | TBD | TBD | FND-02 | TBD | Every field with the secret hint is stripped | unit, API | `.venv\Scripts\python.exe -m pytest tests/test_secrets.py -q` | ❌ W0 | ⬜ pending |
| TBD | TBD | TBD | FND-03 | TBD | Only a strict local request skips the token | API | `.venv\Scripts\python.exe -m pytest tests/test_trust.py -q` | ❌ W0 | ⬜ pending |
| TBD | TBD | TBD | VER-05 | N/A | N/A | script check | `powershell -NoProfile -File packaging\checkRunScripts.ps1`, then the same with `pwsh` | ❌ W0 | ⬜ pending |
| TBD | TBD | TBD | REL-02 | N/A | N/A | smoke | `powershell -NoProfile -File packaging\smokeTest.ps1 -Build` | ❌ W0 | ⬜ pending |
| TBD | TBD | TBD | REL-04 | TBD | Zip holds notices and no `data/` folder | smoke | `powershell -NoProfile -File packaging\smokeTest.ps1 -Build` | ❌ W0 | ⬜ pending |

*Status: ⬜ pending · ✅ green · ❌ red · ⚠️ flaky*

## Wave 0 Requirements

- [ ] `tests/test_trust.py` and a `localClient` fixture in `tests/conftest.py` (FND-03)
- [ ] `tests/test_paths.py` (FND-01)
- [ ] `tests/test_secrets.py` (FND-02)
- [ ] `packaging/smokeTest.ps1` and `packaging/checkRunScripts.ps1` (REL-02, REL-04, VER-05)

## Manual-Only Verifications

All phase behaviors have automated verification. A clean Windows 11 machine with Smart App Control is not claimed.

## Validation Sign-Off

- [ ] All tasks have `<automated>` verify or Wave 0 dependencies
- [ ] Sampling continuity: no 3 consecutive tasks without automated verify
- [ ] Wave 0 covers all MISSING references
- [ ] No watch-mode flags
- [ ] Feedback latency < 60s
- [ ] `nyquist_compliant: true` set in frontmatter

**Approval:** pending
