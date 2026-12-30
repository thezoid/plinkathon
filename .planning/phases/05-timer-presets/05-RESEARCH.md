# Phase 5: Timer presets - Research

**Researched:** 2026-12-09
**Domain:** templated HTTP outputs (FastAPI, httpx, Pydantic v2 schema hints, plain JS dashboard) and three third-party timer APIs
**Confidence:** HIGH for the request shapes and the code seams, MEDIUM for runtime behavior of the three products (nothing replayed live)

<user_constraints>
## User Constraints (from CONTEXT.md)

### Locked Decisions

Copied from `05-CONTEXT.md` `## Implementation Decisions`. Items there marked "Provisional, owner to confirm" are planned as written.

#### Where presets live and how the dashboard gets them
- Presets stay templates, not integrations: each preset is a ready-filled `OutputTarget` (method, URL, headers, body, flags). No vendor-specific code in `outputs.py` or the engine. Source: docs/decisions.md 6
- Move the output presets out of `dashboard.js` (`outputPresets`, line 23) into a new `plinkathon/presets.py`, and hand them to the dashboard through the existing schema: the `targets` field's `objectList` widget hint gains `presets=...` in `config.py`, and the dashboard's "Add output" select reads `prop.presets`. The existing Streamer.bot, webhook, GET link and blank presets move unchanged. One source of truth that Python contract tests can import, no new route and no JSON file without an SPDX header. Source: docs/decisions.md 7 (schema is the single source), CLAUDE.md (settings defined once). Provisional, owner to confirm. **Reversibility:** costly: the schema shape is read by the dashboard and by anyone scripting `/api/settings/schema`
- `GET /api/settings/schema` is already unauthenticated; presets carry only loopback URLs, the public Stagetimer host and placeholder text, never a secret, so nothing new is exposed. Source: CLAUDE.md invariant 4 spirit, app.py `getSchema`
- Each preset carries display-only check info that is never saved into `settings.json`: product, version checked, date checked, how it was checked (`replayed on this PC` or `documentation only` or `documentation and source`), the source URL, and one or two lines of setup help. The dashboard shows it under the preset select when a preset is chosen and repeats it in the toast after "Add output". Source: ROADMAP phase 5 criterion 3. Layout and copy Provisional, owner to confirm

#### Subathon Manager preset (TMR-01)
- Request, locked by ROADMAP criterion 1 and research SUMMARY corrections: `POST http://127.0.0.1:14040/api/data/control`, `Content-Type: application/json`, body `{"type":"ExternalSub","amount":1,"seconds":{resultSeconds},"points":{count},"user":"{user}","id":"{dropGuid}"}`, `sign` off, `fireOn` land. `seconds` is unquoted so it renders as a JSON number. Source: research SUMMARY.md (v2.0.5: amount 1, numeric seconds, fresh id per result, default REST port 14040, loopback only, no auth)
- `points` is `{count}` (one point per sub in the ball), Provisional, owner to confirm; alternatives are a fixed 1 or 0. Research only records that seconds 0 with points 0 falls back to the seeded default
- `user` is the viewer (`{user}`), Provisional, owner to confirm; the documented example uses a service name (`"MyService"`), so the alternative is the fixed text `Plinkathon`
- Multipliers the streamer turns on inside Subathon Manager still apply to `ExternalSub`; the preset note says so. The exact-seconds `Command` with `AddTime` path is not used because it ignores `id`, so a retry or resend can double-add. Source: research SUMMARY.md, ROADMAP criterion 1 (names amount, seconds and id, which is the `ExternalSub` shape)
- New template variable `dropGuid`: a UUID derived from `dropId` with `uuid.uuid5` and a fixed namespace, so every result gets its own id, a resend of the same result carries the same id, and each dashboard test send (which already gets a random `dropId`) gets a fresh one, avoiding the "fixed test id works once" trap. Listed in `templateVariables` as "Unique id for this ball, as a GUID". Source: research SUMMARY.md ("use a new GUID per result"). Provisional, owner to confirm on the name. **Reversibility:** costly: streamers write template variables into their own outputs and exports
- A result of 0 seconds must not reach Subathon Manager, which turns seconds 0 into its 60 second default. New `OutputTarget.skipZero` (bool, default off, title "Skip results of 0 seconds"): when on, a 0 second result is not sent and gets a delivery record marked skipped (shown as a "skipped" badge, never as a failure, and never offered for resend). The three timer presets turn it on; existing outputs keep today's behavior. Results are never negative (`applySlot` clamps at 0), so only zero needs handling. Source: research SUMMARY.md, `plinko.py` `applySlot`, CLAUDE.md invariant 6 (outputs always return a record). Provisional, owner to confirm. **Reversibility:** costly: persisted field in `settings.json` and exports
- Checked against: Subathon Manager v2.0.5 documentation and source, as recorded in research; not replayed on this PC (it is not installed, and an autonomous run does not install third-party apps). The executor re-reads the documentation page before writing the preset and records the date it was read. Live replay is owner UAT. Source: ROADMAP criterion 3, PROJECT.md (live checks may not be possible on this PC; say what ran live)

#### Mix It Up preset (TMR-02)
- Request: `POST http://localhost:8911/api/v2/commands/PASTE_COMMAND_ID`, `Content-Type: application/json`, body `{"Platform":"Twitch","Arguments":"{resultSeconds} {user}","IgnoreRequirements":false}`, `sign` off, `fireOn` land. The streamer's own Mix It Up command reads the first argument as seconds and adds them to whatever timer Mix It Up drives. Source: research FEATURES.md (Mix It Up developer API, Services, Developer API, Connect; no auth documented)
- `Platform` is the fixed text `Twitch`, Provisional, owner to confirm; alternative is a value from the event source once Phase 6 and 7 add native Twitch and Kick
- Arguments order `{resultSeconds} {user}` (seconds first, so a command that reads only `$arg1text` still works), Provisional, owner to confirm; alternative is named `SpecialIdentifiers`, not used because research did not read the full desktop API reference
- The command id stays a visible placeholder in the URL. A send with the placeholder fails with Mix It Up's own error and shows as a failed badge; the preset note says where to copy the id. Source: existing `deliver` error handling
- Checked against: Mix It Up developer API documentation only; the version is recorded if the docs state one, otherwise the note says "version not stated in the docs" with the date read. The executor re-reads https://mixitup.bot/docs/reference/developer-api and the desktop API reference before writing the preset; where they differ from research, the docs win. Source: ROADMAP criterion 3

#### Stagetimer preset (TMR-03)
- Request: `GET https://api.stagetimer.io/v1/add_time?room_id=PASTE_ROOM_ID&amount={resultSeconds}s`, header `Authorization: Bearer PASTE_API_KEY`, `sign` off, `fireOn` land. The header value is already stripped from exports (decision 15). Nothing about the viewer is sent: no name, no payload, only the room and the seconds. Source: research FEATURES.md (Stagetimer API: `add_time`, `amount` with unit, bearer key, acts on the selected timer)
- Stagetimer is a cloud service and its API needs a paid license, so it is an open owner question (see below). The plan ships it in the narrowest form: added only when the streamer picks it, never a default, HTTPS only, sends only room id and seconds, and the note states that it sends to Stagetimer's servers and needs a paid Stagetimer plan
- Checked against: Stagetimer API documentation only, with the date read; no live replay, because that needs a paid license. Source: ROADMAP criterion 3, CLAUDE.md (anything that costs money is the owner's call)

#### Resend warning and retries (TMR-04)
- New `OutputTarget.resendSafe` (bool, default off, title "Safe to resend", description "Turn on only if this target ignores a result it already has, so a resend can't add the time twice."). Default off means every target is treated as one where a resend could add time twice, which is the cautious reading for Streamer.bot, webhooks and GET links whose receivers Plinkathon cannot see. Source: research PITFALLS.md pitfall 12, ROADMAP criterion 4. Provisional, owner to confirm. **Reversibility:** costly: persisted field in `settings.json` and exports
- All three timer presets ship with `resendSafe` off. Subathon Manager probably ignores a repeated `id` (research: the fixed test id "works once"), but that was never replayed, so it stays off until a live check confirms it; then the preset flips it and the note says so. Provisional, owner to confirm
- The dashboard asks before resending: "Resend failed" looks up the targets that would be resent; if any has `resendSafe` off, it opens the existing `confirmAction` dialog naming them, for example title "Resend to Subathon Manager?", text "Subathon Manager may have added this time already, even though Plinkathon didn't get an answer. Resending could add it twice. Check your timer first.", button "Resend". Cancel sends nothing. Copy Provisional, owner to confirm; follows CLAUDE.md UI copy rules (sentence case, says what happened and what to do)
- The warning is per target, not per failure reason: a refused connection could never have added time, but telling reasons apart is a refinement with its own wording; the per-target rule is the one criterion 4 names. Provisional, owner to confirm
- The API stays as it is: `POST /api/results/{dropId}/resend` keeps its shape and needs no confirm flag. The dashboard already has the settings draft, so it can decide alone. A bot calling the API is making a deliberate choice; the README says the API resends without asking. Source: no new contract needed (narrowest option). **Reversibility:** costly if changed later: adding a required flag would break callers
- Automatic retries: for a target with `resendSafe` off, `deliver` does not retry after a timeout, because the target may have applied the first request. Refused connections, 429 and 5xx answers retry as today. This changes today's behavior for existing outputs (a slow Streamer.bot was retried up to twice and could add time three times). Source: research PITFALLS.md pitfall 12 ("a retried or resent delivery adds the time twice"). Provisional, owner to confirm

#### Verification scope
- Contract tests in a new `tests/test_presets.py`: for each timer preset, `buildRequest` with fixed sample values must equal a recorded request in `tests/fixtures/presets/` (method, URL, headers that matter, body bytes parsed as JSON), written from the documented shape and naming its source and date. Also: `seconds` is a JSON number, `dropGuid` is a valid UUID, stable for one `dropId` and different across two; a 0 second result with `skipZero` is skipped and recorded, not sent; a timeout with `resendSafe` off is not retried; the schema carries every preset with its check info. Source: ROADMAP criteria 1 and 2, research PITFALLS.md pitfall 12 (contract tests against recorded fixtures, not the live service)
- Delivery tests through `httpx.MockTransport` (`Receiver` in `tests/conftest.py`) for skip and retry behavior, in `tests/test_api.py` style
- Browser check `tests/checkPresets.py` (headless Chromium, Playwright): choosing a timer preset shows its check note, "Add output" fills the card, "Resend failed" on a `resendSafe` off target opens the dialog and Cancel sends nothing, Resend sends; with `resendSafe` on there is no dialog. Screenshot `/dashboard` per CLAUDE.md
- No live replay in this run. The README and the dashboard note say, per preset, "checked against its documentation" with the date; live replay of Subathon Manager and Mix It Up goes to owner UAT, Stagetimer stays documentation only unless the owner buys a plan

#### Open owner questions (planned around, not decided)
- 1. Stagetimer is a cloud vendor whose API needs a paid plan, and results would cross from this PC to its servers. Planned narrowest: the preset exists but is opt-in only, sends only room id and seconds over HTTPS, keeps the key in a header that exports strip, and is never replayed live. One edit removes it: delete the `stagetimer` entry in `plinkathon/presets.py`, its fixture and test case, and its README section (TMR-03 would then move to v2)
- 2. Subathon Manager is AGPL-3.0-only. Research and STATE.md list a licensing check as the owner's call. Planned: Plinkathon only sends HTTP requests to it, bundles none of its code or assets, and the README names it with a link. If the owner wants it gone, delete the `subathonManager` entry in `plinkathon/presets.py` and its README section
- 3. Changing automatic retries after a timeout touches existing outputs, not only the new presets. Planned: the change applies to every target with `resendSafe` off. The narrower option is to leave `deliver` alone and set `retries: 0` on the three timer presets only; that is one condition in `deliver` to delete and one field per preset

#### Decided autonomously
- [Presets] Q: "Module name for presets?" Selected: "plinkathon/presets.py, a plain list of dicts with a key, label, target and check info": module layout, imported in one place
- [Presets] Q: "Order in the Add output select?" Selected: "Streamer.bot, Subathon Manager, Mix It Up, Stagetimer, webhook, GET link, blank": a list order
- [Presets] Q: "Default output name for each preset?" Selected: "the product name, made unique by the existing uniqueNames validator": the streamer can rename
- [Presets] Q: "Placeholder text for values only the streamer knows?" Selected: "PASTE_COMMAND_ID, PASTE_ROOM_ID, PASTE_API_KEY, in capitals so they stand out": preset text only
- [dropGuid] Q: "Which UUID namespace?" Selected: "a fixed uuid5 namespace constant in templates.py": internal constant, but changing it changes ids, so it is set once and noted in a comment
- [Tests] Q: "Where do fixtures live?" Selected: "tests/fixtures/presets/<key>.json, one per timer preset, with a source and checkedOn field beside the request": test layout only
- [Docs] Q: "Which docs change?" Selected: "README (a Timer presets section with one recipe per preset and its check record, plus the resend warning), docs/architecture.md (presets in the schema, skipZero, resendSafe, dropGuid), a docs/decisions.md entry for presets and resend safety, docs/handoff.md status": docs only

### Implementer's discretion
- Exact wording of preset help lines and the check note layout, within the CLAUDE.md copy rules
- How the skipped delivery record looks (fields beyond `ok`, `skipped` and `error`), as long as `deliver` still never raises and the dashboard never offers a resend for it
- Whether the check note is a small paragraph under the select or a details element
- Internal function names and file split, within the 300-line file and 30-line function limits (`config.py` is already over 300 lines, so new code goes in `presets.py`)

### Deferred Ideas (OUT OF SCOPE)
- An importable Streamer.bot action and a verified DoAction preset (Phase 2 owns the live check)
- Chat-command timers through Mix It Up's chat endpoint, once tested
- A per-failure-reason resend warning (no warning after a refused connection)
- A confirm flag on the resend API for scripted callers
- More timer presets when a timer publishes an add-time API (research SUMMARY.md, v1.x)
- Setting Mix It Up's `Platform` from the event source after Phases 6 and 7

The UI contract in `05-UI-SPEC.md` (approved 2026-12-09) is also binding for the dashboard work: option labels, check sentence formats, the "Resend result" and "Don't resend" dialog, `confirmAction(title, text, okLabel, cancelLabel = "Cancel")`, the `#confirmText` rule and the copy table. Where this research corrects a fact behind a UI-SPEC line, it says so below and the copy change is listed as an owner question.
</user_constraints>

<phase_requirements>
## Phase Requirements

| ID | Description | Research Support |
|----|-------------|------------------|
| TMR-01 | Streamer can add a Subathon Manager output from a preset that applies the exact seconds | Subathon Manager v2.0.5 source read at the tag: `seconds` must be a JSON number, `amount` multiplies seconds, `id` must parse as a GUID and repeats of a processed `(Id, Source)` are ignored, REST binds `127.0.0.1` on port `14040` (Findings 1 to 4). Contract fixture and test shape in Code Examples |
| TMR-02 | Streamer can add a Mix It Up output from a preset | Mix It Up Developer API v2.0.0 page read: `POST /commands/{commandId}` with `RunCommandParameters`, ids from `GET /commands`, `$arg1text` and `$arg2text` (Finding 5) |
| TMR-03 | Streamer can add a Stagetimer output from a preset | Stagetimer API v1 page read: `GET /v1/add_time`, `room_id`, `amount` like `30s`, bearer key, any paid license, 100 requests per minute (Finding 6) |
| TMR-04 | Streamer is warned before resending to a target where a resend could add the time twice | Idempotency table (Finding 7), the `resendSafe` flag, timeout classification in `deliver` (Pattern 3), dashboard resend set from `ui.saved` (Pattern 5) |
</phase_requirements>

## Summary

All three products publish an add-time API, so all three presets ship. Every request shape in CONTEXT matches each product's own documentation as read on 2026-12-09, and Subathon Manager's behavior was also read in its v2.0.5 source. Nothing was replayed: none of the three products is installed on this PC (no matching process, nothing in Program Files), so every check record says "documentation only" or "documentation and source", never "replayed on this PC".

The Subathon Manager source settles criterion 1 and adds one correction. `seconds` is read only when it is a JSON number (`elemSeconds.ValueKind == JsonValueKind.Number`), so a quoted `"90"` is dropped without an error. `amount` multiplies the seconds (`GetAmountMultiplier() * SecondsValue * ... MultiplierSeconds`), so it must be 1. `id` is used only if `Guid.TryParse` accepts it. A repeated `(Id, Source)` that was already processed is ignored. The correction: the 60 second DEFAULT fallback fires only when **both** seconds and points are 0. With `points` set to `{count}` (always 1 or more), a 0 second ball would add 0 seconds plus the points, not a minute. `skipZero` stays a sound guard (a streamer can edit points to 0), but UI-SPEC help line 2 states the reason wrongly and needs new copy (Owner question 4).

The Plinkathon side needs no new dependency and no vendor code. Pydantic 2.14.4 emits a `presets` list inside `json_schema_extra` unchanged (probed this session), so `config.py` can import a plain-dict `presets.py` and the dashboard reads `prop.presets`. `buildRequest` already renders each preset exactly as the docs ask (probed: `"seconds": 90` as an int, `amount=90s`, bearer header, `"Arguments": "90 Ann \"the\" Bear"`). Older `settings.json` files load unchanged because no model sets `extra="forbid"` and both new fields default to off. The existing parametrized `testOldSettingsKeepValuesAndTakeNewDefaults` already checks that the file bytes stay the same.

**Primary recommendation:** Put the skip rule and the timeout rule inside `OutputDispatcher.deliver`, the one function every send path (dispatch, resend, Send test) goes through. Return a skipped record with `ok: True, skipped: True`, so every existing "not ok" check (resend, failing pill, failure toast) leaves it alone without edits. Write one recorded fixture per timer preset and assert it twice: once through `buildRequest` and once through `Receiver` with `httpx.MockTransport`.

## Architectural Responsibility Map

| Capability | Primary Tier | Secondary Tier | Rationale |
|------------|-------------|----------------|-----------|
| Preset definitions and check info | API / Backend (`plinkathon/presets.py`, read by `config.py`) | Browser (renders `prop.presets`) | Decision 7: the schema is the single source. Contract tests import the same list |
| Rendering a preset into a request | API / Backend (`outputs.buildRequest`, `templates.render`) | none | Pure function, already escapes by context. No vendor code (decision 6) |
| `dropGuid` value | API / Backend (`templates.templateValues`) | none | Derived from the server's `dropId`. The browser never makes ids (invariant 1 spirit) |
| Skip a 0 second result | API / Backend (`outputs.deliver`) | Database / Storage (`results.jsonl` record) | One place for dispatch, resend and Send test. The record has to survive a restart (`loadLog`) |
| No retry after a timeout | API / Backend (`outputs.deliver`) | none | The retry loop lives there |
| Resend warning | Browser (`dashboard.js` `resend`) | API (unchanged `POST /api/results/{dropId}/resend`) | CONTEXT: the API keeps its shape. The dashboard decides from `ui.saved` |
| Skipped and failed badges | Browser (`renderResults`) | API (`/api/results`, `/ws` `delivery` message) | `/ws` carries only a `skipped` boolean (invariant 4) |
| Old settings compatibility | Database / Storage (`SettingsStore.load`) | none | Pydantic defaults. No migration code |

## Findings from each product's documentation

Each fetched on 2026-12-09 with WebFetch. Quotes are from the fetched pages or files.

### Finding 1: Subathon Manager v2.0.5, request shape (TMR-01)

Sources:
- Docs page "Development - Subathon Manager", https://subathonmanager-docs.pages.dev/latest/Development/ (no version on the page, footer "© 2025-2026 WolfwithSword")
- Release list, https://github.com/WolfwithSword/SubathonManager/releases: "v2.0.5", marked Latest, dated "29 Oct" (the year is not shown; the footer suggests 2026) [CITED]
- Source at tag `v2.0.5` through `raw.githubusercontent.com/WolfwithSword/SubathonManager/v2.0.5/...` [VERIFIED: source files read this session]

What the docs say [CITED: subathonmanager-docs.pages.dev/latest/Development/]:
- `POST /api/data/control`: "Commands, ExternalDonation, ExternalSub"
- ExternalSub fields: `type` ("ExternalSub"), optional `amount` (defaults to 1), optional `value`, `seconds`, `points`, optional `user`, optional `id`. "Supplied values are affected by active multipliers." `id`: "Persist a unique ID from your service." Duplicate handling is not stated
- The only host and port on the page is "`ws://localhost:14040/ws`". No REST base URL and no authentication are described
- The `Command` type is documented only with `RunAction`. **AddTime and SubtractTime are not on the docs page**, which supports CONTEXT's choice of `ExternalSub`

What the v2.0.5 source adds:
- `SubathonManager.Server/WebServer.cs`: `Port = int.Parse(_config.Get("Server", "Port", "14040")!);` and `builder.WebHost.UseUrls($"http://127.0.0.1:{Port}");`. No token check, no CORS or Origin handling. So the preset URL `http://127.0.0.1:14040/api/data/control` is the default, and a streamer who changed the port edits the URL
- `SubathonManager.Server/WebServer.Api.cs`: routes `("POST", "/api/data/control")` and `("PUT", "/api/data/control")`. The body is parsed as JSON whatever the Content-Type. Success writes `200, "OK"`. Bad JSON, an empty body or an unknown `type` gets 400 `"Invalid control data"`, and a failed process gets 400 `"Invalid API Request"`. Plinkathon's `deliver` already treats 4xx as final (no retry), which is right here
- `SubathonManager.Integration/ExternalEventService.cs` `ProcessExternalSub`:
  - `if (elemSeconds.ValueKind == JsonValueKind.Number) subathonEvent.SecondsValue = elemSeconds.GetDouble();`: a quoted number is silently ignored, so `{resultSeconds}` must stay unquoted
  - `subathonEvent.Amount = elemAmount.ValueKind == JsonValueKind.Number ? elemAmount.GetInt16() : 1;`
  - `if (elemPoints.ValueKind == JsonValueKind.Number) subathonEvent.PointsValue = elemPoints.GetInt16();`: points are a 16-bit integer
  - `if (elemId.ValueKind == JsonValueKind.String && Guid.TryParse(elemId.GetString()!, out Guid id))` then `subathonEvent.Id = id;`. A non-GUID id is ignored and the model default `Guid.NewGuid()` is used, so Plinkathon's 12-hex `dropId` would not work as the id. That is why `dropGuid` is needed
  - A blank `user` becomes `"EXTERNAL"`
- `SubathonManager.Core/Models/SubathonEvent.cs`: `public int Amount { get; set; } = 1;`, `public double? SecondsValue { get; set; } = 0;`, `public int? PointsValue { get; set; } = 0;`, and `GetFinalSecondsValueRaw` returns `GetAmountMultiplier() * SecondsValue * (Source == SubathonEventSource.Command ? 1 : MultiplierSeconds) ?? 0;`. **Amount multiplies seconds**, so `amount` 1 is required for exact seconds, and the streamer's multiplier applies on top
- `SubathonManager.Services/EventService.cs`:
  - Duplicate check: `SingleOrDefaultAsync(s => s.Id == ev.Id` ... `&& s.Source == ev.Source);` then `if (dupeCheck is { ProcessedToSubathon: true }) return (false, true);`. **A repeat of an id that was already processed adds nothing.** A matching event that was not processed is updated and processed
  - DEFAULT fallback gate: `ev is { EventType: SubathonEventType.ExternalSub, SecondsValue: 0, PointsValue: 0 }`, then `v.EventType == ev.EventType && v.Meta == "DEFAULT"`. **The fallback needs both seconds 0 and points 0** (see Finding 2)

Check record for the preset: product "Subathon Manager", version "v2.0.5", how "documentation and source", source URL `https://subathonmanager-docs.pages.dev/latest/Development/`, checked on the date the executor re-reads it (this research: 2026-12-09).

### Finding 2: Correction to the zero-seconds rationale (affects UI-SPEC copy)

CONTEXT and UI-SPEC say Subathon Manager "turns seconds 0 into its 60 second default". The v2.0.5 source shows the DEFAULT row is used only when seconds **and** points are both 0 [VERIFIED: SubathonManager.Services/EventService.cs at v2.0.5, the `SecondsValue: 0, PointsValue: 0` gate quoted above]. With the locked `"points":{count}`, `count` is at least 1 (`count: int = Field(1, ge=1, le=10000, ...)`, `plinkathon/events.py:25`), so a 0 second result reaching Subathon Manager adds 0 seconds and `count` points, not 60 seconds.

What this means for the plan:
- `skipZero` stays as CONTEXT decided. It is still the safe guard: a streamer who changes `points` to `0` (CONTEXT lists 0 as an alternative) would hit the 60 second fallback on every 0x ball. It is also harmless for Mix It Up and Stagetimer, where 0 seconds is a wasted request
- The cost of `skipZero` on Subathon Manager: a ball on a 0x slot no longer counts its sub points there. Owner question 4 asks whether to keep it on
- UI-SPEC "Subathon Manager help, line 2" ("Results of 0 seconds are skipped, because Subathon Manager would add its 60 second default instead.") is wrong as worded. Recommended accurate copy: "Results of 0 seconds are skipped. Subathon Manager adds its default time to an external sub with 0 seconds and 0 points, so this keeps a 0x slot from ever adding a minute." The `skipZero` description ("Turn this on for timers that turn 0 into a default amount, like Subathon Manager.") is close enough, and the planner can keep it
- Points are `GetInt16()`. Plinkathon caps one event's `count` at 10000, under the 32767 limit. A merged gift batch can grow past a single event's count (`batch["unit"]["count"] += 1`, `events.py:155`), but reaching 32768 subs in one batch is not realistic. Recorded as a pitfall, no code needed

### Finding 3: Subathon Manager idempotency and `dropGuid`

Because a processed `(Id, Source)` is never applied twice, the same result sent twice with the same `dropGuid` adds time once, according to the source. `uuid5(namespace, dropId)` gives exactly that: stable for one result (a resend or restart replays the same id), new for every new ball and for every Send test (`"test" + uuid.uuid4().hex[:8]`, `engine.py:379`). The source supports flipping `resendSafe` on for this preset after an owner replay. CONTEXT keeps it off until then, and this research agrees: the gate depends on `ProcessedToSubathon` and on `Source` being the same for every external call, and no replay has checked either.

Recommendation for the constant: generate one UUID once with `uuid.uuid4()`, hard-code it in `templates.py` as `dropGuidNamespace = uuid.UUID("...")` with a comment that changing it changes every id, and pin its value through the fixture (the fixture stores the rendered `id`, so a changed namespace fails the contract test on purpose). Add `dropGuid` to `templateValues` only, not to `buildPayload`, so `{json}`, `/ws` and OBS payloads keep their shape. Python's `str(uuid.uuid5(...))` gives the lowercase 8-4-4-4-12 form, which `Guid.TryParse` accepts [ASSUMED: .NET `Guid.TryParse` accepts the lowercase hyphenated "D" format; standard behavior, not re-read this session].

### Finding 4: Subathon Manager risks the README must name

- **Double counting:** if Subathon Manager also listens to Twitch subs itself, a sub adds its own value and then the board's `ExternalSub` [ASSUMED: inferred from the product's feature set, not read in the docs]. README recipe step: turn off Subathon Manager's own time for the sub events that also go through Plinkathon, or use another event route
- **Multipliers:** the docs state "Supplied values are affected by active multipliers" [CITED]. The help line already says so
- **Port:** the default is 14040, configurable in Subathon Manager [VERIFIED: WebServer.cs]. The help line says "on this PC (port 14040)", which is accurate
- **License:** AGPL-3.0-only (the repo README says "We use the AGPL-3-0-only license for the software") [CITED: github.com/WolfwithSword/SubathonManager]. Plinkathon only sends HTTP requests and bundles nothing. This stays owner question 2 from CONTEXT

### Finding 5: Mix It Up Developer API (TMR-02)

Source: https://mixitup.bot/docs/reference/developer-api, footer "Mix It Up Developer API · v2.0.0", "Last updated July 19, 2026", "Last audited July 19, 2026" [CITED].

- Enable: Services page, Developer API section, Connect. Base URL `http://localhost:8911/api/v2`
- Run a command: `POST /commands/{commandId}`, "Runs a command." Path parameter `commandId` is "`string <uuid>`", required, "The command ID to run". Body schema `RunCommandParameters`: `Platform` (string, optional), `Arguments` (string, optional), `SpecialIdentifiers` (map of string to string, optional), `IgnoreRequirements` (boolean, optional): "If true, bypasses all command requirements (cooldowns, roles, costs). Defaults to false."
- Documented example body: `{"Platform": "Twitch", "Arguments": "arg1 arg2 arg3", "IgnoreRequirements": false}`. The locked preset body matches it
- Responses: 200 success, 400 "Bad request", 404 "Command not found". No authentication is described
- **Where to find the command id:** the page does not name a place in the app. It documents `GET /commands` ("Gets a list of all commands with pagination", query `skip` and `pageSize`), whose `Command` schema has `ID`, `Name`, `Type`, `IsEnabled`, `Unlocked` and `GroupName`. So the documented way to find an id is opening `http://localhost:8911/api/v2/commands` in a browser. Recommended UI-SPEC help line 1 ending, per its "If the docs name where the id is shown" rule: "You'll find the id by opening http://localhost:8911/api/v2/commands in your browser while Mix It Up is running."
- **Argument identifiers:** https://mixitup.bot/docs/reference/special-identifiers ("Last updated August 19, 2026"): "$arg1text = Argument 1, $arg2text = Argument 2, etc...", "$allargs = All text after the command" [CITED]. So `"{resultSeconds} {user}"` reaches the command as `$arg1text` (seconds) and `$arg2text` (viewer). A viewer name with spaces (possible for custom events) spreads over more arguments, but `$arg1text` stays the seconds
- **Desktop API reference:** https://mixitup.bot/desktopapidocs/ returned HTTP 404 on 2026-12-09. No observation, so nothing from it is used. The developer-api page names it "Full REST documentation". The check note uses the developer-api page as its source URL
- Not documented: whether the 200 comes before or after the command runs, duplicates, idempotency, what happens when a requirement (cooldown) blocks a run, and allowed `Platform` values (the page gives only examples, "Twitch, YouTube, All", on the chat endpoint)
- `localhost`, not `127.0.0.1`: keep the documented host. Some local .NET HTTP servers match the Host header against their registered prefix and refuse other host names [ASSUMED: general HttpListener behavior, not checked for Mix It Up]

Check record: product "Mix It Up", version "Developer API v2.0.0" (the docs state it), how "documentation only", source URL `https://mixitup.bot/docs/reference/developer-api`, checked on the date read.

### Finding 6: Stagetimer API v1 (TMR-03)

Source: https://stagetimer.io/docs/api/, "API Documentation", version toggle "API Version 0" and "API Version 1", footer "Version 3.7.3" (the app version), no last-updated date [CITED].

- Base URL `https://api.stagetimer.io/v1/`. "All endpoints, including mutations, use GET." (The one exception is a POST form of `update_timer`)
- `GET /v1/add_time`: `room_id` (required string), `amount` (optional string, a number plus a unit such as `30s` or `10m`), `milliseconds` (optional integer). "Use either amount or milliseconds." It acts on "the selected timer in the room", "the one with the blue background on the controller page". No `timer_id` parameter
- Auth: `api_key` query parameter, or `-H "Authorization: Bearer YOUR_API_KEY"`. Room keys cover one room: "Generate it from the room controller page." Team keys come from the dashboard. Where the room id is shown is not stated (example `6ADP4P5U`)
- Plans: "The API is accessible with any paid license and is also available for the desktop app."
- Rate limits: 100 requests per minute per key budget. Rejected requests also count against a per-IP limit of 100 per minute, after which every request from that IP gets `429`
- Responses: JSON with `ok`, `message`, `data` (`playback_status`), 200 on success, and 400, 401, 404, 429 documented. 401 example: `"ok": false`, `"message": "Access Denied: Valid API key required"`
- No idempotency key: a repeat adds the time again

The locked preset (bearer header, `amount={resultSeconds}s`) fits the docs. The header form is right: a key in the query string would sit in the URL, which exports keep, while header values are stripped (decision 15). Check record: product "Stagetimer", version "API v1", how "documentation only", source URL `https://stagetimer.io/docs/api/`, checked on the date read.

### Finding 7: Which targets can add time twice

| Target | Idempotency key | A resend or retry after an unclear failure | `resendSafe` in preset | Evidence |
|--------|-----------------|--------------------------------------------|------------------------|----------|
| Subathon Manager `ExternalSub` | `id` (GUID), deduped on `(Id, Source)` once processed | Adds once, according to the source. Not replayed | off (CONTEXT, until owner replay) | v2.0.5 `EventService.cs` [VERIFIED] |
| Subathon Manager `Command` AddTime | none (`ProcessExternalCommand` passes no id) | Adds twice | not used | v2.0.5 `ExternalEventService.cs` [VERIFIED] |
| Mix It Up command | none documented | Runs the command twice, so the timer gets the time twice | off | developer-api page [CITED] |
| Stagetimer `add_time` | none documented | Adds twice | off | api docs [CITED] |
| Streamer.bot DoAction, webhook, GET link | unknown (the receiver is the streamer's) | Unknown, so treated as could add twice | off (default) | CONTEXT |

## Standard Stack

No new library. Everything below is already pinned and installed (probed this session with `.venv/Scripts/python.exe`).

### Core
| Library | Version | Purpose | Why Standard |
|---------|---------|---------|--------------|
| httpx | 0.29.0 | Outbound requests, `MockTransport` in tests, the timeout and error classes | Already the output client. `ConnectTimeout`, `ReadTimeout`, `WriteTimeout` and `PoolTimeout` all subclass `TimeoutException` (probed) |
| pydantic | 2.14.4 | `OutputTarget` fields, `json_schema_extra` carrying `presets` | Probed: a list of dicts in `json_schema_extra` comes out verbatim in `model_json_schema()`, and unknown keys are ignored on validate |
| fastapi | 0.165.2 | Unchanged routes (`/api/settings/schema`, resend, test) | Existing |
| Python `uuid` (stdlib) | 3.13.13 | `uuid5` for `dropGuid` | Stdlib, deterministic |

### Supporting
| Library | Version | Purpose | When to Use |
|---------|---------|---------|-------------|
| pytest | 9.2.0 | Contract and delivery tests | `tests/test_presets.py`, additions to `tests/test_api.py` |
| Playwright (system Python, not a project dependency) | 1.65.3 | `tests/checkPresets.py` browser check | Run with system `python`, per `tests/checkHarness.py` |

### Alternatives Considered
| Instead of | Could Use | Tradeoff |
|------------|-----------|----------|
| Presets in the schema hint | A JSON file or a `/api/presets` route | Locked by CONTEXT: a JSON file cannot carry SPDX and needs a PyInstaller data entry, a route is a new contract |
| Skip rule in `deliver` | Skip rule in `Engine.sendTo` (CONTEXT's first suggestion) | `Engine.testOutput` calls `deliver` directly, so a `sendTo` check would miss Send test, which UI-SPEC requires to follow the same rule. `deliver` covers every path |
| `ok: True, skipped: True` record | `ok: False, skipped: True` | `ok: False` needs a `skipped` exception in `Engine.resend`, `statusView`, the `delivery` toast and two dashboard loops. One missed spot offers a resend or shows a failure. `ok: True` fails safe |

**Installation:** none.

## Package Legitimacy Audit

No external package is installed or added in this phase. Python's `uuid` is the standard library. Playwright is already on the system Python and is not a project dependency.

| Package | Registry | Age | Downloads | Source Repo | Verdict | Disposition |
|---------|----------|-----|-----------|-------------|---------|-------------|
| none | n/a | n/a | n/a | n/a | n/a | nothing to install |

**Packages removed due to [SLOP] verdict:** none
**Packages flagged as suspicious [SUS]:** none

## Architecture Patterns

### System Architecture Diagram

```
[Dashboard, browser]                                [Server, one FastAPI process]
GET /api/settings/schema  <-------------------------  Settings.model_json_schema()
  prop.presets (targets objectList hint)                 config.py imports presets.outputPresets
  preset select -> check note (textContent only)
  "Add output" -> items.push({...itemDefaults, ...preset.target})   (check info never copied)
  "Save changes" -> PUT /api/settings  ------------->  OutputTarget(skipZero, resendSafe) -> settings.json

Ball lands / resolves                               Engine.dispatch / Engine.resend / Engine.testOutput
                                                       |
                                                       v
                                                    templateValues(payload) + dropGuid = uuid5(ns, dropId)
                                                       |
                                                       v
                                                    OutputDispatcher.deliver(target, values)
                                                       |-- skipZero and resultSeconds == 0 --> record {ok:true, skipped:true}  (no request)
                                                       |-- buildRequest (escape json/url/none)
                                                       |-- send --> 2xx/3xx: ok record
                                                       |        --> 4xx (not 429): stop
                                                       |        --> 429/5xx, ConnectError, ConnectTimeout, PoolTimeout: retry
                                                       |        --> ReadTimeout/WriteTimeout and resendSafe off: stop, "Not retried" text
                                                       v
                                                    Engine.sendTo: deliveries[name] = record, results.jsonl,
                                                    /ws {"type":"delivery", ok, status, skipped}
                                                       |
Recent results <-- GET /api/results (token) ----------+
  badge: skipped / ok / failed
  "Resend failed" (any record not ok and not skipped)
     resend set = ui.saved targets with a failed record
     caution set = resend set with resendSafe off
     empty caution -> POST /api/results/{dropId}/resend
     else confirmAction(..., "Resend result", "Don't resend") -> POST only on confirm
```

### Recommended Project Structure
```
plinkathon/
  presets.py         # new: outputPresets list (key, label, target, check, help). No imports from config
  config.py          # OutputTarget.skipZero, OutputTarget.resendSafe, retries description, presets hint
  outputs.py         # deliver: skip rule, timeout rule, skipped record
  templates.py       # dropGuidNamespace, dropGuid in templateValues and templateVariables
  engine.py          # sendTo broadcasts skipped; loadLog keeps "skipped"
  static/dashboard.js   # reads prop.presets, check note, resend confirm, skipped badge
  static/dashboard.css  # .presetNote, #confirmText rules (UI-SPEC)
  static/dashboard.html # id="confirmCancel" on the cancel button
tests/
  test_presets.py    # new: contract tests, schema carries presets, dropGuid
  fixtures/presets/subathonManager.json, mixItUp.json, stagetimer.json
  fixtures/README.md # one paragraph standing in for SPDX on the new JSON fixtures
  checkPresets.py    # new browser check
```

### Pattern 1: Presets as plain data, imported into the schema hint
**What:** `presets.py` holds `outputPresets = [ {...}, ... ]` with only JSON-safe values. `config.py` does `from .presets import outputPresets` and sets `json_schema_extra=widget("objectList", itemTitle="name", presets=outputPresets)`. `presets.py` must not import `config` (circular import). Contract tests validate each `target` with `OutputTarget.model_validate` so a typo in a field name fails a test. Pydantic ignores unknown keys, so a misspelled field would otherwise vanish without a sound.

Existing keys and labels to move unchanged [VERIFIED: plinkathon/static/dashboard.js:23-34]: `streamerbot` ("Streamer.bot action"), `webhook` ("Webhook (full JSON)"), `getUrl` ("Simple GET link"), `blank` ("Blank", `target: {}`). Keep these keys. New keys per CONTEXT: `subathonManager`, `mixItUp`, `stagetimer`.

```python
# Source: CONTEXT locked request shapes; field names from plinkathon/config.py:495-515
outputPresets = [
    # streamerbot moves here unchanged from dashboard.js
    {
        "key": "subathonManager",
        "label": "Subathon Manager",
        "target": {
            "name": "Subathon Manager", "method": "POST", "url": "http://127.0.0.1:14040/api/data/control",
            "headers": "Content-Type: application/json", "sign": False, "fireOn": "land", "skipZero": True, "resendSafe": False,
            "bodyTemplate": '{"type":"ExternalSub","amount":1,"seconds":{resultSeconds},"points":{count},"user":"{user}","id":"{dropGuid}"}',
        },
        "check": {"product": "Subathon Manager", "version": "v2.0.5", "how": "documentation and source",
                  "checkedOn": "2026-12-09", "sourceUrl": "https://subathonmanager-docs.pages.dev/latest/Development/"},
        "help": ["...", "..."],  # UI-SPEC copy table, with the Finding 2 correction
    },
]
```
The `Content-Type` header line is optional: `buildRequest` adds `application/json` itself when the body looks like JSON (`outputs.py:41-42`). Leaving it out keeps the card cleaner, and either way the fixture asserts the header that goes out.

### Pattern 2: Skip rule inside `deliver`
```python
# Source: plinkathon/outputs.py:68-94 (existing loop); new lines marked
async def deliver(self, target, values, secret):
    started = time.time()
    if target.skipZero and values.get("resultSeconds") == 0:          # new
        return skippedRecord()                                         # new: {"ok": True, "skipped": True, "status": None, "error": None, "attempts": 0, "ms": 0}
    ...
```
Compare the rendered `resultSeconds` (an int, `templates.py:78`), not `resultMs`: a 400 ms result renders as 0 and would send `"seconds":0`. Keep `deliver` under 30 lines by moving the retry loop body or the skip check into small helpers.

### Pattern 3: Timeout rule with the right httpx classes
`ConnectTimeout` and `PoolTimeout` mean the request never reached the receiver, so a retry is safe. `ReadTimeout` and `WriteTimeout` mean it may have arrived. The class hierarchy is [VERIFIED: httpx 0.29.0 probed this session]; what each class means for delivery is [ASSUMED] (A6), read from the class names, not from the httpx docs. CONTEXT's rule says "after a timeout". Applying it to read and write timeouts only keeps a refused or unreachable port retrying as today.
```python
except (httpx.ConnectTimeout, httpx.PoolTimeout):
    error = f"no answer within {target.timeoutMs} ms"           # never sent: retry as today
except httpx.TimeoutException:
    error = f"no answer within {target.timeoutMs} ms"
    if not target.resendSafe:
        error += ". Not retried, because the first try may have added the time. Check your timer, then resend if it's missing."
        break
```
`httpx.ReadError` and `RemoteProtocolError` (the connection dropped after the request went out) are just as unclear. CONTEXT names only timeouts, so they keep retrying. That is listed as a deferred refinement, not planned.

### Pattern 4: Skipped record survives restart and `/ws`
- `Engine.sendTo` broadcast: add `"skipped": record.get("skipped", False)` (a boolean, invariant 4 holds)
- `Engine.loadLog` rebuilds records from `("ok", "status", "error", "attempts", "ms", "at")` [VERIFIED: plinkathon/engine.py:463]. Add `"skipped"` to that tuple, or after a restart a skipped record loses its flag and shows as an ok badge (still never resent, because `ok` is true)
- `Engine.resend` (`previous is not None and not previous["ok"]`, `engine.py:368`) and `statusView` (`... .get("ok") is False`, `engine.py:119`) need no change with `ok: True`

### Pattern 5: Dashboard resend confirmation from saved settings
```javascript
// Source: plinkathon/static/dashboard.js:257-283 (renderResults, resend); UI-SPEC "Recent results: resend warning"
async function resend(entry) {
  const failed = (r) => r && !r.ok && !r.skipped;
  const targets = (ui.saved?.outputs.targets || []).filter((t) => failed(entry.deliveries[t.name]));
  const caution = targets.filter((t) => !t.resendSafe);
  if (caution.length && !(await confirmAction(resendTitle(targets), resendText(caution, entry), "Resend result", "Don't resend"))) return;
  // existing POST and toasts unchanged
}
```
`Engine.resend` walks `self.settings.outputs.targets` (saved settings), so the dashboard must use `ui.saved`, not `ui.draft`, as UI-SPEC says. `renderResults` currently passes `entry.dropId`. Pass the entry (or look it up in `ui.results`).

### Anti-Patterns to Avoid
- **Vendor branches in `outputs.py` or `engine.py`** (for example `if "14040" in url`): decision 6. All product knowledge lives in `presets.py` data
- **Quoting `{resultSeconds}` in the Subathon Manager body:** Subathon Manager drops a non-number `seconds` without an error (Finding 1)
- **Using `{dropId}` as the Subathon Manager id:** it is not a GUID, so Subathon Manager makes a new random id per request and dedupe never works
- **Copying `check` or `help` into the saved item:** `items.push` must spread `preset.target` only. `OutputTarget` would drop the extra keys on save anyway, but the dirty-state draft would carry them
- **`new Date(checkedOn)` in the note:** UI-SPEC forbids it (timezone shift). Show the string
- **`innerHTML` for downstream error text in the dialog:** use `textContent` (the existing `confirmAction` does)
- **Pressing Send test on an unedited Stagetimer card in checks or tests:** it would reach `api.stagetimer.io` from this PC with a placeholder key, and rejected requests count against the per-IP limit. Browser checks point every URL at a closed local port

## Don't Hand-Roll

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| Escaping viewer names into JSON and URLs | String concatenation per preset | Existing `render(..., "json")` and `renderUrl` | Already tested. Quotes and backslashes in names are handled (probed: `Ann "the" Bear`) |
| A per-preset settings form | Hand-built inputs for room id, key, command id | The existing card fields (URL, Headers) with placeholders | CLAUDE.md: don't hand-build settings forms. Decision 7 |
| Ids for Subathon Manager | Random GUID per send, or a counter in a file | `uuid.uuid5(fixedNamespace, dropId)` | Deterministic per result, so resend and restart dedupe. No new state |
| Faking downstream servers in tests | A real local HTTP server | `httpx.MockTransport` with `Receiver`, a handler that raises `httpx.ReadTimeout(..., request=request)` | Already the project pattern. No ports, no flakiness |
| Old settings migration | A version field and a migration step | Pydantic defaults (`False`) and the existing fixture tests | No model forbids extra keys, and new fields default to today's behavior |
| Stripping the Stagetimer key from exports | A new secret list | The existing `secretPart="headerValues"` on `headers` | Decision 15 |

**Key insight:** every product difference fits in a URL, a header line and a body template. The only real code changes are two generic flags (`skipZero`, `resendSafe`) and one generic variable (`dropGuid`), each useful for any target.

## Common Pitfalls

### Pitfall 1: The zero-seconds reason is stated wrongly
**What goes wrong:** help copy claims a 60 second default that `points: {count}` already prevents (Finding 2). A streamer who reads the source would distrust the note.
**How to avoid:** use the corrected help line. Keep `skipZero` per CONTEXT. Ask owner question 4.
**Warning signs:** a review comment or an owner replay where a 0 second external sub with points adds nothing.

### Pitfall 2: Skipped flag lost after restart
**What goes wrong:** `loadLog` copies a fixed key tuple (`engine.py:463`) and drops `skipped`.
**How to avoid:** add `"skipped"` to the tuple. Test it: write a skipped record, build a new `Engine` on the same folder, assert `deliveries[name]["skipped"] is True`.

### Pitfall 3: Slow tests from the retry backoff
**What goes wrong:** `deliver` sleeps `0.5 * 3**attempt` between attempts (`outputs.py:93`). A retry test with `retries=2` sleeps 2 seconds.
**How to avoid:** use `retries=1` in retry tests, or monkeypatch `plinkathon.outputs.asyncio.sleep` with an async no-op. The no-retry timeout test needs neither, because it breaks before sleeping.

### Pitfall 4: A Mix It Up command with a cooldown or role requirement
**What goes wrong:** with `IgnoreRequirements: false` (locked, and the documented example), Mix It Up applies "cooldowns, roles, costs". Balls that land close together may be refused or skipped by the command. What the API answers in that case is not documented.
**How to avoid:** README and help: give the command no cooldown and no cost. Owner question 5 asks whether the preset should send `true`.

### Pitfall 5: Double counting with Subathon Manager's own Twitch connection
**What goes wrong:** the sub adds time once through Subathon Manager's Twitch link and again through the board.
**How to avoid:** a README recipe step. No code.

### Pitfall 6: Stagetimer rate limit during a gift bomb
**What goes wrong:** more than 100 results a minute (a big gift bomb split into many balls) gets 429. `deliver` retries 429 after 0.5 s and 1.5 s, which may still be inside the minute.
**How to avoid:** README note that Stagetimer limits the API to 100 requests a minute, and that gift grouping (one ball per batch) keeps a bomb to one request. No code change in this phase.

### Pitfall 7: Placeholder sends
**What goes wrong:** `PASTE_COMMAND_ID` is not a UUID, so Mix It Up answers 400 or 404. `PASTE_API_KEY` gets Stagetimer's 401 `"Access Denied: Valid API key required"`. Both show as failed badges with the receiver's text, which CONTEXT accepts.
**How to avoid:** nothing in code. The help lines say what to paste where.

### Pitfall 8: Em dashes or horizontal rules in new copy
The CLAUDE.md done check is `rtk grep -rnP "\x{2014}" .`. On this PC `/usr/bin/grep -P "\x{2014}"` fails with "character value in \x{} or \o{} is too large" under the default locale, so run it with `LC_ALL=C.UTF-8` or use a Python one-liner, or the check proves nothing.

### Pitfall 9: Files over the size limits
`config.py` is 633 lines, `engine.py` 488 and `dashboard.js` 931, all already over the 300-line rule. New logic goes into `presets.py` and small helpers. Don't grow `deliver` past 30 lines: move the skip check and error text into helpers.

## Code Examples

### Contract fixture (one per timer preset)
```json
{
  "preset": "subathonManager",
  "source": "https://subathonmanager-docs.pages.dev/latest/Development/ and SubathonManager v2.0.5 source (ExternalEventService.cs, EventService.cs, WebServer.cs)",
  "version": "v2.0.5",
  "checkedOn": "2026-12-09",
  "how": "documentation and source",
  "request": {
    "method": "POST",
    "url": "http://127.0.0.1:14040/api/data/control",
    "headers": {"Content-Type": "application/json"},
    "json": {"type": "ExternalSub", "amount": 1, "seconds": 90, "points": 1, "user": "fixture_viewer", "id": "<uuid5 of the fixture dropId, written once by the executor>"}
  }
}
```
Mix It Up `request`: `POST`, `http://localhost:8911/api/v2/commands/PASTE_COMMAND_ID`, `Content-Type: application/json`, json `{"Platform": "Twitch", "Arguments": "90 fixture_viewer", "IgnoreRequirements": false}`. Stagetimer `request`: `GET`, `https://api.stagetimer.io/v1/add_time?room_id=PASTE_ROOM_ID&amount=90s`, headers `{"Authorization": "Bearer PASTE_API_KEY"}`, no body. These outputs were probed this session through the real `buildRequest` with a 90 second sample.

### Contract test, two ways
```python
# Source: tests/conftest.py Receiver and httpx.MockTransport; plinkathon/outputs.py buildRequest
@pytest.mark.parametrize("key", ["subathonManager", "mixItUp", "stagetimer"])
def testPresetMatchesRecordedRequest(key):
    fixture = json.loads((fixturesDir / "presets" / f"{key}.json").read_text(encoding="utf-8"))
    target = OutputTarget.model_validate(presetByKey(key)["target"])
    request = buildRequest(target, sampleValues(), "unused")
    want = fixture["request"]
    assert (request["method"], request["url"]) == (want["method"], want["url"])
    for name, value in want["headers"].items():
        assert request["headers"][name] == value
    if "json" in want:
        body = json.loads(request["body"])
        assert body == want["json"]
    else:
        assert request["body"] == b""

def testSubathonManagerSecondsIsANumber():
    body = json.loads(buildRequest(OutputTarget.model_validate(presetByKey("subathonManager")["target"]), sampleValues(), "x")["body"])
    assert type(body["seconds"]) is int and body["amount"] == 1 and uuid.UUID(body["id"])

def testTimeoutNotRetriedWhenNotResendSafe():
    calls = []

    def handler(request):
        calls.append(request)
        raise httpx.ReadTimeout("slow", request=request)

    async def scenario():
        dispatcher = OutputDispatcher(httpx.MockTransport(handler))
        await dispatcher.start()
        record = await dispatcher.deliver(OutputTarget(url="http://timer.local/", retries=2), sampleValues(), "s")
        await dispatcher.stop()
        return record

    record = asyncio.run(scenario())
    assert len(calls) == 1 and record["ok"] is False and "Not retried" in record["error"]
```
`sampleValues()` builds `templateValues(buildPayload(entry))` from a fixed entry (`dropId` such as `"fixture01"`, `user` `"fixture_viewer"`, `resultMs` 90000), the same way `Engine.sendTo` does (`engine.py:349`). Async style: the dev extra is only `dev = ["pytest>=8"]` (`pyproject.toml:28`), with no async plugin, and the suite already wraps coroutines in `asyncio.run(...)` inside sync tests (`tests/test_obs.py:61`, `tests/test_moments.py:52`). Follow that.

Through the app (`tests/test_api.py` style): `addOutput(client, **preset target, url=...)` keeps the preset URL, because `MockTransport` never opens a socket. Post an event and assert `receiver.requests[0]` against the same fixture (`request.method`, `str(request.url)`, `request.headers[...]`, `json.loads(request.content)`).

### Old settings keep loading
The existing `testOldSettingsKeepValuesAndTakeNewDefaults` (parametrized over `settings-0.2.0.json` and `settings-phase3.json`, `tests/test_sounds.py:432-448`) checks animation and text only. Add the outputs side: for every loaded target, `skipZero is False` and `resendSafe is False`, and `retries` is the written value. The test's `assert target.read_bytes() == before` already proves the file is not rewritten. `settings-phase3.json` has one target without the new fields [VERIFIED: tests/fixtures/settings-phase3.json:126-138, keys `"name"`, `"enabled"`, `"fireOn"`, `"method"`, `"url"`, `"headers"`, `"bodyTemplate"`, `"sign"`, `"timeoutMs"`, `"retries"`].

## README and dashboard wording: "checked against docs" vs "replayed on this PC"

Nothing was replayed in this phase. Each preset says so in the same words in both places. The check sentences come from UI-SPEC. The values come from this research and are re-read by the executor:

| Preset | Dashboard check sentence (UI-SPEC format) | README check line |
|--------|-------------------------------------------|-------------------|
| Subathon Manager | "Checked against the Subathon Manager v2.0.5 documentation and source code on 2026-12-09. Not replayed on this PC." | "Checked against the Subathon Manager v2.0.5 documentation and source code on 2026-12-09. Not yet replayed against a running Subathon Manager." |
| Mix It Up | "Checked against the Mix It Up documentation on 2026-12-09 (Developer API v2.0.0). Not replayed on this PC." | "Checked against the Mix It Up Developer API v2.0.0 documentation on 2026-12-09. Not yet replayed against a running Mix It Up." |
| Stagetimer | "Checked against the Stagetimer documentation on 2026-12-09 (API v1). Not replayed on this PC." | "Checked against the Stagetimer API v1 documentation on 2026-12-09. Not replayed: its API needs a paid plan." |

Rules for the wording:
- "Replayed on this PC" ("Replayed against {product} {version} on this PC on {checkedOn}.") is used only after an owner UAT replay, and the check record's `how` changes to `replayed on this PC` in the same commit
- Never "verified", "tested with" or "works with" for a documentation-only preset
- A timer without a preset: "no documented API found", never "has no API" (CONTEXT specifics)
- README resend paragraph: the dashboard asks before resending to an output that is not marked Safe to resend, while `POST /api/results/{dropId}/resend` resends without asking (CONTEXT)

## State of the Art

| Old Approach | Current Approach | When Changed | Impact |
|--------------|------------------|--------------|--------|
| Research draft: Subathon Manager REST port "unverified" | Port 14040 bound to 127.0.0.1, from `WebServer.cs` at v2.0.5 | Read 2026-12-09 | The preset URL is grounded in source, not guessed |
| Research draft: "seconds 0 falls back to 60 s" | Fallback only when seconds and points are both 0 | Read 2026-12-09 | Help copy correction (Finding 2) |
| Mix It Up desktop API reference at `/desktopapidocs/` | That URL returns 404. The developer-api page (v2.0.0) is the reference | 2026-12-09 | Check note links the developer-api page |
| FEATURES curl draft used `"IgnoreRequirements": true` | CONTEXT locks `false` (the documented example) | CONTEXT 2026-12-09 | Owner question 5 |

**Deprecated/outdated:** none in the stack.

## Assumptions Log

| # | Claim | Section | Risk if Wrong |
|---|-------|---------|---------------|
| A1 | .NET `Guid.TryParse` accepts Python's lowercase hyphenated `uuid5` string | Finding 3 | Subathon Manager makes a fresh id per send, so dedupe never happens. Time is still added once per send. Owner replay would show it |
| A2 | Subathon Manager's own Twitch connection would also add time for the same sub | Finding 4, Pitfall 5 | Only a README step is affected |
| A3 | Mix It Up's local server may refuse a Host other than `localhost` | Finding 5 | None if the preset keeps the documented `localhost` |
| A4 | A blocked Mix It Up requirement (cooldown) drops the run | Pitfall 4 | README advice only |
| A5 | The year of the v2.0.5 release is 2026 (the page shows "29 Oct" only) | Finding 1 | Cosmetic: the version, not the release date, goes in the check record |
| A6 | `ReadTimeout` and `WriteTimeout` can mean the request arrived, `ConnectTimeout` and `PoolTimeout` mean it did not | Pattern 3 | If wrong, a connect timeout retry could double-add, which cannot happen when no connection was made |

## Open Questions

All resolved or turned into owner questions. CONTEXT owner questions 1 to 3 stand as written. This research adds 4 and 5.

1. **Is the Subathon Manager request shape right?** Resolved: docs and v2.0.5 source agree (Finding 1)
2. **Is there a REST port and auth for Subathon Manager?** Resolved: 127.0.0.1:14040 by default, configurable, no auth (`WebServer.cs`)
3. **Where does a streamer find the Mix It Up command id?** Resolved: `GET http://localhost:8911/api/v2/commands` (documented). The help line says so
4. **Mix It Up version to record?** Resolved: "Developer API v2.0.0", the docs state it
5. **Stagetimer version to record?** Resolved: "API v1". The page has no date, so the check date is the read date
6. **Async test style for `deliver`?** Resolved: `asyncio.run` inside a sync test, as `tests/test_obs.py` does. There is no async plugin
7. **Owner question 4 (new): `skipZero` on the Subathon Manager preset?** Today it skips 0x balls, so their sub points are not counted there either. Options: A keep it on (recommended: guards a streamer who sets points to 0, matches CONTEXT), B turn it off for this preset only (0x balls add points and 0 seconds, but a points 0 edit brings back the 60 second fallback). Either way the help line 2 copy changes as in Finding 2
8. **Owner question 5 (new): Mix It Up `IgnoreRequirements`?** A keep `false` (recommended for now: it is the documented example and CONTEXT locked it; README says to give the command no cooldown or cost), B send `true` so cooldowns, roles and costs never block a paid ball (FEATURES' curl draft did this). Either is one character in `presets.py` and its fixture

## Environment Availability

| Dependency | Required By | Available | Version | Fallback |
|------------|------------|-----------|---------|----------|
| Python venv | tests, app | yes | 3.13.13 | none needed |
| pytest | tests | yes | 9.2.0 (baseline: 356 passed, 2 skipped, this session) | none needed |
| Playwright on system Python | `tests/checkPresets.py` | yes | 1.65.3 | none needed |
| Subathon Manager | live replay of TMR-01 | no (no process, not in Program Files) | none | documentation and source check, replay is owner UAT |
| Mix It Up | live replay of TMR-02 | no | none | documentation check, replay is owner UAT |
| Stagetimer paid plan | live replay of TMR-03 | no | none | documentation check only, owner question 1 |

**Missing dependencies with no fallback:** none block the build. Live replay is out of scope (CONTEXT).

## Validation Architecture

### Test Framework
| Property | Value |
|----------|-------|
| Framework | pytest 9.2.0, FastAPI `TestClient`, `httpx.MockTransport` |
| Config file | `pyproject.toml` `[tool.pytest.ini_options]` `testpaths = ["tests"]` (existing) |
| Quick run command | `.venv/Scripts/python.exe -m pytest -q -p no:cacheprovider tests/test_presets.py tests/test_api.py` |
| Full suite command | `.venv/Scripts/python.exe -m pytest -q -p no:cacheprovider` |
| Browser check | `python tests/checkPresets.py` (system Python with Playwright, own scratch data folder and free port, stopped by its own process handle per `checkHarness.py`) |

### Phase Requirements to Test Map
| Req ID | Behavior | Test Type | Automated Command | File Exists? |
|--------|----------|-----------|-------------------|-------------|
| TMR-01 | Subathon Manager preset renders the recorded request: amount 1, int seconds, GUID id | unit (contract) | `pytest tests/test_presets.py -k subathon -q` | no, Wave 0 |
| TMR-01 | `dropGuid` valid UUID, stable per `dropId`, different across two | unit | `pytest tests/test_presets.py -k dropGuid -q` | no, Wave 0 |
| TMR-01 | 0 second result with `skipZero` sends nothing, records `skipped`, survives restart, not resent | integration (MockTransport) | `pytest tests/test_api.py -k skip -q` | no, Wave 0 |
| TMR-02 | Mix It Up preset matches its fixture | unit (contract) | `pytest tests/test_presets.py -k mixItUp -q` | no, Wave 0 |
| TMR-03 | Stagetimer preset matches its fixture, GET with no body, bearer header, export strips the key | unit plus API | `pytest tests/test_presets.py -k stagetimer -q` | no, Wave 0 |
| TMR-01..03 | Schema carries every preset with check info, each `target` validates as `OutputTarget` | unit | `pytest tests/test_presets.py -k schema -q` | no, Wave 0 |
| TMR-04 | Read timeout with `resendSafe` off: 1 attempt and the "Not retried" text; with it on: retries; connect error still retries | unit (MockTransport) | `pytest tests/test_presets.py -k timeout -q` | no, Wave 0 |
| TMR-04 | Dialog on unsafe resend, "Don't resend" sends nothing, "Resend result" sends, no dialog when safe | browser | `python tests/checkPresets.py` | no, Wave 0 |
| all | Older settings load unchanged with new fields at defaults | unit | `pytest tests/test_sounds.py -k OldSettings -q` | yes (extend) |

### Sampling Rate
- **Per task commit:** the quick run command
- **Per wave merge:** the full suite
- **Phase gate:** full suite green, `python tests/checkPresets.py` passing, the em dash check run with a UTF-8 locale

### Wave 0 Gaps
- [ ] `tests/test_presets.py`: contract, schema, dropGuid and timeout tests
- [ ] `tests/fixtures/presets/subathonManager.json`, `mixItUp.json`, `stagetimer.json`, plus a paragraph in `tests/fixtures/README.md` (JSON cannot carry SPDX; the README stands in, as it already does for the settings fixtures)
- [ ] `tests/checkPresets.py`: every URL rewritten to a closed local port before any send
- [ ] No framework install needed

## Security Domain

`security_enforcement` is on, ASVS level 1.

### Applicable ASVS Categories

| ASVS Category | Applies | Standard Control |
|---------------|---------|-----------------|
| V2 Authentication | no change | Existing `requireAuth` on settings, test and resend |
| V3 Session Management | no | none |
| V4 Access Control | yes | Resend API unchanged and token-gated. Schema stays public but holds no secret (only placeholders) |
| V5 Input Validation | yes | Pydantic on `OutputTarget` (two booleans). Template escaping by context, unchanged. Dashboard sets downstream error text with `textContent` |
| V6 Cryptography | no | `uuid5` is an identifier, not a secret |
| V8 Data Protection | yes | Stagetimer preset sends only room id and seconds, no viewer name. The key lives in a header value that exports strip (decision 15). `/ws` gains only a boolean |
| V9 Communications | yes | Stagetimer over HTTPS only. Local targets over loopback HTTP, as today |

### Known Threat Patterns for this stack

| Pattern | STRIDE | Standard Mitigation |
|---------|--------|---------------------|
| Viewer name with quotes breaking a JSON body | Tampering | `render(..., "json")`, tested with `Ann "the" Bear` this session |
| Downstream error text with markup in the resend dialog | Tampering (XSS) | `textContent` only, `#confirmText` pre-line |
| A secret in the public schema | Information disclosure | Presets carry placeholders only. A test asserts no preset header value other than `PASTE_` placeholders |
| A double-added result after retry or resend | Tampering (integrity of the subathon total) | `resendSafe` default off, no retry after a read or write timeout, confirm dialog, Subathon Manager GUID dedupe |
| Delivery details leaking on `/ws` | Information disclosure | Broadcast only `ok`, `status`, `skipped` (invariant 4) |

## Sources

### Primary (HIGH confidence)
- SubathonManager v2.0.5 source, read at the tag: `SubathonManager.Server/WebServer.cs`, `SubathonManager.Server/WebServer.Api.cs`, `SubathonManager.Integration/ExternalEventService.cs`, `SubathonManager.Services/EventService.cs`, `SubathonManager.Core/Models/SubathonEvent.cs` (https://github.com/WolfwithSword/SubathonManager, tag v2.0.5)
- Plinkathon code read this session: `plinkathon/outputs.py`, `templates.py`, `config.py` (lines 1-60, 490-634), `engine.py` (1-160, 300-475), `app.py` (100-220), `static/dashboard.js` (15-60, 155-185, 240-320, 640-720), `tests/conftest.py`, `tests/test_api.py`, `tests/test_sounds.py:410-449`, `tests/fixtures/README.md`
- Probes this session: httpx 0.29.0 exception hierarchy, Pydantic 2.14.4 `json_schema_extra` passthrough and extra-key handling, `buildRequest` output for all three presets, a `ReadTimeout` through `MockTransport` with `retries=0`, the baseline test run

### Secondary (MEDIUM confidence)
- https://subathonmanager-docs.pages.dev/latest/Development/ (read 2026-12-09, no version on the page)
- https://github.com/WolfwithSword/SubathonManager/releases (v2.0.5 Latest)
- https://mixitup.bot/docs/reference/developer-api (Developer API v2.0.0, last updated 2026-07-19)
- https://mixitup.bot/docs/reference/special-identifiers (last updated 2026-08-19)
- https://stagetimer.io/docs/api/ (API v1, app 3.7.3)

### Tertiary (LOW confidence)
- https://mixitup.bot/desktopapidocs/ returned 404 on 2026-12-09: no observation, not used

## Metadata

**Confidence breakdown:**
- Request shapes: HIGH for Subathon Manager (docs plus source), MEDIUM for Mix It Up and Stagetimer (docs only, no replay)
- Architecture: HIGH (every seam read and the key ones probed)
- Pitfalls: MEDIUM (product runtime behavior unreplayed)

**Research date:** 2026-12-09
**Valid until:** 2027-01-08 for the code seams. Product docs can change at any release, so the executor re-reads each page and records its own date

_Researcher: gsd-phase-researcher_
