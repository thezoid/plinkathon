# Plinkathon

A plinko board for subathons. Every sub drops a ball, the slot it lands in multiplies the time that sub is worth, and the result goes to the subathon timer you already use.

![The board pops in, three named balls fall past the pegs into 1.5x, 2x and 5x slots, the 5x sets off a jackpot banner with confetti, and the board leaves again](docs/media/overlay.gif)

This is the real overlay with made-up viewers, the jackpot zoom turned on and more time between balls. The odds were changed for the clip so that it holds a jackpot. With the default slots that is about 1 ball in 128.

Plinkathon doesn't keep a timer. It's the fun part in the middle:

```
Streamer.bot, SAMMI, Firebot, a script   ->   Plinkathon (board on stream)   ->   your timer, your bot, anything with an HTTP endpoint
            sub, resub, gift bomb                  ball drops, lands on 2x                   "add 120 seconds for PixelPanda"
```

* OBS browser source with a high-fidelity board: peg wobble, name tags on balls, bigger balls for gift bombs, jackpot confetti and fanfare, per-slot landing sound, confetti and number color, and sound that is synthesized by default or your own WAV and Ogg files
* The widget can hide when idle and animate in (pop, slide, drop, flip and more) before the first ball falls, then leave on its own
* Bigger moments: a big gift gets its own entrance, a longer pause and an incoming banner, idle ghost balls keep the board alive, a jackpot can zoom toward its slot, and you can paste your own custom keyframes for the entrance and exit
* Gift bombs drop **one** ball worth the whole batch (or split into several)
* Results go out as templated HTTP requests, with presets for Streamer.bot, Subathon Manager, Mix It Up, Stagetimer and plain webhooks, signed with HMAC, retried and resendable
* Everything is configurable from a dashboard with a live preview of unsaved changes
* Runs on your PC. No accounts, no cloud, no telemetry, and no third-party requests unless you point an output at a cloud service, like the Stagetimer preset

## Quick start

New here? Follow the [setup guide](docs/guide/README.md). It goes from download to the first ball on stream, with pictures, and links the sections below for the details.

On Windows you can start it without Python, and Docker does not need Python on your PC either. The other ways need Python 3.10 or newer.

| System | Run |
| :-- | :-- |
| Windows, without Python | unzip the Windows zip and double-click `plinkathon.exe` |
| Windows, with Python | double-click `run.bat`, or `.\run.ps1` in PowerShell |
| macOS, Linux | `./run.sh` |
| Any, with pip | `pip install .` then `plinkathon` |
| Docker | `docker compose up -d` |

The first Windows zip is published with the first release. Until then, `powershell -ExecutionPolicy RemoteSigned -File packaging\build.ps1` makes one in `dist\` (it needs git and a git clone of this repository, not the source ZIP, and exactly Python 3.13.13 with the py launcher, which the python.org installer adds). If you download the source as a ZIP, use `run.bat`. Windows refuses PowerShell scripts that came from the web, and many PCs refuse all of them by default. `run.bat` works on both, so leave the execution policy as it is.

The dashboard opens in your browser by itself at <http://127.0.0.1:8777/dashboard>. With Docker no browser opens, so open that address yourself. Press **Sub** under **Try it** and watch the preview.

![The dashboard: totals so far, buttons that send test events, recent results, and a live preview of the widget](docs/media/dashboard.png)

With Docker the dashboard asks for the API token first, because requests reach the container from Docker's network and not from this PC. Print only the token, when you are not streaming and with the output off screen, then paste it into the box and press **Use token**:

```
docker compose exec plinkathon python -c "import json; print(json.load(open('/data/settings.json'))['access']['apiToken'])"
```

### Check the Windows download

From the first release on, each release lists a `SHA256SUMS.txt` next to the zip. To check that your zip is the published one, open PowerShell in the folder with the zip and run:

```
Get-FileHash .\plinkathon-*-windows.zip
```

The long value under **Hash** must be the one next to that file name in `SHA256SUMS.txt`. Capital letters do not matter. If it differs, delete the zip and download it again from the [releases page](https://github.com/thezoid/plinkathon/releases).

Plinkathon is not signed yet, so Windows may say **Windows protected your PC** when you start it. If the value matched, choose **More info**, then **Run anyway**. Leave SmartScreen, Smart App Control and your antivirus on. If your antivirus still blocks the exe, `run.bat` from the source files is the other way. Smart App Control can block a downloaded `run.bat` too, and neither was tried on a PC that has it on.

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
| add `?mute` to `/overlay`, or `&mute` to a link that already has a `?` | No sound |

## Send events in

### Streamer.bot

Make one action per trigger with a **Network > Fetch URL** sub-action. Fetch URL also wants a **Variable Name**, and any word will do. The dashboard's **API access** tab has the Subscription and Gift Bomb addresses with your token filled in. For the other two rows, replace `TOKEN` with your token.

| Trigger | URL |
| :-- | :-- |
| Twitch Subscription | `http://127.0.0.1:8777/api/hook?type=sub&user=%user%&tier=%tier%&token=TOKEN` |
| Twitch Resubscription | `http://127.0.0.1:8777/api/hook?type=resub&user=%user%&tier=%tier%&token=TOKEN` |
| Twitch Gift Bomb | `http://127.0.0.1:8777/api/hook?type=gift&user=%user%&tier=%tier%&count=%gifts%&token=TOKEN` |
| Twitch Gift Subscription | `http://127.0.0.1:8777/api/hook?type=gift&user=%user%&tier=%tier%&fromBomb=%fromGiftBomb%&token=TOKEN` |

The variable names come from Streamer.bot's documentation and were not tried in Streamer.bot yet. If one comes through empty, check that trigger's variable list. Tier values like `1000`, `Tier 1` and `prime` are all understood.

### Twitch, without a bot

Plinkathon can connect to your Twitch channel itself, so subs, resubs and gifts drop balls with no bot in between. You register your own Twitch app once, paste its Client ID into the **Twitch** tab and approve a short code on Twitch. The step by step page is [docs/guide/twitch.md](docs/guide/twitch.md). Nothing here was tried against live Twitch yet: it was checked against fake Twitch servers, and the guide says how it was written.

How it counts, so the numbers do not surprise you:

* Prime subs arrive from Twitch as tier 1, so the Tier 1 multiplier applies and the Prime multiplier does not. Prime subs sent from Streamer.bot still use the Prime multiplier.
* Twitch sends nothing for a sub that renews on its own. Only a resub the viewer shares in chat drops a ball, so the count can differ from a bot that reports every renewal.
* A returning subscriber counts once, even though Twitch reports the sub and the chat message separately.
* A bot and native Twitch reporting the same sub, resub or gift within a minute count once. Two cases still count twice: an anonymous gift that both report, and a viewer whose display name differs between the bot and Twitch.
* The two extra ball switches on the Twitch tab (**Extra ball for a tier upgrade** and **Extra ball when a gifted or Prime sub turns paid**) are off by default and only act within 10 minutes of the viewer's earlier sub. After that window a new sub always counts as a new ball.
* A gift of several subs is one gift of that size, and the viewers who receive it add nothing on top.
* The login stays on this PC in `tokens.json` in the data folder. It is not part of settings, exports or anything the overlay receives, and **Disconnect Twitch** deletes it.

### Kick, through Streamer.bot

Kick sends its events only to a public web address, and Plinkathon runs on your PC, so Streamer.bot receives them and passes them on. One Streamer.bot action with four Kick triggers posts each sub, resub and gift to Plinkathon.

Read this before you build it. The steps, menu names and variable names below come from Streamer.bot's documentation, read on 2026-12-20. They were not run: the action was compiled against stand-in code only, it has not been run in Streamer.bot, and no live Kick event was run. If a name or label differs on your screen, please tell us in an issue.

There is no import string. Streamer.bot's import format needs a number for each Kick trigger that its documentation does not give, and a guessed number could land on the wrong trigger and never fire, with no error. Until someone exports a working action, you build it from the steps below, which takes about five minutes.

You need Streamer.bot 1.0.5 or later, because that version added the count to the Mass Gift Subscription trigger.

1. In Streamer.bot, sign in at the bottom left, open **Platforms > Kick** and log in your broadcaster account. On the Streamer.bot website, connect the same Kick account under Account Settings, Connections.
2. On the **Actions** tab, add an action named `Plinkathon Kick`.
3. Add four triggers from **Kick > Subscriptions**: Subscription, Resubscription, Gift Subscription and Mass Gift Subscription.
4. Add the sub-action **Core > C# > Execute C# Code**. Paste the whole of [examples/streamerbotKick.cs](examples/streamerbotKick.cs), press **Find Refs**, then **Save and Compile**. If Find Refs misses them, add `System.Net.Http.dll` and `Newtonsoft.Json.dll` under References.
5. Use each trigger's test option once, before you go live: a test drops a real ball and sends real time to your outputs. Test Mass Gift Subscription last: for 60 seconds after it, a single gift from the same name counts as part of it and drops no ball. The Streamer.bot log should show one Plinkathon line with 200 per trigger, and **Recent results** in the dashboard should show the balls. A line that says refused means that event did not count: 401 means the token is missing or wrong.
6. Set **Base time per Kick sub** on the **Subs and gifts** tab. Kick sends no tier, so every Kick sub, resub and gift is worth this, times its count.

| Trigger | Sends | Reads |
| :-- | :-- | :-- |
| Subscription | `sub` | `user` |
| Resubscription | `resub` | `user` |
| Gift Subscription | `gift` | `user` |
| Mass Gift Subscription | `gift` | `user` and `count`, or the recipient names if `count` is missing |

Each post also carries `source` set to `kick`, which is how Plinkathon knows to use the Kick base time. A missing name, or an anonymous gift, is sent as `anonymous`. The action builds its JSON with a serializer, so a name with quotes or an ampersand cannot break it.

The action posts to port 8777. If you run Plinkathon on another port, change it in the `url` line of the file.

On the same PC no token is needed while **Trust this PC** is on. Otherwise paste your API token into the `token` line of the file. Keep that line empty before you export or share the action, because an export carries it.

What to expect:

* Kick sends no tier, so the Kick base time is multiplied by the count. The happy hour multiplier and the **Resubs drop a ball** switch apply as usual.
* A viewer with the same name on Twitch and Kick counts as two viewers. Kick never merges with Twitch.
* A mass gift is one batch of its size. While **Ignore per-recipient gifts after a bomb** is on, recipient gifts add nothing when they arrive after it, or inside the gift grouping window before it.
* For the bomb follow-up window after a mass gift, single gifts from that gifter count as its recipients, so a real extra gift in that time is missed. A single gift from that gifter just before a mass gift, inside the grouping window, is taken as part of it.
* Streamer.bot's documentation does not say which triggers fire together. If a recipient also fires Subscription, or a gift of one fires both gift triggers, those count extra. Check the log on your first real gift.
* Anonymous gifters share one name, so they share one gift lane.
* Kick can deliver an event twice and sends no id, so a repeat counts twice.
* A gift whose card payment failed may still add balls and time. Correct your timer by hand.
* Plinkathon has no Kick receiver of its own. Streamer.bot must stay online and signed in, and nothing arrives while it is closed.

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
| `source` | text | optional. `kick` with no `tier` uses the Kick base time |
| `id` | text | optional. Repeats are ignored, so retries are safe |

Send a list to post several at once. On the same PC, requests to `127.0.0.1` or `localhost` need no token. From anywhere else send `Authorization: Bearer TOKEN`, and do the same through a tunnel or proxy (see [Security](#security) for the one case a tunnel can hide).

## Get results out

Add outputs under **Send results**. Each one is an HTTP request built from a template, sent when the ball lands (or when it starts falling, since the result is already decided). **Send test** fires a sample result at it right from the form.

### Into Streamer.bot (then into any timer Streamer.bot can drive)

1. In Streamer.bot, turn on the HTTP server (Servers/Clients, HTTP Server), and turn on **Auto Start** because it is off by default. The default port is 7474.
2. Make an action called `Plinko Result` that adds `%resultSeconds%` seconds to your timer.
3. In Plinkathon, **Add output** with the **Streamer.bot action** preset.

### Timer presets

Pick the preset in the **Add output** list under **Send results**. A note under the list says how that preset was checked, and a message appears after you add it. Nothing here was replayed against the real product yet: each preset was read against the product's documentation, and each check line below says which version and when. If something doesn't match your copy of the product, tell us in an issue.

#### Subathon Manager

Plinkathon sends each result as one external sub to `http://127.0.0.1:14040/api/data/control`. Change the port in the URL if you changed it in Subathon Manager. The request carries amount 1, the exact seconds, the ball's sub count as points, the viewer, and an id that is new for every result and the same on a resend (`{dropGuid}`).

* Multipliers you turned on in Subathon Manager still apply to the seconds.
* **Skip results of 0 seconds** is on. Subathon Manager adds its default time to an external sub with 0 seconds and 0 points, so a 0x slot would otherwise add time.
* If Subathon Manager also listens to your subs itself, turn off its own time for the events that go through Plinkathon, or the time is added twice.
* Subathon Manager is licensed AGPL-3.0-only ([repository](https://github.com/WolfwithSword/SubathonManager)). Plinkathon only sends it HTTP requests and bundles none of its code.

Checked against the Subathon Manager v2.0.5 documentation and source code on 2026-12-09. Not yet replayed against a running Subathon Manager.

#### Mix It Up

1. In Mix It Up, turn on the Developer API (Services, Developer API, Connect).
2. Make a command that adds `$arg1text` seconds to your timer. `$arg2text` is the viewer.
3. Give the command no cooldown and no cost. The preset leaves Mix It Up's requirements on, so a cooldown or a cost can stop it.
4. While Mix It Up runs, open `http://localhost:8911/api/v2/commands` in your browser and find your command's id.
5. In Plinkathon, **Add output** with the **Mix It Up command** preset and paste the id over `PASTE_COMMAND_ID` in the URL.

Checked against the Mix It Up Developer API v2.0.0 documentation on 2026-12-09. Not yet replayed against a running Mix It Up.

#### Stagetimer

Stagetimer is a cloud service, and its API needs a paid plan. This is the one preset that sends results to someone else's servers: it sends only the room id and the seconds, over HTTPS, and adds them to the room's selected timer. It sends nothing about the viewer.

1. In Stagetimer, copy your room id and make an API key.
2. In Plinkathon, **Add output** with the **Stagetimer (cloud, paid plan)** preset.
3. Paste the room id over `PASTE_ROOM_ID` in the URL, and the API key over `PASTE_API_KEY` in **Headers**. Settings exports leave the key out.

Stagetimer's API allows about 100 requests a minute, so keep **One ball per gift batch** on for big gift bombs.

Checked against the Stagetimer API v1 documentation on 2026-12-09. Not replayed: its API needs a paid plan.

#### Other timers

SAMMI, Marathon-Timer, Streamlabs, tawmae and other timers have no preset because we found no documented API. They are listed as "no documented API found", not "no API": if yours has one, use a **Webhook** or a **Simple GET link** output, or let Streamer.bot drive it (see above).

#### Resends and retries

* **Skip results of 0 seconds** sends nothing to that output when a ball settles on 0 seconds, and the result list shows it as skipped. It is on in the three timer presets and off everywhere else.
* **Safe to resend** says the receiver ignores a repeated request, so sending the same result twice can't add the time twice. It is off in every preset, because none of them has been replayed to prove it.
* When a request gets no answer in time, or the connection drops or resets after it was sent, the timer may already have added the time. An output that is not **Safe to resend** is therefore not retried in those cases. Refused connections and server errors are still retried, and a server error from a gateway in front of a timer can still add the time twice.
* Redirects are not followed. When the timer's address has moved (HTTP 301, 307 or 308, or a redirect from `http` to `https`), the result shows as failed with the new address, so you can put that in **URL**.
* **Resend failed** in the dashboard asks first when an output that would be resent is not **Safe to resend**, whatever the reason its try failed (no answer in time, a dropped or refused connection, or an error answer), and names those outputs. A send that was under way when Plinkathon stopped shows as failed after the next start, so check your timer and resend it if the time is missing. The resend API, `POST /api/results/{dropId}/resend`, resends without asking.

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
| `{dropGuid}` | Unique id for this ball, as a GUID. A resend of the same result carries the same one |
| `{json}` | Everything as one JSON object |

Use `{resultSeconds}` if your timer adds nothing on its own, or `{bonusSeconds}` if it already adds base time per sub and only needs the board's bonus.

### Other ways

* **Signed webhooks:** with **Sign with HMAC** on for an output, each request carries `X-Plinkathon-Signature: sha256=<HMAC of the body>`. It is on in the **Webhook (full JSON)** and **Blank** presets and off in the others. See `examples/webhookReceiver.py`.
* **OBS:** with **Broadcast results to other OBS WebSocket apps** on, each result goes out as an obs-websocket `CustomEvent` (realm `plinkathon`) that other OBS WebSocket apps can react to.
* **Live stream:** connect to `ws://127.0.0.1:8777/ws?role=client` and read `landed` messages.
* **Polling:** `GET /api/results` (token needed from other machines).

## The board

The server rolls every result and the overlay only animates it, so every overlay shows the same outcome and results still go out with no overlay open. The result is decided when the ball is queued and saved to disk, so a crash or restart replays the same ball.

Each slot has a mode (multiply, or add seconds), a value, a weight (relative chance) and a color. The default board copies a real 8-row plinko board: each 5x edge hits 0.39% of the time (about 1 drop in 128 lands on one of the two) and the average is about 1.07x. The **Board** tab shows each slot's chance and the average, best and worst case as you edit.

When a raid queues more balls than you allow (100 by default), the extras roll instantly with the same odds so the board never falls an hour behind.

## Gift bombs

Twitch reports a gift bomb as one bomb event **and** one event per recipient. Plinkathon handles both:

* A bomb becomes one batch. Per-recipient events from the same gifter that follow are ignored, so nothing counts twice.
* Single gifts from the same gifter that arrive close together merge into one batch.
* **One ball per gift batch** on: a 50 gift bomb drops one big ball worth 50 subs. Off: it splits across up to 10 balls.
* Kick mass gifts work the same way, in their own lane. See [Kick, through Streamer.bot](#kick-through-streamerbot).

## Animations

**Animations** controls how the widget comes and goes: entrance effect (fade, pop, zoom, slide from any edge, drop, flip), easing, durations, the pause before the first ball, how long it stays after the last landing, and the exit. The server waits for the entrance to finish before the first ball falls, so your timer never gets a result before viewers see it. The tab shows the whole sequence as a timeline and can replay it in the preview.

Board details are switchable too: peg wobble, ball squash, trails, slot pulse, floating numbers, feed entry style, jackpot confetti, flash and shake, and a reduced motion mode.

### Big moments

Set **Subs for a big moment** to the size of event you want to make a fuss about, for example 10. An event with at least that many subs gets the **Big entrance** instead of the normal entrance, then a pause (**Pause before a big moment's ball**), then its ball. A gift batch counts every sub in it. Bits, tips and other custom events never count as big. 0 turns big moments off.

* **Incoming banner.** During the pause a banner shows the text from **Incoming banner** on the **Text** tab. It understands `{user}`, `{count}` and `{tier}`, and an empty text means no banner.
* **Widget already on screen.** The big ball and the balls behind it wait the pause, so the banner still comes first.
* **Try it.** **Play big entrance** in the Animations box or the preview plays the big entrance, the pause and a sample banner. It works even while big moments are off.
* The timeline in the Animations box shows a second row for big moments when the threshold is above 0.

### Ghost balls

Turn on **Ghost balls** and a faint ball rolls every so often (**Time between ghost balls**) while the widget is on screen with nothing falling, so it never looks frozen. A ghost has no name, sound, result or output, and it never keeps the widget on screen. The server picks its path with your slot weights. They are off while **Reduce motion** is on. With auto-hide on, a ghost only rolls if it can land before the widget leaves, so **Stay on screen after the last landing** has to be at least a second longer than the time between ghost balls plus one fall, for example 13000 ms with the default times. With the widget always on screen there is no such limit.

### Jackpot zoom

Turn on **Zoom toward the slot on a jackpot** and a jackpot zooms into the winning slot and back in about a second. The banners and the feed stay where they are. It is off while **Reduce motion** is on.

### Custom keyframes

For your own entrance or exit, pick **Custom keyframes** for **Entrance**, **Big entrance** or **Exit**, then paste a list of frames into **Entrance keyframes** or **Exit keyframes**:

```json
[{"opacity": 0, "transform": "translateY(-300px) scale(0.8)"}, {"opacity": 1, "transform": "translateY(0) scale(1)"}]
```

The dashboard checks the text as you type, and the preview plays only text that passed the check. Length and easing come from the fields above the keyframes. A file that fails the check on load is cleared and plays a fade, so the board always appears, and **Reduce motion** skips custom keyframes. What you may use (a short list of properties and functions with size limits) is in [docs/customizing.md](docs/customizing.md#custom-keyframes).

## Sounds

Out of the box the tick, landing and jackpot sounds are synthesized. To use your own, copy `.wav` or `.ogg` files (Ogg Vorbis or Opus) into `data/sounds` (inside the data folder from [Your data](#your-data)), then pick them on the **Look** tab. The file list updates when you click into a sound field, so you don't need to reload. Press **Play sound** to hear a file at the volumes you have typed, before you save.

* **Three sounds, three volumes.** Tick, landing and jackpot each have a file and a volume. The volume sits on top of the master **Sound volume**, so 50 and 50 play at a quarter.
* **Limits.** A file can be up to 2 MB and 15 seconds long, and only the first 60 files, sorted by name, are listed and played. File names are plain: letters, numbers, spaces, dots, dashes and underscores, like `tick.wav`, and not a name Windows reserves (`NUL`, `CON` and the like).
* **If a file can't play**, the built-in sound plays instead. The Look tab says why under the field (not found, too big, not a readable WAV or Ogg Vorbis or Opus file, too long, or a name to change). Nothing is shown on stream.
* **Sound effects** off and `mute` in the link (`?mute` or `&mute`) still silence everything. **Play sound** works either way.

### Slot effects

On the **Board** tab, **Show effects** opens a row under each slot with three choices:

* **Landing sound.** A file from `data/sounds` that plays when a ball lands in that slot. It replaces the landing sound, and the jackpot sound too if the slot is a jackpot. If it can't play, the global landing or jackpot sound plays, then the built-in one.
* **Confetti.** **Auto (jackpots only)** is the default, **Always** throws confetti on every landing in that slot and **Never** turns it off there. **Reduce motion** still turns confetti off everywhere.
* **Number color.** The floating number uses this color instead of the slot color. **Use slot color** clears it.

Slot effects are looked up when the ball lands, so a change you save applies to balls that are already waiting. They never change a result.

## Customize it

See [docs/customizing.md](docs/customizing.md). In short: every setting lives in `plinkathon/config.py` and shows up in the dashboard by itself, themes are plain CSS files in `data/themes`, every word on screen is in the **Text** tab, and the overlay is plain JS with no build step.

## Your data

Plinkathon decides the folder once, when it starts, and prints it: `data folder: ... (from ...)`. Set `PLINKATHON_DATA` to use another folder with any way of starting.

| How you start it | Data folder |
| :-- | :-- |
| `plinkathon.exe` | `PLINKATHON_DATA` if set, then a `data` folder next to the exe if one exists, then `%LOCALAPPDATA%\Plinkathon` |
| `run.bat`, `run.ps1`, `run.sh` | the project's `data` folder |
| `python -m plinkathon` or `plinkathon` | `data` in the current folder |
| Docker | `/data` (a volume) |

The exe keeps your data outside its own folder by default, so unzipping a newer version leaves your settings alone. A second copy on the same port stops with a message. Two copies on different ports must not share one data folder, because each would overwrite the other's settings and queue.

The folder holds:

* `settings.json` your settings, including the API token
* `queue.json` balls waiting to drop, with their results already rolled. A file that can't be read is kept as `queue.broken.json`
* `results.jsonl` an append-only log of every result and every send
* `tokens.json` your Twitch login, only while Twitch is connected (see [Twitch, without a bot](#twitch-without-a-bot)). Never shared, exported or sent to the overlay. Delete it, or press **Disconnect Twitch**, to sign out
* `themes/` your theme files
* `sounds/` your WAV and Ogg sound files (see [Sounds](#sounds))

## Security

* Listens on `127.0.0.1` unless you set `PLINKATHON_HOST`
* Cross-site browser requests are rejected, so a web page can't send fake subs to your board
* Writes need the API token unless they come from this PC. GET hooks always need it
* "From this PC" is strict. All of these must hold: the request comes from the loopback address, its Host is `127.0.0.1`, `localhost` or `[::1]`, it carries no forwarded or proxy header (`X-Forwarded-For`, `Forwarded`, `Via` and similar), and its Origin is not `null`. Anything else needs the token, even with **Trust this PC** on
* Turn **Trust this PC** off if you share the port through a tunnel or proxy: a tunnel that sends `localhost` as the host and adds no header can't be told apart from this PC
* Settings exports leave out your token, signing secret, OBS password and output header values. Output URLs and bodies are included and may hold keys, so read an export before you share it
* The WebSocket stream is read only and carries no secrets or delivery errors
* Files in `data/sounds` can be fetched by name at `/sounds/<name>` without the token, so OBS can play them, like theme files. Only plain-named WAV and Ogg files that pass the size and length limits are served. The list of files (`/api/sounds`) needs the token from other machines
* Outgoing requests can be HMAC signed. Fonts are bundled and nothing calls out to third parties, except an output you point at a cloud service. The Stagetimer preset sends the room id and the seconds of each result to Stagetimer's servers

Report vulnerabilities privately, see [SECURITY.md](SECURITY.md).

## API

For a tool that reads OpenAPI, the full description is at <http://127.0.0.1:8777/openapi.json>.

| Method | Path | Token | What it does |
| :-- | :-- | :-- | :-- |
| POST | `/api/events` | yes | Send one event or a list |
| GET | `/api/hook` | always | The same as a GET, for fetch-URL tools |
| GET | `/api/results` | yes | Recent results with delivery status |
| POST | `/api/results/{dropId}/resend` | yes | Resend failed deliveries (the dashboard asks first, the API does not) |
| POST | `/api/outputs/test` | yes | Send a sample result to an output |
| POST | `/api/keyframes/check` | yes | Check custom keyframes without saving |
| POST | `/api/widget/peek?seconds=10` | yes | Bring the widget on screen |
| GET, PUT | `/api/settings` | yes | Read or partially update settings |
| POST | `/api/settings/export` | yes | The settings you send, without secrets and output header values. Nothing is saved |
| POST | `/api/obs/sources` | yes | The source names in OBS. Connects first when there is no connection |
| GET | `/api/obs/problems` | yes | Source names in your settings that OBS does not have |
| GET | `/api/themes` | yes | The theme folder and the CSS files in it |
| GET | `/api/sounds` | yes | The WAV and Ogg files in `data/sounds` with a status each, and the limits |
| GET | `/sounds/{name}` | no | One sound file, so the overlay can play it |
| GET | `/api/stats`, `/api/public`, `/api/health` | no | Totals, overlay config, version |
| WS | `/ws` | no | Live, read-only stream |

## Develop

```bash
pip install -e ".[dev]"
python -m pytest -q
```

Run the tests with the project's own Python (the `.venv` that `run.bat` makes, or your own), not a `pytest` that belongs to another install.

```powershell
powershell -ExecutionPolicy RemoteSigned -File packaging\smokeTest.ps1 -Build
powershell -ExecutionPolicy RemoteSigned -File packaging\checkRunScripts.ps1
```

* `smokeTest.ps1 -Build` builds the Windows zip, unpacks it, starts the exe with Python off `PATH` and checks pages, a sound file served from the data folder, the new scripts, the keyframe check, the timer presets, data folder, second copy, token rule, license and notices
* `checkRunScripts.ps1` clones HEAD twice and starts `run.ps1` and `run.bat` from another folder. Run it in `powershell` and in `pwsh`, it checks the shell it runs in

Architecture, decisions and the roadmap are in [docs/](docs/). Contributions welcome, see [CONTRIBUTING.md](CONTRIBUTING.md).

## License

Plinkathon is free software under the [GNU Affero General Public License v3.0 or later](LICENSE). If you run a modified version for other people over a network, you have to offer them your source. The dashboard's **Source code** link (set in `plinkathon/__init__.py`) is there for that.

Bundled fonts, Bungee and Atkinson Hyperlegible, are under the SIL Open Font License 1.1.
