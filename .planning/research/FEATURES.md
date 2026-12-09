# Feature Research

> Fact-checked after writing. Where this file and the Corrections list in SUMMARY.md disagree, SUMMARY.md wins. That includes the Subathon Manager request shape.

**Domain:** Subathon plinko widget for OBS (alert-style overlay, with outputs to subathon timers and sub intake from bots)
**Researched:** 2026-12-08
**Confidence:** MEDIUM (every external claim comes from vendor docs read through WebFetch or WebSearch. No curated docs provider was available, so the confidence seam rates single web fetches LOW and cross-checked ones MEDIUM. Every request shape below must be replayed against the real product in the verification phase before it ships as a preset.)

Scope: the 0.2.0 app already has intake, server-rolled results, canvas overlay, templated HTTP outputs, obs-websocket and a schema-driven dashboard. This file covers only what the Active requirements in PROJECT.md need. Nothing here proposes a timer, a hosted service, YouTube memberships or multiple boards (all Out of Scope).

## Headline findings

1. Most subathon timers have no documented add-time HTTP API. They take time from platform events or chat commands. Only a few expose a local or web API (section "Timer integration matrix").
2. Streamer.bot is the common glue. Its HTTP server accepts `POST /DoAction` (documented, 204 on success) and its Fetch URL sub-action only supports GET, which fits Plinkathon's existing `GET /api/hook`.
3. A localhost app cannot receive Kick sub events directly. Kick delivers events by webhook only and the URL must be publicly reachable. Streamer.bot receives them through its own website relay, so a streamer needs no tunnel. This closes the open risk in PROJECT.md.
4. Streamers expect per-event sounds, volume control, condition-based variations (including "gifted at least N subs at once") and a test button. The existing dashboard already has the test button.

## Feature Landscape

### Table Stakes (Users Expect These)

| Feature | Why Expected | Complexity | Notes |
|---------|--------------|------------|-------|
| Per-event sound with volume, stock or uploaded file | Streamlabs gives every platform event its own sound, volume, and a choice of stock or uploaded audio (https://support.streamlabs.com/hc/en-us/articles/52499995174299-Setting-Up-Your-Streamlabs-Alerts). Plinkathon equivalent is per-slot landing sound plus sound packs | MEDIUM | Needs a files-in-`data/sounds` listing, per-sound volume, synth fallback. Confidence MEDIUM |
| Condition-based variations by event size | Streamlabs variations include "User gifted at least <amount> subs at once" and "Subscription tier is <tier>" (https://streamlabs.com/content-hub/post/how-do-alert-box-variations-work). StreamElements ships separate gifted-sub and community-gift variations so a 10-sub gift does not fire 10 alerts (https://support.streamelements.com/hc/en-us/articles/16789217829778-Setting-Up-Twitch-Alerts-with-StreamElements-Overlays, read via search excerpt only). Plinkathon equivalent is the alternate entrance with a threshold plus existing gift grouping | MEDIUM | The server must choose the sequence (invariant 3 and 1). Test which sequence is picked. Confidence MEDIUM |
| Test or emulate button per alert | StreamElements recommends "Emulate" per variation (https://streamhub.world/streamer-blog/software/955-adding-custom-stream-alerts-with-streamelements-customization-and-triggers/, third party, LOW) | LOW | Already built ("Send test", live preview). Keep it covering every new effect |
| Alert queue and delay control | Streamlabs has a global alert delay for all alert types (same Streamlabs article above) | LOW | Already covered by queue, `maxQueuedBalls` and `holdAfterMs`. No new work |
| Custom code escape hatch | Streamlabs offers a Custom HTML/CSS/JS toggle per alert (same article, details not verified). Plinkathon equivalent is themes plus custom keyframes | MEDIUM | Keyframes JSON is validated server side. Themes already exist |
| Output to the streamer's existing timer | Subathon tools take time from events or commands, so the result must reach one of them | MEDIUM | Section "Timer integration matrix" |
| Sub intake without writing code | Streamers expect "connect account and go". Today that needs Streamer.bot (documented path) | MEDIUM to HIGH | Native Twitch (device flow), Kick via Streamer.bot (docs only) |

### Differentiators (Competitive Advantage)

| Feature | Value Proposition | Complexity | Notes |
|---------|-------------------|------------|-------|
| Per-slot landing sound, confetti and floater color | Each slot has its own identity, so the board reads as a designed object not a generic wheel | MEDIUM | New optional fields on `PlinkoSlot`, expandable row in slot table. Depends on sound packs for file choice |
| Sound packs with fallback to synth | Streamers bring their own audio without code, and nothing breaks when a file is missing | MEDIUM | Local files only (invariant 7). Do not bundle third-party or copyrighted audio. See pitfalls |
| Alternate entrance and "incoming" banner for large gift bombs | Makes a 50-sub gift feel bigger than a single sub, the "scaled alert" streamers know from alert tools | MEDIUM | Threshold setting, server picks sequence, timeline shows both |
| Attract mode (idle ghost ball) | Widget never looks frozen while shown. No verified source says streamers expect it, treat as taste. Confidence LOW | LOW | Must not touch results or outputs. Runs only in the `shown` hold window |
| Jackpot camera zoom | Strongest single moment of the board | MEDIUM | Respect reduced motion. Whether OBS's browser honors the OS reduced-motion setting is unverified |
| Custom keyframes for entrance and exit | Power users get any animation without forking | MEDIUM | JSON validated server side, preview replays, clear refusal message |
| Server-authoritative rolls with replay on restart | Trust story ("not rigged client") that hosted alert tools do not advertise | Already built | Keep as a headline in README |
| Timer-agnostic output with verified presets | The one tool that adjusts time in whatever timer the streamer already trusts | MEDIUM | Presets only where a documented API exists |

### Anti-Features (Commonly Requested, Often Problematic)

| Feature | Why Requested | Why Problematic | Alternative |
|---------|---------------|-----------------|-------------|
| Built-in countdown or timer UI | Competitors bundle one (Marathon-Timer, Subathon Manager) | Out of Scope (decisions.md 1). Duplicates trusted tools | Outputs and presets |
| Text to speech | Present in StreamElements alerts | Adds a vendor or a speech engine, unverified in OBS's browser. Not in Active requirements | Defer. Sound packs cover custom audio |
| Bundled meme or hit-song sound library | Streamers like familiar sounds | AGPL distribution and copyright risk. Public repo | Ship synthesized default plus a few CC0 clips if any, document where to drop files |
| Hosted relay or cloud account for events | Would make Kick direct | Out of Scope (local tool, no hosted service). Adds a subprocessor | Streamer.bot as relay for Kick |
| Per-sound upload through the browser dashboard to arbitrary paths | Convenient | Path traversal and write endpoint risk | Read-only listing of `data/sounds`. If upload is wanted later, plain file names only, as themes do |
| Randomness in the overlay for effects that change outcomes | Easier animation code | Breaks invariant 1 | Cosmetic randomness only, results from server |
| Unofficial Kick chat websocket scraping | Looks like a way to get Kick subs locally | Not in official docs, can break or violate terms. Unverified | Streamer.bot relay or Kick's official webhooks |
| Native YouTube, multiple boards, translations | Common asks | Out of Scope or after v1 | Backlog P2 |

## Timer integration matrix

What each popular subathon timer offers for adding seconds from another program. "No usable API" means no HTTP, WebSocket or other programmatic add-time interface was found in its own docs. Chat commands do not count: Plinkathon cannot post to chat.

| Timer or bridge | Verdict | Request shape, auth, source | Confidence |
|-----------------|---------|-----------------------------|------------|
| Streamer.bot (bridge to any timer built on Streamer.bot actions) | Has a documented local API | `POST http://127.0.0.1:7474/DoAction`, header `Content-Type: application/json`, body `{"action":{"id":"<guid>","name":"<name>"},"args":{"key":"value"}}` (id or name, args optional). Response `204 No Content`. No authentication documented. HTTP server must be started (Servers/Clients, HTTP Server, Auto Start is off by default; default host 127.0.0.1, port 7474). https://docs.streamer.bot/api/http/requests/do-action and https://docs.streamer.bot/api/http/guide/configuration. How `args` surface inside the action is not documented (the executing-actions page is a stub, https://docs.streamer.bot/api/http/guide/executing-actions), so confirm in the verification phase | MEDIUM |
| Subathon Manager (open source, AGPL-3.0-only, Windows first) | Has a documented local REST and WebSocket API | `POST /api/data/control` with JSON. Add time: `{"type":"ExternalSub","amount":1,"seconds":60,"points":1,"user":"MyService","id":"<guid>"}`. Active multipliers apply. Also `{"type":"ExternalDonation","currency":"USD","amount":"12.34","user":"MyService"}` and `{"type":"Command","command":"RunAction","message":"<action name>","user":"MyService"}`. Auth not documented. The page shows host and port only in the WebSocket example `ws://localhost:14040/ws`, so the REST port is unverified. Source: https://subathonmanager-docs.pages.dev/latest/Development/ . Project README gives no port and links https://docs.subathonmanager.app , only 25 GitHub stars at fetch time, so "popular" is unproven (https://github.com/WolfwithSword/SubathonManager). Calling it over HTTP creates no AGPL linking problem | MEDIUM for shape, LOW for port and auth |
| Mix It Up (automation bot, can drive a timer such as Subathon Manager) | Has a documented local API | `POST http://localhost:8911/api/v2/commands/{commandId}`, `Content-Type: application/json`, body `{"Platform":"Twitch","Arguments":"arg1 arg2 arg3","IgnoreRequirements":false}`, optional `SpecialIdentifiers` map. Enable under Services, Developer API, Connect. No auth documented. Reference: https://mixitup.bot/desktopapidocs/ (not read). Source: https://mixitup.bot/docs/reference/developer-api | MEDIUM |
| Stagetimer (generic event countdown, not subathon branded, cloud) | Has a documented web API | `GET https://api.stagetimer.io/v1/add_time?room_id=<ROOM>&amount=30s` (or `milliseconds=30000`, not both) and `/v1/subtract_time`. Auth: `Authorization: Bearer <API_KEY>` or `api_key` query parameter. Acts on the selected timer. Docs say any paid license, free plan not stated. Source: https://stagetimer.io/docs/api/ . Useful for a negative slot (`subtract_time`) | MEDIUM |
| Streamer.bot Subathon Countdown Timer extension | No usable API | Time from Twitch sub events and chat command `!subathonAdd <duration>` only. https://extensions.streamer.bot/t/subathon-countdown-timer/392 | MEDIUM |
| Mustached Maniac "Pretty Okay-ish SUBATHON" (Streamer.bot extension) | Partial: a Streamer.bot action can add a fixed number of seconds | Custom Triggers "watch any Streamer.bot action and add a set number of seconds whenever it runs". Seconds are fixed per trigger, so variable results from the board cannot be passed in per the page. No input arguments documented. https://mustachedmaniac.com/extensions/subathon | MEDIUM |
| tawmae "SUBATHON" (Streamer.bot) | No usable API | Local WebSocket at 127.0.0.1:8080 serves the overlay and dock only. Chat command `!subathonAddTime`, dock Add button. No add-time args documented. https://tawmae.xyz/subathon | MEDIUM |
| Blerp subathon timer | No usable API found | Time added by connected platform events. Only integration point in its guides is the overlay browser source URL. Product page returned 403 to the fetch tool. https://blerp.com/blog/post/blerp-subathon-timer-setup-guide (search excerpt) | LOW |
| Marathon-Timer | No usable API found | Subs, cheers and donations add time, chat commands on Twitch, Kick and YouTube. No API mentioned on its page or in its comparison. https://www.marathon-timer.com/ | MEDIUM |
| StreamElements Subathon widget | No documented HTTP add-time API | Chat command for mods (`addtime`). https://widgets.streamelements.com/element/subathon-widget (search excerpt). A bot "say" call could in theory type the command, but the endpoint was not verified and bot messages may not be parsed as commands. Do not build on it | LOW |
| Streamlabs Stream Timer, TriBathon, subathontimer.com, Aurora Subathon Timer | Unverified | Pages unreachable or not found by the tools used. State "unverified", not "no API" | LOW |
| SAMMI | Unverified | No official docs reached. Do not ship a preset | LOW |

Takeaways for the roadmap:

- Ship presets that were checked against a documented API: Streamer.bot DoAction, Subathon Manager external events, Mix It Up command, Stagetimer. Everything else is a generic webhook template with a "no known API" note in the README.
- Streamer.bot-hosted timers need a user-made action that reads the seconds argument. The README should provide an importable action or exact C# for it. Whether the action can then call a given extension's add-time is unverified.
- Streamer.bot Fetch URL is GET only ("Only GET requests are supported at this time", https://docs.streamer.bot/api/sub-actions/core/network/fetch-url). Inbound events to Plinkathon from Streamer.bot should use the GET hook or C# for POST.

## Sub intake: who relays Kick and Twitch to local HTTP

| Source | What it does | Local HTTP to Plinkathon | Confidence |
|--------|-------------|--------------------------|------------|
| Streamer.bot Kick triggers | Triggers: Subscription (`duration`, `monthsSubscribed`, `expiresAt`), Resubscription, Gift Subscription, Mass Gift Subscription (`count`, `recipient.#.userName`, `subscribedAt`). Kick webhooks are "forwarded to Streamer.bot through the Streamer.bot Website Integration". Setup: sign in to Streamer.bot, Platforms, Kick, log in as Broadcaster Account, and connect the same Kick account on the Streamer.bot website. Streamer.bot must stay online and signed in. Sources: https://docs.streamer.bot/guide/platforms/kick , https://docs.streamer.bot/api/triggers/kick/subscriptions/mass-gift-subscription , https://docs.streamer.bot/api/triggers/kick/subscriptions/subscription . The user variable names (collapsed in docs) are unverified | Yes: Fetch URL (GET) to Plinkathon `GET /api/hook`, or C# POST to `/api/events` | MEDIUM |
| Streamer.bot Twitch triggers | Gift Subscription variables: `tier`, `fromGiftBomb`, `subBombCount`, `recipientUserName`, `anonymous`. Gift Bomb variables: `gifts`, `tier`, `anonymous`, `bonusGifts`. Sources: https://docs.streamer.bot/api/triggers/twitch/subscriptions/gift-subscription , https://docs.streamer.bot/api/triggers/twitch/subscriptions/gift-bomb . This confirms `%tier%`, `%gifts%` and `%fromGiftBomb%` from handoff.md, but `%user%` was not checked | Yes, same as above | MEDIUM |
| Official Kick webhooks (direct) | Events: `channel.subscription.new`, `channel.subscription.renewal`, `channel.subscription.gifts`, `kicks.gifted` and others (https://docs.kick.com/events/event-types.md). Delivery is webhook only: the URL "must be accessible over the public internet" and localhost "won't work unless you expose them" via a tunnel (https://docs.kick.com/events/introduction.md). Subscribe with `POST https://api.kick.com/public/v1/events/subscriptions`, body `{"events":[{"name":"channel.subscription.new","version":1}],"method":"webhook"}`, scope `events:subscribe` (https://docs.kick.com/events/subscribe-to-events.md). Verify with headers `Kick-Event-Signature`, `Kick-Event-Message-Id`, `Kick-Event-Message-Timestamp` over `id.timestamp.rawBody` using the public key from `https://api.kick.com/public/v1/public-key` (https://docs.kick.com/events/webhook-security.md). Kick unsubscribes the app after more than a day of failed delivery | No. Needs a public HTTPS URL, so a local-only app needs a relay or tunnel | HIGH on the "no localhost" fact (three pages agree), MEDIUM on details |
| Mix It Up | Documents Kick pages for channel point and Kicks commands (https://dev.site.mixitupapp.com/docs/platforms/kick/kick-channel-point-commands). A Kick subscription event trigger was not found | Possible through Developer API only if a Kick sub trigger exists | LOW |
| SAMMI | Third-party "Kick for SAMMI" extension on itch.io. Sub events not confirmed | Unverified | LOW |

Kick payload facts that affect intake design (https://docs.kick.com/events/event-types.md):

- Kick sub events carry no tier field. Intake needs a default tier for Kick.
- `channel.subscription.new` and `renewal` carry `duration`. `channel.subscription.gifts` has `gifter` (nulled when anonymous), a `giftees` array and no duration. Gift count equals the length of `giftees`.
- The docs do not say whether a gift also fires `channel.subscription.new` per recipient. Until that is tested, dedupe must treat a gift and its recipient events as one group. Unverified.
- Events are at-least-once (message id is documented as an idempotency key). Dedupe on `Kick-Event-Message-Id` if native Kick is ever built.

Native Twitch facts (https://dev.twitch.tv/docs/eventsub/handling-websocket-events/ , https://dev.twitch.tv/docs/authentication/getting-tokens-oauth/ , https://dev.twitch.tv/docs/eventsub/reference/channel):

- EventSub over WebSocket at `wss://eventsub.wss.twitch.tv/ws` needs a user access token. App access tokens make the subscriptions fail.
- Limits per user token: 3 WebSocket connections with enabled subscriptions, 300 subscriptions per connection. Server sends a reconnect message about 30 seconds before closing; keepalive timeout defaults are set in the Welcome message.
- Device code flow: `POST https://id.twitch.tv/oauth2/device` with `client_id` and `scopes`, then poll `POST https://id.twitch.tv/oauth2/token` with `grant_type=urn:ietf:params:oauth:grant-type:device_code`. Public clients need no secret. Device and refresh tokens are single use, so store the new refresh token atomically.
- `channel.subscribe` needs scope `channel:read:subscriptions` with the token user equal to the broadcaster. It has `is_gift` and `tier` (`1000`, `2000`, `3000`). The fields of `channel.subscription.gift` (total, anonymous) were not confirmed (document was truncated). Verify before writing the parser.
- A Twitch application with a client ID must be registered by the project owner. This is a human step.

## Feature Dependencies

```
Verified against real OBS and Streamer.bot (Active 1)
    └──gates──> every preset and every "works in OBS" claim

Sound packs (file listing, per-sound volume, fallback)
    └──requires──> audio loader in overlay.js (local files, Web Audio)
    └──enhances──> Per-slot effects (slot picks a file from the pack)

Per-slot effects (PlinkoSlot fields, expandable row)
    └──requires──> dashboard schema widgets (config.py hints)
    └──enhances──> Jackpot camera zoom (zoom toward winning slot)

Bigger moments: alternate entrance for large events
    └──requires──> server-side sequence choice by event size
    └──requires──> presence state machine (entranceTotalMs per sequence)
Attract mode ──requires──> presence "shown" and hold window
Custom keyframes ──requires──> server validation, preview replay

Timer presets ──requires──> verified request shapes (verification phase)
    └──requires──> templated outputs with headers and per-context escaping (existing)

Native Twitch ──requires──> input-source shape that only creates InboundEvent
    └──requires──> secret setting widget (existing "secret" hint)
    └──requires──> registered Twitch client ID (human)
Kick via Streamer.bot ──requires──> Streamer.bot inbound docs verified, default tier for Kick
Native Kick ──conflicts──> local-only, no public endpoint (needs tunnel or relay)

Windows exe ──requires──> bundled static, fonts, themes, sounds directory outside the bundle
Public repo and release ──requires──> .github files from owner, OWNER placeholders replaced
```

### Dependency Notes

- **Sound packs before per-slot effects:** the slot needs something to point at, and both share the same audio loader and volume model.
- **Bigger moments need timing changes in the engine:** `launchReady` waits `entranceTotalMs()`, so a longer entrance for large events changes the wait. Keep it one code path that takes the chosen sequence.
- **Presets require verification first:** handoff.md lists unverified Streamer.bot request shapes. Do not publish presets for products never run against.
- **Native Kick conflicts with the local-only constraint:** a public HTTPS endpoint is a new exposure and an authn model change. That is a human decision (see below).
- **Windows exe and sound packs interact:** user audio must live in the data directory, not inside a frozen bundle.

## MVP Definition

PROJECT.md says v1 includes all Active items, so this is ordering and cut lines, not a scope change.

### Launch With (v1)

- [ ] Real OBS, obs-websocket and Streamer.bot verification with fixes: everything else rests on it
- [ ] Streamer.bot DoAction preset and Streamer.bot as the documented Twitch and Kick intake path: covers Kick with docs only
- [ ] Sound packs and per-slot effects: core of "make the board their own"
- [ ] Bigger moments (alternate entrance, attract mode, camera zoom, custom keyframes): the headline visuals for the README clip
- [ ] Subathon Manager, Mix It Up and Stagetimer presets, each replayed against the real product
- [ ] Native Twitch EventSub intake
- [ ] Windows download, public repo, CI and release

### Add After Validation (v1.x)

- [ ] Native Kick intake: only after the owner decides how to expose or relay a public endpoint (see decision list)
- [ ] More timer presets: when a timer publishes an add-time API
- [ ] Sound upload from the dashboard: if streamers ask, with plain file names only

### Future Consideration (v2+)

- [ ] Multiple boards, translations, accessibility pass, rate limit, history rotation: already P2 in handoff.md
- [ ] Text to speech: no verified demand and adds a dependency

## Feature Prioritization Matrix

| Feature | User Value | Implementation Cost | Priority |
|---------|------------|---------------------|----------|
| Real-world verification | HIGH | MEDIUM | P1 |
| Streamer.bot preset and docs for Twitch and Kick | HIGH | LOW | P1 |
| Sound packs | HIGH | MEDIUM | P1 |
| Per-slot effects | HIGH | MEDIUM | P1 |
| Alternate entrance for large events | HIGH | MEDIUM | P1 |
| Windows download | HIGH | MEDIUM | P1 |
| Public repo, CI, release | HIGH | LOW | P1 |
| Subathon Manager preset | MEDIUM | LOW | P2 |
| Mix It Up preset | MEDIUM | LOW | P2 |
| Native Twitch | MEDIUM | HIGH | P2 |
| Camera zoom | MEDIUM | LOW | P2 |
| Custom keyframes | LOW to MEDIUM | MEDIUM | P2 |
| Attract mode | LOW to MEDIUM | LOW | P2 |
| Stagetimer preset | LOW | LOW | P3 |
| Native Kick | MEDIUM | HIGH | P3 until decided |

**Priority key:** P1 must have for launch, P2 should have, P3 nice to have

## Competitor Feature Analysis

| Feature | Streamlabs / StreamElements alert boxes | Subathon Manager and Marathon-Timer | Our Approach |
|---------|------------------------------------------|-------------------------------------|--------------|
| Per-event sound and volume | Yes, stock or upload | Marathon-Timer and Manager have widgets and a wheel, sound unverified | Per-slot sounds plus sound packs with synth fallback |
| Scale by event size | Variations: gifted at least N subs at once | Wheel spins and goals, not size scaled | Alternate entrance by threshold, server chosen |
| Custom code | Custom HTML, CSS, JS toggle | Widget development docs | Themes plus validated keyframes, no CDN |
| Timer included | No | Yes | No, outputs only (decisions.md 1) |
| Randomized reward on a sub | No | Wheel spins (Subathon Manager lists wheel-slots presets) | Server-rolled plinko that edits time before it reaches any timer |
| Platforms | Twitch, YouTube, tips | Manager: Twitch, YouTube, Picarto. Marathon-Timer: Twitch, Kick, YouTube | Bot-relayed Twitch and Kick, native Twitch |
| Cost and license | Hosted, free tiers | Manager AGPL-3.0-only, Marathon-Timer hosted | Local, AGPL-3.0-or-later |

A plinko overlay that handles subs and is free was not found. A paid Steam title, King of the Chat, uses a plinko-style board with channel points, bits and subs (https://store.steampowered.com/app/3523820, search excerpt, LOW). Plinko is therefore an uncrowded niche, but not empty.

## Decisions needed from the owner (Tier 3)

1. Native Kick: ship Streamer.bot route only (recommended, no new exposure), or add a public webhook receiver behind a user-run tunnel. The second adds a public endpoint, a signature scheme and a user-side vendor. Recommend: Streamer.bot route for v1, revisit if Kick ships a non-webhook transport.
2. Twitch client ID: the project needs one registered Twitch application for the device flow. Human step on the developer console.
3. Subathon Manager preset: it is AGPL-3.0-only. Calling its HTTP API is not linking, so no conflict is expected, but the README should not bundle its code. Confirm.

## Verification checklist for the roadmap's first phase

Run each against the real product on Windows PowerShell 5.1 (use `curl.exe`, not the `curl` alias). Replace the bracketed values.

1. Streamer.bot (enable HTTP Server first). Expect HTTP 204.
   `curl.exe -i -X POST http://127.0.0.1:7474/DoAction -H "Content-Type: application/json" -d "{\"action\":{\"name\":\"Plinkathon test\"},\"args\":{\"seconds\":\"60\"}}"`
2. Subathon Manager (confirm the REST port first, 14040 is only shown for WebSocket). Expect the timer to gain 60 seconds.
   `curl.exe -i -X POST http://localhost:14040/api/data/control -H "Content-Type: application/json" -d "{\"type\":\"ExternalSub\",\"amount\":1,\"seconds\":60,\"points\":1,\"user\":\"Plinkathon\",\"id\":\"00000000-0000-0000-0000-000000000001\"}"`
3. Mix It Up (Developer API connected, replace the command id).
   `curl.exe -i -X POST http://localhost:8911/api/v2/commands/[commandId] -H "Content-Type: application/json" -d "{\"Platform\":\"Twitch\",\"Arguments\":\"60\",\"IgnoreRequirements\":true}"`
4. Stagetimer (paid license).
   `curl.exe -i "https://api.stagetimer.io/v1/add_time?room_id=[roomId]&amount=30s" -H "Authorization: Bearer [apiKey]"`
5. Streamer.bot inbound: create a Fetch URL sub-action pointing at the Plinkathon hook and confirm the Kick trigger variable names in the Streamer.bot UI. Record them in docs.
6. OBS: play a custom sound from `data/sounds` in the browser source with "Control audio via OBS" on and off. Forum reports describe silent or glitchy audio with that option (https://obsproject.com/forum/threads/no-audio-in-browser-source-when-using-control-audio-via-obs.161356/ , anecdotal, LOW). Also confirm which audio formats decode in OBS 30's Chromium 103.

## Sources

- Streamer.bot HTTP server and DoAction: https://docs.streamer.bot/api/http/requests/do-action , https://docs.streamer.bot/api/http/guide/configuration , https://docs.streamer.bot/api/sub-actions/core/network/fetch-url
- Streamer.bot Kick and Twitch triggers: https://docs.streamer.bot/guide/platforms/kick , https://docs.streamer.bot/api/triggers/kick , https://docs.streamer.bot/api/triggers/kick/subscriptions/subscription , https://docs.streamer.bot/api/triggers/kick/subscriptions/mass-gift-subscription , https://docs.streamer.bot/api/triggers/twitch/subscriptions/gift-subscription , https://docs.streamer.bot/api/triggers/twitch/subscriptions/gift-bomb
- Kick developer docs: https://docs.kick.com/events/introduction.md , https://docs.kick.com/events/event-types.md , https://docs.kick.com/events/subscribe-to-events.md , https://docs.kick.com/events/webhook-security.md
- Twitch developer docs: https://dev.twitch.tv/docs/eventsub/handling-websocket-events/ , https://dev.twitch.tv/docs/authentication/getting-tokens-oauth/ , https://dev.twitch.tv/docs/eventsub/reference/channel
- Timers: https://subathonmanager-docs.pages.dev/latest/Development/ , https://subathonmanager-docs.pages.dev/latest/config/setup/StreamerBot/ , https://subathonmanager-docs.pages.dev/latest/FAQ , https://github.com/WolfwithSword/SubathonManager , https://stagetimer.io/docs/api/ , https://mixitup.bot/docs/reference/developer-api , https://mustachedmaniac.com/extensions/subathon , https://tawmae.xyz/subathon , https://extensions.streamer.bot/t/subathon-countdown-timer/392 , https://www.marathon-timer.com/ , https://www.marathon-timer.com/en/best-subathon-timer
- Alert tools: https://support.streamlabs.com/hc/en-us/articles/52499995174299-Setting-Up-Your-Streamlabs-Alerts , https://streamlabs.com/content-hub/post/how-do-alert-box-variations-work , https://support.streamelements.com/hc/en-us/articles/16789217829778-Setting-Up-Twitch-Alerts-with-StreamElements-Overlays

Not verified (could not reach or no docs found): Blerp, subathontimer.com, TriBathon, Aurora Subathon Timer and Streamlabs Stream Timer APIs; SAMMI HTTP API; Mix It Up and SAMMI Kick sub events; StreamElements bot "say" endpoint; Kick behavior for gifts (per-recipient events); Twitch `channel.subscription.gift` field list; whether streamers expect idle animation; OBS reduced-motion and audio format behavior.

Feature research for: subathon plinko widget (Plinkathon)
Researched: 2026-12-08
