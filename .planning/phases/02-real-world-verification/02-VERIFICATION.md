---
phase: 02-real-world-verification
verified: 2026-12-28
status: human_needed
score: 3/5 success criteria verified, 1 partly, 1 waiting for the owner
behavior_unverified: 0
overrides_applied: 0
human_verification:
  - test: "A sub from a real Streamer.bot action, and the result back in one (queue item '2: Streamer.bot sends a sub and gets the result')"
    expected: "A ball drops, and the Streamer.bot action gets the seconds that Recent results shows. Variable names that differ from the README are written down"
    why_human: "Streamer.bot is a desktop program with no command line, and the owner's own copy must not be touched"
  - test: "OBS 33 with its WebSocket server on (queue item '2: OBS 33 with its WebSocket server on')"
    expected: "checkObs.py ends with 0 failed and 0 not checked on 33.0.3"
    why_human: "The server listens on every network and Windows asks about its firewall. That answer is the owner's"
  - test: "Listen to a landing sound and a jackpot on a stream or a recording"
    expected: "They are heard once per landing, at a level that fits"
    why_human: "The checks read levels and buffers. Nobody has listened"
---

# Phase 2: Real-world verification, Verification Report

**Phase Goal:** The overlay, the obs-websocket client and the Streamer.bot hand-offs work against the real products on Windows, with product versions recorded and the findings fixed
**Verified:** 2026-12-28, code at `089cd5b`
**Status:** human_needed

The OBS half of the goal is reached. The Streamer.bot half has not been shown: nothing ran in it. The table follows an independent reviewer's check of every requirement at `1a450a4`, brought up to date with the later runs.

## Roadmap success criteria

| # | Criterion | Status | Evidence |
|---|-----------|--------|----------|
| 1 | The overlay in OBS 30 and in current OBS: transparent, entrance, drops, sound, exit, no console errors, versions recorded | VERIFIED, one part open | `checkObs.py` at `c0671a0`: 0 failed on 30.2.3 (Chromium 103.0.5060.134) and 33.0.3 (Chromium 150.0.7871.287). Both are in the handoff. On 33.0.3 the page plays the sound and the level in the mixer was not read. On 30.2.3 it was read at `bf00776` |
| 2 | The idle cost is measured and recorded with the version | VERIFIED | The phase 2 row in the handoff and 02-02 and 02-03 SUMMARY. A still board costs the browser processes 2 to 5 ms a second on both versions, which cannot be told from no overlay at all |
| 3 | Text (GDI+ and FreeType), media, custom event, wrong password, wrong source name, recovery after a restart | PARTLY | All of it on 30.2.3 at `bf00776` (36 ok, 0 not checked). `plinkathon/obs.py` is the same file today. Nothing of it on 33.0.3 |
| 4 | Streamer.bot in and out | NOT VERIFIED | Never run. The request and the event are tested against documentation only |
| 5 | A new version shows without a manual refresh | VERIFIED | Both OBS versions ran 0.0.1 and then 0.0.2 with no refresh by hand. The first upgrade from 0.2.0 needs one refresh, because that version does not know the message yet (decision 25, page 10) |

## Requirements

| Requirement | Status | Note |
|-------------|--------|------|
| VER-01 | met, owner check open | the mixer level in OBS 33 |
| VER-02 | met | |
| VER-03 | met on OBS 30.2.3, owner check open | OBS 33 |
| VER-04 | open | Streamer.bot |
| VER-06 | met | |

## Prohibitions of the plans

| Prohibition | Held |
|-------------|------|
| Never start while an OBS runs, never touch the installed OBS, never use ports 4455, 7474 or 8777, never record or stream | yes. The script refuses, and a reviewer tried the refusals |
| Never start OBS 33 with its server on before the owner says yes | yes |
| Never print ok for something that timed out or was skipped | yes. Skipped parts print `not checked` and are counted |
| Never record a check as run when it was read or skipped | yes after corrections: the first review found four places that said more than had run |
| Never claim criterion 3 for OBS 33 | yes |

One thing was not as planned. The server of OBS 30.2.3 was on in earlier runs because its two firewall rules were taken for blocking rules, and they allow it. For the length of those runs (about 13 minutes each) other PCs on the network could have reached that test copy, behind a password made up for the run. It is off since `c3276f3`.
