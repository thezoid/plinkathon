# Architecture

One Python process. FastAPI serves the overlay, the dashboard, the HTTP API and a read-only WebSocket, and holds a long-running `Engine` that owns all state.

## Flow of one sub

```mermaid
flowchart LR
  bot[Streamer.bot, SAMMI, script] -->|POST /api/events or GET /api/hook| intake[EventIntake: dedupe, gift grouping]
  intake --> plan[planDrops: base time, split or group]
  plan -->|rollDrop: result decided now| queue[(queue.json)]
  queue -->|presence shown| launch[launchReady]
  launch -->|drop msg| ws[/ws overlays/]
  launch -->|fireOn drop| outputs
  launch -->|after fall time| land[land]
  land -->|landed msg| ws
  land -->|fireOn land| outputs[OutputDispatcher: templated HTTP, retries, HMAC]
  land --> obs[OBS: text, media, CustomEvent]
  land --> log[(results.jsonl)]
  outputs --> timer[The streamer's timer or bot]
```

When the board is off, or the queue is past `maxQueuedBalls`, `resolve()` settles the result instantly (no animation) and it goes out the same way, marked `instant`.

Per-slot effects (landing sound, confetti, number color) are looked up by `slotIndex` in the overlay when the ball lands. They never enter the roll or `queue.json` (see Slot effects below).

## Widget presence

The server owns whether the widget is on screen, so every overlay agrees and outputs never fire before viewers can see the ball.

```mermaid
stateDiagram-v2
  [*] --> hidden
  hidden --> entering: balls queued, a landing, or peek
  exiting --> entering: new activity mid-exit
  entering --> shown: entranceTotalMs elapsed
  shown --> exiting: idle for holdAfterMs
  exiting --> hidden: exitTotalMs elapsed
```

`launchReady()` does nothing unless presence is `shown`. With `autoHide` off, presence is always `shown`. The overlay receives `widget` messages (`enter`, `exit`, `shown`) and plays the configured effect with the Web Animations API, continuing from mid-animation if interrupted.

## Modules

| File | Responsibility |
| :-- | :-- |
| `plinkathon/__main__.py` | `python -m plinkathon` and the exe: prints the data folder, checks the folder, then binds the port and keeps that socket for uvicorn, all before the app is imported, then runs uvicorn with the app object and proxy headers off. Ctrl+C at any point returns normally (exit 0), and a start that never finished exits 3, as `uvicorn.run` does. `PLINKATHON_HOST=::` takes IPv4 clients too off Windows and stays IPv6 only on Windows, the OS defaults uvicorn's own bind kept |
| `plinkathon/paths.py` | Where data lives, decided once at start. The only module that checks whether this is the exe |
| `plinkathon/config.py` | Every setting, as Pydantic models. The dashboard form is generated from this schema |
| `plinkathon/filenames.py` | The one plain file name rule for theme and sound files (`fileNameProblem`), decided from the name alone with no filesystem access, and the plain sentences for each way a name breaks it |
| `plinkathon/redact.py` | Removes what the schema marks secret (the `secret` widget, `secretPart`), for exports and defaults. No hand-kept list |
| `plinkathon/events.py` | `InboundEvent` (forgiving aliases), tier normalization, dedupe, gift batching, bomb suppression, `planDrops` |
| `plinkathon/plinko.py` | Weighted slot pick, peg path for a slot, slot math, pass-through |
| `plinkathon/engine.py` | Queue, presence state machine, launch and land, stats, logs, output dispatch, OBS notifications |
| `plinkathon/outputs.py` | Builds and sends templated HTTP requests with retries and signatures |
| `plinkathon/templates.py` | Result payload shape, `{placeholder}` rendering with context-aware escaping |
| `plinkathon/sounds.py` | Lists `data/sounds`, gives each file a status (`ok`, `tooBig`, `notAudio`, `tooLong`, `badName`), reads clip length from the WAV and Ogg headers, and `findSound`, the one place that decides what `/sounds/{name}` serves. Holds the limits (2 MB, 15 seconds, 60 files) |
| `plinkathon/obs.py` | Minimal obs-websocket v5 client (auth, requests, reconnect) |
| `plinkathon/security.py` | Origin check, local trust, API token |
| `plinkathon/app.py` | HTTP routes and `/ws` |
| `plinkathon/static/overlay.*` | Canvas board, effects, sound, presence animations, live preview hook |
| `plinkathon/static/dashboard.*` | Schema-driven settings, outputs editor, results with delivery status, preview |
| `plinkathon/static/sound.js` | `soundFiles`: fetch, check, decode, cache and play sound files from `/sounds/{name}`, and the page's one `AudioContext`. Shared by the overlay and the dashboard's Play sound. Applies the 15 second limit again after decoding |
| `plinkathon/static/landing.js` | Pure functions that turn the current config and a landing slot into choices: the slot, the sound choices in fallback order, whether to throw confetti, the number color |
| `plinkathon/static/soundfield.js` | The dashboard's sound file field: file list from `/api/sounds`, status line, Play sound (it reads the volume fields, it does not draw them) |
| `plinkathon/static/slotdetail.js` | The Board tab's Show effects row under each slot: landing sound, confetti, number color |
| `plinkathon/themes/` | Example theme files, copied to `data/themes` on first run |
| `packaging/` | Windows zip: `build.ps1` (PyInstaller, one folder, console, no UPX), `smokeTest.ps1` (proves the zip), `checkRunScripts.ps1` (proves `run.ps1` and `run.bat` from a fresh clone), the lock file, notices. Build tools only, never an app dependency |

## `/ws` messages

All JSON with a `type`. Public: no secrets, no URLs, no delivery error text.

| type | When | Payload |
| :-- | :-- | :-- |
| `hello` | on connect | `config` (public view), `recent`, `status`, `stats`, `presence` |
| `config` | settings saved | `config` |
| `widget` | presence changes | `state`: `enter`, `exit`, `shown` |
| `drop` | a ball launches | `drop`: result fields plus `path`, `slotCount`, `durationMs` |
| `landed` | a result settles | `entry`, `stats` |
| `delivery` | an output answered | `dropId`, `target`, `ok`, `status` |
| `status` | periodically and on change | OBS state, overlay count, queue, failing outputs |

Clients identify with `?role=overlay|preview|dashboard|client`. Only `overlay` counts toward "overlays open".

## Data files

The folder is chosen once by `paths.py` when the app starts, and printed. Order: `PLINKATHON_DATA` if set; for the exe, a `data` folder next to it if one exists, otherwise `%LOCALAPPDATA%\Plinkathon`; for the Python install, `data` in the current folder (the project's folder when started with `run.bat`, `run.ps1` or `run.sh`). Docker sets `PLINKATHON_DATA=/data`.

| File | Written | Notes |
| :-- | :-- | :-- |
| `settings.json` | on save | atomic write. A broken file is moved aside as `settings.broken.json` |
| `queue.json` | on every queue change | atomic write. Balls mid-air at shutdown drop again |
| `results.jsonl` | append only | `landed` lines and `delivery` lines. Recent history and stats rebuild from it on start |
| `themes/*.css` | by the streamer | served at `/themes/<name>.css`, plain file names only |
| `sounds/*.wav`, `sounds/*.ogg` | by the streamer | created empty at start. Served at `/sounds/<name>` when the name is plain and the file passes the size and length limits, listed by `/api/sounds` |

## Local trust

`isLocal` in `security.py` decides whether a request may skip the token (when `allowLocalWithoutToken` is on). It looks at that one request and remembers nothing. All four must hold:

1. the client address is a loopback address
2. the Host header is exactly `127.0.0.1`, `localhost` or `[::1]`, with an optional port
3. no forwarded or proxy header is present (`Forwarded`, `Via`, `X-Real-IP`, `CF-Connecting-IP`, anything starting with `X-Forwarded-` and the others listed in `forwardedHeaders`)
4. the Origin is not `null`

`__main__.py` starts uvicorn with `proxy_headers=False`, so `request.client` is always the real TCP peer and no `X-Forwarded-For` or `FORWARDED_ALLOW_IPS` setting can rewrite it. A tunnel that sends `localhost` as the host and adds no header passes all four tests. The code cannot see it, which is why the setting text tells people to turn the setting off for tunnels.

## Slot effects

Each slot carries an optional landing sound, confetti choice and number color. The overlay reads them from its current config by `slotIndex` at the moment the ball lands, in `landingEffects` (animated landings and instant results alike). They never enter the roll, the `drop` message or `queue.json`, so a change saved while balls wait applies to those balls, and a result is the same with or without effects. A `slotIndex` that is null or past the end of the board gets an empty slot, so defaults apply.

## Timing model

Fall time is fixed per ball (`dropDurationMs`). The overlay animates the path over that time; the server sleeps the same time and then lands it. Overlays that connect mid-fall skip that ball's animation but still get the `landed` message and feed entry.
