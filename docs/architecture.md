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
| `plinkathon/config.py` | Every setting, as Pydantic models. The dashboard form is generated from this schema |
| `plinkathon/events.py` | `InboundEvent` (forgiving aliases), tier normalization, dedupe, gift batching, bomb suppression, `planDrops` |
| `plinkathon/plinko.py` | Weighted slot pick, peg path for a slot, slot math, pass-through |
| `plinkathon/engine.py` | Queue, presence state machine, launch and land, stats, logs, output dispatch, OBS notifications |
| `plinkathon/outputs.py` | Builds and sends templated HTTP requests with retries and signatures |
| `plinkathon/templates.py` | Result payload shape, `{placeholder}` rendering with context-aware escaping |
| `plinkathon/obs.py` | Minimal obs-websocket v5 client (auth, requests, reconnect) |
| `plinkathon/security.py` | Origin check, local trust, API token |
| `plinkathon/app.py` | HTTP routes and `/ws` |
| `plinkathon/static/overlay.*` | Canvas board, effects, sound, presence animations, live preview hook |
| `plinkathon/static/dashboard.*` | Schema-driven settings, outputs editor, results with delivery status, preview |
| `plinkathon/themes/` | Example theme files, copied to `data/themes` on first run |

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

| File | Written | Notes |
| :-- | :-- | :-- |
| `settings.json` | on save | atomic write. A broken file is moved aside as `settings.broken.json` |
| `queue.json` | on every queue change | atomic write. Balls mid-air at shutdown drop again |
| `results.jsonl` | append only | `landed` lines and `delivery` lines. Recent history and stats rebuild from it on start |
| `themes/*.css` | by the streamer | served at `/themes/<name>.css`, plain file names only |

## Timing model

Fall time is fixed per ball (`dropDurationMs`). The overlay animates the path over that time; the server sleeps the same time and then lands it. Overlays that connect mid-fall skip that ball's animation but still get the `landed` message and feed entry.
