# Phase 6: Native Twitch intake - Research

**Researched:** 2026-12-09
**Domain:** Twitch device code login (Public client), refresh-token rotation, EventSub WebSocket lifecycle, sub/gift payload mapping and dedupe, hosted inside the existing FastAPI monolith
**Confidence:** MEDIUM overall. Twitch wire facts are HIGH (read from Twitch's own markdown docs this session). Three things are MEDIUM or LOW and are called out: public-client refresh behavior (a 2025 Twitch bug report), the poll error strings Twitch uses for denial and expiry (undocumented), and the exact dedupe window lengths (design choices).

<user_constraints>
## User Constraints (from CONTEXT.md)

### Locked Decisions

**Twitch application and Client ID**
- Bring your own app (owner changed this on 2026-12-09, replacing "built-in with override"): the project ships no Client ID and no Twitch application. Each streamer registers their own Public Twitch application and pastes its Client ID into the dashboard. The Client ID field is a normal, first-class setting on the Twitch tab, empty by default, not an advanced override. Until it is filled in, the Twitch card shows the "not set up" state with a short how-to and a link to the setup guide page. **Reversibility:** costly. Tokens are bound to the issuing Client ID, and shipping a default later would change every user's login path.
- The setup guide (`docs/guide/twitch.md`) walks a streamer through registering the app step by step: console URL, name, redirect `http://localhost:3000`, category, Client Type Public, where to copy the Client ID. The dashboard's not-set-up state links to it.
- When the Client ID changes (edited, settings imported), discard stored tokens and return the status to needs login, because tokens are bound to the client that issued them.

**Token storage**
- Tokens live in a separate `tokens.json` in the data folder, plain JSON, written only by the Twitch source with an atomic write. Never in Settings, never in exports, API responses, `/ws` or logs. Same protection as `settings.json` (the user profile folder's permissions). No DPAPI. **Reversibility:** costly. Moving to encryption later needs a migration of existing token files. This departs from the `docs/handoff.md` line "token stored in settings as a secret" and gets a `docs/decisions.md` entry.

**Upgrades and switches**
- Owner's answer: add an option to turn on extra balls for the different sub types. Default off for each, so the safe behavior (count once, no extra ball for a tier upgrade, a gift-to-paid switch or a Prime-to-paid switch from the same user inside the dedupe window) holds until the streamer opts in. Split the switches as finely as Twitch's EventSub payloads allow; where Twitch cannot tell two kinds apart, one switch covers both and the description says so.

**Decided autonomously**
- [Auth] Q: "Which OAuth flow and scopes?" -> Selected: "Device code flow with a Public client, scope channel:read:subscriptions only, no client secret" (locked by TWI-01 and research; only the scope list would change)
- [EventSub] Q: "Library or hand-rolled?" -> Selected: "Hand-rolled module on the existing websockets and httpx, about 200 lines, no new dependency" (local module, swappable)
- [EventSub] Q: "Which subscriptions?" -> Selected: "channel.subscribe, channel.subscription.gift, channel.subscription.message, version 1" (adding one later is one call)
- [Mapping] Q: "How do Twitch events map to InboundEvent?" -> Selected: "channel.subscribe with is_gift true is ignored; gift maps to one gift event with count = total and fromBomb when total > 1; subscribe maps to sub; subscription.message maps to resub; tier 1000/2000/3000 to 1/2/3" (pure function, tested with documented payloads)
- [Mapping] Q: "Prime subs?" -> Selected: "Treated as tier 1 because EventSub cannot tell them apart; README and dashboard say primeMultiplier does not apply to native Twitch" (documentation only)
- [Dedupe] Q: "How is one real event counted once?" -> Selected: "EventSub message_id dedupe, gift recipient subscribes ignored, a same-user window across subscribe and resub, and a cross-source window so a bot reporting the same sub counts once; two anonymous gifts with the same tier and size both count" (window lengths are settings constants)
- [Lifecycle] Q: "Token refresh behavior?" -> Selected: "One refresh at a time behind a lock, save the new refresh token before use, one refresh attempt on 401, needsLogin only when that refresh fails, validate on start and hourly" (internal to the source)
- [Lifecycle] Q: "Public status vocabulary?" -> Selected: "off, connecting, connected, needsLogin, error, plus a possible-gap note after a reconnect" (strings in one module)
- [API] Q: "Endpoint shape?" -> Selected: "POST /api/sources/twitch/connect, POST /api/sources/twitch/disconnect, GET /api/sources/twitch/status, all behind requireAuth; device code and link go only to the dashboard" (local app, no external callers yet)
- [Testing] Q: "How is it tested?" -> Selected: "Fake EventSub WebSocket server and fake token endpoint in tests, following tests/test_obs.py; payload shapes from Twitch docs, and the record says which were documentation and which were captured" (test-only code)

### Claude's Discretion
- Exact names of the per-type extra-ball switches and where they sit in the settings schema, following the schema-first pattern in `config.py`.
- Dashboard layout of the Twitch card (status, Connect, code and link, Disconnect, gap note), following the UI-SPEC for this phase.

### Deferred Ideas (OUT OF SCOPE)
- `channel.chat.notification` for exact Prime or per-recipient handling: needs `user:read:chat` and a spike; not in v1.
- Live login on the owner's channel: owner UAT once the Client ID exists.
</user_constraints>

<phase_requirements>
## Phase Requirements

| ID | Description | Research Support |
|----|-------------|------------------|
| TWI-01 | Streamer can connect a Twitch account from the dashboard with a device code, without a bot or a client secret | Device flow wire facts (Standard Stack, Pattern 1), connect endpoint contract, fake token endpoint spec, poll error handling, Client ID registration facts for the guide |
| TWI-02 | Twitch subs, shared resubs and gift subs drop balls without a bot | EventSub lifecycle (Pattern 2), payload shapes and the mapping table (Pattern 3), existing `EventIntake` semantics for gift batches |
| TWI-03 | One real sub, resub or gift bomb counts once, even when Twitch sends several events or a bot reports it too | Three dedupe layers (Pattern 4): message_id, same-user memory, cross-source credit ledger; anonymous rule; window constants |
| TWI-04 | The connection recovers from drops and token expiry by itself, and the dashboard says when a new login is needed | Reconnect and refresh state machine (Pattern 2 and 5), close-code table, status vocabulary mapping, gap note rules |
| TWI-05 | Twitch tokens never appear in settings exports, API responses, `/ws` or logs | Token store design, logging rules, canary sweep test, frozen-exe seeded-file smoke check (Pattern 6, Security Domain) |
| TWI-06 | Streamer can disconnect Twitch, which removes the stored tokens | Disconnect sequence (cancel poll, close socket, best-effort revoke, delete file), Client ID change discard rule |
</phase_requirements>

## Summary

Everything the phase needs runs on libraries already in `pyproject.toml` (`websockets>=13`, `httpx>=0.27`), so there is no new dependency and no Package Legitimacy Audit rows. Twitch's device flow for a Public client needs no secret: `POST https://id.twitch.tv/oauth2/device` with `client_id` and `scopes`, then poll `POST https://id.twitch.tv/oauth2/token`. Access tokens last 4 hours, refresh tokens are single use and rotate, and a Public client's refresh token expires after 30 days. A refresh that fails answers HTTP 400 with the body `{"status": 400, "message": "Invalid refresh token"}` (not 401 and not `invalid_grant`), so the source must treat both 400 and 401 on refresh as "log in again", and must treat network errors and 5xx as transient, keeping the tokens.

The EventSub WebSocket needs a small explicit state machine: connect, wait for `session_welcome`, create three subscriptions through Helix within 10 seconds, then read notifications with a watchdog of `keepalive_timeout_seconds` plus a grace. Follow `session_reconnect` by connecting to the given URL without resubscribing, and treat every other loss as a fresh connect that resubscribes and records a possible gap. The `websockets` client must run with `ping_interval=None`, because Twitch closes with 4001 on any client traffic other than Pong and its own keepalive replaces the library's ping.

Counting once needs three layers, because Twitch's own docs say `channel.subscribe` fires for gift recipients, returning subscribers, tier upgrades and gift, Prime or token switches to paid, and says `channel.subscription.message` is a separate event for the same viewer. No payload field distinguishes an upgrade or a switch (verified in the channel reference). The only way to recognize them is a short in-memory record of the same viewer's earlier events, so the two extra-ball switches can only act inside the window, and the owner should know that a switch made days later arrives as a plain new subscribe and counts as a sub.

**Primary recommendation:** Build five small modules (`tokens`, `twitchauth`, `twitchmap`, `eventsub`, `twitch`), put the pure mapping and same-user memory in `twitchmap`, add a cross-source credit ledger to `EventIntake`, inject endpoints and timings so every test runs in milliseconds against a fake token endpoint (`httpx.MockTransport`) and a real local fake EventSub server (`websockets.serve`), and run tests with the project `.venv`, not the bare `rtk pytest` on this PC (see Environment Availability).

## Project Constraints (from CLAUDE.md)

- camelCase everywhere (Python functions, variables, JSON keys, Pydantic fields); classes PascalCase; module file names stay single lowercase words.
- Every source file starts with `SPDX-License-Identifier: AGPL-3.0-or-later` in its comment syntax.
- No em dashes and no horizontal rules in code, comments, docs or UI copy. UI copy is sentence case, no all-caps labels, no exclamation marks.
- Widget not a timer: no countdown or timer state. One FastAPI process, no database, no build step, no frameworks or CDN in the frontend.
- Settings are defined once in `plinkathon/config.py`; the dashboard renders the schema, so use `Field(title=..., description=...)`, widget hints and `labels(...)`. Do not hand-build settings forms.
- Invariants: server decides every result; result rolled when queued; `/ws` is public and read only (no secrets, URLs or delivery error text); every write endpoint uses `requireAuth`, GET hooks use `requireToken`, cross-site Origins refused; outputs never raise (sources likewise report status instead of raising into the engine); fonts and sounds are local.
- Add a test with every behaviour change. Visual changes: screenshot `/dashboard` with Playwright.
- Done means: tests pass, no em dashes (`rtk grep -rnP "\x{2014}" .`), docs updated (`README.md` for users, `docs/` for maintainers), `docs/handoff.md` status refreshed, anything unverified listed as such.
- Global rules: files under 300 lines, functions under 30 lines, nesting max 3, no new dependency without justification, commit per logical step on a feature branch (current branch `gsd/phase-06-native-twitch-intake`), never mention Claude as a contributor.

## Architectural Responsibility Map

| Capability | Primary Tier | Secondary Tier | Rationale |
|------------|-------------|----------------|-----------|
| Device login, refresh, validate, revoke | API / Backend (`twitchauth`) | Database / Storage (`tokens.json`) | Tokens and the Client ID flow stay server side; the browser only sees the user code and link (CONTEXT) |
| EventSub socket, subscriptions, reconnect | API / Backend (`eventsub`) | none | A long-lived outbound connection to Twitch; never from the overlay (invariant 7) |
| Mapping Twitch payloads to `InboundEvent` | API / Backend (`twitchmap`, pure) | none | Pure function, tested with documented payloads |
| Same-viewer memory (pair merge, upgrade, switch) | API / Backend (`twitchmap`) | none | Needs Twitch-specific user ids and event kinds; in memory with a bounded size |
| Cross-source credit ledger (bot plus native) | API / Backend (`EventIntake`) | none | Must sit next to id dedupe, gift batching and `bombBudget`, which it has to order against |
| Token persistence | Database / Storage (`tokens.json` in the data folder) | none | Separate from Settings so a stale dashboard draft cannot overwrite a rotated token (ARCHITECTURE.md decision) |
| Public status string and gap note | API / Backend (`Engine.statusView`, status endpoint) | Browser / Client (card and pill) | `/ws` carries one coarse word; detail (`configured`, `gap`) only on the authenticated endpoint |
| Connect, disconnect, status endpoints | API / Backend (`app.py`, `requireAuth`) | Browser / Client (`dashboard.js`) | Invariant 5; the device code travels only in the connect response |
| Twitch card, pill, switches, Client ID field | Browser / Client (dashboard) | API / Backend (schema) | UI-SPEC; fields come from `TwitchSettings`, the card is the one hand-built part |
| Setup guide `docs/guide/twitch.md` | Docs (repo) | none | Success criterion 6; linked from the not-set-up state |

## Standard Stack

### Core

| Library | Version | Purpose | Why Standard |
|---------|---------|---------|--------------|
| websockets | floor `>=13` (pyproject.toml:23); 17.4 in the project `.venv` | EventSub client in `eventsub`, fake EventSub server in tests via `websockets.serve` | Already a direct dependency and already used by `obs.py` and `tests/test_obs.py` [VERIFIED: pyproject.toml:23, obs.py:80, .venv run this session] |
| httpx | floor `>=0.27` (pyproject.toml:24); 0.29.0 in the project `.venv` | Device, token, validate, revoke and Helix calls; `httpx.MockTransport` as the fake token and Helix endpoint | Already a direct dependency, already the project's fake-server pattern for outputs (`tests/conftest.py` `Receiver`) [VERIFIED: pyproject.toml:24, tests/conftest.py] |
| FastAPI, Pydantic | in use | Three endpoints, `TwitchSettings` | Existing stack |

No new package is recommended. Hand-rolling the roughly 300 lines of Twitch handling is the locked decision; Twitch client libraries were not evaluated and need no approval because none is added.

### Alternatives Considered

| Instead of | Could Use | Tradeoff |
|------------|-----------|----------|
| Hand-rolled EventSub client | a Twitch SDK (for example a Python Twitch library) | New dependency and vendor surface (CLAUDE.md Tier 3), and the SDKs the research looked at require `client_secret` in constructors (see twitch.py doc snippet in Sources); rejected by the locked decision |
| Poll-only device flow in the browser | the dashboard talking to Twitch directly | Would put tokens and CORS in the browser; violates "tokens never leave the server" |
| Separate `TokenStore` encryption | DPAPI or keyring | Locked out of scope (CONTEXT); a later migration path exists because the file carries a `version` field (recommended below) |

**Installation:** none. `pip install -e ".[dev]"` already covers it.

**Version verification:** versions above were read from `pyproject.toml` and from a run of the project `.venv` (`websockets 17.4`, `httpx 0.29.0`, Python 3.13.13). A different interpreter on this PC resolves `websockets 14.1` and `httpx 0.27.2`, so code must stay valid across 13 to 17: pass only `open_timeout`, `ping_interval`, `max_size` and `additional_headers` style arguments that exist in all of them, do not pass `proxy` (not in 14), and read the close code from `ws.close_code`, which printed `4003` on 14.1 and 17.4 in this session's probe. `asyncio.timeout` is Python 3.11 and the floor is `>=3.10` (pyproject.toml:12), so use `asyncio.wait_for`.

## Package Legitimacy Audit

No external packages are installed by this phase, so there is nothing to run through the legitimacy gate.

| Package | Registry | Age | Downloads | Source Repo | Verdict | Disposition |
|---------|----------|-----|-----------|-------------|---------|-------------|
| none | none | none | none | none | none | none |

**Packages removed due to [SLOP] verdict:** none
**Packages flagged as suspicious [SUS]:** none

## Architecture Patterns

### System Architecture Diagram

```
Dashboard (browser)                       Plinkathon process (one asyncio loop)                          Twitch

 Connect Twitch --POST /api/sources/twitch/connect--> app.py (requireAuth)
                                                        |
                                                        v
                                               TwitchSource.startLogin()
                                                        |  POST id.twitch.tv/oauth2/device (client_id, scopes)
                                                        |-----------------------------------------------------> id.twitch.tv
 <-- {userCode, verificationUri, expiresIn} ------------|<---- device_code, user_code, verification_uri, interval
                                                        |
 user approves on twitch.tv  . . . . . . . . . . . . . .|  poll task: POST /oauth2/token (device_code grant)
                                                        |    authorization_pending -> wait interval, repeat
                                                        |    slow_down            -> interval += 5
                                                        |    other 4xx / expired  -> status off, no tokens
                                                        v
                                               TokenStore.save(tokens.json)  <- new refresh token written BEFORE use
                                                        |
 GET status (poll 2s while connecting) <----------------|        run loop (reconnect with backoff)
                                                        v
                                    validate token (GET /oauth2/validate, hourly)  --401--> refresh once (lock) --400/401--> needsLogin
                                                        |
                                                        v
                                    EventSubSession: connect wss://eventsub.wss.twitch.tv/ws
                                       session_welcome ---> POST helix/eventsub/subscriptions x3 (within 10 s)
                                       notification ------> twitchmap.mapNotification + SubMemory
                                                              |  InboundEvent(source="twitch", id="twitch:<message_id>")
                                                              v
                                                    Engine.handleEvent -> EventIntake.receive
                                                       (id dedupe, cross-source ledger, bombBudget, gift batching)
                                                              v
                                                    existing queue, board, outputs, /ws
                                       session_reconnect -> connect reconnect_url, close old after new welcome (no resubscribe)
                                       keepalive silence / close 4000..4007 / error -> fresh connect + resubscribe + gap note

 Engine.statusView()["twitch"] = off|connecting|connected|needsLogin|error  --> /ws hello and status (public, coarse)
```

### Recommended Project Structure

```
plinkathon/
  tokens.py       # TokenSet (repr hides secrets), TokenStore (load, save atomic, clear)  ~80 lines
  twitchauth.py   # TwitchEndpoints, startDevice, pollDevice, refresh, validate, revoke   ~200 lines
  twitchmap.py    # mapNotification (pure), SubMemory (same-viewer window)                ~160 lines
  eventsub.py     # EventSubSession: connect, subscribe, read loop, watchdog, reconnect    ~220 lines
  twitch.py       # TwitchSource: status, login task, run loop, gap, lock, public API      ~250 lines
  events.py       # + CrossSourceLedger inside EventIntake                                 (+50 lines)
  config.py       # + TwitchSettings, window constants
  engine.py       # + wiring (see below)
  app.py          # + three endpoints
tests/
  faketwitch.py            # fake token/Helix endpoint (MockTransport handler) + fake EventSub server (websockets.serve)
  fixtures/twitch/*.json   # payloads, with a README paragraph saying which are documentation and which are captured
  test_tokens.py, test_twitchauth.py, test_twitchmap.py, test_eventsub.py, test_twitch.py
  checkTwitchCard.py       # Playwright, per UI-SPEC
docs/guide/twitch.md
```

Each file stays under the 300 line guideline by splitting along those seams. `twitchmap` and `CrossSourceLedger` are pure and take explicit `now` values, like the rest of `events.py`.

### Component wiring (existing code seams)

All quotes below were read this session.

- `engine.py:43`: `def __init__(self, root: Path | None = None, transport: httpx.AsyncBaseTransport | None = None, clock=nowMs):` Add one optional keyword (for example `twitchEndpoints=None`) holding the injectable endpoints and timings; do not reuse `transport`, which the output tests use to record requests.
- `engine.py:84`: `self.tasks = [asyncio.create_task(self.tickLoop()), asyncio.create_task(self.obs.runForever())]` Add `self.twitch.runForever()` as a third task. `stop()` already cancels and gathers `self.tasks` with `return_exceptions=True`, so the session `async with` closes the socket on cancel.
- `engine.py:122`: `"obs": self.obs.status,` inside `statusView()`. Add `"twitch": self.twitch.status` as the one public word. `onObsStatus` (engine.py:146-148) is the pattern for a status callback that calls `broadcastStatus()`.
- `engine.py:157-161`: `def updateSettings(self, newSettings: Settings) -> None:` / `obsChanged = newSettings.obs != self.settings.obs` / `self.store.save(newSettings)` / `if obsChanged:` / `self.obs.reconnect()`. Add `clientChanged = newSettings.twitch.clientId != self.settings.twitch.clientId` before the save and call `self.twitch.clientIdChanged(newSettings.twitch.clientId)` after. This one path covers a dashboard Save, an Import and `PUT /api/settings`.
- `engine.py:170-174`: `def handleEvent(self, event: InboundEvent) -> str:` returns the intake status. The Twitch source calls it directly; it is synchronous and runs on the same loop, so no thread hop.
- `app.py:30-37`: lifespan builds `Engine` from `app.state.engineFactory` and calls `await engine.start()`, so tests inject a fake-endpoint engine exactly as `tests/conftest.py` `startClient` does.
- `app.py:148`: `@app.post("/api/events", dependencies=[Depends(requireAuth)], tags=["events"])` is the pattern for the three new routes.
- `static/dashboard.js:140`: `if (!resp.ok) throw new ApiError(resp.status, body.detail);` and `dashboard.js:135`: `if (resp.status === 401) {`. Two consequences: the fixed failure code must be returned as `detail` (`HTTPException(409, detail={"code": "notConfigured"})`), and **no endpoint may ever pass a Twitch 401 through as its own 401**, because the dashboard would answer it by opening the API token dialog.
- `static/dashboard.js:8`: `const sectionOrder = ["board", "events", "overlay", "animation", "text", "outputs", "obs", "access"];` gains `"twitch"` after `"events"` (UI-SPEC).
- `config.py:603-611`: `class Settings(BaseModel):` ... `obs: ObsSettings = Field(default_factory=ObsSettings)` / `access: AccessSettings = Field(default_factory=AccessSettings)`. Add `twitch: TwitchSettings = Field(default_factory=TwitchSettings)`. Old `settings.json` files lack the key and load with defaults (the existing `settings-phase3.json` fixture test proves the pattern).
- `config.py:625-630`: `def atomicWriteJson(path: Path, data) -> None:` writes `path.with_suffix(path.suffix + ".tmp")` then `os.replace(tmp, path)`. Reuse it for `tokens.json`. It does not `fsync`; decide in planning whether to add `flush` plus `os.fsync` for the tokens file only (recommended, five lines, because this file is the one a crash can lock the streamer out of).
- `config.py:53-61`: `def clearOrRefuse(value: str, info: ValidationInfo, kind: str, message: str) -> str:` is how a bad hand-edited value is cleared on disk load and refused elsewhere; use it for `clientId`.
- `events.py:22-30` (the model the source must build):

```python
    type: Literal["sub", "resub", "gift", "custom"] = "sub"
    user: str = Field("anonymous", validation_alias=AliasChoices("user", "username", "userName", "name", "gifter"))
    tier: str = "1"
    count: int = Field(1, ge=1, le=10000, validation_alias=AliasChoices("count", "gifts", "amount", "quantity"))
    seconds: float | None = Field(None, description="custom events only: base seconds to add")
    fromBomb: bool = Field(False, validation_alias=AliasChoices("fromBomb", "fromGiftBomb", "isBomb"))
    message: str | None = None
    source: str = "api"
    id: str | None = Field(None, description="optional dedupe key from the sending system")
```

  `model_config = {"populate_by_name": True}` is set (events.py:32), so build with the field names `user`, `count`, `fromBomb`, `source`, `id`.
- `events.py:76`: `mapping = {"1000": "1", "2000": "2", "3000": "3", "": "1"}` inside `normalizeTier`, so pass Twitch's `tier` string straight in; Prime never arrives as such (docs below).
- `events.py:118-123`: `def receive(self, event: InboundEvent, cfg: EventSettings, now: int) -> tuple[str, list[dict]]:` / `if self.isDuplicate(event.id):` / `return "duplicate", []`. The status vocabulary the engine already understands is "accepted, batched, duplicate, ignored or suppressed" (events.py:119 docstring).
- `obs.py:80`: `async with websockets.connect(uri, open_timeout=5, max_size=2**22) as ws:` is the connect pattern to copy (plus `ping_interval=None`).
- `security.py:77`: `async def requireAuth(request: Request) -> None:` (calls `checkOrigin`, then trusts local requests only when all four local checks pass).

### Pattern 1: Device login with a Public client

**What:** two form POSTs, no secret. **Sources:** [CITED: https://dev.twitch.tv/docs/authentication/getting-tokens-oauth/ (read as markdown this session)].

Start:
```
POST https://id.twitch.tv/oauth2/device
  client_id=<id>&scopes=channel%3Aread%3Asubscriptions        (form body; scopes is a space delimited list, URL encoded)
-> {"device_code": "...", "expires_in": 1800, "interval": 5, "user_code": "ABCDEFGH",
    "verification_uri": "https://www.twitch.tv/activate?public=true&device-code=ABCDEFGH"}
```
Poll every `interval` seconds:
```
POST https://id.twitch.tv/oauth2/token
  client_id, scopes (the page lists it), device_code, grant_type=urn:ietf:params:oauth:grant-type:device_code
-> 200 {"access_token", "expires_in", "refresh_token", "scope": [..], "token_type": "bearer"}
-> 400 {"status": 400, "message": "authorization_pending"}      keep polling
-> 400 {"status": 400, "message": "invalid device code"}        the device_code was already used or is invalid
```
Facts and decisions:
- Twitch's page is inconsistent about the scope parameter name: the table says `scopes`, one example sends `scope` (singular) to the token endpoint, and the flow's own forum thread repeats the grant_type slip. **Send `scopes`** to both endpoints, as the reference table says, and read the granted `scope` array from the response. Use `application/x-www-form-urlencoded` (`httpx` `data=`), which the second example uses; the page does not settle form versus multipart [CITED: same page].
- `expires_in` is 1800 in every example (30 minutes) and a community member states the limit is 30 minutes [CITED: discuss.dev.twitch.com extending-device-code-authentication-timeout]. The dashboard countdown uses the returned `expiresIn`.
- The `verification_uri` embeds the user code (`device-code=ABCDEFGH` equals the example `user_code`), not the secret `device_code`. Still return only `userCode`, `verificationUri`, `expiresIn` to the dashboard and keep `device_code` server side.
- **Undocumented by Twitch:** what the token endpoint answers when the user denies, when the code expires, and whether `slow_down` is ever sent. Only `authorization_pending` and `invalid device code` are in Twitch's docs. A third party client reads either an `error` or a `message` key from the body and handles `authorization_pending`, `slow_down` (add 5 seconds), `access_denied` and `expired_token` [CITED: docs.rs barbed native.rs]. Implement: read `message` then `error`; `authorization_pending` continue; `slow_down` add 5 seconds to the interval [CITED: RFC 8628 section 3.5, https://datatracker.ietf.org/doc/rfc8628]; **any other 4xx is terminal** (status back to `off`, nothing stored, the dashboard shows "Login not finished"); network error or 5xx on a poll is retried after the interval; stop locally when `expires_in` elapses. The fake token endpoint must emit all of these strings, and the source must also survive an unknown one. [ASSUMED] for the denial and expiry strings.
- **A poll whose response was lost can burn the code**: the device code is one use, so a second poll after a successful but unseen first poll returns `invalid device code` (a Twitch forum regular reports exactly this "successful response ignored" double attempt) [CITED: discuss.dev.twitch.com extending-device-code-authentication-timeout]. Keep polling strictly sequential (never overlap two polls), give each poll a short explicit timeout, and treat `invalid device code` as terminal. The user then presses Connect again.
- After approving, Twitch sends the browser to `https://www.twitch.tv/settings/connections` and the console redirect URL is not used by the device flow, except that a user who presses "don't auth" is sent to the registered redirect URL [CITED: discuss.dev.twitch.com device-code-flow-documentation-fixes, community members, not staff]. The guide should therefore say that a "can't reach this page" tab at `localhost:3000` after pressing Cancel on Twitch is expected.
- Validate the result before saving: call `GET https://id.twitch.tv/oauth2/validate` (`Authorization: OAuth <token>`; `Bearer` also works) and require `client_id` equal to the configured Client ID, a non-empty `user_id`, and `scopes` containing `channel:read:subscriptions`. Save `userId` and `login` in `tokens.json` (the login never goes to `/ws` or the status endpoint) [CITED: https://dev.twitch.tv/docs/authentication/validate-tokens/].
- `connect` failure codes for the dashboard (UI-SPEC): empty Client ID -> `notConfigured`; Twitch answers the device request with a 4xx -> `clientRejected`; transport error or 5xx -> `unreachable`. Choose HTTP statuses 409, 400 and 502; never 401 (see wiring). No Twitch text in the body.

### Pattern 2: EventSub WebSocket session

**Sources:** [CITED: https://dev.twitch.tv/docs/eventsub/handling-websocket-events/ and https://dev.twitch.tv/docs/eventsub/websocket-reference/, both read this session].

| Rule | Implementation |
|------|----------------|
| URL `wss://eventsub.wss.twitch.tv/ws`; optional `?keepalive_timeout_seconds=` 10 to 600 | Leave the default (10 s) so a silent loss is found fast; read the real value from the welcome message |
| Subscribe within 10 s of `session_welcome` or the server closes with 4003 | Send the three create calls right after welcome, sequentially, each with a short timeout (for example 4 s) so the whole set fits; do not run token refresh inside this window (refresh before connecting) |
| No event or keepalive for longer than `keepalive_timeout_seconds` means the connection is lost | `asyncio.wait_for(ws.recv(), keepalive + grace)`; recommend `grace = 5` s; timeout -> treat as a lost socket |
| Pings do not reset the keepalive timer; respond to Pings with Pongs; the client may send only Pong | `websockets` answers pings itself. **Pass `ping_interval=None`** so the library never sends its own Ping, since Twitch says outgoing traffic other than a Pong closes the socket with 4001. Whether a Ping control frame counts as such traffic is not stated: [ASSUMED], and the cost of avoiding it is nil because Twitch's keepalive replaces it |
| `session_reconnect` arrives 30 s before close with `reconnect_url` (use exactly as given) | Open the new socket to that URL; keep reading the old one until the new one's `session_welcome`; then close the old one. **Do not create subscriptions on the new socket:** "The new connection includes the same subscriptions as the old one". If the new welcome does not arrive within 30 s the server closes the old one with 4004 |
| Events are not replayed | Every fresh connect records a possible gap (start = last message time on the lost socket, end = time the three subscriptions succeeded). A `session_reconnect` hand-off records none |
| `revocation` message (`authorization_revoked`, `user_removed`, `version_removed`) | See refresh rule below; `user_removed` and `authorization_revoked` mean the login is dead |
| Limits: 3 connections per client and user, 300 subscriptions per connection, `max_total_cost` 10 | Three subscriptions at cost 0 (doc examples show `"cost": 0`) fit; one connection only |
| `message_id` is repeated on a resend ("at least once") | Dedupe on `message_id` (Pattern 4) |

Close codes [CITED: websocket-reference, verbatim names]:

| Code | Twitch name | Meaning for the source | Action |
|------|-------------|------------------------|--------|
| 4000 | Internal server error | Twitch side | Fresh connect with backoff |
| 4001 | Client sent inbound traffic | Our bug (anything but Pong) | Log the fixed code only, fresh connect; a test with the fake server proves the client sends nothing |
| 4002 | Client failed ping-pong | Our bug or a stalled loop | Fresh connect |
| 4003 | Connection unused | Subscriptions not created in 10 s | Fresh connect; if the create call returned 401 or 403 take the token path, not a tight loop |
| 4004 | Reconnect grace time expired | Hand-off too slow | Fresh connect |
| 4005 | Network timeout | Transient | Fresh connect |
| 4006 | Network error | Transient | Fresh connect |
| 4007 | Invalid reconnect | `reconnect_url` rejected | Fresh connect to the base URL |

Create-subscription call [CITED: https://dev.twitch.tv/docs/api/reference/eventsub.md]: `POST https://api.twitch.tv/helix/eventsub/subscriptions`, headers `Authorization: Bearer <user token>` and `Client-Id: <id>` (must match the client the token was issued to), JSON body:

```json
{"type": "channel.subscribe", "version": "1",
 "condition": {"broadcaster_user_id": "<userId from validate>"},
 "transport": {"method": "websocket", "session_id": "<welcome session id>"}}
```
Answers: 202 with `data`, `total`, `total_cost`, `max_total_cost`. 400 includes "The WebSocket session doesn't exist or has already disconnected" (fresh connect). 401: token or Client-Id invalid (one refresh, then retry once). 403: token lacks the scope or the token user is not the broadcaster (a moderator logging in) -> `needsLogin`. 409: already exists, treat as success. 429: "would exceed the maximum of 3 WebSocket connections" or the cost cap (another Plinkathon copy is running) -> `error` with backoff. A subscription type that needs user authorization requires a user token; an app token fails.

Reconnect pacing: exponential backoff from 1 s to a 60 s ceiling with jitter, reset on a successful `connected`. The status stays `error` across retries after the first failed attempt (do not flap `error` to `connecting` every cycle); it goes `connecting` only for the first attempt after login, start or a drop. Raw timings (grace, backoff base and cap, welcome and subscribe timeouts, validate interval, poll interval floor) live in one injectable dataclass so tests set milliseconds.

### Pattern 3: Payloads and the mapping function

**Sources:** [CITED: https://dev.twitch.tv/docs/eventsub/reference/channel.md, read this session].

| Type | Scope and condition | Event fields (null only where stated) |
|------|--------------------|----------------------------------------|
| `channel.subscribe` v1 | `channel:read:subscriptions`, `broadcaster_user_id` | `user_id`, `user_login`, `user_name`, `broadcaster_user_id`, `broadcaster_user_login`, `broadcaster_user_name`, `tier` ("1000" first-level paid or Prime, "2000", "3000"), `is_gift` (boolean) |
| `channel.subscription.gift` v1 | same | `user_id`, `user_login`, `user_name` (null when anonymous), broadcaster fields, `total` (Integer), `tier`, `cumulative_total` (null for anonymous, broadcaster gifter, or opted out), `is_anonymous` |
| `channel.subscription.message` v1 | same | `user_id`, `user_login`, `user_name`, broadcaster fields, `tier`, `message` object with `text` (empty string if no message or an automatic notice) and `emotes` (null if none), `cumulative_months`, `streak_months` (nullable), `duration_months` |

Verbatim semantics from the reference that drive the design:
- `channel.subscribe` "sends a notification when a user starts a new subscription to the specified channel", "including when the user receives a gift subscription", and "This includes users who subscribe again after a previous subscription ended, users who upgrade to a higher tier, users who start a new recurring subscription after canceling their current one, and users who switch from a gift, Prime, or sub token subscription to a paid one." "Automatic renewals of a recurring subscription don't send a notification." "To get the resubscription messages that users share in chat, use `channel.subscription.message`."
- `channel.subscription.message` fires "when a user shares their resubscription in the channel's chat, with or without a message", and Twitch "can also post a resubscription notice on its own for a returning subscriber. That notice sends this event with an empty message." So a returning subscriber produces **both** a `channel.subscribe` and a `channel.subscription.message`.
- `total`: "During some gift-matching promotions, this count also includes the subscriptions added to match the gift." Gift subscriptions that Twitch itself sends in the channel also send a notification, with the user fields naming the sending account.
- **No field on any of the three distinguishes Prime, a tier upgrade or a gift-to-paid switch.** The only discrete values are `tier` and `is_gift`. This answers the owner's switch question: payload fields cannot tell them apart; only remembered earlier events can.

The websocket envelope [CITED: websocket-reference]:
```json
{"metadata": {"message_id": "...", "message_type": "notification", "message_timestamp": "...",
              "subscription_type": "channel.subscribe", "subscription_version": "1"},
 "payload": {"subscription": {"id": "...", "status": "enabled", "type": "channel.subscribe", "version": "1",
                              "cost": 0, "condition": {"broadcaster_user_id": "..."},
                              "transport": {"method": "websocket", "session_id": "..."}, "created_at": "..."},
             "event": { }}}
```
Other `message_type` values: `session_welcome` (payload.session `id`, `status`, `connected_at`, `keepalive_timeout_seconds`, `reconnect_url`), `session_keepalive` (payload `{}`), `session_reconnect` (payload.session `reconnect_url`, `status` "reconnecting", `keepalive_timeout_seconds` null), `revocation` (payload.subscription `status`).

Mapping table (pure `mapNotification(subscriptionType, event, messageId) -> InboundEvent | None`; every unknown, null or wrongly typed field returns `None`, never raises):

| Notification | Result |
|--------------|--------|
| `channel.subscribe`, `is_gift` false | `InboundEvent(type="sub", user=user_name, tier=tier, source="twitch", id="twitch:" + message_id)` |
| `channel.subscribe`, `is_gift` true | no event; recorded in `SubMemory` as a gift recipient |
| `channel.subscription.gift` | `InboundEvent(type="gift", user=user_name or "anonymous", tier=tier, count=total, fromBomb=total > 1, source="twitch", id=...)`. Treat `is_anonymous` true or a null name as `anonymous` |
| `channel.subscription.message` | `InboundEvent(type="resub", user=user_name, tier=tier, message=message.text or None, source="twitch", id=...)` |

Notes: namespace the id (`twitch:`) so a bot's ids can never collide in the shared `seenIds` set; `count` is capped by the model at 10000 (`le=10000`) so clamp `total` before building; `normalizeTier` turns "1000" into "1", and Prime therefore reports as tier 1 (CONTEXT); `message_timestamp` is RFC 3339 with nanoseconds and is not needed.

### Pattern 4: Counting once, in three layers

Layer 1, message id: `InboundEvent.id` through the existing `EventIntake.isDuplicate` (events.py:108-116, `dedupeSize` 1000). Twitch documents resends with the same `message_id` [CITED: websocket-reference]. Also covers the brief overlap during `session_reconnect`.

Layer 2, same viewer inside Twitch (`SubMemory` in `twitchmap`), keyed by `user_id` (stable; names are not), bounded dict pruned by age and size. It records, per viewer, the last tier, time and kind (`paid`, `giftRecipient`, `message`). Decision table for an incoming event at time `t` with `prior` = the viewer's record younger than `sameUserWindowSeconds`:

| Incoming | Prior in window | Result |
|----------|-----------------|--------|
| `subscribe` (not gift) | none | emit `sub`; record `paid` |
| `subscribe` (not gift) | `message`, same tier | skip (the same real sub, second half of the pair); no switch |
| `subscribe` (not gift) | `paid`, higher tier now | tier upgrade: emit only if `extraBallOnTierUpgrade`; record new tier |
| `subscribe` (not gift) | `paid`, same tier | a second subscribe at the same tier: Prime or a lapsed sub turning paid; emit only if `extraBallOnPaidSwitch` |
| `subscribe` (not gift) | `giftRecipient` | gifted sub turning paid: emit only if `extraBallOnPaidSwitch` (if the tier is also higher, either switch being on is enough) |
| `subscribe` (not gift) | `paid`, lower tier | skip, no switch |
| `message` | none | emit `resub`; record `message` |
| `message` | `paid` or `message`, same tier | skip (pair merge or repeat) |
| `message` | `giftRecipient` | skip (the gift event already counted it) |
| `subscribe` with `is_gift` true | any | never emit; record `giftRecipient` |

The pair can arrive in either order; both orders must produce exactly one ball. Which half counts is irrelevant to the board, but note a skipped `message` loses its chat text; acceptable (recommended: when the `subscribe` half came first and the `message` half has text, nothing is added; log it as a Tier 2 assumption). With the existing `resubsCount` setting off, a returning subscriber still counts once through the `subscribe` half; that is the safe reading of the owner's "count once" rule.

Why this reaches only as far as the window: a gifted sub turning paid days later, or a Prime sub turning paid next month, arrives as a plain `channel.subscribe` with no remembered prior event, and counts as a sub. The two switches only change what happens inside the window. This is a limit of the platform, not the implementation, and the UI copy ("soon after") already says so. Recommend the planner records it in `docs/decisions.md` and tells the owner.

Layer 3, across sources (bot plus native), a **credit ledger** in `EventIntake`, applied after id dedupe and before gift batching and `bombBudget` accounting. Key `(tier, family)` plus the lowercased viewer name; family is `paid` for both `sub` and `resub` (a bot may call a returning sub a resub; Twitch calls it a subscribe), and `gift` for gifts; normalize tier `prime` to `1` for the key (a bot may send `prime`, Twitch sends 1000). Per key keep a short list of `{source, remaining, expiresAt}`.

Algorithm for an event from source S with count `c`:
1. If the viewer is anonymous (`user` is "anonymous"), skip the ledger entirely, so two anonymous gifts of the same tier and size both count (success criterion 3; the cost is that a bot plus native double count for anonymous gifts, which must be documented as a known limit).
2. For each unexpired entry from a source other than S, take `m = min(c_left, entry.remaining)`; subtract from both.
3. If `c_left == 0` return `duplicate`. If `0 < c_left < c`, continue with the reduced count (partial credit, for example a bot that already sent 3 singles and then native reports a gift of 5 leaves 2). Otherwise add `{source: S, remaining: c_left}` and continue.
4. Credit is added only for events that were accepted or batched. A gift of `count == 1` that `bombBudget` suppresses must be checked against the budget first and must not add credit, otherwise stale credit would swallow a later real single gift from the same gifter. Likewise a `bombBudget` increment must use the reduced count (a duplicate bomb must not double the budget, PITFALLS.md pitfall 1).

An entry never matches events from its own source (two real gifts of 5 from the same source both count; a true resend is already handled by `message_id`). Matching is one to one, so two real gifts of 5 reported by both sources in any interleaving give two balls. A plain exact-fingerprint set is simpler but misses the case "bot sent 5 singles first, then native reports total 5", so the ledger is the recommendation; the planner may downgrade to exact fingerprints and must then list that case as a known gap.

Windows (module constants in `config.py`, not user settings, so descriptions and tests read one value, matching UI-SPEC question 9): `sameUserWindowSeconds = 600` (viewer-visible: "within 10 minutes") and `crossSourceWindowSeconds = 60`. Both are design choices with no source: [ASSUMED]. Rationale: Twitch emits the subscribe and message pair together, so seconds would do for merging, but upgrades and switches that the owner wants held back "soon after subscribing" need minutes; a bot normally reports within a second or two, and 60 s covers a laggy action queue without matching genuinely separate gifts (matching is one to one and ignores same-source events). Log both as Tier 2 assumptions in SUMMARY.md.

Display names: Twitch gives `user_name` (display name) and `user_login`; bots differ on which they send. The ledger lowercases names, which matches when the bot sends either `Cool_User` or `cool_user`; a localized display name versus ASCII login will not match and double counts when both sources run. Recommended: document it; optional hardening is to let the Twitch source pass its login as an alias to `handleEvent`. [ASSUMED] that Streamer.bot's name variables behave as described; not verified.

### Pattern 5: Tokens, refresh and status

`TokenStore` (`tokens.py`): `tokens.json` in `engine.root`, with `version`, `clientId` (the issuer), `userId`, `login`, `accessToken`, `refreshToken`, `scopes`, `obtainedAt`, `expiresAt`. A `TokenSet` dataclass with `field(repr=False)` on both tokens (a stray `print(tokens)` or an exception message must never carry them). Load tolerates a missing or corrupt file (treated as no login, the bad file renamed like `settings.json` does at `config.py:640-645`). **On load and on any Client ID change, discard the file when its `clientId` differs from the configured one** (empty configured value included).

Refresh rules (all decided in CONTEXT, restated with sources):
- One refresh at a time behind an `asyncio.Lock`; a second caller waits and reuses the new token (test: two concurrent 401s make exactly one refresh request).
- `POST https://id.twitch.tv/oauth2/token`, form body `client_id`, `grant_type=refresh_token`, `refresh_token`; no `client_secret` for a Public client; `httpx` `data=` URL-encodes the token, which Twitch requires [CITED: https://dev.twitch.tv/docs/authentication/refresh-tokens.md].
- On 200: **write `tokens.json` first, then use the new access token** (a crash between rotation and save otherwise forces a re-login, since the old token is dead). Test: the fake Helix handler reads `tokens.json` from disk when the next request arrives and asserts it already holds the new refresh token.
- On 400 or 401 from the refresh call: `needsLogin`, keep no tokens, stop retrying until the user logs in again. Twitch's own docs say 401, its own example and the live behavior say `400 {"status": 400, "message": "Invalid refresh token"}`, and a Twitch community regular says any 4xx here means the user has no valid tokens [CITED: refresh-tokens.md, getting-tokens-oauth.md, discuss.dev.twitch.com oauth-authorization-flow-refreshing-access-token]. The CONTEXT line mentioning `invalid_grant` does not match Twitch; the fake must answer with the real shape.
- On a transport error, timeout or 5xx from the refresh call: status `error`, **keep the tokens**, retry with backoff. Never discard on a network blip.
- Refresh only reactively: on a 401 from validate or Helix, or after a `revocation`. Twitch "recommends that apps reactively respond to HTTP status code 401" and discourages timers based on `expires_in` [CITED: refresh-tokens.md]. A Public client's refresh token "will expire 30 days after they are generated" [CITED: refresh-tokens.md] (the OAuth page words it as inactive for 30 days; since every refresh issues a new token the two readings coincide for an app that runs). A streamer who does not run Plinkathon for a month will simply see `needsLogin`.
- Validate at start and hourly, as Twitch requires ("Your app must validate the OAuth token when it starts and on an hourly basis thereafter") [CITED: validate-tokens]. With 4 hour access tokens, an hourly validate hits a 401 near hour four, which triggers the reactive refresh; this is the normal path, so the refresh must not drop the live socket or lose events. Whether existing WebSocket subscriptions survive an access token expiring is not documented: [ASSUMED] that they do; the design does not rely on it, because `revocation` and the next fresh connect repair either outcome.
- A `revocation` message, or a validate or Helix 401 followed by a failed refresh, ends the session: status `needsLogin`, socket closed, tokens removed.

**Known risk, needs a live check:** a Twitch forum report (January 2025, labelled "ticketed" in a linked GitHub issue) says a refresh of a token obtained by the device flow with a Public client returned `{"status":400,"message":"Invalid refresh token"}` while the same token still validated [CITED: discuss.dev.twitch.com cannot-refresh-token-device-code]. No fix is confirmed anywhere found this session. If it is still broken, every streamer would need to log in again about every 4 hours, and no fake can show it. The fake-server tests prove the code is correct against the documented behavior; the owner UAT must include leaving the live connection past one access token lifetime (4 hours) and recording whether the refresh worked. Plan this as an explicit item in `docs/handoff.md`.

Public status mapping (one module, strings only):

| Condition | `status` |
|-----------|----------|
| No Client ID, or no tokens and no login in progress | `off` (the dashboard shows "Not set up" from `configured: false`, not from a sixth word) |
| Device login waiting, or opening the first socket | `connecting` |
| Three subscriptions created | `connected` |
| Refresh failed, revocation, 403 on subscribe, Client ID changed while a login existed | `needsLogin` |
| Cannot reach Twitch, 429, repeated failures (tokens kept) | `error` |
| Device login denied, expired, or cancelled | `off` |

A Client ID change with stored tokens: discard and set `needsLogin` (CONTEXT). A Client ID change or first paste with no tokens: `off`, so a first paste does not raise a red pill (Tier 2 choice, reverse by returning `needsLogin` always). "Cancel login" and "Disconnect" are the same endpoint (UI-SPEC provisional 4): it cancels the poll task, closes the socket, calls revoke best effort, deletes the file, sets `off`.

The gap object in the status endpoint: `{"start": "<ISO 8601 with offset>", "end": "<same>"}` built with `datetime.fromtimestamp(ms / 1000, tz=timezone.utc).isoformat()`; in memory only, replaced by the next gap, cleared on disconnect. Events missed while Plinkathon itself was not running cannot be reported (unknown interval) and are not.

### Pattern 6: Tokens never leak

- No log line contains a response body, a header or a token. Log fixed codes only (`[plinkathon] Twitch: needsLogin`). The existing pattern `print(f"[plinkathon] OBS: {status}")` (engine.py:147) interpolates a status string that can be an error message; do not copy that for Twitch beyond the five fixed words. Never log `httpx` exception strings that could embed a URL with a query (the device `verification_uri` carries the user code); catch and map to a code.
- `publicEntry`, `/api/public`, `hello`, `status`, `/api/settings`, `/api/settings/export`, `/api/settings/defaults`, `/api/results` and `results.jsonl` do not read `TokenStore`; the only data crossing the boundary are `userCode`, `verificationUri`, `expiresIn` in the connect response, and `status`, `configured`, `gap` in the status response.
- The Client ID is not a secret (Twitch: "Client IDs are public") [CITED: register-app.md], so it stays an ordinary string in Settings and in exports; `redact.withoutSecrets` needs no change, and must not be given a `secret` widget hint on it.
- `tokens.json` sits in the data folder next to `settings.json` and `queue.json`; `.gitignore` already excludes `data/`. The release zip does not contain a data folder. Optional on POSIX: `os.chmod(path, 0o600)`; on Windows rely on the profile folder permissions (CONTEXT).
- Test: set sentinel strings as access token, refresh token and device code in the fake, drive login, refresh, drop, gap and disconnect, then assert none appears in any of the listed API responses, in a `/ws` hello and status messages, in captured stdout and stderr, in `results.jsonl`, or in `repr()` of the objects. Add a frozen-exe check to `packaging/smokeTest.ps1`: seed `tokens.json` with a sentinel and a `clientId` that differs from the (empty) setting, start the exe, expect the status endpoint to answer `off` and the file to be deleted (this proves the exe reads the data-folder path and the discard rule, with no Twitch traffic), and expect the sentinel in none of the API answers.

### Anti-Patterns to Avoid

- **Tokens in `Settings` or a `secret` field.** A dashboard Save of a stale draft would overwrite a rotated refresh token and lock the streamer out (ARCHITECTURE.md).
- **Treating "connect and listen" as enough** (PITFALLS.md pitfall 3): no watchdog, no resubscribe, no gap note.
- **Library keepalive pings to Twitch.** Use `ping_interval=None`.
- **Refreshing on a timer from `expires_in`.** Twitch discourages it; react to 401.
- **Creating subscriptions after `session_reconnect`.** They carry over; creating them again returns 409 at best.
- **Discarding tokens on any refresh error.** Only 400 and 401 from the refresh call mean log in again.
- **Proxying a Twitch 401 as our 401** (opens the dashboard's token dialog).
- **Hand-built settings form for the Twitch fields.** Only the connection card is hand-built (UI-SPEC).
- **Counting `channel.subscribe` with `is_gift` true.** It names only the recipient.
- **Using `bombBudget` as the cross-source defence.** It keys on the gifter name and adds `event.count` per bomb it sees, so two reports of one bomb double the budget (PITFALLS.md).

## Don't Hand-Roll

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| WebSocket framing, Pong replies, close codes | a socket layer | `websockets` (already a dependency) | Answers pings automatically; exposes `ws.close_code` |
| Form encoding of tokens | manual `urlencode` strings | `httpx` `data={...}` | Twitch requires the refresh token URL encoded; the library does it |
| HTTP fakes | a local HTTP server for the token endpoint | `httpx.MockTransport` (pattern in `tests/conftest.py`) | No sockets, deterministic, already used |
| Atomic file replacement | a new writer | `atomicWriteJson` (`config.py:625`) plus an optional `fsync` | Existing pattern, same-folder `os.replace` |
| Secret stripping | a second list of secret fields | nothing: tokens never enter Settings; the Client ID is public | Decision 15 (schema hint defines a secret) |
| Time handling in tests | monkeypatching `asyncio.sleep` | injected timings dataclass and the existing `FakeClock` (`tests/conftest.py`) | Fast and robust |
| JSON schema widget for the new fields | custom form code | `Field(title, description)` and the existing boolean and text branches | CLAUDE.md schema-first rule |

**Key insight:** every hard part here is a state or ordering problem (refresh before use, one refresh at a time, which half of a pair counts, when a gap starts), not a missing library. Keep those as pure or tiny injectable pieces so tests can drive each ordering directly.

## Runtime State Inventory

Not a rename or migration phase. One related item, so the five categories are answered anyway:

| Category | Items Found | Action Required |
|----------|-------------|------------------|
| Stored data | None existing for Twitch. New file `tokens.json` in the data folder | New code, plus a `docs/decisions.md` entry; not in git (`data/` ignored) |
| Live service config | None. No Twitch app is registered by the project | The owner registers a personal test app for UAT by following the new guide |
| OS-registered state | None | None, verified by grep for "twitch" in `plinkathon/` (only `events.py:74` mentions `twitchprime`) |
| Secrets and env vars | None added. The Client ID is a setting, not an env var | None |
| Build artifacts | None. PyInstaller already bundles `websockets` and `httpx` | Re-run the frozen smoke test; `wss` TLS to Twitch cannot be proven offline (see Open Questions) |

## Common Pitfalls

### Pitfall 1: Refresh token rotation loses the login
**What goes wrong:** a crash or a second concurrent refresh uses the old refresh token; Twitch answers 400 "Invalid refresh token".
**Why:** refresh tokens are one time use.
**How to avoid:** lock, save before use, never overwrite with an older value, tests listed in Pattern 5.
**Warning signs:** `needsLogin` after a restart that followed a refresh.

### Pitfall 2: The 10 second subscribe window
**What goes wrong:** the socket closes with 4003 and the source loops.
**Why:** refreshing a token or doing slow work after the welcome.
**How to avoid:** validate and refresh before connecting; subscribe immediately; per-call timeouts; do not retry a 401 inside the window beyond one refresh; a loop of 4003 with a 401 cause goes to the token path.

### Pitfall 3: A client Ping closes the connection
**What goes wrong:** 4001 shortly after connecting.
**Why:** `websockets` pings every 20 s by default.
**How to avoid:** `ping_interval=None`; the fake server closes with 4001 if it ever receives a text frame, and a long-running fake test asserts the client stayed up.

### Pitfall 4: Polling the device code twice
**What goes wrong:** the first poll succeeds but its response is lost, the next poll answers `invalid device code`.
**How to avoid:** strictly one poll in flight; on a poll timeout, wait the interval; after `invalid device code`, end the login and ask the user to connect again.

### Pitfall 5: Double counting from the platform itself
**What goes wrong:** one returning subscriber drops two balls; one gift of 5 drops 5 plus 1 more; bot plus native drop twice.
**How to avoid:** Pattern 4, with a test for each of: repeated `message_id`, gift plus N recipient subscribes, subscribe then message, message then subscribe, bot then native, native then bot, bot singles then native total, two anonymous gifts of equal size.

### Pitfall 6: Gift-matching and Twitch-sent gifts
**What goes wrong:** `total` includes matched subs, and gifts sent by Twitch name the sending account; counts look larger than the gifter's own number.
**How to avoid:** count = `total` as documented, state it in the README Twitch recipe, and keep a fixture for it. `cumulative_total` is months and must never be used as the count.

### Pitfall 7: The dashboard treats a Twitch 401 as its own
**What goes wrong:** the token prompt appears while connecting.
**How to avoid:** the status and connect endpoints map any upstream failure to 400, 409 or 502 with a fixed code; assert this in a test (upstream 401 -> our response is not 401).

### Pitfall 8: Wrong account connected
**What goes wrong:** a moderator logs in; the three subscriptions answer 403 and the card shows needs login forever.
**How to avoid:** the guide and the body copy say "sign in as the channel owner"; the 403 path ends the login (no loop). The UI-SPEC body for needs login is generic; the guide carries the explanation.

### Pitfall 9: Tests that sleep for real time
**What goes wrong:** the suite (24 s today) grows by minutes.
**How to avoid:** injected timings with millisecond values; fake server events driven by the test, not by wall time; keep each scenario under a second.

### Pitfall 10: Unbounded memory in a long stream
**How to avoid:** bound `SubMemory` and the ledger by age and by count (for example 5000 entries); prune on each call, like `flushDue` does for `bombBudget`.

## Code Examples

### Pure mapping (Twitch envelope to `InboundEvent`)

```python
# Shapes: events.py:22-30 (field names), Twitch channel reference (user_name, tier, is_gift, total, is_anonymous, message.text)
def mapNotification(subscriptionType: str, event: dict, messageId: str) -> "InboundEvent | None":
    try:
        if subscriptionType == "channel.subscribe":
            if event["is_gift"]:
                return None  # recipient of a gift; the gift event carried the count
            return InboundEvent(type="sub", user=event["user_name"], tier=event["tier"], source="twitch", id=f"twitch:{messageId}")
        if subscriptionType == "channel.subscription.gift":
            total = min(int(event["total"]), 10000)
            anonymous = bool(event["is_anonymous"]) or not event.get("user_name")
            return InboundEvent(type="gift", user="anonymous" if anonymous else event["user_name"], tier=event["tier"],
                                count=total, fromBomb=total > 1, source="twitch", id=f"twitch:{messageId}")
        if subscriptionType == "channel.subscription.message":
            text = (event.get("message") or {}).get("text") or None
            return InboundEvent(type="resub", user=event["user_name"], tier=event["tier"], message=text, source="twitch", id=f"twitch:{messageId}")
    except (KeyError, TypeError, ValueError):
        return None  # a changed or malformed payload is dropped, never raised into the engine
    return None
```
`count=total` is bounded below by the model (`ge=1`), so a `total` of 0 raises a validation error that `ValidationError` (a `ValueError`) turns into `None`.

### Reactive refresh behind a lock

```python
async def freshTokens(self) -> TokenSet | None:
    """Called after a 401. One refresh at a time; later callers reuse the result."""
    seen = self.tokens.accessToken if self.tokens else None
    async with self.refreshLock:
        if self.tokens and self.tokens.accessToken != seen:
            return self.tokens  # another caller already refreshed
        outcome = await refreshTokens(self.http, self.endpoints, self.clientId(), self.tokens.refreshToken)
        if outcome.kind == "rejected":      # HTTP 400 or 401 from the refresh call
            self.endLogin()                 # delete tokens.json, status needsLogin
            return None
        if outcome.kind == "unreachable":   # transport error, timeout or 5xx: keep tokens, status error
            return None
        self.tokens = outcome.tokens
        self.store.save(self.tokens)        # save BEFORE anything uses the new access token
        return self.tokens
```

### Fake EventSub server (tests, following tests/test_obs.py)

```python
async def fakeEventSub(script):
    """script is an async callable(ws, sessionId) that plays one connection. Close codes come from Twitch's table."""
    async def handler(ws):
        sessionId = uuid.uuid4().hex
        await ws.send(json.dumps(welcome(sessionId, keepaliveSeconds=1)))
        await script(ws, sessionId)
    return await websockets.serve(handler, "127.0.0.1", 0)   # the source is given ws://127.0.0.1:<port> through TwitchEndpoints
```
The fake also owns the Helix handler for `httpx.MockTransport` (so a created subscription is tied to a `session_id` the fake knows), closes with 4003 when no subscription arrives within a shortened window, closes with 4001 if it receives any frame, and can: send keepalives, send notifications from fixtures, send `session_reconnect` pointing at itself, close with any code in 4000 to 4007, go silent (to trip the watchdog), and send `revocation`.

## State of the Art

| Old Approach | Current Approach | When Changed | Impact |
|--------------|------------------|--------------|--------|
| IRC chat for subs, or webhook EventSub needing a public URL | EventSub over WebSocket with a user token | Twitch deprecated IRC-style paths over time; WebSocket transport needs no public endpoint | A local app can receive events with no tunnel |
| Confidential client with a client secret | Public client with device code flow, no secret | Twitch added Public client type and device flow (documented for "open platforms such as windows") | No secret in an AGPL repo; each streamer registers their own app |
| `Twitch.tv/oauth2` implicit flow | device flow for local tools | n/a | Implicit flow cannot be used by Public clients [CITED: getting-tokens-oauth.md] |

**Deprecated or outdated:** the page `https://dev.twitch.tv/docs/eventsub/eventsub-subscription-types/` has moved to `/docs/eventsub/reference/`; use the reference page. Some third party material still tells apps to use `Authorization: OAuth` for Helix; Helix uses `Bearer`, validate accepts both.

## Assumptions Log

| # | Claim | Section | Risk if Wrong |
|---|-------|---------|---------------|
| A1 | The Twitch console form has a "Client Type" choice labelled Confidential and Public, a Category list, and requires at least one OAuth Redirect URL even for the device flow. Twitch's register-app page lists Name, OAuth Redirect URLs, Category, "I'm not a robot", Create, Manage, Client ID but does not mention Client Type; the Public requirement and `http://localhost:3000` are in the OAuth page; "Public" and "Confidential" labels come from a community reply | Guide (docs/guide/twitch.md) | Guide step wording wrong; check once against the live console and record the date |
| A2 | `sameUserWindowSeconds = 600` and `crossSourceWindowSeconds = 60` are sensible | Pattern 4 | Too short misses an upgrade, too long swallows a real second sub; both are constants in one place |
| A3 | Twitch answers other poll failures (denied, expired) with a 400 whose `message` or `error` carries the reason, and may send `slow_down` | Pattern 1 | Handled generically (any other 4xx ends the login), so impact is only the label the dashboard shows |
| A4 | A client-sent WebSocket Ping frame counts as inbound traffic and would close with 4001 | Pattern 2 | None if wrong: `ping_interval=None` costs nothing |
| A5 | Existing WebSocket subscriptions keep delivering after the access token's 4 hour expiry | Pattern 5 | If wrong, events stop until the next fresh connect after a 401; the revocation and watchdog paths repair it, but a gap would be reported late |
| A6 | A public-client refresh now works (the January 2025 bug is fixed) | Pattern 5 | HIGH: streamers would re-login every 4 hours; only a live 4 hour run shows it |
| A7 | The subscribe and message events of a returning subscriber arrive close together, in either order | Pattern 4 | A window shorter than their gap would double count; 600 s makes this unlikely |
| A8 | Streamer.bot sends the viewer's display or login name in `user`; lowercased comparison is usually enough | Pattern 4 | A localized display name vs a different bot value double counts when both sources run |
| A9 | Three user-authorized EventSub subscriptions cost 0 against `max_total_cost` 10 | Pattern 2 | A 429 on the third create; doc examples show `"cost": 0` |
| A10 | `wss://` verification works in the frozen exe (Windows certificate store through `ssl`) | Environment | Fix by pointing `ssl` at `certifi` for the socket only; check in owner UAT with the exe |
| A11 | Twitch Client IDs are 30 character lowercase alphanumeric strings (the docs example `0mmkby2n450y6ho3s2b4xth9fjggz1` is 30 characters; no rule is stated) | `clientId` validation | Pattern `^[A-Za-z0-9]*$` with `max_length=64` (UI-SPEC) accepts it; do not tighten to 30 |
| A12 | Trimming surrounding whitespace from a pasted Client ID before validating is friendlier than refusing it | `clientId` validation | UI-SPEC says spaces fail validation; trimming the ends and refusing interior spaces keeps that intent |
| A13 | A best-effort `POST https://id.twitch.tv/oauth2/revoke` (`client_id`, `token`, no secret, 200 empty on success, 400 "Invalid token") on Disconnect is welcome and harmless | Pattern 5 | If it fails nothing changes locally; it must never block deleting the file [CITED for the endpoint: revoke-tokens.md] |

## Open Questions (RESOLVED)

1. **Does a Public client's refresh work today?**
   - What we know: a January 2025 forum report says it returned 400 for a valid token; no resolution found.
   - What's unclear: whether Twitch fixed it.
   - Recommendation: build to the documented behavior; make "stay connected past 4 hours, confirm one refresh" a named owner UAT step in `docs/handoff.md`. If it fails, the fallback is a loud, one-click re-login (already in the UI) and a note in the guide.
   - RESOLVED: owner UAT step in `docs/handoff.md` (plan 06-07); build follows the documented refresh behavior with a one-click re-login fallback.

2. **Window lengths (A2) and whether the two switches are worth their complexity.**
   - What we know: switches act only inside the window; outside it Twitch's payload is indistinguishable from a new sub.
   - Recommendation: keep UI-SPEC's two switches and 600 s; owner confirms or edits the two constants.
   - RESOLVED: two switches, `sameUserWindowSeconds` 600 and `crossSourceWindowSeconds` 60 as `config.py` constants (plans 06-01, 06-02); Provisional, owner to confirm.

3. **Gap note thresholds.**
   - What we know: every fresh connect loses an unknown amount; hand-offs lose none.
   - Recommendation: no minimum, the gap object is cheap and only shown in the card; reconsider if a flaky network makes it noisy.
   - RESOLVED: no minimum (plans 06-04, 06-05).

4. **`needsLogin` versus `off` after the first Client ID paste.**
   - Recommendation: `off` when no tokens existed (log as Tier 2), `needsLogin` when a login existed.
   - RESOLVED: `off` with no prior tokens, `needsLogin` when a login existed (plan 06-01).

5. **Alias matching across sources.**
   - Recommendation: ship lowercased display name matching; document the localized-name limit; add the login alias later if the owner sees double counts.
   - RESOLVED: lowercased display name matching, limit documented in the README (plans 06-02, 06-07); login alias deferred.

## Environment Availability

| Dependency | Required By | Available | Version | Fallback |
|------------|------------|-----------|---------|----------|
| Python (project `.venv`) | everything | yes | 3.13.13 | none needed |
| websockets (`.venv`) | EventSub client, fake server | yes | 17.4 (pip floor 13; another interpreter on this PC has 14.1) | none |
| httpx (`.venv`) | Twitch HTTP, fakes | yes | 0.29.0 (floor 0.27) | none |
| pytest (`.venv`) | tests | yes | `.venv/Scripts/python -m pytest -q`: 423 passed, 2 skipped in 24 s at the phase start | none |
| `rtk pytest` on this PC | CLAUDE.md command | **no** | prints "Pytest: No tests collected" for existing test files; the bare `python` resolves a user-site FastAPI that fails at `conftest.py` import with `Router.__init__() got an unexpected keyword argument 'on_startup'` | Use `.venv/Scripts/python -m pytest` (through `rtk proxy` if the wrapper is wanted); tell executors up front |
| Playwright + Chromium | `tests/checkTwitchCard.py` | not probed here (existing `check*.py` scripts use it) | n/a | follow `tests/checkPresets.py` |
| Twitch network access and a real Twitch account | live UAT only | owner | n/a | all automated tests use the fakes |
| Twitch developer account with 2FA and a registered Public app | live UAT | owner action | n/a | Not a build blocker (ROADMAP: owner input none to build) |

**Missing dependencies with no fallback:** none for build and automated tests.
**Missing dependencies with fallback:** `rtk pytest` (use the `.venv` interpreter).

## Validation Architecture

### Test Framework

| Property | Value |
|----------|-------|
| Framework | pytest 8 or newer (9.2.0 installed), plain functions named `testSomething`, async scenarios run with `asyncio.run(scenario())` as in `tests/test_obs.py` (no pytest-asyncio) |
| Config file | `pyproject.toml` (`testpaths = ["tests"]`); fixtures in `tests/conftest.py` (`FakeClock`, `client`, `localClient`, `startServer`) |
| Quick run command | `.venv/Scripts/python -m pytest tests/test_twitchmap.py tests/test_tokens.py tests/test_twitchauth.py tests/test_eventsub.py tests/test_twitch.py -q` |
| Full suite command | `.venv/Scripts/python -m pytest -q` (baseline 423 passed, 2 skipped, about 24 s; keep the Twitch additions under about 8 s) |

### Phase Requirements to Test Map

| Req ID | Behavior | Test Type | Automated Command | File Exists? |
|--------|----------|-----------|-------------------|-------------|
| TWI-01 | Device login: request bodies carry `client_id` and `scopes` and no `client_secret`; pending then success; `slow_down` lengthens the interval; denied, expired, `invalid device code` and unknown 4xx end the login with no tokens; poll never overlaps | unit with `MockTransport` | `pytest tests/test_twitchauth.py -q` | Wave 0 |
| TWI-01 | Connect endpoint: 409 `notConfigured` with no Client ID; `clientRejected`; `unreachable`; response has only `userCode`, `verificationUri`, `expiresIn`; status goes connecting then connected; upstream 401 is never returned as 401 | API through `client` fixture and the fake endpoints | `pytest tests/test_twitch.py -q -k connect` | Wave 0 |
| TWI-01 | Endpoints need auth: all three refuse without a token and with a cross-site Origin | API | `pytest tests/test_twitch.py -q -k auth` | Wave 0 |
| TWI-02 | Mapping for sub, resub, gift (total 1, 5, 1000), anonymous gift (null name), recipient subscribe ignored, tiers 1000/2000/3000, malformed payloads give `None` | pure unit with fixtures | `pytest tests/test_twitchmap.py -q -k map` | Wave 0 |
| TWI-02 | Engine level: gift of 5 is one unit worth 5 subs (one ball, or split by `groupGiftBatches`), recipient events add nothing | engine via fake EventSub | `pytest tests/test_twitch.py -q -k gift` | Wave 0 |
| TWI-03 | message_id repeated; gift plus N recipient subscribes; subscribe then message and message then subscribe; two anonymous gifts same size both count; switches default off and on for upgrade and paid switch; window expiry with `FakeClock` | pure unit | `pytest tests/test_twitchmap.py -q -k "dedupe or window or switch"` | Wave 0 |
| TWI-03 | Cross-source ledger: bot then native, native then bot, bot singles then native total, same-source repeats still count, anonymous skipped, `bombBudget` not doubled, expiry | unit on `EventIntake` | `pytest tests/test_core.py tests/test_twitchmap.py -q -k ledger` | Wave 0 (extend test_core.py) |
| TWI-04 | Fake EventSub: welcome then subscribe within the window; keepalive silence reconnects and resubscribes with a gap note; `session_reconnect` hand-off with no resubscribe and no gap; close codes 4000, 4003, 4004, 4007 recover; 4001 never provoked (client sends nothing); revocation ends the login | async scenario with `websockets.serve` | `pytest tests/test_eventsub.py -q` | Wave 0 |
| TWI-04 | Tokens: 401 on validate or Helix gives one refresh even with two concurrent callers; refresh 400 and 401 give `needsLogin`; refresh 5xx or transport error gives `error` with tokens kept; new refresh token is on disk before the next request; hourly validate; validate on start | async scenario | `pytest tests/test_tokens.py tests/test_twitch.py -q -k "refresh or validate"` | Wave 0 |
| TWI-05 | Sentinel sweep across settings, export, defaults, public, results, status, `/ws` hello and status frames, captured stdout and stderr, `results.jsonl`, `repr`; Client ID may appear in exports | integration | `pytest tests/test_secrets.py tests/test_twitch.py -q -k "sentinel or leak"` | Wave 0 (extend test_secrets.py) |
| TWI-05 | Frozen exe: seeded `tokens.json` in the data folder is discarded at start (mismatched Client ID) and a sentinel appears nowhere | PowerShell smoke | `packaging/smokeTest.ps1` (extend) | Wave 0 |
| TWI-06 | Disconnect: cancels an in-flight login, closes the socket, calls revoke best effort (also when it fails), deletes `tokens.json`, status `off`; idempotent; Client ID change discards tokens and sets `needsLogin` or `off` | async scenario and API | `pytest tests/test_twitch.py -q -k "disconnect or clientId"` | Wave 0 |
| UI (TWI-01, TWI-04, TWI-06) | Card states, pill, switches, gap note, long text at 1280 and 560 px | Playwright check script | `.venv/Scripts/python tests/checkTwitchCard.py` | Wave 0 |

### Sampling Rate
- **Per task commit:** the quick run command for the module the task touched.
- **Per wave merge:** full suite `.venv/Scripts/python -m pytest -q`, plus `rtk grep -rnP "\x{2014}" .` clean.
- **Phase gate:** full suite green, `tests/checkTwitchCard.py` screenshots reviewed, frozen smoke run, before `/gsd-verify-work`.

### Wave 0 Gaps
- [ ] `tests/faketwitch.py` - fake token, validate, revoke and Helix endpoint (`MockTransport` handler holding shared state) plus the fake EventSub server; documented response shapes, including `{"status": 400, "message": "Invalid refresh token"}`, `authorization_pending`, `invalid device code`, and the undocumented denial and expiry strings flagged as assumed
- [ ] `tests/fixtures/twitch/*.json` - payloads built from the documentation shapes (one per type plus anonymous gift, gift with total 1, gift matching, resub with empty text) and a paragraph added to `tests/fixtures/README.md` saying they are written from Twitch's reference pages on 2026-12-09 and not captured from a live channel; a later real gift bomb replaces or joins them with the record updated (CONTEXT specifics)
- [ ] `tests/test_tokens.py`, `tests/test_twitchauth.py`, `tests/test_twitchmap.py`, `tests/test_eventsub.py`, `tests/test_twitch.py`
- [ ] `TwitchEndpoints` and a timings dataclass in code so tests inject `ws://127.0.0.1:<port>`, the MockTransport and millisecond timings
- [ ] Framework install: none

## Security Domain

`security_enforcement` is not set to false, so this section applies.

### Applicable ASVS Categories

| ASVS Category | Applies | Standard Control |
|---------------|---------|-----------------|
| V2 Authentication | yes (consuming OAuth, not building login) | OAuth 2.0 device authorization grant, Public client, no secret; validate token owner, client and scope after login |
| V3 Session Management | no | Plinkathon has no user sessions of its own |
| V4 Access Control | yes | `requireAuth` on connect and disconnect and status; `checkOrigin` refuses cross-site requests |
| V5 Input Validation | yes | `clientId` pattern and length through Pydantic and `clearOrRefuse`; Twitch payloads parsed defensively (every field type-checked, malformed dropped) |
| V6 Cryptography | no hand-rolled crypto | TLS only; never pass `verify=False`, never a custom `ssl` context that disables checks |
| V7 Error Handling and Logging | yes | Fixed status words and codes in logs and responses; no bodies, tokens or URLs with codes |
| V8 Data Protection | yes | `tokens.json` plain by decision, profile folder permissions; never in Settings, exports, `/ws`, results |
| V9 Communications | yes | `wss://` and `https://` only to Twitch hosts; check the `reconnect_url` scheme matches the base URL scheme; set `max_size` on the socket (for example `2**20`) |

### Known Threat Patterns for this stack

| Pattern | STRIDE | Standard Mitigation |
|---------|--------|---------------------|
| Token disclosure through logs, exceptions, `repr`, API or `/ws` | Information disclosure | `repr=False` on token fields, fixed-code logging, sentinel sweep test (Pattern 6) |
| Stale draft overwrites a rotated refresh token | Tampering | Tokens in `tokens.json`, never in Settings |
| Cross-site page triggers connect or disconnect | Tampering, Elevation | `requireAuth` plus `checkOrigin` on every route; tests for both |
| User code or verification link logged or stored | Information disclosure | Memory only in the dashboard (UI-SPEC); not logged server side; link rendered only when it starts with `https://` |
| Device code phishing (someone else's code) | Spoofing | The streamer starts the login from their own dashboard and compares nothing; the guide says to approve only a code Plinkathon showed |
| Wrong Twitch account or app connected | Spoofing | Validate `client_id` equals the configured one and `user_id` is present; 403 on subscribe ends the login |
| Hostile or oversized frame | Denial of service | `max_size` limit, parse inside try, bound the memory structures |
| Replay of an old notification | Repudiation (double count) | `message_id` dedupe, three layers (Pattern 4) |
| Fake `session_reconnect` pointing elsewhere | Spoofing | Frame arrives on the TLS-verified Twitch socket; require the same scheme as the base URL; tests inject the fake host through `TwitchEndpoints` |

## Sources

### Primary (HIGH confidence)
- https://dev.twitch.tv/docs/authentication/getting-tokens-oauth.md - device flow request and response tables, `authorization_pending`, `invalid device code`, `Invalid refresh token`, public client rules, redirect `http://localhost:3000`, "register as Public" (read in full for the device section)
- https://dev.twitch.tv/docs/authentication/refresh-tokens.md - refresh request, no secret for Public, 30 day Public expiry, react to 401, tokens invalid on password change or disconnect
- https://dev.twitch.tv/docs/authentication/validate-tokens/ - validate request and response, hourly rule, 401 body
- https://dev.twitch.tv/docs/authentication/revoke-tokens/ - revoke request without a secret, 200 and 400 and 404 answers
- https://dev.twitch.tv/docs/authentication/register-app.md - registration steps, 2FA requirement, Client IDs are public
- https://dev.twitch.tv/docs/eventsub/handling-websocket-events/ - URL, welcome, keepalive, ping and pong, reconnect, revocation, close codes, limits, no replay
- https://dev.twitch.tv/docs/eventsub/websocket-reference/ - message shapes, `message_id` at-least-once
- https://dev.twitch.tv/docs/eventsub/reference/channel.md - the three subscription types, fields, semantics, "no field distinguishes" evidence
- https://dev.twitch.tv/docs/api/reference/eventsub.md - Create EventSub Subscription: headers, body, answers 202, 400, 401, 403, 409, 429
- In-repo files read this session: `plinkathon/events.py`, `engine.py`, `app.py`, `obs.py`, `redact.py`, `paths.py`, `security.py`, `config.py` (head, `Settings`, `atomicWriteJson`), `static/dashboard.js` (`sectionOrder`, `apiFetch`, `setStatus`), `tests/test_obs.py`, `tests/conftest.py`, `pyproject.toml`, `.planning` phase 6 CONTEXT and UI-SPEC, ROADMAP phase 6, REQUIREMENTS

### Secondary (MEDIUM confidence)
- https://datatracker.ietf.org/doc/rfc8628 - `slow_down`, `access_denied`, `expired_token` and the 5 second increase (the standard, not Twitch's documented behavior)
- https://docs.rs/crate/barbed/latest/source/src/native.rs - a third party Twitch device-flow client reading `error` or `message` and handling the RFC codes
- https://discuss.dev.twitch.com/t/cannot-refresh-token-device-code/62211 - public-client refresh failure report, January 2025, no fix shown
- https://discuss.dev.twitch.com/t/oauth-authorization-flow-refreshing-access-token/62408 - refresh failure is 400 "Invalid refresh token" in practice; community advice to treat any failure as re-authenticate
- https://discuss.dev.twitch.com/t/device-code-flow-documentation-fixes/59136 and https://discuss.dev.twitch.com/t/extending-device-code-authentication-timeout-any-advice/62224 - grant_type correction, redirect behavior, 30 minute limit, double-poll caution (community members, not staff)
- https://discuss.dev.twitch.com/t/what-type-of-client-to-choose/63638 - Public and Confidential labels and the device flow link

### Tertiary (LOW confidence, marked for validation)
- The exact console form (Client Type label, Category list) and the denial and expiry poll strings: not found in any official page; see A1 and A3
- Whether a Public client's refresh is currently reliable (A6)

## Metadata

**Confidence breakdown:**
- Standard stack: HIGH. No new packages; versions read from the project environment.
- Architecture: HIGH for the seams (read the code), MEDIUM for the module split and the ledger, which are design proposals.
- Twitch wire facts: HIGH for EventSub, device request and payload shapes (read from Twitch's markdown this session); MEDIUM for refresh behavior; LOW for denial and expiry strings.
- Pitfalls: HIGH where tied to a cited rule, MEDIUM for the dedupe edge cases (design).

**Research date:** 2026-12-09
**Valid until:** 2026-12-23 for Twitch behavior (the docs and the refresh bug status move), 30 days for the in-repo seams unless phases 7 and 07.1 change `engine.py` or `dashboard.js`.
