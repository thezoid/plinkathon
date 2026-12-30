---
phase: "04"
slug: bigger-moments
status: validated
nyquist_compliant: true
wave_0_complete: true
created: "2026-12-09"
---

# Phase 4: Bigger moments, validation

Audit of the finished phase (State B: rebuilt from the plans and summaries). Every requirement and success criterion maps to an automated check that was run in this audit. No gap needed a new test, so no test or implementation file changed.

## Test Infrastructure

| Property | Value |
|----------|-------|
| Framework | pytest (server) and scripted Playwright in headless Chromium (overlay and dashboard) |
| Config file | `pyproject.toml`; browser scripts are `tests/check*.py`, not collected by pytest |
| Quick run command | `.venv/Scripts/python.exe -m pytest -q -p no:cacheprovider tests/test_moments.py tests/test_keyframes.py` |
| Full suite command | `.venv/Scripts/python.exe -m pytest -q -p no:cacheprovider` |
| Browser command | `python tests/<script>.py --shots <folder>` with the system Python that has Playwright |
| Estimated runtime | pytest about 17 s; each browser script under about 1 minute (`checkIdle.py` measures for a fixed window) |

Browser scripts start their own server on a scratch data folder and a free port and stop it by handle.

## Sampling Rate

- After every task commit: quick run command.
- After every plan wave: full suite command plus the browser script for that wave.
- Before verify-work: full suite green and the five browser scripts passing.

## Per-Task Verification Map

| Task ID | Requirement | Behavior | Test type | Automated command | Status |
|---------|-------------|----------|-----------|-------------------|--------|
| 04-01-01..03 | MOM-04 | Bad JSON, `url(`, separate scale, unsupported property refused on save with a plain message; hand-edited or imported bad keyframes are cleared and the file loads; Custom with no keyframes is refused or falls back to fade | unit, API | `pytest tests/test_keyframes.py tests/test_api.py -k "eyframe"` | green |
| 04-02-01..03 | MOM-01 | At or above the threshold the server picks the big sequence, a longer pause, one announcement; no ball launches before the entrance ends (fake clock); gift batches count every sub, custom events never big; queue order, restart replay, and `/ws` public fields only | unit, API | `pytest tests/test_moments.py tests/test_core.py tests/test_api.py -k "ig or ntrance or oment"` | green |
| 04-03-01..03 | MOM-01, MOM-04 | Overlay plays the big entrance, banner before the ball, custom keyframes as written, broken keyframes fall back to a fade and the board still appears, no third-party request | browser | `python tests/checkMoments.py` (34 ok) | green |
| 04-04-01..03 | MOM-02 | Ghost balls roll at the interval only while shown and idle; no name tag, sound, feed entry or output; results, stats, queue, presence and auto-hide unchanged; idle cost with ghosts off is near zero | unit, browser | `pytest tests/test_moments.py -k "host or ttract"`; `python tests/checkGhosts.py` (16 ok); `python tests/checkIdle.py` | green |
| 04-05-01..03 | MOM-04 | Dashboard check line shows the server's message, handles empty, stale and failed checks; only checked text reaches the preview; timeline big row and Play big entrance | browser | `python tests/checkMomentsDashboard.py` (23 ok) | green |
| 04-06-01..02 | MOM-03 | Jackpot zooms toward the winning slot and returns; no zoom with Reduce motion or the toggle off; one zoom per jackpot gap; edge slots stay inside the board | browser | `python tests/checkZoom.py` (38 ok) | green |
| 04-07-01..03 | MOM-01..04 | Frozen exe serves the new scripts and refuses a bad keyframe with the same message; docs updated; phase gate | build smoke, full suite | full suite command; recorded in `04-07-SUMMARY.md` | green (exe build not rerun in this audit) |

## Success Criteria Coverage

| Criterion | Covered by | Result |
|-----------|-----------|--------|
| 1. Threshold gives alternate entrance, longer pause, banner; small events normal; no launch before entrance ends | `tests/test_moments.py` (fake clock), `checkMoments.py` | green |
| 2. Ghost balls at the interval while shown and idle; no tag, sound or output; results, outputs, auto-hide unchanged; idle cost near zero | `tests/test_moments.py` ghost tests (`testGhostsChangeNothingThatCounts` asserts no outputs, unchanged stats, queue, presence), `checkGhosts.py`, `checkIdle.py` | green; idle cost measured in headless Chromium, not OBS (stated in the script's first output line and in `docs/handoff.md`) |
| 3. Jackpot zoom, none with Reduce motion | `checkZoom.py` | green |
| 4. Paste, preview, plain message for invalid; bad file cannot hide the board | `tests/test_keyframes.py`, `checkMomentsDashboard.py`, `checkMoments.py` | green |

## Wave 0 Requirements

Existing infrastructure covers all phase requirements. No stubs were needed.

## Manual-Only Verifications

| Behavior | Requirement | Why manual | Test instructions |
|----------|-------------|------------|-------------------|
| Looks and feel: banner, ghost faintness, zoom, copy | MOM-01..03 | Visual taste; scripts save screenshots but do not judge them | Owner UAT list in `04-07-SUMMARY.md` |
| Big entrance, banner, ghosts, zoom and custom keyframes inside OBS 30 (Chromium 103) | MOM-01..04 | OBS is not installed; Phase 2 owns it | `docs/handoff.md` item 8 |
| Idle cost with ghost balls off and on in OBS | MOM-02 | Measured in headless Chromium only; ghost-on cost is high (about 137 to 141 ms/s) and is logged as a follow-up in the handoff | Reuse `checkIdle.py` `measureWindow` against OBS in Phase 2 |

## Audit Results (2026-12-09)

| Check | Result |
|-------|--------|
| `pytest -q -p no:cacheprovider` | 356 passed, 2 skipped |
| `checkMoments.py` | 34 ok, all passed |
| `checkMomentsDashboard.py` | 23 ok, all passed |
| `checkGhosts.py` | 16 ok, all passed |
| `checkIdle.py` | 5 ok, all passed |
| `checkZoom.py` | 38 ok, all passed |

Gaps found: 0. Escalated: 0.

## Validation Sign-Off

- [x] All requirements and success criteria have an automated check that was run
- [x] No three consecutive tasks without an automated check
- [x] Wave 0 not needed
- [x] No watch-mode flags
- [x] `nyquist_compliant: true` set

**Approval:** approved 2026-12-09

_Auditor: gsd-nyquist-auditor_
