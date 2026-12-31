---
phase: "02"
slug: "real-world-verification"
status: validated
nyquist_compliant: true
wave_0_complete: true
created: "2026-12-28"
---

# Phase 2: Validation Strategy

> Which check would notice if a result of this phase broke again.

## Test Infrastructure

| Property | Value |
|----------|-------|
| **Quick run command** | `E:/repos/plinkathon/.venv/Scripts/python.exe -m pytest -q -p no:cacheprovider tests/test_obs.py tests/test_delivery.py` |
| **Full suite command** | `E:/repos/plinkathon/.venv/Scripts/python.exe -m pytest -q -p no:cacheprovider` |
| **Browser scripts** | `PLINKATHON_PYTHON=E:/repos/plinkathon/.venv/Scripts/python.exe python tests/<script>.py` |
| **Real OBS** | `E:/repos/plinkathon/.venv/Scripts/python.exe tests/checkObs.py --obs local/obs30`, about 13 minutes, with no other OBS running |

## Requirement to check

| Requirement | Runs in every test run | Runs in a real OBS | Only a person |
|-------------|------------------------|--------------------|---------------|
| VER-01 overlay in OBS | `checkSounds.py`, `checkMoments.py`, `checkZoom.py`, `checkGhosts.py` in Chromium | `checkObs.py`, overlay and moments | the mixer of OBS 33, what is heard |
| VER-02 idle cost | `checkIdle.py`: no frames while nothing moves | `checkObs.py`, idle | none |
| VER-03 texts, clips, events, login | `test_obs.py` against `fakeobs.py` | `checkObs.py`, actions (needs the server) | the same in OBS 33 |
| VER-04 Streamer.bot | `test_presets.py` for the request, `test_api.py` for the event | none | all of it |
| VER-06 upgrade without a refresh | `checkUpgrade.py`, `test_api.py` | `checkObs.py`, upgrade | none |

## Behavior added by the reviews

| Behavior | Check |
|----------|-------|
| A send that a restart cut off is shown, can be sent again, and is not sent twice by itself | `test_delivery.py` |
| A landing costs nothing extra while the queue file is in use | `test_delivery.py` |
| No result and no waiting ball is lost while `results.jsonl` or `queue.json` is in use | `test_delivery.py` |
| An address that moved is a failed send, and a login redirect after a taken request is not | `test_delivery.py` |
| The run scripts repair a broken `.venv`, refuse an old Python, and only one window sets up | `tests/checkRunRepair.py` by hand on Windows, `test_runscripts.py` for the version check |
| A clock that is set forward changes no wait | `test_delivery.py` |
| An odd header never raises | `test_delivery.py` |
| No page asks another site for a script | `test_api.py` |
| An import keeps the token, passwords, OBS address and Twitch Client ID of this PC | `checkExport.py` |
| The audio device sleeps, wakes and never piles up sounds | `checkSounds.py`, `checkObs.py` |

**Known blind spots:** `checkObs.py` does not run by itself, because it needs a portable OBS and a quiet PC. `tests/checkRunRepair.py` and `packaging/checkRunScripts.ps1` are run by hand too, because they start real windows and take minutes. `run.sh` was checked in a Linux container by hand, with no script kept.

## Manual-Only Verifications

| Behavior | Requirement | Queue item |
|----------|-------------|------------|
| A sub from Streamer.bot drops a ball and the seconds come back | VER-04 | "2: Streamer.bot sends a sub and gets the result" |
| Texts, clips, events and the mixer level in OBS 33 | VER-01, VER-03 | "2: OBS 33 with its WebSocket server on" |

**Approval:** validated on 2026-12-28 by the autonomous session
