# Pitfalls Research

**Domain:** Local streaming widget (OBS browser source, obs-websocket, Twitch and Kick event intake, bundled Windows exe, public AGPL repo)
**Researched:** 2026-12-08
**Confidence:** MEDIUM overall. Twitch, Kick, obs-websocket and OBS release facts are HIGH (official docs or source, URLs inline). Anything marked "unverified" could not be checked from a primary source and must be confirmed in the phase that depends on it.

Scope: the Active requirements in `.planning/PROJECT.md` only. Existing 0.2.0 behavior is referenced where a new feature interacts with it (`plinkathon/events.py`, `plinkathon/obs.py`, `plinkathon/security.py`, `plinkathon/engine.py`, `plinkathon/static/overlay.js`).

## Critical Pitfalls

### Pitfall 1: Bot and native source both report the same sub, and it is counted twice

**What goes wrong:**
A streamer keeps Streamer.bot posting to `/api/events` and also turns on native Twitch intake. Every sub arrives twice and every ball (and every second added to the timer) doubles. Gift bombs are worse: `bombBudget` in `events.py` adds `event.count` for each bomb it sees, so two reports of one 10-gift bomb build a budget of 20 and then swallow the next 10 genuine single gifts from that gifter within `bombSuppressSeconds`.

**Why it happens:**
`EventIntake.isDuplicate` only compares `event.id`, and only when one is supplied (`id` defaults to `None`). A bot id and a Twitch `message_id` never match. The seen-id set is in memory only, so a restart forgets it. Gift batching and bomb budgets key on `(user.lower(), tier)`, so every anonymous gifter shares the key `("anonymous", "1")` and merges into one batch.

**How to avoid:**
1. Add a cross-source fingerprint (type, lowercased user, tier, count) inside a short window (for example 30 to 60 s) checked after the id check, and record which `source` won so the dashboard can show "dropped as duplicate of bot". Confidence: MEDIUM (design choice, no external authority).
2. Add one explicit setting per event type: "who is the source of truth" (bot or native). Default native intake off, and show a warning when both are active. Confidence: HIGH that a visible setting beats silent heuristics.
3. Do not apply `bombBudget` to events from a source that never sends per-recipient children (native Twitch sends one gift event with a total, see Pitfall 2).
4. Give anonymous gifts a per-event key (unit id) so they never merge.
5. Persist the recent-ids window (or rebuild it from `results.jsonl`) so a restart does not reopen the door. Confidence: MEDIUM.

**Warning signs:**
Two `landed` entries a few hundred ms apart with the same user and tier but different `source`. Timer total exceeds sub count times base seconds. Single gifts after a bomb showing `suppressed`.

**Phase to address:**
Native Twitch intake phase (design the dedupe before writing the EventSub client). Test with recorded payloads from both sources for the same real event.

### Pitfall 2: Twitch gift subs arrive as one gift event plus one subscribe event per recipient

**What goes wrong:**
Subscribing to `channel.subscribe` and `channel.subscription.gift` naively turns a 20-gift bomb into 1 gift ball (total 20) plus 20 sub balls, or the reverse if the wrong one is dropped.

**Why it happens:**
Per the EventSub reference, `channel.subscribe` fires "when a user starts a new subscription ... including gift subscriptions" and carries `is_gift`; `channel.subscription.gift` carries the gifter, `total`, `tier`, `is_anonymous` and a nullable `cumulative_total` (https://dev.twitch.tv/docs/eventsub/reference/channel.md). That page documents no id linking the two. The `community_gift_id` field exists only on `channel.chat.notification` (https://dev.twitch.tv/docs/eventsub/reference/chat.md). Other facts from the same page that break the 0.2.0 model:
- `total` is the number of subs in the gift and can include subs added by gift-matching promotions. Only `cumulative_total` counts months. The event has no duration field, so `count = total` stays the right mapping. Twitch's own matching gifts can arrive as a separate gift event, so fingerprint dedupe must not merge two anonymous gifts with the same tier and count.
- `channel.subscribe` `tier` value 1000 covers "first-level paid or Prime", so Prime cannot be told apart and `primeMultiplier` cannot be applied from this event.
- Automatic renewals send no `channel.subscribe`. `channel.subscription.message` covers resubs that post a notice, and "fires for some automatic resubscription notices, with an empty message", so `resubsCount` coverage is partial.
- Anonymous gifts have a null gifter.

**How to avoid:**
Ignore `channel.subscribe` where `is_gift` is true. Map `channel.subscription.gift` to one `InboundEvent` of type `gift` with `count = total` and `fromBomb = true` for `total > 1`. Map `channel.subscribe` (not gift) to `sub` and `channel.subscription.message` to `resub`. Document the Prime and auto-renew gaps in the README rather than guessing. If exact Prime or per-recipient handling is wanted, evaluate `channel.chat.notification` (needs `user:read:chat`), but do not adopt it without a phase spike because its sub/gift relationship is only partly documented. Confidence: HIGH on the field facts, MEDIUM on the mapping.

**Warning signs:**
A test stream with a real bomb shows N+1 balls. Prime subs always valued at tier 1.

**Phase to address:**
Native Twitch intake phase, tested against recorded real payloads from a test gift bomb (not hand-written JSON).

### Pitfall 3: EventSub WebSocket lifecycle handled as "connect and listen"

**What goes wrong:**
The socket is closed with 4003 because subscriptions were not created fast enough, or it drops silently, or it reconnects into a state with no subscriptions, and subs during the gap are lost with no error shown.

**Why it happens:**
Facts from https://dev.twitch.tv/docs/eventsub/handling-websocket-events/ (HIGH):
- Subscribe within 10 seconds of `session_welcome` or the server closes with 4003.
- No message for `keepalive_timeout_seconds` (10 to 600) means the connection is lost.
- `session_reconnect` carries a `reconnect_url` about 30 seconds before close. Use it unchanged, keep the old socket until the new one's welcome arrives, otherwise 4004. A reconnect via that URL keeps subscriptions; a lost connection does not, and missed events are not replayed.
- Sending inbound traffic other than Pong closes with 4001.
- Max 3 enabled WebSocket connections per user token, and `max_total_cost` of 10.
- WebSockets require a user access token. An app token makes the subscription fail.
- Delivery is at least once and a resent message keeps the same `message_id` (https://dev.twitch.tv/docs/eventsub/ and https://dev.twitch.tv/docs/eventsub/websocket-reference/).

**How to avoid:**
Model the client as an explicit state machine (connecting, welcomed, subscribing, live, reconnecting, lost) in its own module that only emits `InboundEvent`s, mirroring how `obs.py` isolates its session. Reuse the existing `websockets` dependency instead of adding a Twitch SDK (an SDK is a new dependency to approve). On any loss, resubscribe and surface "events may have been missed between HH:MM and HH:MM" in the dashboard status. Do not claim recovery: the docs describe no replay. Key dedupe on `message_id` with a bounded set. Never write to the socket except Pong. Refuse to start a second connection when one is already live (two instances, or the exe plus a dev run, hit the 3-connection cap). Test with a fake EventSub server following `tests/test_obs.py`, including welcome, keepalive timeout, `session_reconnect`, 4003 and a duplicated `message_id`. Confidence: HIGH.

**Warning signs:**
Close code 4003 or 4004 in logs. Status stays "connected" but no events after a network blip. Subscription create returns an authorization error.

**Phase to address:**
Native Twitch intake phase.

### Pitfall 4: Twitch token lifecycle (device flow, single-use refresh, 30-day expiry) and secrets in exports

**What goes wrong:**
After a crash between receiving a new refresh token and saving it, the streamer is locked out and must re-authorize. A streamer who skips streaming for a month finds native intake dead. The Twitch refresh token or OBS password leaks through the dashboard's settings export or a screenshot.

**Why it happens:**
From https://dev.twitch.tv/docs/authentication/getting-tokens-oauth/ and https://dev.twitch.tv/docs/authentication/refresh-tokens/ (HIGH): the device code flow supports public clients, which Twitch suggests for open platforms such as Windows, and needs no client secret. Access tokens last 4 hours. Refresh tokens are one time use, a refresh returns a new refresh token, and a public client's refresh token expires (30 days; the two pages word the trigger differently, "after they are generated" vs "inactive", so treat it as 30 days without use). A refresh can fail with 401 and then the user must re-consent. Twitch advises reacting to 401 rather than refreshing on a timer from `expires_in`. A password change or disconnecting the app also invalidates tokens. The device code is single use and `expires_in` was 1800 in the examples.

**How to avoid:**
Write the new refresh token with `atomicWriteJson` before using the new access token, and serialize refreshes behind one lock. React to 401 and to `revocation` messages by moving to a visible "reconnect Twitch" state with a one-click device flow, not a retry loop. Run the dashboard check "token still valid" on startup. Store tokens under the existing `secret` widget and make export/import strip every `secret` field (verify what export does today; unverified). Keep the settings file out of the exe zip and out of git (`data/` is already in `.gitignore`). Registering a Twitch application (client id) for the project is an owner decision about a vendor account, so flag it as Tier 3 in the plan. Confidence: HIGH on token facts, MEDIUM on the UX.

**Warning signs:**
`401` on refresh. Native status "needs login" after a quiet month. `settings.json` or exported theme files containing `refresh_token`.

**Phase to address:**
Native Twitch intake phase (auth sub-step first), and the public repo phase for the export audit.

### Pitfall 5: Kick cannot reach a localhost app without a public URL, and the tunnel can bypass local trust

**What goes wrong:**
Kick support is planned as "another input source" but Kick delivers events only by webhook to a public URL. The obvious fix, a tunnel pointed at the app, forwards internet traffic that arrives at the app from `127.0.0.1`. `security.py` `isLocal()` then treats it as local, and with `allowLocalWithoutToken` on, anyone who finds the tunnel URL can POST `/api/events` with no token and open the dashboard API.

**Why it happens:**
Verified from https://docs.kick.com/events/introduction.md: events are delivered by webhook, the URL "must be publicly reachable", and localhost "won't work unless you expose" it with a tunnel. Subscribing is `POST https://api.kick.com/public/v1/events/subscriptions` with `method: "webhook"` (https://docs.kick.com/events/subscribe-to-events.md). The OAuth flow is authorization code with PKCE and a `client_secret` is required at the token endpoint (https://docs.kick.com/getting-started/generating-tokens-oauth2-flow.md), so a public repo cannot ship a shared secret and each streamer would need their own Kick developer app. This answers the open risk in `PROJECT.md`: not directly, only through a public webhook (or a bot).

**How to avoid:**
Run a spike before committing Kick to the roadmap. If it proceeds:
1. Serve the webhook on a separate loopback listener (second port) that exposes only the webhook path, and point the tunnel at that port only. Never tunnel the main app port. Confidence: HIGH that this is the safe shape.
2. Require the Kick signature on that listener: `Kick-Event-Signature` over message id, timestamp and raw body joined by `.`, verified with the key from `https://api.kick.com/public/v1/public-key`, which Kick says not to hardcode (https://docs.kick.com/events/webhook-security.md). Fetching that key is an outbound third-party request, acceptable for the server but never from the overlay (invariant 7). Cache and refetch on failure.
3. Dedupe on `Kick-Event-Message-Id` (documented as the idempotent key).
4. Re-subscribe on every start. Kick unsubscribes an app whose webhook keeps failing for more than a day (same page), which is exactly what a PC that is off between streams causes. List subscriptions (`GET` same endpoint) and recreate missing ones at launch.
5. Retry policy and timeouts are not documented, so assume events sent while the PC or tunnel is down are lost and say so in the README.
6. Kick subscription payloads have no tier field, a `giftees` array for gifts and a null gifter when anonymous (https://docs.kick.com/events/event-types.md). Map to tier 1 explicitly and count `len(giftees)`.
7. Unofficial Kick chat websockets exist in the community; unverified and unofficial, so do not build on them without an owner decision.

**Warning signs:**
Tunnel URL working for `/dashboard`. Kick events stop after a day offline. Signature verification disabled "for testing" and left off.

**Phase to address:**
A dedicated Kick feasibility spike, then the Kick intake phase (after native Twitch, so the input-source shape is proven). Treat Kick as droppable from v1 if the spike shows the tunnel setup is too heavy for the target streamer.

### Pitfall 6: Developing against modern Chromium while OBS ships three different engines

**What goes wrong:**
The overlay works in headless Chrome (the Playwright runs in `docs/handoff.md`) and in OBS 33, then renders a blank or broken board in OBS 30 because a new feature (custom keyframes, camera zoom, per-slot effects, sound loading) uses a post-103 API.

**Why it happens:**
Browser source engine by release: OBS 30 uses Chromium 103 (the project's stated floor; not re-verified here, the OBS 30 notes URL returned 404), OBS 31 updated CEF to 127 (https://obsproject.com/blog/obs-studio-31-0-release-notes), OBS 32 changed nothing in CEF (https://obsproject.com/blog/obs-studio-32-0-release-notes), OBS 33 (2026-10-23) moved CEF from 127 to 150 (https://obsproject.com/blog/obs-studio-33-0-release-notes), described as invisible to users but with a request to report browser source problems. Users on OBS 28 to 30 stay on 103 until they upgrade, and plugin builds such as Streamlabs or StreamElements differ again (unverified).

**How to avoid:**
Keep one OBS 30 portable install as the compatibility floor and run the real overlay in it for every phase that touches `overlay.*`. Re-test on current OBS (33) once per release. Feature-detect (`CSS.supports`, `typeof`) for anything optional and degrade rather than throw. Keep the CLAUDE.md banned list (`color-mix()`, nesting, `:has()`). For custom keyframes, validate property names and value functions against a Chromium 103 allowlist rather than trusting the browser to ignore what it cannot parse (an unparsable keyframe value is silently dropped and the animation does nothing). Specific later-than-103 features to avoid or detect, from memory and unverified: `linear()` easing, `Object.groupBy`, newer Set methods, `AbortSignal.any`. Check each against MDN browser-compat data before use. Confidence: HIGH on engine versions, MEDIUM on the process.

**Warning signs:**
"Works in my browser" reports from OBS 28 to 30 users. Console errors only visible via OBS "Interact" or the debug port.

**Phase to address:**
Real-OBS verification phase (establish the matrix), then every overlay feature phase carries the check.

### Pitfall 7: User-supplied keyframes and audio treated as trusted

**What goes wrong:**
Custom keyframes JSON, a shared theme or imported settings carries `backgroundImage: url(https://...)` (a third-party request that leaks the streamer's IP and breaks invariant 7), `filter: blur(100000px)` or `iterations: Infinity` (GPU and CPU burn on the stream PC), or an end state that leaves the widget invisible so balls drop unseen while outputs fire (breaks invariant 3). Audio paths escape the sounds folder, or a huge file exhausts memory on decode.

**Why it happens:**
Keyframes accept camelCase CSS property/value pairs and the animation API does not itself restrict them (https://developer.mozilla.org/en-US/docs/Web/API/Web_Animations_API/Keyframe_Formats; MDN does not define a value grammar). Settings import and hand-edited `settings.json` bypass any check done only in the dashboard. On Windows, file names have extra hazards: reserved device names (`CON`, `NUL`, `COM1`, and so on, even with an extension), a colon (alternate data streams use `name:stream`), trailing dots and spaces, case-insensitivity, and the `\\?\` prefix (https://learn.microsoft.com/en-us/windows/win32/fileio/naming-a-file). Decoded audio is large: a 10 minute stereo 44.1 kHz clip is roughly 210 MB as 32-bit float PCM (my arithmetic: 44100 x 4 x 2 x 600).

**How to avoid:**
Keyframes (server side, in the Pydantic model, run on every load path including import and startup):
- Allowlist properties (`opacity`, `transform`, `translate`, `rotate`, `scale`, `filter`, `clipPath`, `offset` keyframe field) and reject values containing `url(`, `image-set(`, `var(`, `;`, `{`, `}`, `@`, or non-finite numbers. Cap keyframe count, duration, iterations (must be finite), numeric magnitudes and payload bytes.
- Derive `entranceTotalMs()` and exit time from the validated duration and delay fields only, never from the JSON body, so presence gating stays honest.
- After an animation finishes, `cancel()` it so the element returns to its base style instead of using `fill: forwards`; the shown state is then always the stylesheet state. Add a failsafe: if the overlay has not confirmed `shown` visible, the server should not hold balls indefinitely (log it).
- The preview replays the same validated object the server stores.

Audio (sound packs):
- Serve sounds by an id taken from an `iterdir()` listing of the sounds folder, never by joining a client string to a path; reuse the plain-file-name rule used for `/themes/<name>`. Reject reserved names and colons, extension allowlist, size cap (a few MB), duration cap checked after decode, and a total pack cap. Set `Content-Type` explicitly and `X-Content-Type-Options: nosniff`.
- Decode once at overlay load, not per ball, and fall back to the synthesized sound for any file that fails to decode, reporting it to the dashboard.
- No zip import in v1. If a zip is ever accepted, extract with path checks (zip slip). Confidence: HIGH on the Windows rules, MEDIUM on exact caps.
- Do not bundle audio of unclear license; defaults must be CC0 or created for the project and compatible with AGPL distribution.
- Codec support in OBS's CEF is unverified: default Chromium and CEF builds leave H.264 and AAC off (https://github.com/chromiumembedded/cef/issues/3559) and OBS-specific MP3 support was not confirmed. Restrict the documented formats to WAV and Ogg until each format is played in real OBS 30 and 33.

**Warning signs:**
Network panel shows any non-local request from the overlay. Overlay GPU use jumps after loading a theme. A sound that plays in Chrome but is silent in OBS.

**Phase to address:**
Per-slot effects and sound packs phase (audio rules) and the bigger moments phase (keyframe validator), with a dedicated test file of hostile inputs for each.

## Moderate Pitfalls

### Pitfall 8: OBS browser source audio assumptions

**What goes wrong:**
Sound works in OBS but not in a normal browser tab or the dashboard preview, or doubles when the overlay is open in both. Sound is silent or glitchy when "Control audio via OBS" is toggled.

**Why it happens:**
`obs-browser` sets `--autoplay-policy=no-user-gesture-required` (https://github.com/obsproject/obs-browser/blob/master/browser-app.cpp line 163), so Web Audio starts in OBS without a click, but `overlay.js` `sound.audio()` lazily creates the `AudioContext` and calls `resume()` on first use; in any ordinary browser that stays suspended until a user gesture. The OBS Knowledge Base page does not explain "Control audio via OBS"; forum reports (LOW confidence, anecdotal, https://obsproject.com/forum/threads/no-audio-in-browser-source-when-using-control-audio-via-obs.161356) describe silence tied to monitoring devices and glitching when the monitoring device equals the default output.

**How to avoid:**
Create and decode audio at load, show a "click to enable sound" affordance only when `ctx.state` stays suspended outside OBS (detect via `window.obsstudio`), keep `?preview` muted by default (already so), and document both audio routing modes with a tested setup. The OBS media-source output (`dropMediaSource`) plays through OBS itself, so tell streamers not to enable both overlay sounds and a media source for the same moment.

**Phase to address:** Real-OBS verification phase, then sound packs phase.

### Pitfall 9: Stale cached overlay after an upgrade

**What goes wrong:**
After updating the exe or Python package, OBS keeps running the old `overlay.js` against the new server messages and the board misbehaves until the streamer clicks "Refresh cache of current page".

**Why it happens:**
Starlette `FileResponse` (used by `StaticFiles`) sets `etag` and `last-modified` but no `cache-control` (confirmed in the Starlette source, `starlette/responses.py`), which lets Chromium apply heuristic freshness. OBS only documents a manual refresh button and an off-by-default "refresh when scene becomes active" option (https://obsproject.com/kb/browser-source). Replaced sound or theme files with the same name have the same problem.

**How to avoid:**
Send `Cache-Control: no-cache` (revalidate every time) for `/overlay`, `/static/*`, `/themes/*` and sound files, or version-stamp asset URLs. Put the app version in the `hello` message and have the overlay reload itself on mismatch. Confidence: HIGH on headers, MEDIUM on how aggressively CEF applies heuristics (unverified).

**Phase to address:** Real-OBS verification phase (reproduce with a deliberate upgrade), shipped in the packaging phase.

### Pitfall 10: Transparency and idle CPU regress as effects grow

**What goes wrong:**
A new effect uses an opaque canvas (`getContext("2d", {alpha:false})`) or a full-screen filter and the board gains a black background; attract mode keeps the page animating forever and idle CPU rises; a hidden scene keeps rendering.

**Why it happens:**
OBS's default Custom CSS makes the body transparent (`body { background-color: rgba(0, 0, 0, 0); margin: 0px auto; overflow: hidden; }`, https://obsproject.com/kb/browser-source), but a streamer who edits Custom CSS can remove it. Today `frame()` in `overlay.js` runs `requestAnimationFrame` every frame and only skips drawing while idle; DOM Web Animations and attract-mode timers are not covered by that skip. "Shutdown source when not visible" and "Refresh browser when scene becomes active" both default off (same page). `obs-browser` exposes `obsSourceVisibleChanged` and `obsSourceActiveChanged` events (https://github.com/obsproject/obs-browser/blob/master/README.md).

**How to avoid:**
Set `html, body { background: transparent }` in `overlay.css` itself. Keep the 2D context default (alpha on). Pause attract mode, timers and drawing on `obsSourceVisibleChanged` false and when the widget is `hidden`. Measure idle CPU for 10 minutes on OBS 30 with attract mode on and off; budget it in the plan. Respect `prefers-reduced-motion` for camera zoom. Avoid per-frame `filter`/`backdrop-filter` on large areas.

**Phase to address:** Real-OBS verification phase (baseline), bigger moments phase (attract mode and camera zoom budgets).

### Pitfall 11: obs.py swallows failures and caches optimistic state

**What goes wrong:**
The "last drop" text goes stale or never updates after an OBS restart or one lost request, the streamer sees no error, and results appear to work.

**Why it happens (specific to `plinkathon/obs.py` and `plinkathon/engine.py`):**
- `setText` records `lastText[sourceName]` before the request runs, and `request()` returns `None` on timeout or send error. A failed write is cached as done and the same text is never retried.
- `lastText` is cleared only by `reconnect()` (settings change). When `runForever` reconnects after OBS restarts or a scene collection reload, the cache still claims the text is current.
- Helpers ignore the `{"error": ...}` dict that `request()` returns for failed requests (wrong source name, wrong source kind), so a typo in a source name is silent.
- `engine.py` starts text, media and CustomEvent work with bare `asyncio.create_task(...)`. Python's docs warn the loop keeps only weak references and an unreferenced task "may get garbage collected at any time, even before it's done" (https://docs.python.org/3/library/asyncio-task.html). Concurrent tasks can also reorder two rapid landings so an older text wins.
- A wrong password closes with `AuthenticationFailed` 4009 (https://github.com/obsproject/obs-websocket/blob/master/docs/generated/protocol.md) and the loop retries every 5 seconds forever.
- OBS 33 no longer starts the WebSocket server in Safe Mode (https://obsproject.com/blog/obs-studio-33-0-release-notes), which looks like "can't reach OBS".

**How to avoid:**
Set the cache only after a successful response, clear it on every new `Identified`, route OBS side effects through one ordered worker that holds task references and logs failures into the dashboard status ("failing outputs" already exists), distinguish auth failure from unreachable in `describeError`, stop retrying on 4009 until settings change, and add "test text source" and "test media source" buttons that report the returned error. Confidence: HIGH for the code observations (read from source), HIGH for the protocol facts.

**Phase to address:** Real-OBS verification phase.

### Pitfall 12: Presets "verified" once and drifting afterwards, plus double-applied time on retry or resend

**What goes wrong:**
A timer preset is written from docs, works in a demo, and breaks when the product changes. Separately, a retried or resent delivery adds the time twice because the timer applied the first request but the response timed out.

**Why it happens:**
Handoff already notes the Streamer.bot request shape was never confirmed against the real product. Outputs have retries and a manual resend (`docs/architecture.md`), but most timer endpoints that add seconds are not idempotent.

**How to avoid:**
Each preset records the product, version and date it was checked and links its source; add a contract test that asserts the exact request shape against recorded fixtures (not the live service). Send `dropId` as an idempotency key wherever the target supports one and make resend a deliberate, labeled action that warns for non-idempotent presets. Do not ship a preset for a product with no documented API or no way to test it. (Outputs code was not re-read for this file; confirm retry semantics in `outputs.py` during the phase.)

**Phase to address:** Output presets phase.

### Pitfall 13: Unsigned exe friction (SmartScreen, Defender, one-file extraction, data location)

**What goes wrong:**
Streamers see a SmartScreen warning or Defender quarantines the exe, one-file startup is slow, and the app writes `data/` somewhere surprising or loses settings between launches.

**Why it happens:**
No code signing means no publisher reputation. Community reports show PyInstaller exes being flagged and Microsoft sometimes declining to add detections after a submission (anecdotal, https://discuss.python.org/t/pyinstaller-false-positive/43171; LOW to MEDIUM). PyInstaller one-file mode extracts to a temp `_MEIxxxxxx` folder on every launch, is "a little slower to start", and leaves that folder behind after a crash or kill (https://pyinstaller.org/en/stable/operating-mode.html). Whether one-folder mode reduces false positives was not confirmed. `config.py` sets `dataDir = Path(os.environ.get("PLINKATHON_DATA", Path.cwd() / "data"))`, so a shortcut with a different "Start in" folder, or running from inside an unextracted zip, changes where data lives. `plinkathon/app.py` resolves static files from `__file__`, which points at the temp extraction folder in one-file mode unless data is bundled.

**How to avoid:**
Prefer one-folder zip (fast start, no temp extraction, easier to inspect) pending evidence otherwise. Resolve the data dir explicitly for a frozen build (next to the exe or under the user's app data folder, chosen once and documented), not from the working directory. Publish a SHA-256 for each release asset and build only in CI from the tagged source so the README can say how to verify it. Treat Microsoft's submission portal as a response to an actual Defender detection only: it does not clear consumer SmartScreen warnings. Document "More info, Run anyway" with a screenshot, and keep the Python install as the documented alternative. Code signing is the real fix: Microsoft's Artifact Signing service exists (https://learn.microsoft.com/en-us/azure/artifact-signing/overview) but eligibility for an individual open source author, cost and SmartScreen effect were not verified, and adding a paid vendor is a Tier 3 owner decision. Pin the PyInstaller version and check Python 3.13 support (unverified). Closing the console window stops the server mid-stream, so say so on first run or provide a tray or clear "keep this window open" text.

**Warning signs:**
"Windows protected your PC" in the first user report. A fresh unzip on a clean VM works but a re-launch from a shortcut shows empty settings.

**Phase to address:** Windows download packaging phase (test on a clean Windows VM or user account with Defender on).

### Pitfall 14: First public push exposes personal details and cannot be taken back

**What goes wrong:**
The repo goes public with the owner's first name, local drive paths and personal tooling references in tracked docs, or with a credential in history, and removing it later requires a history rewrite that does not clear forks or cached commit views.

**Why it happens:**
A grep of tracked files (excluding the virtual environment) shows the owner's first name and a local path or wiki reference in `CLAUDE.md`, `docs/handoff.md`, `docs/decisions.md` and `.planning/PROJECT.md`. GitHub's own guidance (https://docs.github.com/en/authentication/keeping-your-account-and-data-secure/removing-sensitive-data-from-a-repository) says rotate secrets first, that a rewrite does not remove data from forks or from commits reachable by SHA, and that GitHub Support only helps when rotation is not enough. The `.planning/` directory is planned to be public, so research and plan files are published too.

**How to avoid:**
Before the first push to the public remote: replace personal names and local paths in tracked docs with neutral wording, scan the full history and working tree with gitleaks, confirm `data/` (which holds the API token, OBS password and future OAuth tokens) is ignored and absent from the exe zip, replace the three `OWNER` placeholders, and create the repo with push protection and secret scanning on (public repos get these: https://docs.github.com/en/code-security/getting-started/quickstart-for-securing-your-repository). Add `SECURITY.md` contact details that do not expose a personal address. Install the CI, issue forms and Dependabot files from the owner's zip, not from memory. Keep release workflow permissions minimal (`contents: write` only on the release job) and avoid `pull_request_target` for fork PRs. Check the AGPL obligations for the exe: ship `LICENSE`, a source link and third party notices for bundled dependencies and fonts. Use the owner's tag scheme consistently for release automation.

**Phase to address:** Public repo and CI phase, as the gate before anything is pushed to a public remote.

## Minor Pitfalls

### Pitfall 15: Real-hardware verification done on the authoring PC only

**What goes wrong:** "Verified" means it worked on the one PC where OBS, Streamer.bot and Docker were installed minutes earlier.
**Prevention:** Record versions (OBS, obs-websocket, Streamer.bot, Docker) in `docs/handoff.md` per check. Test the Docker image's reach to a host OBS: inside a container `127.0.0.1` is the container, so `ObsSettings.host` needs a host-reachable address (Docker Desktop's host alias is unverified here), and the app's local-trust shortcut does not apply to container requests (documented behavior in `handoff.md`). Test `run.ps1` on PowerShell 5.1 from a clean clone.

### Pitfall 16: obs-websocket request shape assumptions

**What goes wrong:** `SetInputSettings` with `{"text": ...}` is assumed to work for both GDI+ and FreeType text sources.
**Prevention:** The protocol defines `SetInputSettings` with `inputName`, `inputSettings` and `overlay` (default true) and `TriggerMediaInputAction` with `OBS_WEBSOCKET_MEDIA_INPUT_ACTION_RESTART` (https://github.com/obsproject/obs-websocket/blob/master/docs/generated/protocol.md, HIGH). That the `text` key is right for both text source kinds is unverified: confirm with `GetInputSettings` against real OBS. Default port is 4455 and OBS generates a password on first load (https://github.com/obsproject/obs-websocket/blob/master/README.md).

### Pitfall 17: Unhandled aliases silently dropping events

**What goes wrong:** `normalizeType` maps `bits`, `cheer`, `tip` and `donation` to `custom`, and `planDrops` returns no drop when `seconds` is missing or zero, so those events vanish without a visible reason.
**Prevention:** Return a distinct `ignored` reason ("custom event without seconds") and show it in the dashboard feed. Relevant when native intake or presets start emitting cheers.

## Technical Debt Patterns

| Shortcut | Immediate Benefit | Long-term Cost | When Acceptable |
|----------|-------------------|----------------|-----------------|
| Dedupe by `event.id` only | Already written | Double counts across sources (Pitfall 1) | Never once a second intake source exists |
| Fire-and-forget `asyncio.create_task` for OBS and outputs | Short code | Tasks can be collected, order is lost, failures invisible | Never; use one tracked worker |
| Trusting hand-written test payloads for Twitch and Kick | Fast tests | Real shape differs (gift/total, nullable fields) | Only alongside at least one recorded real payload per event type |
| Validating keyframes in the dashboard only | Simple UI | Import and hand-edited files bypass it | Never; validate in the model |
| One-file exe for easier download | One file | Slow start, temp folders, more antivirus attention | Only if one-folder testing shows no benefit |
| Committing `.planning/` and `CLAUDE.md` unreviewed | Visible roadmap | Personal details in public history | Only after the pre-publish scrub |

## Integration Gotchas

| Integration | Common Mistake | Correct Approach |
|-------------|----------------|------------------|
| Twitch EventSub WebSocket | App token, late subscribe, replying on the socket | User token with `channel:read:subscriptions`, subscribe within 10 s, Pong only |
| Twitch auth | Timer-based refresh, overwriting refresh token late | React to 401, persist the new refresh token first |
| Twitch gifts | Counting `channel.subscribe` for gift recipients | Ignore `is_gift`, use `channel.subscription.gift.total` |
| Kick events | Tunnel to the main app port | Separate loopback webhook listener, signature required |
| Kick subscriptions | Subscribe once and forget | Re-list and resubscribe at every start (auto-unsubscribe after a day of failures) |
| obs-websocket | Treat `None` from `request()` as success | Check the response, report errors, clear caches on reconnect |
| OBS browser source | Assume browser-tab behavior for audio and caching | Test in real OBS 30 and current OBS, set cache headers |
| Timer outputs | Resend as a free action | Idempotency key where supported, labeled resend otherwise |

## Performance Traps

| Trap | Symptoms | Prevention | When It Breaks |
|------|----------|------------|----------------|
| Per-ball `decodeAudioData` | Hitch on every landing | Decode once at load | First big gift bomb |
| Unbounded keyframe or filter cost | Dropped frames in the stream encode | Magnitude and count caps, test on a mid-range GPU | Any heavy custom effect on OBS 30 |
| Attract mode timers plus DOM animations | Idle CPU no longer near zero | Pause when hidden or idle-hidden, measure | After attract mode ships |
| Replaying all of `results.jsonl` at start | Slow start | Existing P2 item; rotate with a backup | Years of use (per handoff estimate) |
| Large gift counts with `groupGiftBatches` off | Many balls queued | `maxBallsPerBatch` already caps; keep the cap on new sources | A 1000-gift bomb |

## Security Mistakes

| Mistake | Risk | Prevention |
|---------|------|------------|
| Tunnel forwards to the main port while `allowLocalWithoutToken` is on | Remote unauthenticated writes (Pitfall 5) | Separate webhook listener, signature check |
| Kick or Twitch tokens in exports, logs or `/ws` | Account takeover | Strip `secret` fields on export, redact logs, keep out of `/ws` (invariant 4) |
| Keyframe `url()` values | Third-party request from the stream PC, tracking | Reject `url(` and `image-set(` |
| Joining client file names to the sounds path | Path traversal, device-name hangs on Windows | Serve by id from a directory listing |
| Disabling signature checks for Kick "temporarily" | Anyone who learns the tunnel URL can mint subs | Fail closed, no off switch |
| Imported themes treated as safe | Hostile CSS or keyframes via a shared file | Same validation as hand-typed input |

## UX Pitfalls

| Pitfall | User Impact | Better Approach |
|---------|-------------|-----------------|
| Both bot and native on with no warning | Double time and balls | Visible conflict banner and a per-event source choice |
| Silent loss during a Twitch reconnect | Streamer cannot tell why a sub is missing | Show "possible gap" with times in the feed |
| Auth expiry discovered at stream start | Native intake dead on air | Startup token check with one-click re-login |
| Kick needs a developer app and a tunnel | Setup abandoned | Honest README section, optional feature, bot path remains |
| SmartScreen wall on first launch | Distrust of an unknown exe | Screenshot walkthrough, checksum, Python alternative |
| Failing OBS source name gives no message | Streamer thinks the feature is broken | Test buttons that print the OBS error text |

## "Looks Done But Isn't" Checklist

- [ ] **Native Twitch intake:** often missing reconnect, token refresh persistence and the gift/total mapping. Verify with a real gift bomb on a test channel and a forced network drop.
- [ ] **Dedupe:** often missing the cross-source case. Verify with bot and native both on for one real sub, expecting one ball.
- [ ] **Kick:** often missing resubscribe on start and signature verification. Verify after leaving the app off for 24 hours and with a forged request (expect rejection).
- [ ] **Sound packs:** often missing the fallback and the size cap. Verify a corrupt file, a 50 MB file and a file named `NUL.wav`.
- [ ] **Custom keyframes:** often missing server validation on import. Verify a `url()` value, `iterations: Infinity` and a keyframe set that ends at opacity 0.
- [ ] **Per-slot effects:** often missing migration for old slot data. Verify loading a 0.2.0 `settings.json`.
- [ ] **Attract mode:** often missing the idle CPU check. Verify 10 minutes idle in OBS 30 with the scene visible and hidden.
- [ ] **OBS integration:** often missing restart recovery. Verify text updates after closing and reopening OBS mid-session.
- [ ] **Exe download:** often missing the data location and clean-machine test. Verify launch from a shortcut with a different "Start in" folder.
- [ ] **Public repo:** often missing the scrub. Verify gitleaks clean, no names or local paths in tracked docs, `OWNER` placeholders gone, `data/` absent from the zip.

## Recovery Strategies

| Pitfall | Recovery Cost | Recovery Steps |
|---------|---------------|----------------|
| Double counted subs mid-stream | MEDIUM | Turn off one source, use resend/undo tooling to correct the timer, add the fingerprint dedupe |
| Twitch token invalid | LOW | One-click device flow login, subscriptions recreate automatically |
| Kick unsubscribed after downtime | LOW | Startup list and resubscribe; manual "resubscribe" button |
| Stale overlay in OBS | LOW | "Refresh cache of current page", then ship cache headers |
| Secret or personal detail pushed public | HIGH | Rotate secrets first, then history rewrite and GitHub Support request; forks keep copies |
| Hostile keyframes or audio loaded | LOW | Reset the offending setting from the dashboard; validator rejects it on next load |
| Exe flagged by Defender | MEDIUM | False-positive submission, direct users to Python install, evaluate signing |

## Pitfall-to-Phase Mapping

Phase kinds, not final numbers; the roadmap should map them.

| Pitfall | Prevention Phase | Verification |
|---------|------------------|--------------|
| 1 Double count across sources | Native Twitch intake | Test: bot and native for one real event give one ball; bomb budget not doubled |
| 2 Gift event shape | Native Twitch intake | Recorded real gift bomb payloads replayed in a test |
| 3 EventSub lifecycle | Native Twitch intake | Fake server tests: welcome, keepalive timeout, reconnect, 4003, duplicate id |
| 4 Token lifecycle and secret export | Native Twitch intake, public repo audit | Crash-between-refresh test, export contains no secrets |
| 5 Kick delivery and tunnel | Kick spike, then Kick intake | Forged request rejected, main port not reachable via tunnel, resubscribe on start |
| 6 Chromium version spread | Real-OBS verification, every overlay phase | Overlay run in OBS 30 and current OBS, no console errors |
| 7 Untrusted audio and keyframes | Sound packs, bigger moments | Hostile input test file passes, no third-party requests from overlay |
| 8 Browser source audio | Real-OBS verification, sound packs | Sound audible in OBS in both audio routing modes |
| 9 Stale cache | Real-OBS verification, packaging | Upgrade test: overlay refreshes without manual cache clear |
| 10 Transparency and idle CPU | Real-OBS verification, bigger moments | Idle CPU measurement recorded, transparent background with custom CSS removed |
| 11 obs.py failure handling | Real-OBS verification | OBS restart test, wrong source name surfaces an error, wrong password stops retry loop |
| 12 Preset drift and resend | Output presets | Contract test per preset, idempotency documented |
| 13 Unsigned exe | Windows packaging | Clean VM run with Defender on, checksum published, data dir stable |
| 14 Public push scrub | Public repo and CI (gate) | gitleaks clean, tracked docs reviewed, push protection on |

## Sources

Official and primary (HIGH):
- Twitch EventSub WebSocket handling: https://dev.twitch.tv/docs/eventsub/handling-websocket-events/
- Twitch EventSub WebSocket reference: https://dev.twitch.tv/docs/eventsub/websocket-reference/
- Twitch EventSub overview (at least once delivery): https://dev.twitch.tv/docs/eventsub/
- Twitch channel events reference: https://dev.twitch.tv/docs/eventsub/reference/channel.md
- Twitch chat events reference: https://dev.twitch.tv/docs/eventsub/reference/chat.md
- Twitch device code flow: https://dev.twitch.tv/docs/authentication/getting-tokens-oauth/
- Twitch refresh tokens: https://dev.twitch.tv/docs/authentication/refresh-tokens/
- Kick events introduction, types, subscribing, webhook security, OAuth and scopes: https://docs.kick.com/events/introduction.md, https://docs.kick.com/events/event-types.md, https://docs.kick.com/events/subscribe-to-events.md, https://docs.kick.com/events/webhook-security.md, https://docs.kick.com/getting-started/generating-tokens-oauth2-flow.md, https://docs.kick.com/getting-started/scopes.md
- obs-websocket protocol and README: https://github.com/obsproject/obs-websocket/blob/master/docs/generated/protocol.md, https://github.com/obsproject/obs-websocket/blob/master/README.md
- OBS release notes 31, 32, 33: https://obsproject.com/blog/obs-studio-31-0-release-notes, https://obsproject.com/blog/obs-studio-32-0-release-notes, https://obsproject.com/blog/obs-studio-33-0-release-notes
- OBS browser source guide: https://obsproject.com/kb/browser-source
- obs-browser source and README: https://github.com/obsproject/obs-browser/blob/master/browser-app.cpp, https://github.com/obsproject/obs-browser/blob/master/README.md
- Starlette `FileResponse` headers: https://github.com/encode/starlette/blob/master/starlette/responses.py
- Python asyncio task reference: https://docs.python.org/3/library/asyncio-task.html
- PyInstaller operating mode: https://pyinstaller.org/en/stable/operating-mode.html
- Windows file naming rules: https://learn.microsoft.com/en-us/windows/win32/fileio/naming-a-file
- MDN keyframe formats: https://developer.mozilla.org/en-US/docs/Web/API/Web_Animations_API/Keyframe_Formats
- GitHub removing sensitive data and repository security quickstart: https://docs.github.com/en/authentication/keeping-your-account-and-data-secure/removing-sensitive-data-from-a-repository, https://docs.github.com/en/code-security/getting-started/quickstart-for-securing-your-repository
- Microsoft Artifact Signing overview (existence only): https://learn.microsoft.com/en-us/azure/artifact-signing/overview

Community and anecdotal (LOW to MEDIUM, used only as warning signs):
- PyInstaller antivirus reports: https://discuss.python.org/t/pyinstaller-false-positive/43171
- OBS "Control audio via OBS" reports: https://obsproject.com/forum/threads/no-audio-in-browser-source-when-using-control-audio-via-obs.161356
- CEF proprietary codec note: https://github.com/chromiumembedded/cef/issues/3559

Unverified, to confirm in the owning phase: OBS 30 engine version (taken from the project constraint), `text` key for both text source kinds, MP3 and AAC playback in OBS's CEF build, whether one-folder PyInstaller reduces detections, Artifact Signing eligibility and cost, Python 3.13 with the pinned PyInstaller, Docker host alias for reaching OBS, `outputs.py` retry semantics, whether settings export currently redacts secrets.

*Pitfalls research for: local plinko subathon widget for OBS*
*Researched: 2026-12-08*
