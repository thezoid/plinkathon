# Architecture Research

**Domain:** local-first stream widget (FastAPI monolith plus plain-JS OBS overlay), adding Active requirements to a working 0.2.0
**Researched:** 2026-12-08
**Confidence:** HIGH for how the code is structured and where each change attaches (read at file:line). MEDIUM for external platform behavior (each claim carries a URL or is marked unverified).

Scope: how the Active requirements in `.planning/PROJECT.md` fit the existing system. The existing system is not re-researched. Nothing here proposes anything under Out of Scope (no timer state, no database, no build step, no hosted service, no YouTube, no multi-board).

## Conclusions a roadmap can depend on

1. **Input sources need no new seam beyond `Engine.handleEvent`.** It is synchronous, returns a status string, and already does dedupe, gift grouping and bomb suppression (`plinkathon/engine.py:164-168`, `plinkathon/events.py:113-159`). A source is a module that builds `InboundEvent`s and calls it. Do not add a base class or plugin system for two sources. (HIGH)
2. **Platform tokens must not live in `Settings`.** Refresh tokens rotate, and the dashboard round-trips the whole settings object (`plinkathon/static/dashboard.js:793`), so a stale draft would overwrite a freshly rotated token. Put them in a separate `tokens.json` written by the source only. This deviates from the handoff line "token stored in settings as a secret" (`docs/handoff.md:63`) and needs a decisions.md entry. (HIGH on the mechanism, MEDIUM on Twitch's exact rotation semantics, see Sources)
3. **The secret list is declared twice and will drift.** Server `secretPaths` (`plinkathon/config.py:405`) and dashboard `secretFields` (`plinkathon/static/dashboard.js:9`) are separate hard-coded lists. Derive both from the schema `widget: "secret"` hint before adding any new secret field. (HIGH)
4. **Per-slot effects and sound packs are overlay-side lookups by `slotIndex`.** No change to the roll, to `queue.json` or to outputs. `publicView` already ships every `PlinkoSlot` field (`plinkathon/config.py:399`). The dashboard slot table is hand-built, so it needs real JS work, and its preset loader will silently drop new fields (`dashboard.js:603`). (HIGH)
5. **A server-chosen alternate entrance is a variant of the existing presence transition, not a new mechanism.** Choose the sequence where `updatePresence` moves to `entering` (`engine.py:221-222`), compute its duration server-side, and carry the sequence name in the `widget` message. The overlay then only picks the matching effect. (HIGH)
6. **Attract mode must be server-driven to keep invariant 1 literally true.** The server emits an `attract` message with a path; the overlay never rolls. It must not touch `lastActivityMs`, or the widget never hides. (MEDIUM-HIGH, a design choice)
7. **Custom keyframes cannot break presence timing, because duration and easing are separate settings.** They can break the overlay. An exception in `el.animate` currently leaves the board invisible while the server believes it is shown (`overlay.js:650-669`), so the overlay needs a guaranteed fallback as well as server validation. (HIGH)
8. **Frozen builds break three specific lines:** `dataDir` defaulting to the working directory (`config.py:29`), `uvicorn.run("plinkathon.app:app")` by import string (`__main__.py:23`), and `packages = ["plinkathon"]` if a subpackage is ever added (`pyproject.toml:38`). Use onedir, not onefile. (HIGH for the code facts, MEDIUM for PyInstaller behavior not yet exercised on this project)
9. **Native Kick is a different class of work from native Twitch.** Kick's official events are webhook-only to a publicly reachable URL, and its token endpoint requires a client secret, so there is no device flow and no secret can ship in an AGPL repo. Treat "Kick support" as two deliverables: a documented Streamer.bot path first, a native webhook receiver second, gated on three human decisions. (HIGH, from Kick's own docs)
10. **Tunnels can defeat "Trust this PC" (fragile default, not a certain bypass).** A tunnel that sends no X-Forwarded-For connects from 127.0.0.1, so `isLocal` is true for internet callers; uvicorn's default proxy handling treats callers as remote when the header is present (`security.py:23-24`, `46-50`). Related: no `Host` header check exists, which is the standard defence against DNS rebinding. Both are security defects to raise as Tier 3 before Kick lands. (HIGH on the code reading, tunnel header behavior unverified)

## Standard Architecture

### System overview (NEW marks additions)

```
 Streamer.bot / SAMMI / scripts          Twitch EventSub (NEW)        Kick webhook (NEW, optional)
        |  POST /api/events                 |  wss, server side           |  POST /api/sources/kick/webhook
        |  GET /api/hook                    |  twitch.py                  |  kick.py (signature auth)
        v                                   v                             v
 +----------------------------------------------------------------------------------+
 |  Engine.handleEvent(InboundEvent)  ->  EventIntake (dedupe, gift groups, bombs)  |
 +----------------------------------------------------------------------------------+
        |  planDrops -> rollDrop (slot, path, result decided here)
        v
 queue.json  -->  presence gate (hidden/entering/shown/exiting)  -->  launchReady
                       ^  NEW: sequence "normal" | "big"                |
                       |  NEW: attract ghost, only when idle and shown  |
                       v                                                v
                 /ws widget{state,sequence}, drop, landed, attract(NEW)   outputs, OBS, results.jsonl
                       |
                       v
 overlay.js: per-slot effects (NEW), sound files (NEW), custom keyframes (NEW), camera zoom (NEW)
 data/: settings.json, queue.json, results.jsonl, themes/, sounds/ (NEW), tokens.json (NEW)
```

### Component responsibilities (new and changed)

| Component | Responsibility | Status |
| :-- | :-- | :-- |
| `plinkathon/paths.py` | Resource dir and default data dir, aware of frozen builds. Single place that decides where files live | NEW |
| `plinkathon/tokens.py` | `TokenStore`: read, write (atomic), delete platform tokens in `tokens.json`. No API returns its contents | NEW |
| `plinkathon/sources.py` | Small registry the engine starts, stops and reports on. Holds the shared status vocabulary | NEW |
| `plinkathon/twitch.py` | Device-code login, token refresh, EventSub websocket, pure `mapNotification()` | NEW |
| `plinkathon/kick.py` | Webhook signature check, subscription upkeep, pure `mapEvent()` | NEW, last |
| `plinkathon/keyframes.py` | Pure allowlist validator for custom Web Animations keyframes | NEW |
| `plinkathon/config.py` | New fields (per-slot, sound, sequences, attract, sources). `AnimationSettings.sequence(name)` becomes the one place that resolves entrance timing. `secretPaths` derived from the schema | CHANGED |
| `plinkathon/engine.py` | Registers sources, picks the entrance sequence, emits `attract`, adds source status to `statusView` | CHANGED |
| `plinkathon/app.py` | `/sounds/{name}`, `/api/sounds`, `/api/sources/*` | CHANGED |
| `plinkathon/security.py` | Host check, forwarded-header awareness (Tier 3, see below) | CHANGED |
| `plinkathon/static/overlay.js` | Per-slot lookup at landing, `sound.playFile`, custom keyframes with fallback, sequence-aware presence, attract ghost, camera zoom | CHANGED |
| `plinkathon/static/dashboard.js` | Slot detail row, `soundFile` widget, source connect panel, schema-derived secret stripping | CHANGED |

### Recommended project structure

Flat modules, matching the existing convention of single lowercase word file names (`CLAUDE.md` Conventions) and avoiding the `packages = ["plinkathon"]` trap in `pyproject.toml:38`, which would silently omit a subpackage from wheels.

```
plinkathon/
  paths.py        resource and data locations (frozen aware)
  tokens.py       platform token store
  sources.py      source registry and status vocabulary
  twitch.py       EventSub source
  kick.py         webhook source
  keyframes.py    keyframe validator
  config.py engine.py events.py app.py outputs.py security.py obs.py plinko.py templates.py   (existing)
  static/         overlay.* dashboard.* fonts/
  themes/         shipped examples
data/             (runtime, not in the repo)
  settings.json queue.json results.jsonl themes/ sounds/ tokens.json
```

If a subpackage is later preferred, change `packages` to a find directive in the same commit. `package-data` (`pyproject.toml:41`) already lists static and themes only, so any new shipped asset directory needs an entry.

## 1. Input sources for Twitch and Kick

### Shape

The Active requirement and handoff say "a plain input source that creates `InboundEvent`s and nothing else" (`docs/handoff.md:63`). The existing code already provides the whole seam:

* `InboundEvent` accepts the canonical fields (`events.py:19-32`).
* `Engine.handleEvent(event) -> status` is the single entry (`engine.py:164`). HTTP routes call it (`app.py:131`, `app.py:152`); sources call it identically.
* `event.id` feeds `EventIntake.isDuplicate` (`events.py:103-111`).
* `event.source` already flows into result payloads and `{source}` (`templates.py:58`, `templates.py:89`), so timers can tell Twitch from a bot.

Recommended contract, deliberately smaller than a base class:

```python
# sources.py
class SourceHandle(Protocol):
    name: str
    status: str                      # fixed vocabulary, see below
    async def start(self) -> None: ...
    async def stop(self) -> None: ...
    def reconnect(self) -> None: ...  # settings changed
```

Each source is split the way `outputs.py` already splits `buildRequest` (pure, `outputs.py:32-45`) from `deliver` (I/O, `outputs.py:68-94`):

* Pure `mapNotification(payload) -> InboundEvent | None`. Tested with recorded payloads, which is the handoff's stated acceptance test.
* Thin async transport that loops, reconnects and calls `emit(event)`. Errors are caught at the loop boundary and never reach the engine, mirroring `tickLoop` (`engine.py:371-372`) and invariant 6.

Engine wiring copies the OBS client exactly: constructed with a settings getter lambda (`engine.py:50`), started and cancelled with the other tasks (`engine.py:76-87`), told to reconnect from `updateSettings` when its settings section changed (`engine.py:151-155`). Add an injectable websocket factory next to the existing `transport` argument (`engine.py:41`) so tests can run a fake EventSub server the way `tests/test_obs.py` runs a fake OBS.

No new dependency is needed for Twitch. `websockets` and `httpx` are already required (`pyproject.toml` dependencies; `obs.py:17` uses `websockets`). (HIGH)

### Twitch: verified platform facts

| Fact | Source |
| :-- | :-- |
| Endpoint `wss://eventsub.wss.twitch.tv/ws`; you must subscribe within 10 s of `session_welcome` or the server closes with 4003 | https://dev.twitch.tv/docs/eventsub/handling-websocket-events/ |
| No message within `keepalive_timeout_seconds` (10 to 600) means the connection is dead; reconnect and resubscribe | same |
| `session_reconnect` arrives about 30 s before close with a `reconnect_url`; keep the old socket until Welcome on the new one; subscriptions carry over | same |
| Events lost while disconnected are not replayed | same |
| WebSocket transport requires a **user** access token. Limits: 3 connections, 300 subscriptions per connection, total cost 10 | same, and https://dev.twitch.tv/docs/api/reference/eventsub |
| Create subscription is `POST https://api.twitch.tv/helix/eventsub/subscriptions` with `Authorization`, `Client-Id`, body `type`, `version`, `condition`, `transport{method:"websocket", session_id}`. 409 means it already exists, 403 means a missing scope | https://dev.twitch.tv/docs/api/reference/eventsub |
| `channel.subscribe`, `channel.subscription.gift`, `channel.subscription.message` all need scope `channel:read:subscriptions` and `condition.broadcaster_user_id` | https://dev.twitch.tv/docs/eventsub/reference/channel |
| `channel.subscribe` fields: `user_name`, `tier` ("1000" etc), `is_gift`. No gifter field is listed. Automatic renewals send no notification | same, and https://dev.twitch.tv/docs/eventsub/reference/ |
| `channel.subscription.gift` fields: `user_name` (null if anonymous), `total`, `tier`, `is_anonymous`, `cumulative_total` | https://dev.twitch.tv/docs/eventsub/reference/channel |
| `channel.subscription.message` fields: `user_name`, `tier`, `message.text`, `cumulative_months`, `streak_months`, `duration_months` (no plain `months`) | same |
| Device flow: `POST https://id.twitch.tv/oauth2/device` with `client_id`, `scopes`; poll `POST https://id.twitch.tv/oauth2/token` with `grant_type=urn:ietf:params:oauth:grant-type:device_code`; pending answers `authorization_pending`; no client secret in the examples | https://dev.twitch.tv/docs/authentication/getting-tokens-oauth/ |
| Apps must validate the token at start and hourly via `GET https://id.twitch.tv/oauth2/validate`; a 401 for a reason other than expiry means end the session | https://dev.twitch.tv/docs/authentication/validate-tokens/ |

### Twitch: mapping rules (design, MEDIUM until run against real payloads)

| Twitch notification | InboundEvent | Why |
| :-- | :-- | :-- |
| `channel.subscribe`, `is_gift` false | `type=sub`, `user=user_name`, `tier=tier`, `id=message_id` | `normalizeTier` already maps "1000" to "1" (`events.py:66-73`) |
| `channel.subscribe`, `is_gift` true | **drop it** | It names only the recipient. The gift event already carried the count, and per-recipient suppression keys on the gifter's name (`events.py:131`, `136-148`), which this event does not have. Dropping is more reliable than suppressing |
| `channel.subscription.gift` | `type=gift`, `count=total`, `fromBomb=total>1`, `user=user_name or "anonymous"` | `InboundEvent.user` is a plain `str` (`events.py:23`), so a null name must be substituted, not passed |
| `channel.subscription.message` | `type=resub`, `message=message.text` | The only resub signal Twitch sends; silent auto-renewals produce no event, so this will differ from what a bot shows. Document it |

Use `metadata.message_id` as `InboundEvent.id` for dedupe. Twitch documents at-least-once delivery, so message_id dedupe is required, not optional. (HIGH)

Known gap to surface in the UI, not hide: a drop in the connection loses events for that interval and Twitch will not replay them (see table). Log a `gap` line with timestamps and show it in source status.

### Twitch: login and runtime flow

1. Dashboard `POST /api/sources/twitch/connect` (`requireAuth`, invariant 5). Server calls the device endpoint with the configured client id and the one scope, returns `{userCode, verificationUri, expiresIn}` to the dashboard only.
2. A server task polls the token endpoint at the returned interval until success or expiry. Tokens go to `TokenStore`. Dashboard polls `GET /api/sources/twitch/status` (`requireAuth`).
3. `TwitchSource.run`: validate or refresh, connect, on Welcome create the three subscriptions inside the 10 s window, then `emit` mapped events. Re-validate hourly. Follow `session_reconnect`. On 401 from validate or Helix, try one refresh. Set status `needsLogin` only when the refresh itself returns 400 or 401.
4. `POST /api/sources/twitch/disconnect` (`requireAuth`) deletes tokens. Revoking at Twitch is a nice-to-have, unverified in this pass.

Public status (`statusView`, `engine.py:111-125`, sent in `hello` to anyone who opens `/ws`) gets coarse strings only: `off`, `connecting`, `connected`, `needsLogin`, `error`. No channel name, no response bodies, no device codes. Compare `ObsClient`, whose `error: ...` strings are public today (`obs.py:65`, `engine.py:116`); do not copy that for sources.

### Twitch: constraints and a human action

* Device flow needs a registered Twitch application and its client id. The docs are internally inconsistent about whether the app must be registered as Public: the flow section says both client types work, an example says Public. Check in the developer console before building. https://dev.twitch.tv/docs/authentication/getting-tokens-oauth/ (MEDIUM)
* A project-owned application is a vendor account the owner must create. Per `CLAUDE.md` that is a Tier 3 decision, and it has lead time, so ask early. Fallback: a `twitchClientId` setting so a streamer can bring their own. A client id is not a secret, so it may live in `Settings` and in exports. If it changes (an imported settings file can change it, `dashboard.js:815-826`), discard stored tokens, because tokens are bound to the client id that issued them.
* The token must belong to the broadcaster (`channel:read:subscriptions`, user id must match the condition). A moderator cannot connect someone else's channel. https://dev.twitch.tv/docs/eventsub/reference/channel

### Kick: verified platform facts and what they force

| Fact | Source |
| :-- | :-- |
| Events are delivered by webhook only (`method` accepts only `"webhook"`). No WebSocket method appears in the docs or the changelog through its 2026-08-11 entry | https://docs.kick.com/events/subscribe-to-events.md, https://docs.kick.com/changelog.md |
| The webhook URL must be publicly reachable; "Localhost URLs won't work" without a tunnel such as Cloudflare Tunnel or ngrok. It is set in the app's Developer tab | https://docs.kick.com/events/introduction.md |
| Events: `channel.subscription.new`, `channel.subscription.renewal`, `channel.subscription.gifts` (`gifter`, `giftees[]`; gifter fields null when anonymous) | https://docs.kick.com/events/event-types.md |
| Headers include `Kick-Event-Message-Id` (ULID, usable as an idempotency key), `Kick-Event-Message-Timestamp`, `Kick-Event-Signature` | https://docs.kick.com/events/webhook-security.md |
| Signature is over `messageId.timestamp.rawBody`, RSA with SHA-256 and PKCS#1 v1.5, public key from `https://api.kick.com/public/v1/public-key` (can rotate) | same |
| More than a day of failed deliveries auto-unsubscribes the app, so the source must re-check and resubscribe | same, and the 2025-12-12 changelog entry |
| Subscribing needs scope `events:subscribe`: `POST https://api.kick.com/public/v1/events/subscriptions` | https://docs.kick.com/events/subscribe-to-events.md, https://docs.kick.com/getting-started/scopes.md |
| Token requests list `client_secret` as required; PKCE is required for the code flow; no device flow is documented; the redirect URI must match the app setting | https://docs.kick.com/getting-started/generating-tokens-oauth2-flow.md |

This answers the open risk in `PROJECT.md:51`: **a localhost app cannot receive Kick sub events directly.** The official route needs a public HTTPS URL, a per-streamer Kick developer app with its own client secret (a shared secret cannot be shipped in an AGPL repository), and a client secret. An app token plus the broadcaster's user id can subscribe, so no user OAuth login is needed.

Recommended split for the roadmap:

1. **Kick via Streamer.bot (no new server code).** Streamer.bot exposes Kick subscription, gift subscription and mass gift subscription triggers (https://docs.streamer.bot/api/triggers/kick/subscriptions/mass-gift-subscription lists `count`, `recipient.#.userName` and so on). Point those at the existing `/api/events`. Deliverable is a README recipe plus a verified action. Variable names for the single and resub triggers were not readable in this pass: unverified.
2. **Native Kick webhook receiver**, only after the owner decides three things (all Tier 3 under `CLAUDE.md`):
   * a new public endpoint (exposure change),
   * an RSA verification dependency, since the standard library cannot verify RSA signatures (`cryptography`, Apache-2.0 or BSD; "anything handling crypto" is Tier 3 for dependencies),
   * a per-streamer secret entered in settings.

   Shape if approved: `POST /api/sources/kick/webhook`, authenticated by signature instead of the token (a documented exception to invariant 5), body size capped, signature checked on the raw bytes before parsing, `Kick-Event-Message-Id` as `InboundEvent.id`, subscription upkeep in the source loop, public key cached and refetched on verification failure. Payload sub-field names (`subscriber.username` and similar) were not visible in this pass: unverified, write the mapper from a recorded real payload.

Unofficial Kick websocket (Pusher) clients exist but are undocumented by Kick and may break without notice. Do not build on them. (Third-party libraries describe it; not verified against Kick.)

## 2. Secret storage given exportable settings

### What exists today

* Secrets in `Settings`: `outputs.signingSecret`, `obs.password`, `access.apiToken` (`config.py:326-328`, `355`, `375-377`).
* Plaintext on disk in `settings.json` (`config.py:441`), which is consistent with how a local tool is built, and readable over `GET /api/settings` by an authorized caller (`app.py:186-188`) because the dashboard's Show and Copy buttons need it (`dashboard.js:481-487`).
* Export strips secrets client-side from a hand-written map (`dashboard.js:9`, `127-131`, `806-813`). `GET /api/settings/defaults` strips them server-side from a second hand-written list (`config.py:405-412`, `app.py:106-109`). Reset tab relies on that (`dashboard.js:832-833`): a secret missing from the server list would be regenerated and replace the live token.

### Recommendation

| Kind of secret | Where | Why |
| :-- | :-- | :-- |
| Static, user-typed or generated (signing secret, OBS password, API token, a Kick client secret) | `Settings` with `widget("secret")` (existing pattern) | The dashboard already edits them and strips them on export |
| Runtime OAuth state (Twitch access and refresh tokens, expiry, user id, issuing client id) | `data/tokens.json` via `TokenStore`, never in `Settings` | The source rewrites it on every refresh. Public clients get a new refresh token on refresh and the old one may stop working (see below); if tokens lived in `Settings`, a dashboard Save of a stale draft would write the old value back and force a re-login |
| Device code and user code | Memory only, returned to the authenticated dashboard request | Short-lived, never persisted |

Rules for `tokens.json`:

* Written with the existing `atomicWriteJson` (`config.py:415-419`), written **before** the new access token is used so a crash cannot lose a rotated refresh token.
* Never returned by any API, never included in `/ws`, `/api/results`, logs, exceptions or error toasts. Add a test that greps all route responses and the log file for a sentinel token.
* On Windows, `chmod` does nothing useful. Protection is the user-profile ACL on the data directory, which is a reason to prefer a per-user default data directory for the exe (section 6). A DPAPI-encrypted file is possible with `ctypes` and no dependency, but encryption and key handling is Tier 3 under `CLAUDE.md`; ship plaintext-in-private-folder first and ask.
* Disconnect deletes the file section. Importing settings must not touch it.

Twitch refresh behavior as documented: public clients refresh without a client secret; refresh tokens are one-time use and expire after 30 days of inactivity (OAuth page) or 30 days after generation (refresh page); the two pages disagree and one says "refresh tokens may change". Design for the worst case: always store the newest refresh token immediately, and treat any 400 or 401 on refresh as "log in again", not as a crash. https://dev.twitch.tv/docs/authentication/getting-tokens-oauth/, https://dev.twitch.tv/docs/authentication/refresh-tokens/ (MEDIUM)

### Make the secret list single-sourced first

Before the first new secret field, replace both lists with a derivation from the schema hint:

* Server: `secretPaths()` walks `Settings.model_fields`, collecting fields whose `json_schema_extra["widget"] == "secret"`. `withoutSecrets` uses it.
* Dashboard: build `secretFields` from the schema it already fetches (`dashboard.js:886`), where the `secret` widget is already recognized (`dashboard.js:481`).
* Test: every `secret`-hinted field is absent from `/api/settings/defaults` and from a simulated export.

(HIGH. This is a small change that removes a whole class of leak.)

## 3. Per-slot effect fields and sound pack serving

### Per-slot effects

New optional fields on `PlinkoSlot` (`config.py:51-56`), all with defaults so old `settings.json` files load unchanged:

| Field | Type | Meaning |
| :-- | :-- | :-- |
| `landSound` | plain file name or `""` | A file in `data/sounds`; empty means the synthesized or pack sound |
| `confetti` | one of `auto`, `on`, `off` | `auto` keeps today's jackpot-only rule |
| `floaterColor` | color or `""` | Empty uses the slot color (`overlay.js:324` uses `drop.color` today) |

Design: **look the slot up by `drop.slotIndex` in the overlay's current config at landing time.** Do not bake these into the roll.

* `rollDrop` and `makeEntry` copy only `label`, `color`, `mode` and numbers into the persisted drop (`plinko.py:52-62`, `engine.py:273`). Keeping effects out of that path means `queue.json` needs no migration and invariant 2 is untouched.
* It matches how slot-count changes already behave for queued balls (`docs/handoff.md:80`, `overlay.js:247` skips balls whose path no longer fits).
* `publicView` already includes `[s.model_dump() for s in self.board.slots]` (`config.py:399`), so the fields reach overlays with no server code.

Overlay changes (`overlay.js`): `landBall` (`:315-329`) reads `state.config.slots[drop.slotIndex]` for floater color, sound and a confetti burst. Split the confetti block out of `celebrate` (`:338-349`) into its own function so a non-jackpot slot with `confetti:"on"` can use it. The instant path (`handle`, `:695-702`) also needs the lookup, and must guard `slotIndex === null` (pass-through results have no slot, `plinko.py:67-76`). Rate-limit sound files on instant floods: a raid past `maxQueuedBalls` resolves many balls at once (`engine.py:177-178`) and each currently plays a chime.

Dashboard changes: the slot table is hand-built (`dashboard.js:560-618`, dispatched at `:440`), not schema-driven, so the expandable detail row is real JS. Two traps: the preset loader rebuilds each slot from five positional values and would drop the new fields (`dashboard.js:603`); "Add slot" and "Mirror left half" spread existing slots and are fine (`:610`, `:612`). Add a test that loads a preset and checks fields survive on non-preset slots only if the preset format is extended.

### Sound packs

Follow the theme file pattern exactly (`app.py:24`, `77-84`, `117-119`; `engine.py:427-434`):

* `data/sounds/` created on demand. Ship no audio: bundled audio would need an AGPL-compatible license (`PROJECT.md:59`) and the requirement is that streamers supply their own.
* `GET /sounds/{name}` public read, name checked by a regex allowlist (plain file name, extensions `mp3`, `ogg`, `wav`), `FileResponse`, size cap (suggest 2 MB). A public read is consistent with `/themes/{name}` and carries no secrets.
* `GET /api/sounds` returns file names and sizes. Do not return an absolute folder path from an unauthenticated route: `getThemes` does today (`app.py:119`). Put the listing behind `requireAuth` or return a relative label.
* Settings, placed in `LookSettings` beside `soundEnabled` and `soundVolume` (`config.py:176-179`) so no new tab or `sectionOrder` edit is needed (`dashboard.js:8`): `tickSound`, `landSound`, `jackpotSound` (file name or `""`) and `tickVolume`, `landVolume`, `jackpotVolume` (0 to 100, multiplied by the master volume at `overlay.js:208`). Validate names with the existing `plainFileName` approach (`config.py:201-207`) generalized to a shared helper rather than a second copy.
* Dashboard: a `soundFile` widget hint that reuses the `themeFile` text input plus datalist mechanism (`dashboard.js:532`).
* Overlay: `sound.playFile(name, volume)` fetches `/sounds/<name>`, `decodeAudioData`, caches the `AudioBuffer` by name, plays through the existing `AudioContext` (`overlay.js:190-198`). **Fallback to the synthesized sound whenever the name is empty, the fetch fails or the buffer is not decoded yet.** Preload referenced names in `applyConfig` (`:125-148`). Send revalidation headers so a replaced file is picked up on the next config message.
* The public `/ws` config would carry file names. That is acceptable (names of the streamer's own files, no paths) and keeps invariant 4.
* `publicView` is an allowlist (`config.py:393-402`), so any new section stays private by default. The sound fields live in `overlay`, which is already public.

Format claim to verify, not assume: whether OBS 30's embedded Chromium 103 decodes mp3, ogg and wav (it should, since these are royalty-free in stock Chromium) is **unverified** in OBS itself. It belongs in the real-OBS verification item (`docs/handoff.md:22`) before the sound pack phase closes.

## 4. Server-chosen alternate entrances, attract mode, camera

### Why the server must choose

Presence timing is server state (`docs/decisions.md`, decision 5). `updatePresence` sets `entering` with `anim.entranceTotalMs()` (`engine.py:221-222`), and `launchReady` refuses to launch until `presence == "shown"` (`engine.py:240-241`). The `widget` message carries only `enter`, `exit` or `shown` (`engine.py:209`, `211`), and the overlay picks the effect from config (`overlay.js:652`). If the overlay chose a longer alternate entrance on its own, the server would still launch balls after the short one and outputs would fire before viewers see the ball. So the server picks the sequence, computes its length, and tells the overlays which one.

### Design

1. **One resolver.** Add `AnimationSettings.sequence(name)` returning effect, duration, easing, beat and keyframes for `"normal"` or `"big"`. `entranceTotalMs` (`config.py:259-262`) takes the name and uses the same resolver. The server timing and the overlay's config therefore cannot drift, because both read the same fields.
2. **Selection where the transition happens.** In `updatePresence`, when moving `hidden` or `exiting` to `entering` (`engine.py:221-222`), choose `"big"` if the feature is on and any queued drop has `count >= bigEventThreshold`. The queue already holds the drop before the tick runs, because `enqueueUnit` runs before `updatePresence` in `tickLoop` (`engine.py:365-367`), and `count` is already on the drop (`engine.py:188`). Store the chosen name in `self.sequence` and use it for `presenceUntil`.
3. **Wire format.** `{"type":"widget","state":"enter","sequence":"big"}`. Old overlays ignore the extra key. `hello` needs no change: a joining overlay applies presence without animating (`overlay.js:686`).
4. **Overlay.** `setPresence` and `playPresence` (`overlay.js:650-677`) take the sequence and read `a.bigEnterEffect` and friends. The dashboard preview's replay hook (`overlay.js:719-723`) gets a sequence argument. That hook currently waits `enterDurationMs + staggerMs`, ignoring `beatMs`; fix it while there.
5. **A big event arriving while already shown** has no entrance to vary. The handoff asks for "a longer pause and an incoming banner" (`docs/handoff.md:53`). Model it as a separate, small server concept, not a presence state: when the head of the queue is a big drop, `launchReady` holds it for `incomingPauseMs` and broadcasts `{"type":"moment","kind":"incoming","dropId":...,"durationMs":...}` once. Same principle as decision 5: the server waits, the overlay decorates. Ship the entrance variant first and this second; they are independent.
6. **Tests** with the existing fake clock (`tests/test_core.py:167-215`): big unit picks the big sequence, normal picks normal, `presenceUntil` differs, `launchReady` launches nothing before the longer entrance ends, an interrupted exit followed by a big event re-enters with the big sequence, `reduceMotion` still shortens both (`config.py:260-261`).

### Attract mode (ghost ball)

Invariant 1 says overlays never roll randomness outside `?demo` (`CLAUDE.md`, `overlay.js:730-755`). A browser-side ghost ball would break the letter of it. Emit it from the server instead:

* In `tickLoop` (`engine.py:359-372`), when presence is `shown`, the queue and `inFlight` are empty, attract is enabled and the interval has elapsed, broadcast `{"type":"attract","path":[...],"slotIndex":n}` using `buildPath` (`plinko.py:24-28`).
* It must **not** set `lastActivityMs` (`engine.py:280`) and must not count in `wantsVisible` (`engine.py:201-203`), otherwise the widget never auto-hides and "no effect on results or outputs" fails.
* Overlay: reuse `spawnBall` with a `ghost` flag that skips the name tag, feed entry, floater, sound and bucket pulse (`overlay.js:245-273`, `315-329`). Do not call it "ghost" in messages: `?ghost` already means the faint outline for hidden state (`overlay.js:12`, `overlay.html`).
* Skip while `reduceMotion` is set.

If the owner would rather keep this overlay-only, the alternative is amending invariant 1 to "no result-bearing randomness in the browser". That is a Tier 3 wording decision, so the server-driven version is the default. (MEDIUM-HIGH)

### Jackpot camera zoom

Overlay-only and presentational, reacting to the server's existing `jackpot` flag (`engine.py:195`). Do not animate `boardBlock` itself: it already carries the presence animation (`overlay.js:666`) and the jackpot shake (`:351`), and concurrent transform animations on one element override each other. Animate the canvas or a new inner wrapper, with `transform-origin` at the winning slot's x (`slotX`, `overlay.js:179`). Respect `motionOk()` (`:96`). The page clips overflow (`overlay.css:36`), so a zoom past the browser source bounds is cropped; size the scale to stay inside the stage padding (`overlay.css:42`).

## 5. Custom keyframe validation

### Where it plugs in

Add `"custom"` to `effectNames` (`config.py:212`) and two string fields on `AnimationSettings`, `customEnterKeyframes` and `customExitKeyframes`, rendered by the existing `textarea` widget (`dashboard.js:503`) so the dashboard needs no new widget. A `model_validator` requires valid JSON when an effect is `custom`. Failed validation raises through the existing 422 path and shows as a toast (`app.py:206-207`, `dashboard.js:800`), satisfying "refused with a clear message".

Timing stays safe because keyframes carry no duration. `duration`, `easing` and `delay` come from settings (`overlay.js:654-666`), and the server uses the same duration for presence (`config.py:259-262`). So invariant 3 holds for any keyframes. (HIGH)

### Validator (`keyframes.py`, pure, unit-tested)

Server side is authoritative. Rules (design, MEDIUM; values are the owner's call but the shape is firm):

| Rule | Reason |
| :-- | :-- |
| Valid JSON, an array of 2 to 12 objects, at most 4 KB | Bound the work and the settings file |
| Keys only from `opacity`, `transform`, `filter`, `clipPath`, `offset`, `easing` | A small allowlist is easier to defend than a denylist |
| `offset` numeric, in 0 to 1, non-decreasing | WAAPI requires it; surface it as a plain error |
| `opacity` number 0 to 1 | |
| `transform` and `filter` values built only from allowlisted function names with numeric arguments and px, percent, deg, rad and turn units | Blocks everything else |
| Reject any value containing `url(`, `var(`, `attr(`, `image-set`, `@`, `;`, `{`, `}`, `\`, `/*` | `filter: url(...)` can reference an external resource, which breaks invariant 7 |
| `easing` from the existing names or a strict `cubic-bezier(...)` or `steps(...)` pattern | |
| Do **not** accept the individual `translate`, `rotate`, `scale` properties | Chromium 103 predates them; MDN lists them as available since August 2022 (Chrome 104 by recollection, version not confirmed). Unknown keyframe properties are ignored silently, so the failure would be a no-op animation with no error. Rejecting them gives a clear message. https://developer.mozilla.org/en-US/docs/Web/CSS/scale (MEDIUM) |

Honest scope note: the security value is limited because `customCss` already lets a streamer inject arbitrary CSS, including `@import url(...)` (`config.py:199`). The real purpose is (a) a clear error for the author, (b) protection from a hostile or broken settings file, because import merges sections from any file the user picks (`dashboard.js:815-826`), and (c) keeping the overlay alive.

### Overlay guard (required, not optional)

`frames()` currently returns a two-element pair and `playPresence` destructures it (`overlay.js:616-638`, `:662`). With custom keyframes it returns an array of any length, and the interrupted-entrance trick (`midway ? current : hidden`, `:664`) only works for a pair. Plan:

* Parse with `JSON.parse` inside `try`. Wrap `el.animate` in `try`. On any failure fall back to the `fade` effect and, in all cases, call `settle(el, entering)` (`:644-648`). Today an exception before `settle` leaves the board `offstage` while the server thinks it is `shown`, so balls launch for nobody and outputs fire.
* For a custom effect interrupted midway, restart from the authored first frame; a visible jump is acceptable and better than a wrong blend.
* The dashboard preview feeds unsaved draft config straight to the overlay (`overlay.js:716-718`), bypassing server validation. The try/catch is the guard there. Optionally add a dry-run `POST /api/settings/validate` (`requireAuth`) so the dashboard can show errors as the user types.
* `reduceMotion` already forces `fade` (`overlay.js:653`); custom keyframes are ignored then. Keep that.

## 6. Paths when frozen into an exe

### What breaks (from the code)

| Location | Problem when frozen |
| :-- | :-- |
| `config.py:29` `dataDir = Path(os.environ.get("PLINKATHON_DATA", Path.cwd() / "data"))` | A double-clicked exe, a shortcut or a launcher may not set the working directory to the install folder. Data would land wherever it was started from. Also evaluated at import time, so tests that set the env var later do not see it |
| `__main__.py:23` `uvicorn.run("plinkathon.app:app", ...)` | An import string is resolved at run time. PyInstaller's static analysis cannot see it, so the module may be missing from the bundle. Import `app` and pass the object. (Reasoned, not yet run in a frozen build) |
| `app.py:23`, `43` and `engine.py:29` `Path(__file__).parent` for `static` and `themes` | Works if the build collects those folders under `plinkathon/`. PyInstaller documents `__file__` for bundled modules as relative to the bundle and recommends `Path(__file__)`-relative lookup. `StaticFiles(directory=...)` raises at import if the folder is missing (`app.py:43`) |
| `pyproject.toml:38` `packages = ["plinkathon"]` | Only matters if a subpackage is added; the flat layout above avoids it |
| `windowed` build with no stdout | `print` is a no-op on a `None` stdout, but uvicorn's logging setup touches the stream. Use a console build (the window doubles as the "keep this open" signal, like `run.bat`). Reasoned, unverified |

PyInstaller facts, from its own docs: detect a frozen app with `sys.frozen`; `sys._MEIPASS` is the `_internal` folder in one-folder builds and a temp folder in one-file builds; one-file extracts to a temp folder on every launch and starts slower, and an unclean exit leaves the folder behind. https://pyinstaller.org/en/stable/runtime-information.html, https://pyinstaller.org/en/stable/operating-mode.html. **Recommendation: onedir, zipped.** (HIGH)

### Recommendation

* New `paths.py` with two functions: `resourceDir()` (`Path(__file__).parent`, identical frozen or not) and `defaultDataDir()`. `config.py`, `engine.py` and `app.py` import from it, so there is one place that knows about freezing. Resolve the data directory lazily (a function, not an import-time constant) so tests and the exe can set it before first use.
* `defaultDataDir()` order: `PLINKATHON_DATA` if set (Docker keeps working: `Dockerfile:8`); else, when frozen, a `data` folder next to the exe if one already exists (portable opt-in); else `%LOCALAPPDATA%\Plinkathon`; else `Path.cwd()/"data"` for the Python install (`run.ps1` sets the location to the repo root, so this is unchanged). Reasons for the per-user default: unzipping a new release into a new folder does not lose settings, an exe run from inside a zip preview or a read-only folder still works, and the user-profile ACL protects `tokens.json`. (MEDIUM, a product call; Tier 2, log it and say how to reverse it)
* Static assets and themes ship through the PyInstaller spec's data collection for the `plinkathon` package (`collect_data_files`, per the runtime-information page above). Sounds are user data, not bundled.
* Add a CI smoke job: build, start the exe on a scratch data directory, `GET /api/health`, `GET /overlay`, `GET /static/overlay.js`, stop. This catches missing hidden imports (uvicorn's standard extras, `websockets`) without guessing. Run it for every phase that adds a file path.
* Windows Defender and SmartScreen reputation for an unsigned exe is a distribution risk, not an architecture one. Unverified here; note it for the release phase.

## Invariants touched

| Invariant (`CLAUDE.md`) | Change that touches it | Resolution |
| :-- | :-- | :-- |
| 1 Server decides every result; no browser randomness outside `?demo` | Attract ghost, per-slot effects, camera zoom | Attract path comes from the server. Per-slot effects and zoom are looked up from server-given `slotIndex` and `jackpot` and add no result. Keep the invariant text as is |
| 2 Result rolled at enqueue, persisted | Sources, per-slot effects, sequences | Nothing new is persisted in `queue.json`. Sources enter through `handleEvent`, so rolling is unchanged |
| 3 Nothing launches until shown | Alternate entrance, incoming moment, custom keyframes | Sequence duration comes from the same resolver the server waits on. Keyframes carry no timing. The incoming pause is also a server wait |
| 4 `/ws` public and secret free | Sound names, sequence name, source status, attract message | All allowed. No tokens, no device codes, no client secret, no error bodies. Source status is a fixed vocabulary. `publicView` stays an allowlist |
| 5 Every write endpoint `requireAuth` | `/api/sources/*` connect and disconnect, optional settings dry-run | `requireAuth`. The Kick webhook is the single exception and authenticates by signature; amend the invariant text in the same change that adds it |
| 6 Outputs never raise | Sources, mappers | Mappers return `None` on anything unexpected; source loops catch at the boundary, like `tickLoop` |
| 7 Fonts and sounds are local | Sound packs, keyframes, sources | Sounds come from `/sounds`. Keyframe allowlist forbids `url()`. Twitch and Kick traffic is server-side, never from the overlay |

## Data flow

### Sub from Twitch to timer

```
Twitch EventSub frame -> twitch.mapNotification -> InboundEvent(source="twitch", id=message_id)
 -> Engine.handleEvent -> EventIntake -> planDrops -> rollDrop -> queue.json
 -> tickLoop: updatePresence picks sequence, waits -> launchReady -> /ws drop -> outputs (fireOn drop)
 -> after dropDurationMs: land -> /ws landed, outputs (fireOn land), OBS, results.jsonl
```

### Per-slot sound on landing

```
/ws landed or ball reaches the bucket -> overlay.landBall(drop)
 -> slot = config.slots[drop.slotIndex] -> slot.landSound ? sound.playFile : sound.land (synth)
 -> floater color = slot.floaterColor || drop.color ; confetti by slot.confetti
```

### State ownership

| State | Owner | Persisted |
| :-- | :-- | :-- |
| Rolled result, path | Engine | `queue.json`, `results.jsonl` |
| Presence and current sequence | Engine | no (rebuilt on start) |
| Slot effect settings, sound names, keyframes | `Settings` | `settings.json` |
| Platform tokens | `TokenStore` | `tokens.json` |
| Decoded audio buffers, ball animation, zoom | Overlay | no |

## Recommended build order

Dependencies drive the order. Each step names what it unblocks.

1. **Real OBS verification first (existing Active item).** It settles three assumptions later steps lean on: audio autoplay in the OBS browser source, Chromium 103 behavior for animation and audio formats, and transparent canvas. Do it before building sound packs and keyframes on guesses.
2. **Foundations, small and in one phase:**
   * `paths.py` and the `uvicorn.run(app)` fix, so the exe phase and every later file location use one resolver.
   * Schema-derived secret list and its test.
   * Security hardening raised as Tier 3: a `Host` header allowlist and treating forwarded-header requests as non-local (details under Pitfalls). Do this before any tunnel is documented.
   * `tokens.py` and the source registry stub in `Engine`.
3. **Exe build with the CI smoke job.** Early, so every later phase is frozen-checked from the start.
4. **Per-slot effects and sound packs.** Overlay and config only, no server flow changes, shares `/sounds` and the `soundFile` widget. Lowest risk of the feature set.
5. **Bigger moments**, in this internal order:
   1. `AnimationSettings.sequence()` resolver refactor with no behavior change (tests first),
   2. `keyframes.py` plus the `custom` effect and the overlay guard,
   3. alternate entrance with the `widget.sequence` field,
   4. incoming-moment hold,
   5. attract `attract` message,
   6. camera zoom.
   Steps 2 and 3 both plug into the resolver; doing the refactor first keeps them from conflicting.
6. **Output presets.** Dashboard list only (`dashboard.js:24`), each verified against the real product; independent of everything above, can run in parallel with step 4 or 5.
7. **Twitch source.** Depends on `tokens.py`, the registry and the secret hygiene from step 2. Start the human action (Twitch developer application, client type, client id) as soon as the roadmap is approved, because it gates the phase and has lead time.
8. **Kick via Streamer.bot recipe**, then **native Kick** only after the owner decides the public endpoint, the RSA dependency and the per-streamer secret. Native Kick depends on step 2's security hardening and on step 7's registry.

Public repo, CI and release workflow (existing Active items) can run alongside steps 1 to 3 and need no architecture change beyond the exe job above.

## Anti-patterns to avoid

### Tokens in `Settings`
**What people do:** follow the backlog wording and add `twitch.refreshToken` as a `secret` widget field.
**Why it is wrong:** the source rewrites it on rotation while the dashboard round-trips a stale copy on Save (`dashboard.js:793`); export, reset and import then become leak or lockout paths.
**Instead:** `tokens.json` written only by the source.

### A source base class or plugin loader
**What people do:** build `BaseSource`, a registry with discovery, config schemas per plugin.
**Why it is wrong:** two sources with different transports (an outbound websocket and an inbound webhook) share only `emit`. It violates the YAGNI rule in `CLAUDE.md`.
**Instead:** the small `SourceHandle` protocol and the pure mapper split.

### Overlay-chosen entrance or overlay-rolled attract
**What people do:** pick the long entrance or the ghost path in `overlay.js` because that is where the animation lives.
**Why it is wrong:** breaks decision 5 and invariant 1; two overlays disagree and outputs fire early.
**Instead:** the server chooses and names the sequence; the overlay only maps names to effects.

### Counting the `is_gift` recipient event
**What people do:** map every `channel.subscribe` to a sub and also the gift event.
**Why it is wrong:** a 50-gift bomb becomes 51 balls, and the recipient events cannot be matched to the gifter for suppression.
**Instead:** drop recipient events, use the gift event's `total`.

### Treating tunnel traffic as local
**What people do:** document "run a tunnel for Kick" and leave "Trust this PC" on.
**Why it is wrong:** see Pitfalls.
**Instead:** harden `isLocal` first and tell users to turn the setting off while tunnelling.

## Pitfalls specific to this system

1. **Local trust plus a tunnel (security, Tier 3).** `requireAuth` skips the token when `allowLocalWithoutToken` is on and the TCP peer is 127.0.0.1 (`security.py:46-50`, `23-24`). A tunnel agent connects from the same machine, so every internet request would look local and could call `PUT /api/settings` and read `GET /api/settings` (which returns the API token and OBS password, `app.py:186-188`). Whether specific tunnels add `X-Forwarded-For`, `CF-Connecting-IP` or similar headers on a tunnel is unverified (Cloudflare documents these headers for its proxy, not explicitly for Tunnel: https://developers.cloudflare.com/fundamentals/reference/http-headers/). Do not rely on headers alone: require a `Host` allowlist for local trust and also treat any forwarded-for style header as non-local.
2. **No `Host` validation (security, Tier 3).** `checkOrigin` compares `Origin` to `Host` (`security.py:34-37`, and the same in `app.py:231-234`), both attacker-controlled under DNS rebinding, so a rebinding page passes the check and is then trusted as local. Adding a `Host` allowlist (127.0.0.1, localhost, ::1 plus the configured host) closes it. This is an existing defect, not caused by the new work, and the new features raise its stakes (tokens on disk, a public endpoint).
3. **Slot edits with balls queued.** Per-slot effect lookup at landing means an edit applies to balls already rolled. That matches existing slot-count behavior; say so in the dashboard hint rather than baking effects into `queue.json`.
4. **Sound spam on instant floods** (see per-slot section).
5. **Imported settings can change `clientId`, sound names and keyframes** (`dashboard.js:815-826`). Tokens are bound to their issuing client id; validate keyframes on the server; unknown sound names must fall back to synth.
6. **`getThemes` leaks an absolute path from an unauthenticated route** (`app.py:117-119`). Do not copy the pattern for sounds.
7. **Themes are copied once** (`engine.py:427-429`): a frozen build upgrade never delivers new example themes to an existing data directory. Not blocking; note it for release notes.
8. **Presence is not persisted**, so a restart mid-`big` entrance re-enters with the normal or big sequence chosen again from the persisted queue (`engine.py:379-388`). That is acceptable; do not add persistence.

## Load and scale

Local, single streamer. Nothing here changes the monolith decision (`docs/decisions.md`, decision 2).

| Concern | Today | After these changes |
| :-- | :-- | :-- |
| Event rate | HTTP posts from one bot | Plus one EventSub websocket. A raid is one gift event with a large `total`, not hundreds of messages |
| First bottleneck | `saveQueue` rewrites `queue.json` on every enqueue (`engine.py:181`) and `results.jsonl` is replayed fully on start (`docs/handoff.md:82`) | Unchanged. Revisit only if bulk native sources produce floods; the P2 prune item covers the log |
| Overlay | Canvas redraws only while animating (`overlay.js:759-765`) | Attract and zoom must go through `keepAnimating` (`overlay.js:98`) so an idle widget still costs near nothing |

## Integration points

### External services

| Service | Pattern | Notes |
| :-- | :-- | :-- |
| Twitch EventSub | Server-side websocket plus Helix subscription calls | Broadcaster user token only; 10 s subscribe window; no replay of missed events; hourly token validate |
| Twitch OAuth | Device code flow, public client | Needs a registered application and client id (human action); refresh handling as above |
| Kick | Inbound signed webhook, tunnel required | Per-streamer app and secret; RSA verify dependency decision; auto-unsubscribe after a day of failures |
| Streamer.bot | Existing outputs and `/api/events` | Kick through Streamer.bot needs no server code |
| OBS | Existing obs-websocket client | Used only to verify audio and format assumptions |

### Internal boundaries

| Boundary | Communication | Notes |
| :-- | :-- | :-- |
| sources to engine | direct call to `handleEvent` | Only `InboundEvent`. Sources never touch queue, presence or outputs |
| engine to overlays | `/ws` messages | New: `widget.sequence`, `attract`, optional `moment` |
| `config.py` to dashboard | JSON schema plus widget hints | New hint: `soundFile`; slot detail row is hand-built |
| `paths.py` to everything | function calls | The only module that checks `sys.frozen` |

## Unverified in this pass

* Twitch: revocation message handling, the revoke endpoint, whether `message_id` dedupe is advised for the WebSocket transport, exact refresh-token invalidation (the two Twitch pages conflict), Public client type requirement for device flow.
* Kick: sub-field names inside `subscriber`, `gifter`, `giftees`; whether `Kick-Event-Message-Id` is also present on every event type; a tunnel's header behavior.
* Streamer.bot: variable names for the single Kick subscription and resubscription triggers.
* PyInstaller: the actual hidden-import list for this project and uvicorn's standard extras; nothing was built.
* OBS 30: mp3, ogg and wav decoding, audio autoplay, individual transform properties absent at Chromium 103 (MDN date only).
* Defender or SmartScreen behavior for an unsigned exe.

## Sources

* Twitch EventSub WebSocket handling: https://dev.twitch.tv/docs/eventsub/handling-websocket-events/
* Twitch EventSub reference, channel events: https://dev.twitch.tv/docs/eventsub/reference/channel and index https://dev.twitch.tv/docs/eventsub/reference/
* Twitch Create EventSub Subscription: https://dev.twitch.tv/docs/api/reference/eventsub
* Twitch device code flow and refresh: https://dev.twitch.tv/docs/authentication/getting-tokens-oauth/ and https://dev.twitch.tv/docs/authentication/refresh-tokens/
* Twitch token validation: https://dev.twitch.tv/docs/authentication/validate-tokens/
* Kick events: https://docs.kick.com/events/introduction.md, https://docs.kick.com/events/webhook-security.md, https://docs.kick.com/events/subscribe-to-events.md, https://docs.kick.com/events/event-types.md
* Kick OAuth, scopes, changelog: https://docs.kick.com/getting-started/generating-tokens-oauth2-flow.md, https://docs.kick.com/getting-started/scopes.md, https://docs.kick.com/changelog.md
* Streamer.bot Kick triggers: https://docs.streamer.bot/api/triggers/kick/subscriptions/mass-gift-subscription
* PyInstaller runtime information: https://pyinstaller.org/en/stable/runtime-information.html
* PyInstaller operating mode (onedir and onefile): https://pyinstaller.org/en/stable/operating-mode.html
* MDN CSS `scale` (individual transform properties): https://developer.mozilla.org/en-US/docs/Web/CSS/scale
* Cloudflare HTTP headers: https://developers.cloudflare.com/fundamentals/reference/http-headers/
* Project code and docs read at the cited file:line: `.planning/PROJECT.md`, `docs/architecture.md`, `docs/decisions.md`, `docs/handoff.md`, `CLAUDE.md`, and every module under `plinkathon/` named above.

*Architecture research for: Plinkathon Active requirements*
*Researched: 2026-12-08*
