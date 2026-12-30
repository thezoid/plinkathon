# Phase 7: Kick through Streamer.bot - Context

**Gathered:** 2026-12-20
**Status:** Ready for planning

<domain>
## Phase Boundary

A Kick streamer follows a README recipe so Kick subs, resubs, gifts and mass gifts reach the board through Streamer.bot and the existing `/api/events` intake. Kick events carry no tier, so the dashboard gets a base time for them. A mass gift of N counts once. The README states the Kick limits plainly. No native Kick receiver, no new endpoint, no tunnel, no Kick login: those are v2 (KICK-04).

</domain>

<decisions>
## Implementation Decisions

### Assumed in autonomous session
These are owner-facing choices taken with the recommended option. Each is queued for confirmation in `.planning/HUMAN-QUEUE.md`.
- A Kick event is recognised by `source` equal to `kick` (case ignored) on `POST /api/events`. The field exists already; the recipe sends it. **Reversibility:** costly, because imported Streamer.bot actions send that exact word.
- One new setting on the Subs and gifts tab: a base time per Kick sub, a duration, default 60 seconds like the tier 1 base time. It is independent of the tier 1 base time and the tier multipliers. **Reversibility:** costly, because the field name is saved in `settings.json`.
- An event from Kick with no tier is worth exactly that base time times its count. The happy hour multiplier still applies, because its description says it applies to every event. An event from Kick that does carry a tier uses the normal tier rules.
- Kick resubs follow the existing "Resubs drop a ball" switch. No Kick-only switch.
- The recipe is a README section beside the Streamer.bot and Twitch ones. The full step by step page belongs to phase 07.1.

### Decided autonomously
- [Intake] Q: "Can a Kick sub and a Twitch sub from the same name merge?" → Selected: "No. The cross-source ledger is Twitch against a bot reporting the same Twitch sub, so Kick events never enter it, and gift batches and bomb budgets keep Kick apart from other sources" (local change in events.py with tests)
- [Intake] Q: "How is a mass gift counted once?" → Selected: "The existing bomb rule: the mass gift is one batch of N, and its per-recipient gifts are eaten inside the follow-up window; tested with a mass gift plus N recipient events" (existing code path)
- [Recipe] Q: "What does the importable action send?" → Selected: "A POST to /api/events with JSON built safely from the trigger's variables, so a name with quotes or an ampersand cannot break it" (the action is one file, replaceable)
- [Testing] Q: "How is it tested?" → Selected: "Through FastAPI with payloads shaped like the recipe's, plus pure intake tests; the record says documentation or real trigger for every variable name" (test-only code)

### Claude's Discretion
- The setting's name, title and description, following the schema-first pattern in `config.py`.
- Whether the dashboard's API access tab gets a Kick snippet.
- Order handling if a recipient event arrives before the mass gift event, based on what research finds.

</decisions>

<code_context>
## Existing Code Insights

### Reusable Assets
- `plinkathon/events.py`: `InboundEvent`, `normalizeTier` (turns a missing tier into "1", so the missing case has to be told apart first), `baseMsFor`, `CrossSourceLedger.sideOf` and `keyFor`, `recordBombBudget`, `eatenByBomb`, `addToBatch` (all keyed by viewer and tier).
- `plinkathon/config.py` `EventSettings`: durations use `widget("duration")`; the dashboard renders new fields by itself.
- `plinkathon/app.py` `getHook`: the GET route for Streamer.bot's Fetch URL; it sets `source` to `hook` and has no source parameter.
- `plinkathon/static/dashboard.js` around line 784: Streamer.bot snippets on the API access tab.

### Established Patterns
- Old `settings.json` files must load with new defaults (`testOldSettingsKeepValuesAndTakeNewDefaults`).
- README recipes state version, date and "Not replayed" when a product was not run.
- camelCase, SPDX headers, no em dashes or horizontal rules, a test with every behaviour change.

### Integration Points
- README "Send events in", next to Streamer.bot and Twitch.
- `docs/handoff.md` backlog line on YouTube memberships and Kick subs, the status table and "Not verified yet".
- `docs/decisions.md`: next free number is 24.
- Phase ends with the frozen exe smoke test in PowerShell 5.1 and 7.

</code_context>

<specifics>
## Specific Ideas

- The roadmap asks for an importable Streamer.bot action. An import string has a product-defined format. Research must find out whether one can be produced and checked without the real product. If it cannot, do not ship a string that was never imported and call it importable: ship the code and exact steps, say so in the README, and queue the export and import check for the owner.
- `.planning/research/FEATURES.md` and `ARCHITECTURE.md` hold earlier Kick findings, with the variable names for single subs and resubs marked unverified.
- State in the README: no native receiver in v1, Streamer.bot must stay online and signed in with the Kick account connected on its website, and a gift whose card payment failed may still add balls and time, so correct the timer by hand.
- Never claim a live Kick event. None was run.

</specifics>

<deferred>
## Deferred Ideas

- Native Kick intake (KICK-04).
- Kicks (Kick's tipping currency) as custom events.
- Phase 6 UI review fixes (06-UI-REVIEW.md): separate from this phase.

</deferred>
