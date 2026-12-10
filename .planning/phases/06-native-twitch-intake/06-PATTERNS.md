# Phase 6: Native Twitch intake - Pattern Map

**Mapped:** 2026-12-09
**Files analyzed:** 26 (14 new, 12 modified)
**Analogs found:** 24 / 26 (two have no analog: the EventSub session state machine and the cross-source ledger, though each has a partial one)

All analog paths below are git-tracked (verified with `git ls-files`). Line numbers are from the working tree on branch `gsd/phase-06-native-twitch-intake`.

Planner note: the bash tool in this environment rewrites commands through a hook, so `rtk` is applied automatically. Run tests with the project `.venv` (see RESEARCH.md, Environment Availability), not a bare interpreter.

## File Classification

| New/Modified File | Role | Data Flow | Closest Analog | Match Quality |
|-------------------|------|-----------|----------------|---------------|
| `plinkathon/tokens.py` (new) | store | file-I/O | `plinkathon/config.py` `SettingsStore` + `atomicWriteJson` (lines 625-651) | role-match |
| `plinkathon/twitchauth.py` (new) | service | request-response | `plinkathon/outputs.py` (httpx client, never raises) | role-match |
| `plinkathon/twitchmap.py` (new) | utility (pure) | transform | `plinkathon/events.py` (`normalizeTier`, `EventIntake`) | role-match |
| `plinkathon/eventsub.py` (new) | service | streaming | `plinkathon/obs.py` `session`/`readLoop` | role-match |
| `plinkathon/twitch.py` (new) | service (source) | event-driven | `plinkathon/obs.py` `ObsClient` (status, `runForever`, `reconnect`) | exact |
| `plinkathon/events.py` (mod, `CrossSourceLedger`) | utility | transform | `EventIntake.isDuplicate` + `bombBudget` (same file, lines 108-176) | exact |
| `plinkathon/config.py` (mod, `TwitchSettings`) | config/model | CRUD | `ObsSettings` (lines 565-582) | exact |
| `plinkathon/engine.py` (mod) | service | event-driven | its own OBS wiring (lines 43-84, 122, 146-161) | exact |
| `plinkathon/app.py` (mod, 3 routes) | route | request-response | `postEvents` (line 148) | exact |
| `plinkathon/static/dashboard.js` (mod) | component | request-response | `sectionExtrasAfter("obs")` (lines 762-776) and `setStatus` (173-180) | role-match |
| `plinkathon/static/dashboard.html` (mod, pill) | component | n/a | `#obsPill` (line 17) | exact |
| `plinkathon/static/dashboard.css` (mod) | config (style) | n/a | `.soundStatus`, `.presetNote`, `.extraBox` (lines 165-169, 208, 249) | exact |
| `plinkathon/static/twitchcard.js` (new, optional split) | component | request-response | `plinkathon/static/presets.js` (separate module for one dashboard box) | role-match |
| `tests/faketwitch.py` (new) | test helper | streaming + request-response | `tests/test_obs.py` `fakeObs` + `tests/conftest.py` `Receiver` | exact |
| `tests/test_tokens.py` (new) | test | file-I/O | `tests/test_secrets.py` | role-match |
| `tests/test_twitchauth.py` (new) | test | request-response | `tests/conftest.py` `Receiver` + `httpx.MockTransport` | role-match |
| `tests/test_twitchmap.py` (new) | test | transform | `tests/test_core.py` (pure logic, `FakeClock`) | exact |
| `tests/test_eventsub.py` (new) | test | streaming | `tests/test_obs.py` | exact |
| `tests/test_twitch.py` (new) | test | event-driven | `tests/test_api.py` + `startClient` fixture | role-match |
| `tests/fixtures/twitch/*.json` + README paragraph | fixture | n/a | `tests/fixtures/README.md`, `tests/fixtures/presets/*.json` | exact |
| `tests/checkTwitchCard.py` (new) | test (Playwright) | request-response | `tests/checkPresets.py` + `tests/checkHarness.py` | exact |
| `docs/guide/twitch.md` (new) | docs | n/a | `docs/customizing.md` (tone and heading style) | role-match |
| `docs/decisions.md` (mod) | docs | n/a | decisions 15 and 17 (entry shape) | exact |
| `docs/architecture.md` (mod) | docs | n/a | Modules table (lines 69-100), Data files table (124-130) | exact |
| `docs/handoff.md` (mod) | docs | n/a | "From phase 5" section (line 84) | exact |
| `README.md` (mod, Twitch recipe) | docs | n/a | "Send events in" (lines 51-84) | exact |
| `packaging/smokeTest.ps1` (mod) | test (script) | request-response | `checkPresetFiles` + `checkTokenRule` (lines 408-432) | exact |

## Pattern Assignments

### `plinkathon/twitch.py` (source, event-driven)

**Analog:** `plinkathon/obs.py` (`ObsClient`). Copy the shape: injected settings getter, an `onStatus` callback, a `status` string with a `setStatus` that only fires on change, a `reconnectEvent`, and a `runForever` loop that never raises.

**Header and imports** (obs.py lines 1-19):
```python
# SPDX-License-Identifier: AGPL-3.0-or-later
"""Minimal obs-websocket v5 client ..."""

from __future__ import annotations

import asyncio
...
from typing import Callable

import websockets

from .config import ObsSettings
```

**Status and constructor pattern** (obs.py lines 27-50):
```python
class ObsClient:
    def __init__(self, getSettings: Callable[[], ObsSettings], onStatus: Callable[[str], None] | None = None):
        self.getSettings = getSettings
        self.onStatus = onStatus or (lambda status: None)
        self.status = "disabled"
        ...
        self.reconnectEvent = asyncio.Event()

    def setStatus(self, status: str) -> None:
        if status != self.status:
            self.status = status
            self.onStatus(status)

    def reconnect(self) -> None:
        """Call after OBS settings change."""
        self.reconnectEvent.set()
```
Twitch differences: status vocabulary is the five fixed words (`off`, `connecting`, `connected`, `needsLogin`, `error`), never an error string (OBS puts `f"error: {describeError(err)}"` in the status; do not copy that, RESEARCH Pattern 6). Provide `clientIdChanged(newId)` in place of `reconnect()`.

**Run loop that never raises into the engine** (obs.py lines 52-75):
```python
    async def runForever(self) -> None:
        while True:
            cfg = self.getSettings()
            self.reconnectEvent.clear()
            if not cfg.enabled:
                self.setStatus("disabled")
                await self.reconnectEvent.wait()
                continue
            try:
                await self.session(cfg)
            except asyncio.CancelledError:
                raise
            except Exception as err:
                self.setStatus(f"error: {describeError(err)}")
            finally:
                self.ws = None
                ...
            try:
                await asyncio.wait_for(self.reconnectEvent.wait(), timeout=5)
            except asyncio.TimeoutError:
                pass
```
Replace the fixed 5 s wait with the injectable backoff (1 s to 60 s with jitter, RESEARCH Pattern 2). Keep `except asyncio.CancelledError: raise` first. Use `asyncio.wait_for`, not `asyncio.timeout` (Python floor 3.10).

**Reader plus reconnect wait pattern** (obs.py lines 96-106): `asyncio.create_task(readLoop)`, `asyncio.wait({reader, reconnectWait}, return_when=FIRST_COMPLETED)`, cancel both in `finally`. Reuse for the Twitch session so Disconnect or a Client ID change ends the session promptly.

**Engine call:** `engine.handleEvent(InboundEvent(...))` is synchronous and returns an intake status string (engine.py line 170). The source takes a `handleEvent` callable, never imports `Engine`.

---

### `plinkathon/eventsub.py` (service, streaming)

**Analog:** `plinkathon/obs.py` `session` and `readLoop` (lines 77-116).

**Connect pattern** (obs.py line 80):
```python
        async with websockets.connect(uri, open_timeout=5, max_size=2**22) as ws:
            hello = json.loads(await asyncio.wait_for(ws.recv(), timeout=5))
```
Add `ping_interval=None` (Twitch closes with 4001 on client traffic other than Pong). Only pass `open_timeout`, `ping_interval`, `max_size`; do not pass `proxy` (not in websockets 14). Read the close code from `ws.close_code`.

**Handshake then read loop** (obs.py lines 81-95, 108-116): first message is awaited with `wait_for`, then `async for raw in ws` dispatches by message type. For EventSub the dispatch is on `metadata.message_type` (`session_welcome`, `session_keepalive`, `notification`, `session_reconnect`, `revocation`); wrap each `recv` in `asyncio.wait_for(ws.recv(), keepalive + grace)` as the watchdog. Subscribe (three Helix POSTs) immediately after welcome, with per-call timeouts.

No existing analog for the reconnect hand-off (open the new URL, close the old socket after the new welcome, do not resubscribe) or for the gap record. Use RESEARCH Pattern 2 as the spec.

---

### `plinkathon/twitchauth.py` (service, request-response)

**Analog:** `plinkathon/outputs.py` (httpx client with injected transport, `deliver` never raises) and the engine's `transport` injection (engine.py line 43). Copy: accept an optional `httpx.AsyncBaseTransport` and an endpoints dataclass so tests use `httpx.MockTransport`. Use `data={...}` form bodies (httpx URL-encodes). Map every transport error to a fixed code string, never put `str(err)` in a log or status (device `verification_uri` embeds the user code).

Read `plinkathon/outputs.py` before writing the plan for the exact client construction and timeouts; it was not re-read for this map beyond its size (143 lines).

---

### `plinkathon/tokens.py` (store, file-I/O)

**Analog:** `plinkathon/config.py` `atomicWriteJson` and `SettingsStore`.

**Atomic write** (config.py lines 625-630) reuse directly, optionally adding `flush` plus `os.fsync` for this file only:
```python
def atomicWriteJson(path: Path, data) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(data, indent=2), encoding="utf-8")
    os.replace(tmp, path)
```

**Tolerant load, bad file moved aside** (config.py lines 640-648):
```python
    def load(self) -> Settings:
        if self.path.exists():
            try:
                return Settings.model_validate_json(self.path.read_text(encoding="utf-8"), context={"fromDisk": True})
            except Exception as err:  # bad hand edit: keep a copy, start fresh
                backup = self.path.with_suffix(".broken.json")
                os.replace(self.path, backup)
                print(f"[plinkathon] settings.json was invalid ({err}); moved to {backup.name}")
```
Differences: do not print `err` (it can carry file content); print a fixed line. Back up to `tokens.broken.json`? Safer to delete a corrupt token file outright, since a backup is a second copy of a secret. Planner decides, log as a Tier 2 assumption. `TokenSet` is a dataclass with `field(repr=False)` on both tokens. Path: `engine.root / "tokens.json"` (engine.py line 46 sets `self.root`).

---

### `plinkathon/twitchmap.py` (utility, transform)

**Analog:** `plinkathon/events.py`.

**Model to build** (events.py lines 19-32, build by field name; `populate_by_name` is on):
```python
class InboundEvent(BaseModel):
    type: Literal["sub", "resub", "gift", "custom"] = "sub"
    user: str = Field("anonymous", validation_alias=AliasChoices(...))
    tier: str = "1"
    count: int = Field(1, ge=1, le=10000, ...)
    fromBomb: bool = Field(False, ...)
    message: str | None = None
    source: str = "api"
    id: str | None = Field(None, ...)
    model_config = {"populate_by_name": True}
```
Clamp `total` to 10000 before building. Pass Twitch's tier string straight to the model; `normalizeTier` (events.py lines 71-78) maps "1000"/"2000"/"3000" to "1"/"2"/"3".

**Pure-function style with explicit time** (events.py module docstring, lines 1-6, and `receive(self, event, cfg, now)`): take `now` as an argument, no `time.time()` inside, so `SubMemory` tests use a plain integer clock. `mapNotification` returns `None` for any unknown, null or wrongly typed field and never raises. Namespace ids as `"twitch:" + messageId`.

---

### `plinkathon/events.py` `CrossSourceLedger` (utility, transform)

**Analog:** the same file, `EventIntake` (lines 101-176).

**Dedupe placement** (lines 118-123): the ledger runs after `isDuplicate` and before the `unit` is built and before gift batching and `bombBudget`:
```python
    def receive(self, event: InboundEvent, cfg: EventSettings, now: int) -> tuple[str, list[dict]]:
        """Returns (status, ready units). status is accepted, batched, duplicate, ignored or suppressed."""
        if self.isDuplicate(event.id):
            return "duplicate", []
        if event.type == "resub" and not cfg.resubsCount:
            return "ignored", []
```
**Time-boxed dict keyed by a tuple, pruned in `flushDue`** (lines 144-146 and 173-175):
```python
remaining = (budget["remaining"] if budget and budget["expiresAt"] > now else 0) + event.count
self.bombBudget[key] = {"remaining": remaining, "expiresAt": now + cfg.bombSuppressSeconds * 1000}
...
for key in list(self.bombBudget):
    if self.bombBudget[key]["expiresAt"] <= now:
        del self.bombBudget[key]
```
Copy the `expiresAt` in ms style, the `now: int` ms argument, and pruning inside `flushDue`. Key `(tier, family)` plus lowercased viewer name per RESEARCH Pattern 4. The bombBudget increment at line 145 uses `event.count`; the reduced count must be used there (RESEARCH layer 3 step 4). Existing returns use the status words `duplicate`, `accepted`, `batched`, `ignored`, `suppressed`; the ledger returns `duplicate` for a fully credited event. Constructor signature (`dedupeSize: int = 1000`) gains no required argument.

---

### `plinkathon/config.py` `TwitchSettings` (config, CRUD)

**Analog:** `ObsSettings` (config.py lines 565-582).
```python
class ObsSettings(BaseModel):
    """Optional. Talk to OBS 28 or newer over its built-in WebSocket server (Tools, WebSocket Server Settings)."""

    model_config = {"title": "OBS"}

    enabled: bool = Field(False, title="Connect to OBS")
    ...
    broadcastCustomEvents: bool = Field(
        True,
        title="Broadcast results to other OBS WebSocket apps",
        description="Sends a CustomEvent with realm plinkathon. ...",
    )
```
Copy: docstring becomes the tab intro; `model_config = {"title": "Twitch"}`; booleans with `title` and `description`; field order decides screen order (clientId first, then the two switches, per UI-SPEC). Copy for titles and descriptions comes verbatim from UI-SPEC's copywriting table. Wire into `Settings` after `events` (config.py lines 603-611):
```python
    obs: ObsSettings = Field(default_factory=ObsSettings)
    access: AccessSettings = Field(default_factory=AccessSettings)
```
add `twitch: TwitchSettings = Field(default_factory=TwitchSettings)`. Old `settings.json` files load with defaults (proved by `tests/fixtures/settings-phase3.json`; add a `settings-phase6` style check or reuse the 0.2.0 fixture test).

**clientId validation:** letters and digits, max 64, empty default, using `clearOrRefuse` (lines 53-61):
```python
def clearOrRefuse(value: str, info: ValidationInfo, kind: str, message: str) -> str:
    if info.context and info.context.get("fromDisk"):
        print(f"[plinkathon] settings.json: {info.field_name} {value!r} was cleared ({message})")
        return ""
    raise PydanticCustomError(kind, message)
```
Do not add a `secret` widget to `clientId` (it is public and goes in exports). Window constants (`sameUserWindowSeconds = 600`, `crossSourceWindowSeconds = 60`) are module constants here, not Fields. Update the widget-hints docstring only if a new hint is added (none expected).

---

### `plinkathon/engine.py` (modify)

**Analog:** its own OBS wiring. Quoted seams (current lines):

- constructor (line 43): `def __init__(self, root=None, transport=None, clock=nowMs):` add a keyword such as `twitchEndpoints=None`; do not reuse `transport` (output tests record requests with it). Build next to line 52: `self.obs = ObsClient(lambda: self.settings.obs, self.onObsStatus)` as `self.twitch = TwitchSource(...)`.
- start (line 84): `self.tasks = [asyncio.create_task(self.tickLoop()), asyncio.create_task(self.obs.runForever())]` add `self.twitch.runForever()`. `stop()` cancels and gathers with `return_exceptions=True`.
- status (line 122): `"obs": self.obs.status,` add `"twitch": self.twitch.status` (public word only).
- status callback (lines 146-148):
```python
    def onObsStatus(self, status: str) -> None:
        print(f"[plinkathon] OBS: {status}")
        self.broadcastStatus()
```
copy as `onTwitchStatus`, printing only the fixed word.
- settings change (lines 157-161):
```python
    def updateSettings(self, newSettings: Settings) -> None:
        obsChanged = newSettings.obs != self.settings.obs
        self.store.save(newSettings)
        if obsChanged:
            self.obs.reconnect()
```
add `clientChanged = newSettings.twitch.clientId != self.settings.twitch.clientId` before the save and `self.twitch.clientIdChanged(...)` after. This covers Save, Import and `PUT /api/settings`.

---

### `plinkathon/app.py` (modify, three routes)

**Analog:** `postEvents` (app.py lines 148-154):
```python
@app.post("/api/events", dependencies=[Depends(requireAuth)], tags=["events"])
async def postEvents(payload: InboundEvent | list[InboundEvent], engine: Engine = Depends(getEngine)):
    """Send subs, resubs, gifts or custom events from Streamer.bot, SAMMI, Firebot or scripts."""
    events = payload if isinstance(payload, list) else [payload]
    if len(events) > 500:
        raise HTTPException(413, "Send at most 500 events per request")
    return {"results": [engine.handleEvent(e) for e in events]}
```
Copy: `dependencies=[Depends(requireAuth)]` on `POST /api/sources/twitch/connect`, `POST .../disconnect` and (per CONTEXT, also behind `requireAuth`) `GET .../status`; `engine: Engine = Depends(getEngine)`; `HTTPException(status, detail=...)`. Use fixed-code details so the dashboard's `ApiError(resp.status, body.detail)` carries them: `409 {"code": "notConfigured"}`, `400 clientRejected`, `502 unreachable`. Never return 401 from a Twitch failure (dashboard.js lines 135-138 would open the token dialog). `getEngine` is at line 49. Do not add the Twitch status to `/api/public` beyond `status.twitch`.

---

### `plinkathon/static/dashboard.js` (modify)

**Analog 1, card in a tab:** `sectionExtrasAfter("obs")` (lines 762-776) builds an `.extraBox` with `h3`, hint and a `buttonRow`, using `apiFetch`, `toast`, `el`. The Twitch card goes in `sectionExtrasBefore(section)` (line 731), whose `overlay` branch (lines 732-741) is the exact precedent:
```javascript
function sectionExtrasBefore(section) {
  if (section === "overlay") {
    return el("div", { class: "extraBox", style: "margin:0 0 20px" }, [
      el("h3", { text: "Start from a look" }),
      ...
    ]);
  }
  if (section === "animation") return timelineBox();
  return null;
}
```
Add `if (section === "twitch") return twitchCard();`. Prefer a class (`.twitchCard`, 24px margin) over an inline style (UI-SPEC deferred note).

**Analog 2, status pill** (lines 173-180):
```javascript
function setStatus(status) {
  ui.status = status;
  const obs = status.obs || "disabled";
  const obsPill = $("obsPill");
  obsPill.classList.toggle("good", obs === "connected");
  obsPill.classList.toggle("bad", obs.startsWith("error"));
  obsPill.querySelector(".pillText").textContent = obs === "connected" ? ... : "OBS not reachable";
  obsPill.title = obs;
```
Add the Twitch pill with the table in UI-SPEC (`bad` for `needsLogin` and `error`; missing word means "Twitch off"). Also refetch the card status when `status.twitch` changes.

**Analog 3, API and confirm** (lines 130-142 and 153-164): `apiFetch(path, options)` throws `ApiError(resp.status, body.detail)`; `confirmAction(title, text, okLabel, cancelLabel)` resolves a boolean. Disconnect uses `confirmAction("Disconnect Twitch?", ..., "Disconnect Twitch", "Keep connected")`. Other reusable pieces named in UI-SPEC: `el`, `toast`, `copyText`, `formatClock`.

**Section order** (line 8): `const sectionOrder = ["board", "events", "overlay", ...]` becomes `["board", "events", "twitch", "overlay", "animation", "text", "outputs", "obs", "access"]`. `sectionOrder` also drives dirty dots (line 361-364) and import (line 840), so no other change is needed for the schema fields.

Size warning: dashboard.js is already large (over 840 lines) and the project rule is files under 300 lines. Put the card in a new `plinkathon/static/twitchcard.js`, following how `presets.js`, `resend.js` and `soundfield.js` were split out (architecture.md lines 90-98), and list it in `docs/architecture.md` and the `smokeTest.ps1` served-files check.

---

### `plinkathon/static/dashboard.html` (modify)

**Analog:** line 17:
```html
<span class="pill" id="obsPill"><span class="dot"></span><span class="pillText">OBS off</span></span>
```
Add `id="twitchPill"` with text "Twitch off" right after it, inside the same `.statusRow` live region. Add `<script src="/static/twitchcard.js">` next to the other module scripts if the split is made.

---

### `plinkathon/static/dashboard.css` (modify)

**Analog:** lines 165-169, 208, 249:
```css
.soundStatus, .keyframeStatus { display: flex; gap: 8px; ... }
.soundStatus .statusDot, .keyframeStatus .statusDot { flex: none; width: 8px; height: 8px; margin-top: 4px; border-radius: 50%; background: var(--lilac); }
.statusDot.ok { background: var(--mint); }
.statusDot.problem { background: var(--candy); }
.presetNote { display: grid; gap: 4px; margin-top: 8px; max-width: 75ch; }
.extraBox { margin-top: 22px; padding: 16px; border-radius: 12px; background: var(--plum); display: grid; gap: 12px; }
```
Per UI-SPEC: extend the `.statusDot` base selector list with `.twitchStatus .statusDot` (the modifiers are already global), group `.presetNote, .twitchNotes`, add `.twitchCard`, `.twitchCode`, `.twitchGap` and the `#panel-twitch` font-size overrides. Spacing from the 4/8/16/24 scale only. Note `.statusDot` base uses `margin-top: 4px` here while UI-SPEC says 8px for a 24px line; follow UI-SPEC for the new selector.

---

### Tests

**`tests/faketwitch.py`, analog `tests/test_obs.py` `fakeObs` (lines 20-38)**:
```python
async def fakeObs(received, password="hunter2"):
    async def handler(ws):
        await ws.send(json.dumps({"op": 0, "d": {...}}))
        identify = json.loads(await ws.recv())
        if ...:
            await ws.close(4009, "Authentication failed")
            return
        ...
        async for raw in ws:
            ...
    return await websockets.serve(handler, "127.0.0.1", 0)
```
and port discovery (line 45): `port = server.sockets[0].getsockname()[1]`. Fake EventSub server: send `session_welcome`, answer nothing, send notifications, close with 4001 if it receives any text frame (proves the client sends no traffic), support `session_reconnect`. Fake token and Helix endpoint use `httpx.MockTransport(handler)` with a recording handler like `Receiver` (conftest.py lines 34-46), including a `raises` switch for transport failures. The fake must emit the real refresh failure shape `{"status": 400, "message": "Invalid refresh token"}`.

**`tests/test_eventsub.py` and `tests/test_twitch.py` scenario shape**, analog `testObsHandshakeAndSetText` (test_obs.py lines 41-61): `asyncio.run(scenario())`, start the runner task, poll up to 50 times with `asyncio.sleep(0.05)` for a condition, assert, `runner.cancel()`, `server.close()`. Twitch tests inject a timings dataclass so waits are milliseconds, and a status-wait helper replaces the repeated `for _ in range(50)` loop.

**API-level tests (`test_twitch.py`, route tests):** use the `client` fixture and `startClient` factory (conftest.py lines 54-74), which builds `Engine(tmp_path, transport=transport)`. Extend the factory (or add a `twitchClient` fixture) to pass the fake Twitch endpoints into the engine. Note the fixture comment: never request `client` and `localClient` in one test.

**`tests/test_twitchmap.py`:** analog `tests/test_core.py` (pure logic, `FakeClock` from conftest.py lines 26-31 with `now = 1_000_000`). Cover the nine Pitfall 5 cases and the SubMemory decision table, in both pair orders.

**Token-leak sweep:** analog `tests/test_secrets.py` (sentinel strings, `exportOf(client, draft)` helper, `assertNoProbeSecrets(text)` at lines 54-62). Use sentinel access, refresh and device codes, drive login, refresh, drop, gap and disconnect, then assert none appears in `/api/settings`, `/api/settings/export`, `/api/settings/defaults`, `/api/results`, `/api/public`, `/ws` hello and status frames, captured stdout and stderr, `results.jsonl`, or any `repr()`.

**`tests/fixtures/twitch/*.json`:** analog `tests/fixtures/presets/*.json` plus `tests/fixtures/README.md`. Add a README paragraph that says which payloads are copied from Twitch documentation and which were captured (CONTEXT testing decision).

**`tests/checkTwitchCard.py`, analog `tests/checkPresets.py`**: not a pytest file, own server on a scratch data folder and free port, imports from `checkHarness`:
```python
from checkHarness import call, finish, freePort, launchBrowser, portIsClosed, report, startServer, stopServer
```
Header docstring style (lines 1-17): how to run, what it checks, what it never does (here: never contacts Twitch, stubs the status endpoint). Screenshots at 1280px and 560px per UI-SPEC.

---

### `packaging/smokeTest.ps1` (modify)

**Analog:** `checkPresetFiles` (lines 408-425) and `checkTokenRule` (427-432), called from `checkFirstStart` (lines 456-462).
```powershell
function checkPresetFiles {
  param([string]$base)
  foreach ($file in @("presets.js", "resend.js")) {
    check "/static/$file is served" ((getStatus "$base/static/$file") -eq 200) "not 200"
  }
  $schema = (getText "$base/api/settings/schema") | ConvertFrom-Json
  ...
```
Add `checkTwitchFiles`: serve check for `twitchcard.js` (if split), schema has a `TwitchSettings` def with `clientId`, and the seeded-token check from RESEARCH Pattern 6. The seeded-token check needs the file written before the exe starts, so it needs its own start (the existing `checkFirstStart` starts the exe once; `checkEnvironmentOverride`, lines 492-502, is the precedent for an extra start with its own data folder). Steps: write `tokens.json` containing a sentinel and a `clientId` that differs from the empty setting into a fresh scratch data folder, `startAndWait`, `GET /api/sources/twitch/status` (needs the token only from non-local hosts; local calls are trusted), expect `off`, expect the file deleted, expect the sentinel in no API answer. Keep PowerShell 5.1 compatible (no `??`, no `?:`). Add `tokens.json` to `$badFiles` (line 206) so the zip must not contain one. Use `check "name" ($bool) "detail"` (lines 24-29) for every assertion.

---

### Docs

- `docs/decisions.md`: entry shape is a bold numbered title with version, date and `(provisional)` where it applies, then one dense paragraph (decisions 15 and 17, lines 33 and 37). Add decisions for: tokens in `tokens.json` outside Settings (departs from the `docs/handoff.md` line "token stored in settings as a secret"; state reversibility cost), bring your own Twitch app and Client ID, the three-layer dedupe and its known limits (a switch days later counts as a sub; anonymous gifts double count with a bot; localized names may not match), and the 600 s and 60 s window constants as Tier 2 assumptions.
- `docs/architecture.md`: add rows to the Modules table (lines 69-100, format `| \`plinkathon/x.py\` | Responsibility |`) for `tokens.py`, `twitchauth.py`, `twitchmap.py`, `eventsub.py`, `twitch.py` and `static/twitchcard.js`; add `tokens.json` to the Data files table (lines 124-130: `| File | Written | Notes |`, noting atomic write, never exported, deleted on Disconnect); add `twitch` to the `status` row of the `/ws` table (line 116) as the one coarse public word; add a short "Twitch intake" section beside "Flow of one sub".
- `docs/handoff.md`: refresh status, and add under Backlog a "From phase 6" block mirroring "From phase 5" (line 84) with the owner UAT items: register a Public app and supply the Client ID, one live login, and leave the connection past 4 hours to see whether the Public client refresh works (RESEARCH Pattern 5 known risk). Update the Not verified section (line 48).
- `docs/guide/twitch.md` (new, new `docs/guide/` folder): step-by-step registration (console URL, name, redirect `http://localhost:3000`, category, Client Type Public, where to copy the Client ID), the expected "can't reach this page" tab at `localhost:3000` after Cancel on Twitch, and that Plinkathon asks only for `channel:read:subscriptions`. Tone and heading style from `docs/customizing.md`. No em dashes.
- `README.md`: add a Twitch subsection under "Send events in" (line 51, before or after "Streamer.bot" at line 53) with the Prime tier 1 note and the primeMultiplier statement, which must match UI-SPEC note 1 word for word in meaning; mention the cross-source dedupe and that tokens stay on this PC. Add a feature bullet near line 16.

## Shared Patterns

### Sources never raise into the engine
**Source:** `plinkathon/obs.py` lines 60-71 (`except asyncio.CancelledError: raise` then `except Exception` sets a status) and CLAUDE.md invariant 6.
**Apply to:** `twitch.py`, `eventsub.py`, `twitchauth.py`. Report through the five status words, never an exception, never an error string.

### Endpoints
**Source:** `plinkathon/app.py` line 148 (`dependencies=[Depends(requireAuth)]`), `plinkathon/security.py` line 77 (`requireAuth`).
**Apply to:** all three new routes (invariant 5). Fixed error codes in `detail`; never a 401 for a Twitch failure.

### Secrets stay out of every channel
**Source:** `plinkathon/redact.py` (the schema hint defines a secret) and `tests/test_secrets.py`.
**Apply to:** `tokens.py`, `twitch.py`, `engine.py`. Tokens never enter `Settings`, so `redact.py` needs no change. The Client ID is public and must not get the `secret` widget. Log only fixed words.

### Atomic JSON write
**Source:** `plinkathon/config.py` lines 625-630.
**Apply to:** `tokens.py` (write the rotated refresh token before using the new access token).

### Injected seams for tests
**Source:** `Engine.__init__(root, transport, clock)` (engine.py line 43) and `tests/conftest.py` `startClient`.
**Apply to:** the engine takes `twitchEndpoints` and a timings dataclass; tests never sleep for real seconds.

### Schema-first settings
**Source:** `plinkathon/config.py` docstring (lines 2-6) and `ObsSettings`.
**Apply to:** `TwitchSettings` only. The one hand-built UI part is the connection card.

### Conventions
camelCase everywhere (functions, variables, JSON keys, Pydantic fields), single lowercase word module names (`tokens`, `twitchauth`, `twitchmap`, `eventsub`, `twitch`), `# SPDX-License-Identifier: AGPL-3.0-or-later` on line 1 of every file (HTML and Markdown docs follow the existing files), no em dashes or horizontal rules anywhere including docs and UI copy, files under 300 lines.

## No Analog Found

| File | Role | Data Flow | Reason |
|------|------|-----------|--------|
| EventSub session state machine inside `eventsub.py` (welcome, subscribe within 10 s, keepalive watchdog, `session_reconnect` hand-off, gap record) | service | streaming | `obs.py` is request/response over one socket with a fixed 5 s retry. Use `obs.py` for structure and RESEARCH Pattern 2 for behavior |
| `CrossSourceLedger` credit matching (partial credit, one-to-one, other-source only) | utility | transform | `bombBudget` is the nearest idea (time-boxed counter per `(user, tier)`) but matches same-source follow-ups, not cross-source duplicates. Use RESEARCH Pattern 4 |
| Device-code poll loop (`authorization_pending`, `slow_down`, terminal errors) | service | request-response | Nothing polls today. Use RESEARCH Pattern 1 |

## Metadata

**Analog search scope:** `plinkathon/*.py`, `plinkathon/static/dashboard.*`, `tests/`, `docs/`, `packaging/`, `README.md`
**Files read:** obs.py, test_obs.py, events.py, conftest.py, test_secrets.py (first 70 lines), redact.py, smokeTest.ps1, app.py (lines 20-200), config.py (lines 1-70, 565-651), engine.py (lines 35-175), dashboard.js (lines 128-187, 725-795), checkPresets.py (first 50 lines), decisions.md, architecture.md (lines 67-132); grep on dashboard.css, dashboard.html, README.md headings
**Not read in full (read before planning if the plan touches them):** `plinkathon/outputs.py`, `tests/test_api.py`, `tests/test_core.py`, `tests/checkHarness.py`, `plinkathon/static/presets.js`
**Pattern extraction date:** 2026-12-09
