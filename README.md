# Plinkathon

A plinko board for subathons. Every sub drops a ball, the slot it lands in multiplies the time that sub is worth, and the result goes to the subathon timer you already use.

Plinkathon doesn't keep a timer. It's the fun part in the middle:

```
Streamer.bot, SAMMI, Firebot, a script   ->   Plinkathon (board on stream)   ->   your timer, your bot, anything with an HTTP endpoint
            sub, resub, gift bomb                  ball drops, lands on 2x                   "add 120 seconds for PixelPanda"
```

* OBS browser source with a high-fidelity board: peg wobble, name tags on balls, bigger balls for gift bombs, jackpot confetti and fanfare, synthesized sound
* The widget can hide when idle and animate in (pop, slide, drop, flip and more) before the first ball falls, then leave on its own
* Gift bombs drop **one** ball worth the whole batch (or split into several)
* Results go out as templated HTTP requests, with presets for Streamer.bot and plain webhooks, signed with HMAC, retried and resendable
* Everything is configurable from a dashboard with a live preview of unsaved changes
* Runs on your PC. No accounts, no cloud, no telemetry, no third-party requests

## Quick start

You need Python 3.10 or newer.

| System | Run |
| :-- | :-- |
| Windows | double-click `run.bat`, or `.\run.ps1` in PowerShell |
| macOS, Linux | `./run.sh` |
| Any, with pip | `pip install .` then `plinkathon` |
| Docker | `docker compose up -d` |

The dashboard opens at <http://127.0.0.1:8777/dashboard>. Press **Sub** under **Try it** and watch the preview.

## Add it to OBS

1. Sources, add **Browser**. URL `http://127.0.0.1:8777/overlay`, width `640`, height `900`.
2. Tick **Control audio via OBS** if you want the sound effects in your mix.
3. Leave **Shutdown source when not visible** off.
4. Press **Show on stream for 10 s** in the dashboard to see where it sits while you position it.

| URL | Shows |
| :-- | :-- |
| `/overlay` | Board with recent drops |
| `/overlay?only=board` | Board only |
| `/overlay?only=feed` | Recent drops only |
| `/overlay?demo&bg` | A loop of fake drops in your current look. Nothing is sent anywhere |
| add `&mute` | No sound |

## Send events in

### Streamer.bot

Make one action per trigger with a **Network > Fetch URL** sub-action. The dashboard's **API access** tab has these with your token filled in.

| Trigger | URL |
| :-- | :-- |
| Twitch Subscription | `http://127.0.0.1:8777/api/hook?type=sub&user=%user%&tier=%tier%&token=TOKEN` |
| Twitch Resubscription | `http://127.0.0.1:8777/api/hook?type=resub&user=%user%&tier=%tier%&token=TOKEN` |
| Twitch Gift Bomb | `http://127.0.0.1:8777/api/hook?type=gift&user=%user%&tier=%tier%&count=%gifts%&token=TOKEN` |
| Twitch Gift Subscription | `http://127.0.0.1:8777/api/hook?type=gift&user=%user%&tier=%tier%&fromBomb=%fromGiftBomb%&token=TOKEN` |

Variable names match recent Streamer.bot versions. If one comes through empty, check that trigger's variable list. Tier values like `1000`, `Tier 1` and `prime` are all understood.

### Anything else

```bash
curl -X POST http://127.0.0.1:8777/api/events \
  -H "Content-Type: application/json" \
  -d '{"type": "gift", "user": "alice", "tier": "1", "count": 5}'
```

| Field | Values | Notes |
| :-- | :-- | :-- |
| `type` | `sub`, `resub`, `gift`, `custom` | `giftbomb`, `tip`, `bits` and similar map automatically |
| `user` | text | also `username`, `userName`, `name`, `gifter` |
| `tier` | `1`, `2`, `3`, `prime` | also `1000`, `Tier 2` |
| `count` | 1 to 10000 | also `gifts`, `amount`, `quantity` |
| `seconds` | number | `custom` only: base time before the board |
| `fromBomb` | true, false | on per-recipient gift events |
| `id` | text | optional. Repeats are ignored, so retries are safe |

Send a list to post several at once. From the same PC no token is needed; from anywhere else send `Authorization: Bearer TOKEN`.

## Get results out

Add outputs under **Send results**. Each one is an HTTP request built from a template, sent when the ball lands (or when it starts falling, since the result is already decided). **Send test** fires a sample result at it right from the form.

### Into Streamer.bot (then into any timer Streamer.bot can drive)

1. In Streamer.bot, turn on the HTTP server (Servers/Clients, HTTP Server). The default port is 7474.
2. Make an action called `Plinko Result` that adds `%resultSeconds%` seconds to your timer.
3. In Plinkathon, **Add output** with the **Streamer.bot action** preset.

### Template variables

Write `{name}` anywhere in the URL, headers or body. Inside a JSON body, text is escaped for you: write `"{user}"` with quotes and `{resultSeconds}` without.

| Variable | Meaning |
| :-- | :-- |
| `{resultSeconds}` | Total seconds from this drop |
| `{bonusSeconds}` | What the board added or took away (can be negative) |
| `{baseSeconds}` | Seconds before the board |
| `{multiplier}` | Result divided by base, like `1.5` |
| `{user}` `{count}` `{tier}` `{type}` `{label}` | Who, how many, which slot |
| `{result}` `{bonus}` | Formatted like `2:30` |
| `{jackpot}` `{dropId}` `{eventId}` `{timestamp}` | Extras |
| `{json}` | Everything as one JSON object |

Use `{resultSeconds}` if your timer adds nothing on its own, or `{bonusSeconds}` if it already adds base time per sub and only needs the board's bonus.

### Other ways

* **Signed webhooks:** every request carries `X-Plinkathon-Signature: sha256=<HMAC of the body>`. See `examples/webhookReceiver.py`.
* **OBS:** with **Broadcast results** on, each result goes out as an obs-websocket `CustomEvent` (realm `plinkathon`) that other OBS WebSocket apps can react to.
* **Live stream:** connect to `ws://127.0.0.1:8777/ws?role=client` and read `landed` messages.
* **Polling:** `GET /api/results` (token needed from other machines).

## The board

The server rolls every result and the overlay only animates it, so every overlay shows the same outcome and results still go out with no overlay open. The result is decided when the ball is queued and saved to disk, so a crash or restart replays the same ball.

Each slot has a mode (multiply, or add seconds), a value, a weight (relative chance) and a color. The default board copies a real 8-row plinko board: the 5x edges hit 0.39% of the time and the average is about 1.07x. The **Board** tab shows each slot's chance and the average, best and worst case as you edit.

When a raid queues more balls than you allow (100 by default), the extras roll instantly with the same odds so the board never falls an hour behind.

## Gift bombs

Twitch reports a gift bomb as one bomb event **and** one event per recipient. Plinkathon handles both:

* A bomb becomes one batch. Per-recipient events from the same gifter that follow are ignored, so nothing counts twice.
* Single gifts from the same gifter that arrive close together merge into one batch.
* **One ball per gift batch** on: a 50 gift bomb drops one big ball worth 50 subs. Off: it splits across up to 10 balls.

## Animations

**Animations** controls how the widget comes and goes: entrance effect (fade, pop, zoom, slide from any edge, drop, flip), easing, durations, the pause before the first ball, how long it stays after the last landing, and the exit. The server waits for the entrance to finish before the first ball falls, so your timer never gets a result before viewers see it. The tab shows the whole sequence as a timeline and can replay it in the preview.

Board details are switchable too: peg wobble, ball squash, trails, slot pulse, floating numbers, feed entry style, jackpot confetti, flash and shake, and a reduced motion mode.

## Customize it

See [docs/customizing.md](docs/customizing.md). In short: every setting lives in `plinkathon/config.py` and shows up in the dashboard by itself, themes are plain CSS files in `data/themes`, every word on screen is in the **Text** tab, and the overlay is plain JS with no build step.

## Your data

Everything lives in `./data` (set `PLINKATHON_DATA` to move it):

* `settings.json` your settings, including the API token
* `queue.json` balls waiting to drop, with their results already rolled
* `results.jsonl` an append-only log of every result and every delivery attempt
* `themes/` your theme files

## Security

* Listens on `127.0.0.1` unless you set `PLINKATHON_HOST`
* Cross-site browser requests are rejected, so a web page can't send fake subs to your board
* Writes need the API token unless they come from this PC (you can turn that off). GET hooks always need it
* The WebSocket stream is read only and carries no secrets or delivery errors
* Outgoing requests can be HMAC signed. Fonts are bundled and nothing calls out to third parties

Report vulnerabilities privately, see [SECURITY.md](SECURITY.md).

## API

Interactive docs at <http://127.0.0.1:8777/docs>.

| Method | Path | Token | What it does |
| :-- | :-- | :-- | :-- |
| POST | `/api/events` | yes | Send one event or a list |
| GET | `/api/hook` | always | The same as a GET, for fetch-URL tools |
| GET | `/api/results` | yes | Recent results with delivery status |
| POST | `/api/results/{dropId}/resend` | yes | Resend failed deliveries |
| POST | `/api/outputs/test` | yes | Send a sample result to an output |
| POST | `/api/widget/peek?seconds=10` | yes | Bring the widget on screen |
| GET, PUT | `/api/settings` | yes | Read or partially update settings |
| GET | `/api/stats`, `/api/public`, `/api/health` | no | Totals, overlay config, version |
| WS | `/ws` | no | Live, read-only stream |

## Develop

```bash
pip install -e ".[dev]"
python -m pytest -q
```

Architecture, decisions and the roadmap are in [docs/](docs/). Contributions welcome, see [CONTRIBUTING.md](CONTRIBUTING.md).

## License

Plinkathon is free software under the [GNU Affero General Public License v3.0 or later](LICENSE). If you run a modified version for other people over a network, you have to offer them your source. The dashboard's **Source code** link (set in `plinkathon/__init__.py`) is there for that.

Bundled fonts, Bungee and Atkinson Hyperlegible, are under the SIL Open Font License 1.1.
