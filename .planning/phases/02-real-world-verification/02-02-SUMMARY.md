---
phase: 02-real-world-verification
plan: 02
subsystem: obs
tags: [obs, browser-source, audio, idle-cost, verification]
provides:
  - scripts that check the overlay and the OBS client in a real portable OBS
  - results on OBS 30.2.3 and 33.0.3, with the idle cost
  - an audio device that opens asleep on load, so the first ball does not hang
affects: [02-03, 08]
key-files:
  created:
    - tests/checkObs.py
    - tests/checkObsParts.py
    - tests/checkObsSound.py
    - tests/obsHarness.py
    - tests/obsWindows.py
  modified:
    - plinkathon/static/sound.js
    - plinkathon/static/overlay.js
    - tests/checkSounds.py
requirements-completed: [VER-01, VER-02, VER-03, VER-06]
completed: 2026-12-28
status: complete
---

# Plan 02: the overlay and the OBS client in a real OBS

Commits `01595a6`, `23fa57b` and `df5084a`. `tests/checkObs.py` starts a portable OBS from files and flags, with its own settings and ports, and reads the result from OBS itself, from the page through DevTools, and from pictures.

## The fault it found

With sound on, the first ball of a stream hung on the first peg. The page's first sound opened the Windows audio device while the ball was falling, and the whole page stood still: 354 to 714 ms on a quiet PC, and more than 5 s in one full run. The overlay now opens the device on load and puts it to sleep, a ball wakes it before its first peg, and it sleeps again 20 s after the last sound started (decision 26). As a control, the new check was run on the code before the fix and failed as it should, with longest frames of 1233 and 1717 ms. The output of those control runs was not saved.

## Results

Date 2026-12-28. PC: AMD Ryzen 9 3900X, RTX 3080 Ti, Windows 11 25H2 (build 26200). The full runs were at `df5084a`. Everything but the idle cost ran again at `8330dd3`, after the engine and overlay changed. After the review fixes, all of it ran once more at `bf00776`: `0 failed, 0 not checked` on 30.2.3 (36 ok) and `0 failed, 3 not checked` on 33.0.3 (24 ok, the three need the server), with a longest first frame of 17 and 33 ms.

| Part | OBS 30.2.3 (Chromium 103.0.5060.134, obs-websocket 5.5.2, server on) | OBS 33.0.3 (Chromium 150.0.7871.287, obs-websocket 5.7.6, server off) |
| :-- | :-- | :-- |
| Transparent while hidden, board drawn, clear after the exit | ok, in OBS's own picture of the source | ok, in the page's picture through DevTools. OBS's own picture needs the server |
| Longest frame of the first ball (limit 200 ms) | 17 and 33 ms | 17 and 17 ms |
| Sound | ok, level read in the OBS mixer, 0.165 at volume 100 and 0.082 at 50 | ok in the page. **Not checked:** the level in the mixer, which needs the server |
| Audio device sleeps and wakes, 6 balls | ok, 0 ms delay added | ok, 0 ms delay added |
| Custom keyframes, jackpot zoom, banner, ghost balls, 100 jackpots | ok, OBS late with 0 of 272 and 0 of 338 frames | ok, late frames not read |
| Login, both text kinds, clip, custom event, order, missing source, wrong password, OBS restart | ok | **Not run**, needs the server |
| Upgrade with no refresh (0.0.1 to 0.0.2) | ok | ok |
| Errors from the overlay in the OBS log | none, and a page that throws on purpose was logged | the same |
| Last line | `finished: 0 failed, 0 not checked` | `finished: 0 failed, 1 not checked` |

One earlier run failed: the overlay part on the first start of a freshly unzipped 30.2.3, with a longest frame of 250 ms against the limit of 200. The six runs after it, on both versions, were at 17 or 33 ms. The limit was not raised.

## Idle cost

CPU time in ms per second (1000 is one core), over 60 s for each state, after a ball with sound had landed and 30 s had passed. The canvas was 1280 by 1000 at 60 fps and the source 640 by 900. OBS starts one GPU, one renderer and one utility process for its browser sources. OBS 33 was measured twice.

| State | 30.2.3: OBS / browser | 33.0.3, first: OBS / browser | 33.0.3, second: OBS / browser |
| :-- | :-- | :-- | :-- |
| Widget hidden | 101.0 / 0.3 | 151.3 / 4.2 | 78.9 / 2.4 |
| On screen, ghost balls off | 84.9 / 2.4 | 148.4 / 2.1 | 74.7 / 5.2 |
| On screen, a ghost ball every 8 s | 93.2 / 83.8 | 142.2 / 95.8 | 98.2 / 157.8 |
| Source hidden in OBS, ghost balls on | 76.3 / 1.1 | not run, needs the server | not run |
| No overlay in OBS | 84.6 / 2.3 | 95.8 / 6.7 | 112.0 / 7.1 |

* A still board costs at most 5.2 ms a second, about half a percent of one core. With no overlay at all the browser processes measured 2.3 to 7.1, so it cannot be told from nothing.
* Ghost balls cost 8 to 16 percent of one core while they are on.
* The run at `bf00776` gave the same picture. Browser processes with a still board: 2.4 ms a second on 30.2.3 and 3.4 on 33.0.3 (5.5 and 7.3 with no overlay). With ghost balls: 88.3 and 80.8.
* OBS's own process moves between 75 and 151 with no pattern that follows the overlay. The first run on 33.0.3 looked like 50 ms extra with the overlay loaded, and the second showed the opposite. These numbers do not say what the overlay costs inside that process.

## Decided here (Tier 2)

| Choice | Why | To reverse |
| :-- | :-- | :-- |
| Open the device on load, sleep 20 s after the last sound | Nothing moves on load, and one timer also covers a board that is always on screen | `soundFiles.open` and `restAfterMs` in `sound.js` |
| OBS 33 runs with its WebSocket server off | It listens on every network, so Windows would ask about its firewall. That is the owner's call and in the queue | `--allow-websocket` |
| A longest frame of 200 ms is the limit for the first ball | Above that a viewer sees the ball stop | The limit in `checkObsParts.py` |

## Not proven

* OBS 33 with the WebSocket server on: text, clips, custom events and the mixer level (queue item "2: OBS 33 with its WebSocket server on").
* What a person hears. The checks read levels and buffers.
* The clicks in the OBS window: the scripts write the scene file.
