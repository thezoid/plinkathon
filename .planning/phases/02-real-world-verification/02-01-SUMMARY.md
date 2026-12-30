---
phase: 02-real-world-verification
plan: 01
subsystem: obs
tags: [obs-websocket, overlay, dashboard, cache]
provides:
  - one ordered queue of OBS requests per connection, forgotten when the connection drops
  - a refused password tried once and named, a missing source named on the OBS tab
  - an open overlay that reloads itself after an upgrade
affects: [02-02, 02-03, 08]
key-files:
  created:
    - tests/fakeobs.py
    - tests/checkUpgrade.py
  modified:
    - plinkathon/obs.py
    - plinkathon/engine.py
    - plinkathon/app.py
    - plinkathon/static/overlay.js
    - plinkathon/static/dashboard.js
    - plinkathon/static/dashboard.css
    - tests/checkHarness.py
    - tests/test_obs.py
    - tests/test_api.py
requirements-completed: []
completed: 2026-12-21
status: complete
---

# Plan 01: OBS client order, a refused login, missing sources and overlays that update themselves

Commits `67ac140` and `5f2b00b`. The research run in a real OBS had shown four faults: landings close together could leave an older text on screen, a wrong password was tried every five seconds for ever, a wrong source name failed in silence, and an overlay left open in OBS kept the old code after an upgrade.

## What changed

* **Order**: requests to OBS go through one queue with one worker for each connection. After a reconnect the queue and the memory of the last text start empty, so the next landing always writes.
* **A refused password** stops the retries until settings are saved or **Fetch OBS sources** is pressed. (Corrected by the phase review: as built here only a changed OBS setting did it. Any save does since `bf00776`.) The top bar says **Check the OBS password**.
* **A missing source** is found when Plinkathon connects and again on each landing. `/api/obs/problems` lists the names and needs the token. The public status carries only a count.
* **Error text** is written by Plinkathon. The library's own text put the address of OBS on the public `/ws`.
* **After an upgrade** the overlay page reloads itself: `hello` carries the version, a page that sees another version reloads once, and the page files are sent with `Cache-Control: no-cache`. The dashboard and the preview do not reload, so unsaved changes stay.

## Decided here (Tier 2)

| Choice | Why | To reverse |
| :-- | :-- | :-- |
| The label **Check the OBS password** for both password errors | The old label sent people to look at the connection | `obsPillText` in `dashboard.js` |
| A page whose first `hello` already comes from the new version stays on the old files | It takes a load in the second between the two servers, and a guard would need the version in the page | Put the version into `overlay.html` |
| The first upgrade from 0.2.0 or older still needs one refresh by hand | The old page does not know the check | None, it is in the past |

## Checks run

| Check | Result |
| :-- | :-- |
| New tests in `test_obs.py` and `test_api.py`, seen failing before the change | 40 passed in the two files |
| `tests/checkUpgrade.py`, two versions on one port, headless Chromium | All 7 lines ok. Without the `no-cache` header it fails, as it should |
| Whole test suite at `5f2b00b` | 639 passed, 2 skipped |
| Two pictures of the **OBS** tab | Looked at: the missing source line and the refused password line read as written |

Real OBS is plan 02.
