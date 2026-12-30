# Phase 6: Native Twitch intake - Context

**Gathered:** 2026-12-09
**Status:** Ready for planning

<domain>
## Phase Boundary

A streamer connects their Twitch account from the dashboard with a device code (no bot, no client secret), and Twitch subs, resubs and gifts become balls through the existing intake. Each real event counts once, the connection recovers from drops and token expiry by itself, the dashboard says when a new login is needed, tokens never leak, and Disconnect removes them. The Twitch source only builds `InboundEvent`s and calls the engine; it adds no timer state (CLAUDE.md scope). Built and tested against a fake EventSub server and a fake token endpoint. The live login on the owner's channel is owner UAT, gated on the owner registering a Public Twitch app and supplying its Client ID.

</domain>

<decisions>
## Implementation Decisions

### Twitch application and Client ID
- Bring your own app (owner changed this on 2026-12-09, replacing "built-in with override"): the project ships no Client ID and no Twitch application. Each streamer registers their own Public Twitch application and pastes its Client ID into the dashboard. The Client ID field is a normal, first-class setting on the Twitch tab, empty by default, not an advanced override. Until it is filled in, the Twitch card shows the "not set up" state with a short how-to and a link to the setup guide page. **Reversibility:** costly. Tokens are bound to the issuing Client ID, and shipping a default later would change every user's login path.
- The setup guide (`docs/guide/twitch.md`) walks a streamer through registering the app step by step: console URL, name, redirect `http://localhost:3000`, category, Client Type Public, where to copy the Client ID. The dashboard's not-set-up state links to it.
- When the Client ID changes (edited, settings imported), discard stored tokens and return the status to needs login, because tokens are bound to the client that issued them.

### Token storage
- Tokens live in a separate `tokens.json` in the data folder, plain JSON, written only by the Twitch source with an atomic write. Never in Settings, never in exports, API responses, `/ws` or logs. Same protection as `settings.json` (the user profile folder's permissions). No DPAPI. **Reversibility:** costly. Moving to encryption later needs a migration of existing token files. This departs from the `docs/handoff.md` line "token stored in settings as a secret" and gets a `docs/decisions.md` entry.

### Upgrades and switches
- Owner's answer: add an option to turn on extra balls for the different sub types. Default off for each, so the safe behavior (count once, no extra ball for a tier upgrade, a gift-to-paid switch or a Prime-to-paid switch from the same user inside the dedupe window) holds until the streamer opts in. Split the switches as finely as Twitch's EventSub payloads allow; where Twitch cannot tell two kinds apart, one switch covers both and the description says so.

### Decided autonomously
- [Auth] Q: "Which OAuth flow and scopes?" → Selected: "Device code flow with a Public client, scope channel:read:subscriptions only, no client secret" (locked by TWI-01 and research; only the scope list would change)
- [EventSub] Q: "Library or hand-rolled?" → Selected: "Hand-rolled module on the existing websockets and httpx, about 200 lines, no new dependency" (local module, swappable)
- [EventSub] Q: "Which subscriptions?" → Selected: "channel.subscribe, channel.subscription.gift, channel.subscription.message, version 1" (adding one later is one call)
- [Mapping] Q: "How do Twitch events map to InboundEvent?" → Selected: "channel.subscribe with is_gift true is ignored; gift maps to one gift event with count = total and fromBomb when total > 1; subscribe maps to sub; subscription.message maps to resub; tier 1000/2000/3000 to 1/2/3" (pure function, tested with documented payloads)
- [Mapping] Q: "Prime subs?" → Selected: "Treated as tier 1 because EventSub cannot tell them apart; README and dashboard say primeMultiplier does not apply to native Twitch" (documentation only)
- [Dedupe] Q: "How is one real event counted once?" → Selected: "EventSub message_id dedupe, gift recipient subscribes ignored, a same-user window across subscribe and resub, and a cross-source window so a bot reporting the same sub counts once; two anonymous gifts with the same tier and size both count" (window lengths are settings constants)
- [Lifecycle] Q: "Token refresh behavior?" → Selected: "One refresh at a time behind a lock, save the new refresh token before use, one refresh attempt on 401, needsLogin only when that refresh fails, validate on start and hourly" (internal to the source)
- [Lifecycle] Q: "Public status vocabulary?" → Selected: "off, connecting, connected, needsLogin, error, plus a possible-gap note after a reconnect" (strings in one module)
- [API] Q: "Endpoint shape?" → Selected: "POST /api/sources/twitch/connect, POST /api/sources/twitch/disconnect, GET /api/sources/twitch/status, all behind requireAuth; device code and link go only to the dashboard" (local app, no external callers yet)
- [Testing] Q: "How is it tested?" → Selected: "Fake EventSub WebSocket server and fake token endpoint in tests, following tests/test_obs.py; payload shapes from Twitch docs, and the record says which were documentation and which were captured" (test-only code)

### Claude's Discretion
- Exact names of the per-type extra-ball switches and where they sit in the settings schema, following the schema-first pattern in `config.py`.
- Dashboard layout of the Twitch card (status, Connect, code and link, Disconnect, gap note), following the UI-SPEC for this phase.

</decisions>

<code_context>
## Existing Code Insights

### Reusable Assets
- `plinkathon/events.py`: `InboundEvent` (type, user, tier, count, fromBomb, source, id), `EventIntake` with id dedupe and gift batching, `normalizeTier` already maps 1000/2000/3000.
- `plinkathon/redact.py`: `withoutSecrets` derives secret fields from the schema; exports go through it.
- `plinkathon/paths.py`: data folder resolver (exe, Python install, Docker); `tokens.json` lands here.
- `plinkathon/security.py`: `requireAuth`, `requireToken`, cross-site Origin refusal.
- `plinkathon/obs.py` and `tests/test_obs.py`: an existing websocket client with a fake server test pattern.

### Established Patterns
- Settings defined once in `config.py` with `Field(title, description)` and widget hints; the dashboard renders them.
- Outputs never raise; sources should likewise report status instead of raising into the engine.
- camelCase everywhere, SPDX header in every file, no em dashes or horizontal rules.

### Integration Points
- `Engine.handleEvent` takes `InboundEvent`s; the Twitch source calls it with `source="twitch"`.
- App lifespan in `app.py` starts and stops background clients (as the OBS bridge does).
- Dashboard (`dashboard.js`, `dashboard.html`) gets a Twitch card that talks to the three endpoints.

</code_context>

<specifics>
## Specific Ideas

- Register the app as Public with redirect placeholder `http://localhost:3000` (research).
- Refresh tokens are single use and rotate; a crash between rotation and write forces a re-login, so the one-click device flow must be easy to reach.
- A recorded real gift bomb, if one is available later, is added to the fixtures and the record says so.

</specifics>

<deferred>
## Deferred Ideas

- `channel.chat.notification` for exact Prime or per-recipient handling: needs `user:read:chat` and a spike; not in v1.
- Live login on the owner's channel: owner UAT once the Client ID exists.

</deferred>
