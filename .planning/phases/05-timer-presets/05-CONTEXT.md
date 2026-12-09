# Phase 5: Timer presets - Context

**Gathered:** 2026-12-09
**Status:** Ready for planning (provisional items and open owner questions listed below; none blocks planning)

<domain>
## Phase Boundary

A streamer adds an output for Subathon Manager, Mix It Up or Stagetimer by picking a preset, fills in what only they know (a command id, a room id, an API key), and the right number of seconds reaches their timer. Each preset says which product version it was checked against, on what date, and whether it was replayed against the real product or checked against documentation only. Before a resend that could add the same time twice, the dashboard says so and asks the streamer to confirm.

Out of this phase: a countdown or any timer state (decision 1), presets for timers with no documented API (SAMMI, Marathon-Timer, Streamlabs, tawmae and others stay a generic webhook with a "no documented API found" note), chat-command timers through Mix It Up's chat endpoint (research: untested, not a verified preset), an importable Streamer.bot action and live checks of Streamer.bot (Phase 2), per-vendor integration code (decision 6).

This discussion ran with the owner asleep. Every answer comes from a cited source or is marked "Provisional, owner to confirm" with the alternatives in 05-DISCUSSION-LOG.md. Phases 3 and 4 are built but their provisional decisions are unconfirmed; this phase touches outputs and the dashboard output list only and does not depend on their open items.

</domain>

<decisions>
## Implementation Decisions

### Where presets live and how the dashboard gets them
- Presets stay templates, not integrations: each preset is a ready-filled `OutputTarget` (method, URL, headers, body, flags). No vendor-specific code in `outputs.py` or the engine. Source: docs/decisions.md 6
- Move the output presets out of `dashboard.js` (`outputPresets`, line 23) into a new `plinkathon/presets.py`, and hand them to the dashboard through the existing schema: the `targets` field's `objectList` widget hint gains `presets=...` in `config.py`, and the dashboard's "Add output" select reads `prop.presets`. The existing Streamer.bot, webhook, GET link and blank presets move unchanged. One source of truth that Python contract tests can import, no new route and no JSON file without an SPDX header. Source: docs/decisions.md 7 (schema is the single source), CLAUDE.md (settings defined once). Provisional, owner to confirm. **Reversibility:** costly: the schema shape is read by the dashboard and by anyone scripting `/api/settings/schema`
- `GET /api/settings/schema` is already unauthenticated; presets carry only loopback URLs, the public Stagetimer host and placeholder text, never a secret, so nothing new is exposed. Source: CLAUDE.md invariant 4 spirit, app.py `getSchema`
- Each preset carries display-only check info that is never saved into `settings.json`: product, version checked, date checked, how it was checked (`replayed on this PC` or `documentation only` or `documentation and source`), the source URL, and one or two lines of setup help. The dashboard shows it under the preset select when a preset is chosen and repeats it in the toast after "Add output". Source: ROADMAP phase 5 criterion 3. Layout and copy Provisional, owner to confirm

### Subathon Manager preset (TMR-01)
- Request, locked by ROADMAP criterion 1 and research SUMMARY corrections: `POST http://127.0.0.1:14040/api/data/control`, `Content-Type: application/json`, body `{"type":"ExternalSub","amount":1,"seconds":{resultSeconds},"points":{count},"user":"{user}","id":"{dropGuid}"}`, `sign` off, `fireOn` land. `seconds` is unquoted so it renders as a JSON number. Source: research SUMMARY.md (v2.0.5: amount 1, numeric seconds, fresh id per result, default REST port 14040, loopback only, no auth)
- `points` is `{count}` (one point per sub in the ball), Provisional, owner to confirm; alternatives are a fixed 1 or 0. Research only records that seconds 0 with points 0 falls back to the seeded default
- `user` is the viewer (`{user}`), Provisional, owner to confirm; the documented example uses a service name (`"MyService"`), so the alternative is the fixed text `Plinkathon`
- Multipliers the streamer turns on inside Subathon Manager still apply to `ExternalSub`; the preset note says so. The exact-seconds `Command` with `AddTime` path is not used because it ignores `id`, so a retry or resend can double-add. Source: research SUMMARY.md, ROADMAP criterion 1 (names amount, seconds and id, which is the `ExternalSub` shape)
- New template variable `dropGuid`: a UUID derived from `dropId` with `uuid.uuid5` and a fixed namespace, so every result gets its own id, a resend of the same result carries the same id, and each dashboard test send (which already gets a random `dropId`) gets a fresh one, avoiding the "fixed test id works once" trap. Listed in `templateVariables` as "Unique id for this ball, as a GUID". Source: research SUMMARY.md ("use a new GUID per result"). Provisional, owner to confirm on the name. **Reversibility:** costly: streamers write template variables into their own outputs and exports
- A result of 0 seconds must not reach Subathon Manager, which turns seconds 0 into its 60 second default. New `OutputTarget.skipZero` (bool, default off, title "Skip results of 0 seconds"): when on, a 0 second result is not sent and gets a delivery record marked skipped (shown as a "skipped" badge, never as a failure, and never offered for resend). The three timer presets turn it on; existing outputs keep today's behavior. Results are never negative (`applySlot` clamps at 0), so only zero needs handling. Source: research SUMMARY.md, `plinko.py` `applySlot`, CLAUDE.md invariant 6 (outputs always return a record). Provisional, owner to confirm. **Reversibility:** costly: persisted field in `settings.json` and exports
- Checked against: Subathon Manager v2.0.5 documentation and source, as recorded in research; not replayed on this PC (it is not installed, and an autonomous run does not install third-party apps). The executor re-reads the documentation page before writing the preset and records the date it was read. Live replay is owner UAT. Source: ROADMAP criterion 3, PROJECT.md (live checks may not be possible on this PC; say what ran live)

### Mix It Up preset (TMR-02)
- Request: `POST http://localhost:8911/api/v2/commands/PASTE_COMMAND_ID`, `Content-Type: application/json`, body `{"Platform":"Twitch","Arguments":"{resultSeconds} {user}","IgnoreRequirements":false}`, `sign` off, `fireOn` land. The streamer's own Mix It Up command reads the first argument as seconds and adds them to whatever timer Mix It Up drives. Source: research FEATURES.md (Mix It Up developer API, Services, Developer API, Connect; no auth documented)
- `Platform` is the fixed text `Twitch`, Provisional, owner to confirm; alternative is a value from the event source once Phase 6 and 7 add native Twitch and Kick
- Arguments order `{resultSeconds} {user}` (seconds first, so a command that reads only `$arg1text` still works), Provisional, owner to confirm; alternative is named `SpecialIdentifiers`, not used because research did not read the full desktop API reference
- The command id stays a visible placeholder in the URL. A send with the placeholder fails with Mix It Up's own error and shows as a failed badge; the preset note says where to copy the id. Source: existing `deliver` error handling
- Checked against: Mix It Up developer API documentation only; the version is recorded if the docs state one, otherwise the note says "version not stated in the docs" with the date read. The executor re-reads https://mixitup.bot/docs/reference/developer-api and the desktop API reference before writing the preset; where they differ from research, the docs win. Source: ROADMAP criterion 3

### Stagetimer preset (TMR-03)
- Request: `GET https://api.stagetimer.io/v1/add_time?room_id=PASTE_ROOM_ID&amount={resultSeconds}s`, header `Authorization: Bearer PASTE_API_KEY`, `sign` off, `fireOn` land. The header value is already stripped from exports (decision 15). Nothing about the viewer is sent: no name, no payload, only the room and the seconds. Source: research FEATURES.md (Stagetimer API: `add_time`, `amount` with unit, bearer key, acts on the selected timer)
- Stagetimer is a cloud service and its API needs a paid license, so it is an open owner question (see below). The plan ships it in the narrowest form: added only when the streamer picks it, never a default, HTTPS only, sends only room id and seconds, and the note states that it sends to Stagetimer's servers and needs a paid Stagetimer plan
- Checked against: Stagetimer API documentation only, with the date read; no live replay, because that needs a paid license. Source: ROADMAP criterion 3, CLAUDE.md (anything that costs money is the owner's call)

### Resend warning and retries (TMR-04)
- New `OutputTarget.resendSafe` (bool, default off, title "Safe to resend", description "Turn on only if this target ignores a result it already has, so a resend can't add the time twice."). Default off means every target is treated as one where a resend could add time twice, which is the cautious reading for Streamer.bot, webhooks and GET links whose receivers Plinkathon cannot see. Source: research PITFALLS.md pitfall 12, ROADMAP criterion 4. Provisional, owner to confirm. **Reversibility:** costly: persisted field in `settings.json` and exports
- All three timer presets ship with `resendSafe` off. Subathon Manager probably ignores a repeated `id` (research: the fixed test id "works once"), but that was never replayed, so it stays off until a live check confirms it; then the preset flips it and the note says so. Provisional, owner to confirm
- The dashboard asks before resending: "Resend failed" looks up the targets that would be resent; if any has `resendSafe` off, it opens the existing `confirmAction` dialog naming them, for example title "Resend to Subathon Manager?", text "Subathon Manager may have added this time already, even though Plinkathon didn't get an answer. Resending could add it twice. Check your timer first.", button "Resend". Cancel sends nothing. Copy Provisional, owner to confirm; follows CLAUDE.md UI copy rules (sentence case, says what happened and what to do)
- The warning is per target, not per failure reason: a refused connection could never have added time, but telling reasons apart is a refinement with its own wording; the per-target rule is the one criterion 4 names. Provisional, owner to confirm
- The API stays as it is: `POST /api/results/{dropId}/resend` keeps its shape and needs no confirm flag. The dashboard already has the settings draft, so it can decide alone. A bot calling the API is making a deliberate choice; the README says the API resends without asking. Source: no new contract needed (narrowest option). **Reversibility:** costly if changed later: adding a required flag would break callers
- Automatic retries: for a target with `resendSafe` off, `deliver` does not retry after a timeout, because the target may have applied the first request. Refused connections, 429 and 5xx answers retry as today. This changes today's behavior for existing outputs (a slow Streamer.bot was retried up to twice and could add time three times). Source: research PITFALLS.md pitfall 12 ("a retried or resent delivery adds the time twice"). Provisional, owner to confirm

### Verification scope
- Contract tests in a new `tests/test_presets.py`: for each timer preset, `buildRequest` with fixed sample values must equal a recorded request in `tests/fixtures/presets/` (method, URL, headers that matter, body bytes parsed as JSON), written from the documented shape and naming its source and date. Also: `seconds` is a JSON number, `dropGuid` is a valid UUID, stable for one `dropId` and different across two; a 0 second result with `skipZero` is skipped and recorded, not sent; a timeout with `resendSafe` off is not retried; the schema carries every preset with its check info. Source: ROADMAP criteria 1 and 2, research PITFALLS.md pitfall 12 (contract tests against recorded fixtures, not the live service)
- Delivery tests through `httpx.MockTransport` (`Receiver` in `tests/conftest.py`) for skip and retry behavior, in `tests/test_api.py` style
- Browser check `tests/checkPresets.py` (headless Chromium, Playwright): choosing a timer preset shows its check note, "Add output" fills the card, "Resend failed" on a `resendSafe` off target opens the dialog and Cancel sends nothing, Resend sends; with `resendSafe` on there is no dialog. Screenshot `/dashboard` per CLAUDE.md
- No live replay in this run. The README and the dashboard note say, per preset, "checked against its documentation" with the date; live replay of Subathon Manager and Mix It Up goes to owner UAT, Stagetimer stays documentation only unless the owner buys a plan

### Open owner questions (planned around, not decided)
- 1. Stagetimer is a cloud vendor whose API needs a paid plan, and results would cross from this PC to its servers. Planned narrowest: the preset exists but is opt-in only, sends only room id and seconds over HTTPS, keeps the key in a header that exports strip, and is never replayed live. One edit removes it: delete the `stagetimer` entry in `plinkathon/presets.py`, its fixture and test case, and its README section (TMR-03 would then move to v2)
- 2. Subathon Manager is AGPL-3.0-only. Research and STATE.md list a licensing check as the owner's call. Planned: Plinkathon only sends HTTP requests to it, bundles none of its code or assets, and the README names it with a link. If the owner wants it gone, delete the `subathonManager` entry in `plinkathon/presets.py` and its README section
- 3. Changing automatic retries after a timeout touches existing outputs, not only the new presets. Planned: the change applies to every target with `resendSafe` off. The narrower option is to leave `deliver` alone and set `retries: 0` on the three timer presets only; that is one condition in `deliver` to delete and one field per preset

### Decided autonomously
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

</decisions>

<code_context>
## Existing Code Insights

### Reusable Assets
- `outputPresets` in `plinkathon/static/dashboard.js` (line 23) and the "Add output" select (around line 701): the list that moves to `presets.py` and the place that reads it
- `buildRequest` in `plinkathon/outputs.py`: pure, so contract tests call it directly
- `OutputDispatcher.deliver` in `outputs.py`: retry loop, the place for the timeout rule; already never raises
- `Engine.dispatch`, `sendTo` and `resend` in `plinkathon/engine.py`: where `skipZero` is checked and the skipped record is written
- `templateValues` and `templateVariables` in `plinkathon/templates.py`: home of `dropGuid`
- `confirmAction` in `dashboard.js` and `#confirmDialog` in `dashboard.html`: the resend warning
- `resend` and the "Resend failed" button in `dashboard.js` (around line 267): where the check goes
- `widget("objectList", itemTitle="name")` on `OutputSettings.targets` in `config.py`: carries `presets`
- `Receiver` and `httpx.MockTransport` in `tests/conftest.py`: downstream stand-ins

### Established Patterns
- Outputs are generic templates with escaping by context (`json`, `url`, `none`); `{resultSeconds}` unquoted renders as a number in a JSON body
- New settings fields are optional with defaults that keep today's behavior, so an older `settings.json` loads unchanged
- Header values are stripped from exports through `secretPart="headerValues"` (decision 15), which covers the Stagetimer key
- Dashboard test sends use a random `dropId`, so anything derived from it is fresh per test
- UI copy: sentence case, plain verbs, errors say what happened and what to do

### Integration Points
- `config.py`: two new `OutputTarget` fields and the `presets` hint
- `outputs.py`: timeout retry rule
- `engine.py`: skip check in `sendTo` (or `dispatch`), and `resend` must not pick skipped records
- `templates.py`: `dropGuid`
- `dashboard.js`: read presets from the schema, show check notes, confirm before resend
- README "Timer presets" section and `docs/` updates

</code_context>

<specifics>
## Specific Ideas

- Subathon Manager turns seconds 0 into a 60 second default: a 0x slot must never add a minute
- The note must say "checked against its documentation" or "replayed on this PC", the product version and the date; no preset claims a live check it did not have
- README wording for timers without a preset: "no documented API found", not "has no API" (research SUMMARY.md)

</specifics>

<deferred>
## Deferred Ideas

- An importable Streamer.bot action and a verified DoAction preset (Phase 2 owns the live check)
- Chat-command timers through Mix It Up's chat endpoint, once tested
- A per-failure-reason resend warning (no warning after a refused connection)
- A confirm flag on the resend API for scripted callers
- More timer presets when a timer publishes an add-time API (research SUMMARY.md, v1.x)
- Setting Mix It Up's `Platform` from the event source after Phases 6 and 7

</deferred>

_Author: gsd-discuss-phase (smart discuss, autonomous run)_
