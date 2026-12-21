---
phase: 07-kick-through-streamer-bot
reviewed: 2026-12-20T00:00:00Z
depth: standard
iteration: 1
files_reviewed: 5
files_reviewed_list:
  - plinkathon/config.py
  - plinkathon/events.py
  - examples/streamerbotKick.cs
  - tests/test_kick.py
  - README.md
findings:
  critical: 0
  warning: 2
  info: 7
  total: 9
  necessity: 0
status: issues_found
---

# Phase 7: Code Review Report

**Reviewed:** 2026-12-20
**Depth:** standard
**Files Reviewed:** 5
**Status:** issues_found

## Summary

Reviewed the Kick intake lane (`kickSecondsPerSub`, `isKickSource`, `isTierless`, `dropBlankTier`, `batchKey`, `absorbEarlyRecipients`, the ledger skip), the Streamer.bot C# action, `tests/test_kick.py` and the README section "Kick, through Streamer.bot" with its source row and Gift bombs line, against CLAUDE.md invariants and the phase 7 context, research and summaries.

I found no defect in the Python intake. I tried these with throwaway scripts (kept in `build/`, gitignored), and each came out right:

* Recipients before, after and on both sides of a mass gift; more early recipients than the mass gift (the surplus stays a batch); exact absorb (batch deleted, budget 0); two mass gifts back to back with interleaved recipients (budgets add, total stays N1 + N2); budget expiry after the follow-up window (late recipients count, as documented); a duplicate mass gift id (dropped before absorb, budget untouched); mass gift of 1 (counts as a single, documented).
* Absorb gated off by `suppressBombChildren` false and by `giftBatchWindowMs` 0 (the documented 10 total).
* Lanes: tierless Kick, Kick with tier 1, other sources, and native Twitch all keep separate batches and budgets. `" KICK "`, `"Kick"` and `"kick"` share one lane.
* `groupGiftBatches` off: a tierless mass gift of 5 after 3 early singles splits into 5 balls of the Kick base each (450000 ms at base 90 s, no loss).
* Tier detection through the real `POST /api/events` (single and list): tier `null`, `""` and absent are tierless, `"2"` and `2` use tier rules, and queue replay never re-enters intake (drops store `baseMs`). `GET /api/hook` hard-codes `source` to `hook`, so it can never be Kick, and the README does not claim it can.
* Non-Kick behaviour: the batch key is `(user, tier, "")`, the same grouping as before; the ledger and budgets are untouched for other sources; the 88 tests in `test_kick.py`, `test_core.py` and `test_ledger.py` pass.

The findings below are in the C# recipe's failure handling, one README gap, and robustness and test-coverage items. None are Critical.

## Warnings

### WR-01: A rejected or failed post is logged at Info level, so a lost sub is easy to miss

**File:** `examples/streamerbotKick.cs:45-48`
**Issue:** After the POST, every HTTP answer is logged with `CPH.LogInfo`, including 401 (token needed, "Trust this PC" off), 413, 422 (for example a mass gift count above 10000, see IN-03) and 5xx. `return response.IsSuccessStatusCode` then returns false, but the Streamer.bot log shows the failure as the same grey Info line as a success. Only the transport exception path uses `LogError`. The README step 5 tells the streamer to check that log, and that is the only place a dropped event can be seen. A streamer who misses the one line loses a sub's time with no visible error. The 422 case also logs the whole validation body, which echoes the viewer name (`input`).
**Fix:**
```csharp
string body = response.Content.ReadAsStringAsync().GetAwaiter().GetResult();
if (!response.IsSuccessStatusCode)
{
    CPH.LogError("Plinkathon: " + (int)response.StatusCode + " for " + type + " x" + count + ". Check the token and that Plinkathon is running.");
    return false;
}
CPH.LogInfo("Plinkathon: " + type + " x" + count + " -> " + body);
```
Logging the status and the type and count, and leaving the viewer name and the raw body out of the error line, also covers IN-04.

### WR-02: The C# hard-codes port 8777 and the README never says to edit `url`

**File:** `examples/streamerbotKick.cs:13`, `README.md:106`
**Issue:** The action posts to `http://127.0.0.1:8777/api/events`. Plinkathon's port is configurable (`PLINKATHON_PORT`, `run.ps1 -Port`, and the exe falls back to a message "set PLINKATHON_PORT to another port" when 8777 is taken). A streamer on another port, or with Streamer.bot on a different PC, gets a connection error on every event, and the README only tells them about the `token` line. Line 106 even says "On the same PC no token is needed", which is true only for the default port and loopback host. The code comment above `token` mentions the token but nothing marks `url` as the second line to change.
**Fix:** Add a comment above `url` ("Change the port if you run Plinkathon on another one. From another PC use its address and set the token.") and one README sentence in the paragraph at line 106: "If Plinkathon is not on port 8777 on this PC, change the `url` line too."

## Info

### IN-01: The stored `source` keeps the sender's spelling, so `" KICK "` reaches outputs and templates unchanged

**File:** `plinkathon/events.py:82-83`, `plinkathon/events.py:224`
**Issue:** `isKickSource` ignores case and spaces, but the unit stores `encodable(event.source)` raw. I posted `source: "KICK "` and the drop came back with `source "KICK "` and Kick pricing. The README source row and the `{source}` template value say `kick`. Anyone filtering on `source == "kick"` downstream (a timer bot, a template) will miss events a script sent with different case. Invariant 6 is not affected.
**Fix:** In `receive`, store the canonical word when it matches: `"source": "kick" if isKickSource(event.source) else encodable(event.source)`. Keep the compare in `isKickSource`.

### IN-02: `CrossSourceLedger.keyFor` indexes `unit["source"]` while `sideOf` uses `unit.get("source")`

**File:** `plinkathon/events.py:146`, `plinkathon/events.py:156`
**Issue:** Both are static helpers on the same class and are meant to be called with the same unit dicts. Before this phase `keyFor` never read `source`, so a hand-built unit without it worked; now it raises `KeyError`. Real callers always set it (`receive`), and the suite passes, so this is a latent trap, not a live bug.
**Fix:** `isKickSource(unit.get("source") or "")`, matching `sideOf`.

### IN-03: The C# does not bound `count` to the API limit of 1 to 10000

**File:** `examples/streamerbotKick.cs:27`, `examples/streamerbotKick.cs:57-62`
**Issue:** `count` comes straight from Streamer.bot or the recipient count. `InboundEvent.count` accepts 1 to 10000, and I confirmed 10001 answers 422 for the whole event (`loc body/InboundEvent/count`), so a count above the limit is not clamped, it is lost (and only logged, see WR-01). The lower bound is handled (`count < 1` falls back to counting recipients, `Math.Max(found, 1)`). A mass gift above 10000 is not realistic on Kick, so this is robustness only.
**Fix:** `if (count > 10000) count = 10000;` after the switch.

### IN-04: Disposal and logging details in the C#

**File:** `examples/streamerbotKick.cs:14`, `examples/streamerbotKick.cs:39`, `examples/streamerbotKick.cs:45-47`
**Issue:** Small items, none causing wrong behaviour: `HttpRequestMessage` and `HttpResponseMessage` are not disposed (a `using` block would do it); the static `HttpClient` is created again each time the streamer presses Save and Compile (one client per compile, harmless at this volume); the viewer display name is written into the Streamer.bot log unsanitised (Kick names are restricted, so log injection is not practical, but the 422 body would echo any text). Thread safety is fine: the only shared state is the static `HttpClient` and read-only strings. Sync-over-async (`GetAwaiter().GetResult()`) matches Streamer.bot's own HTTP example and carries no deadlock risk on its action threads, which have no synchronisation context. A 10 second timeout blocks the action only if Plinkathon hangs; a closed Plinkathon refuses the connection at once.
**Fix:** Wrap in `using (var request = ...)` and `using (HttpResponseMessage response = ...)`. Apply the log change from WR-01.

### IN-05: README overstates one limit and omits one risk of the test step

**File:** `README.md:94`, `README.md:112`
**Issue:** (a) Line 112 says recipient gifts "add nothing when they arrive after it, or inside the gift grouping window before it". That holds only while **Ignore per-recipient gifts after a bomb** is on, and, for the "before" half, while **Gift grouping window** is above 0 (`testLateRecipientsAndTheSwitchOffAreKnownDoubleCounts` pins a total of 10 for both). Line 113 qualifies the follow-up window but neither line names the two settings. (b) Step 5 asks the streamer to press each trigger's test option once. Plinkathon cannot tell a test post from a real one, so each press queues a real ball and sends real time to every output, including a live timer. The Twitch recipe has the same shape, but this one tells the streamer to do it with no warning.
**Fix:** (a) Append "while Ignore per-recipient gifts after a bomb is on and the grouping window is above 0" to line 112. (b) Add "Each test adds a real ball and sends its time to your outputs, so do it before you go live or turn the outputs off" to step 5.

### IN-06: Tier detection depends on `model_fields_set`, so a round trip or unusual tier values price at tier rules

**File:** `plinkathon/events.py:34-37`, `plinkathon/events.py:39-48`
**Issue:** Checked, no live path reaches this today. A Kick `InboundEvent` rebuilt with `model_validate(event.model_dump())` or `model_validate_json(event.model_dump_json())` loses "not sent" (the dump carries `tier: "1"`), so it is priced at `secondsPerSub`, not the Kick base. Nothing in the app does that (no `model_copy`, `model_dump` or re-validation of an event exists; `model_copy` keeps the set). Separately, any non-blank tier value counts as sent: `0`, `false`, `"tier"`, `"kick"` and `"x"` all normalise to tier 1 and use the tier 1 base, not the Kick base. A hand-written script that sends `"tier": "none"` for Kick gets the wrong price silently. Both are narrow; the summaries already say a tier on a Kick event uses tier rules.
**Fix:** Leave the code. Add a sentence to the README source row: "`kick` with any `tier` value, even an unknown one, uses the tier rules", and keep the round trip in mind if a future change rebuilds events.

### IN-07: Test gaps around the new budget and lane logic

**File:** `tests/test_kick.py:133-211`
**Issue:** The probes above all passed, but no test pins them: two mass gifts back to back (budgets add, and the early batch of the second is taken while the first has budget left), budget expiry after `bombSuppressSeconds`, a mass gift repeated with the same `id` (dropped before absorb), `groupGiftBatches` off with a tierless mass gift, and a lane check with `" KICK "` against `"kick"` (only the base price test uses the spaced spelling). `testRecipeShapedKickEventsDropWithTheKickBase` waits in `while len(landed) < 4` with no bound, so a regression that loses a drop hangs the run instead of failing it (the same pattern exists elsewhere in the suite, so this is not new). `testReadmeKickRecipeNamesRealThings` only checks that names appear in the section, which a mention in a sentence about something else would also satisfy.
**Fix:** Add three short `Tally` tests (two mass gifts with interleaved recipients totalling N1 + N2, a late recipient after `61000` ms counting, the duplicate id leaving `bombBudget` unchanged) and put a loop counter or `time.time()` deadline in the websocket wait.


_Reviewed: 2026-12-20_
_Reviewer: Claude (gsd-code-reviewer)_
_Depth: standard_

## Disposition

Recorded after the fix pass, 2026-12-20.

| Finding | Outcome |
|---------|---------|
| WR-01 | fixed: a refused event is logged as an error with its status, without the viewer name |
| WR-02 | fixed: a comment in the file and a README line name the port |
| IN-01 | fixed: a Kick source is stored as `kick`, with a test that failed first |
| IN-02 | fixed: `keyFor` reads the source with a default |
| IN-03 | fixed: count is capped at 10000 in the action |
| IN-04 | fixed for disposal; one HttpClient per compile is accepted, and the name stays in the success line because the owner's live check reads it |
| IN-05 | fixed: the README names the switch and warns that a test sends real time |
| IN-06 | open: any tier text that is not blank counts as sent; the shipped action sends none |
| IN-07 | partly: back to back mass gifts and the spelling are pinned; expiry and the unbounded test loop stay as they are |
