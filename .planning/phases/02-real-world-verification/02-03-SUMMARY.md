---
phase: 02-real-world-verification
plan: 03
subsystem: docs
tags: [records, guide, gate, review]
provides:
  - one gate commit for phases 2 and 8
  - guide pages that say what ran in a real OBS and what was only read
  - owner steps for Streamer.bot and for OBS 33 with its WebSocket server on
key-files:
  modified:
    - docs/handoff.md
    - docs/decisions.md
    - docs/architecture.md
    - docs/guide/
    - .planning/HUMAN-QUEUE.md
requirements-completed: [VER-01, VER-02, VER-03, VER-06]
completed: 2026-12-28
status: complete
---

# Plan 03: records, guide and gate

## What was done

* The guide, the README, the architecture page and the decisions say what the app does now, and "What was checked" on each changed page keeps what ran in OBS apart from what was read.
* Four reviews, each by agents that had not written the code. They found 28 things in the phase, 25 in the fixes and in phase 8, 15 in the fixes of the second and 16 in the fixes of the third, 7 of which the third round had brought in. Two small checks of only the newest commits found 9 more and then 1. One of them was serious: without Python, `run.bat` blamed another window. What became of each is in 02-REVIEW-DISPOSITION.md.
* The OBS runs were repeated at `c0671a0`, on both versions, with the WebSocket server off. The overlay files and `obs.py` are the same since. `engine.py`, `outputs.py` and `config.py` changed after it, only in how results are saved and sent. The gate covers that part, OBS did not run again.
* The gate passed at `089cd5b`.

## The gate at `089cd5b`

| Check | Result |
| :-- | :-- |
| pytest, in four parts | 700 passed, 2 skipped |
| 16 browser scripts in headless Chromium | all exit 0, 0 FAIL: Presets 30, Ghosts 16, MomentsDashboard 28, Moments 34, SlotTable 11, Resend 25, SlotEffects 22, SoundsDashboard 15, Export 23, TwitchCard 77, Sounds 28, Zoom 38, Upgrade 7, GuideShots 22, ReadmeMedia 7, Idle 5 |
| `packaging/smokeTest.ps1 -Build`, Windows PowerShell 5.1, and again in PowerShell 7 | 63 ok, 0 FAIL, both times |
| `packaging/checkRunScripts.ps1`, 5.1.26100.9818 | run.ps1 55 s, run.bat 40 s |
| `packaging/checkRunScripts.ps1`, 7.6.10 | run.ps1 53 s, run.bat 34 s |
| `tests/checkRunRepair.py`, before the gate, on the same scripts | 51 of 51 |
| `run.sh` in a Linux container, Python 3.13, before the gate, on the same script | 8 of 8 |
| gitleaks 8.30.1 over every branch | 399 commits, no leaks |
| Release dry run on GitHub, `e3de2ef`, three commits before | build green, `publish` skipped (run 52352111833) |
| `git status` after | clean |

## The OBS runs at `c0671a0`

| | OBS 30.2.3 | OBS 33.0.3 |
| :-- | :-- | :-- |
| Last line | `finished: 0 failed, 3 not checked` | `finished: 0 failed, 3 not checked` |
| Longest frame of the first ball (limit 200 ms) | 33 ms | 17 ms |
| Most confetti in a flood of 100 jackpots | 600 | 600 |
| Browser processes, widget hidden | 2.7 ms a second | 2.2 |
| Browser processes, on screen, ghost balls off | 2.3 | 2.1 |
| Browser processes, a ghost ball every 8 s | 74.4 | 67.2 |
| Browser processes, no overlay in OBS | 2.6 | 4.2 |

Not checked in these two runs, because they need the WebSocket server: the level in the mixer, texts, clips and custom events, and finding OBS again after a restart. The last run of those was on 30.2.3 at `bf00776`, with 36 ok and nothing left out, and `plinkathon/obs.py` has not changed since. They never ran on 33.0.3.

The server was on for 30.2.3 in earlier runs because its two firewall rules were taken for blocking rules. They allow it. The script now keeps the server off unless a rule blocks the copy or `--allow-websocket` is given.

## Decided here (Tier 2)

| Choice | Why | To reverse |
| :-- | :-- | :-- |
| The last OBS runs go without the WebSocket server | With the rules as they are, other PCs on the network could reach it, and `obs.py` did not change | `--allow-websocket` |
| Waits use a clock that nobody can set, times people read use the clock of the PC | Windows can move the time of day in the middle of a stream | `plinkathon/clock.py` |
| A send is written down before it goes out | Only then can a restart tell a send that was cut off from one that never started | `sendTo` in `engine.py`, decision 4 |

## Not proven

* Streamer.bot, in or out (VER-04). Nothing ran in it. Queue item "2: Streamer.bot sends a sub and gets the result".
* OBS 33 with its WebSocket server on. Queue item "2: OBS 33 with its WebSocket server on".
* What a person hears, and the clicks in the OBS window.
