# Phase 7: Kick through Streamer.bot - Research

**Researched:** 2026-12-20
**Domain:** Streamer.bot Kick triggers feeding the existing `/api/events` intake; a tierless Kick base time; counting a mass gift once
**Confidence:** HIGH on variable names and intake behaviour, LOW on which Kick triggers fire together (undocumented), HIGH that no honest import string can be shipped now

<user_constraints>
## User Constraints (from CONTEXT.md)

### Locked Decisions

#### Assumed in autonomous session
These are owner-facing choices taken with the recommended option. Each is queued for confirmation in `.planning/HUMAN-QUEUE.md`.
- A Kick event is recognised by `source` equal to `kick` (case ignored) on `POST /api/events`. The field exists already; the recipe sends it. **Reversibility:** costly, because imported Streamer.bot actions send that exact word.
- One new setting on the Subs and gifts tab: a base time per Kick sub, a duration, default 60 seconds like the tier 1 base time. It is independent of the tier 1 base time and the tier multipliers. **Reversibility:** costly, because the field name is saved in `settings.json`.
- An event from Kick with no tier is worth exactly that base time times its count. The happy hour multiplier still applies, because its description says it applies to every event. An event from Kick that does carry a tier uses the normal tier rules.
- Kick resubs follow the existing "Resubs drop a ball" switch. No Kick-only switch.
- The recipe is a README section beside the Streamer.bot and Twitch ones. The full step by step page belongs to phase 07.1.

#### Decided autonomously
- [Intake] Q: "Can a Kick sub and a Twitch sub from the same name merge?" -> Selected: "No. The cross-source ledger is Twitch against a bot reporting the same Twitch sub, so Kick events never enter it, and gift batches and bomb budgets keep Kick apart from other sources" (local change in events.py with tests)
- [Intake] Q: "How is a mass gift counted once?" -> Selected: "The existing bomb rule: the mass gift is one batch of N, and its per-recipient gifts are eaten inside the follow-up window; tested with a mass gift plus N recipient events" (existing code path)
- [Recipe] Q: "What does the importable action send?" -> Selected: "A POST to /api/events with JSON built safely from the trigger's variables, so a name with quotes or an ampersand cannot break it" (the action is one file, replaceable)
- [Testing] Q: "How is it tested?" -> Selected: "Through FastAPI with payloads shaped like the recipe's, plus pure intake tests; the record says documentation or real trigger for every variable name" (test-only code)

### Claude's Discretion
- The setting's name, title and description, following the schema-first pattern in `config.py`.
- Whether the dashboard's API access tab gets a Kick snippet.
- Order handling if a recipient event arrives before the mass gift event, based on what research finds.

### Deferred Ideas (OUT OF SCOPE)
- Native Kick intake (KICK-04).
- Kicks (Kick's tipping currency) as custom events.
- Phase 6 UI review fixes (06-UI-REVIEW.md): separate from this phase.
</user_constraints>

<phase_requirements>
## Phase Requirements

| ID | Description | Research Support |
|----|-------------|------------------|
| KICK-01 | Streamer can follow a README recipe that sends Kick subs, resubs and gifts from Streamer.bot to the board | Variable names read from the docs source (Q1). One compile-checked Execute C# Code action (Q4). No honest import string can be made now, so the recipe is C# source plus UI steps and an owner export task (Q3) |
| KICK-02 | Kick events, which carry no tier, get a base time the streamer can set | `model_fields_set` tells "tier not sent" from tier 1 with no model change; `kickSecondsPerSub` in `EventSettings`; `baseMsFor` branch (Q5) |
| KICK-03 | A Kick mass gift counts once | Probed against the current intake: mass gift first already counts once; recipients first double counts, so absorb early recipients (Q2, Q5) |
</phase_requirements>

## Summary

Streamer.bot has four Kick triggers that matter: Subscription, Resubscription, Gift Subscription and Mass Gift Subscription. I read their variable lists from the documentation source, not the rendered page, because the rendered page collapses the shared user variables. None carries a tier, an anonymous flag, a "from a mass gift" flag, or any id. The viewer is `user` (display name) and `userName` (login). Mass gift has `count` (added in 1.0.5) and `recipient.#.userName`. Whether Streamer.bot fires the per-recipient Gift Subscription trigger alongside the Mass Gift trigger, and whether a gift recipient also fires Subscription, is not documented anywhere I could read. The intake therefore has to tolerate both orders of mass gift and recipients, and only mass gift first works today.

An importable Streamer.bot action cannot be shipped honestly now. The format is a base64 string holding the four ASCII bytes `SBAE` followed by gzip-compressed JSON; I decoded three official examples and the structure is clear. But the integer `type` of each Kick trigger is documented nowhere, and I cannot run Streamer.bot to prove an import is accepted. Ship the C# source (compile-checked here against stubs, C# 7.3) and exact UI steps, say so plainly in the README, and queue an export-and-check task for the owner.

The intake change is small. `InboundEvent.model_fields_set` already knows whether `tier` was sent, so no default changes. A Kick event with no tier gets `unit["tierless"]`, `baseMsFor` prices it with a new `kickSecondsPerSub`, and the stored tier stays `"1"` so queue.json, results, templates and the overlay need no change. Kick gets its own lane in the batch and bomb-budget keys and is excluded from the cross-source ledger (today a Kick sub and a native Twitch sub from the same name merge, which I confirmed by running it).

**Primary recommendation:** Use `source=kick` plus an omitted `tier`, price it in `baseMsFor`, key batches and budgets by a Kick lane, skip the ledger for Kick, absorb recipient gifts that arrive before their mass gift, ship C# plus steps (not a string), and send no `id`.

## Architectural Responsibility Map

| Capability | Primary Tier | Secondary Tier | Rationale |
|------------|-------------|----------------|-----------|
| Kick event delivery to the PC | Streamer.bot (external) | Kick webhooks via the Streamer.bot website integration | Kick only delivers by public webhook; Streamer.bot relays them (earlier research, ARCHITECTURE.md) |
| Mapping a trigger to `InboundEvent` JSON | Streamer.bot Execute C# Code (external) | none | The only place that knows the trigger variables |
| Telling "no tier" from tier 1 | API / Backend (`InboundEvent`) | none | Pydantic already records which fields were sent |
| Pricing a tierless Kick event | API / Backend (`baseMsFor`) | Settings schema (`EventSettings`) | Pure intake maths; the dashboard renders the schema |
| Counting a mass gift once | API / Backend (`EventIntake`) | none | Batches and bomb budgets live there |
| Kick versus Twitch merge | API / Backend (`CrossSourceLedger.keyFor`) | none | The ledger already decides who may merge |
| Setting UI | Browser (dashboard renders schema) | API | No hand-built form: `Field(title, description, widget("duration"))` |
| Recipe, limits, steps | README | `docs/handoff.md` | Docs only |

## Standard Stack

### Core
| Library | Version | Purpose | Why Standard |
|---------|---------|---------|--------------|
| pydantic | 2.14.4 (installed in the repo venv) | `model_fields_set` to detect an unsent tier | Already the model layer; no new dependency |
| FastAPI | existing | `POST /api/events` unchanged | No new endpoint (CONTEXT) |
| pytest | 9.2.0 (venv) | Tests | Existing |

### Supporting (inside Streamer.bot, not installed by this repo)
| Library | Version | Purpose | When to Use |
|---------|---------|---------|-------------|
| `System.Net.Http.HttpClient` | .NET Framework 4.x in Streamer.bot | POST the event | Fetch URL is GET only |
| `Newtonsoft.Json` | bundled with Streamer.bot | `JsonConvert.SerializeObject` escapes names | Official `http-post` example uses it; reference `.\Newtonsoft.Json.dll` appears in an official import |

### Alternatives Considered
| Instead of | Could Use | Tradeoff |
|------------|-----------|----------|
| C# POST | Fetch URL to `/api/hook` with `source=kick` | No C# needed, but `getHook` has no source parameter (change to a public route), the token must sit in the URL, and `%user%` encoding is unverified. Contradicts the CONTEXT decision, so not chosen |
| Newtonsoft | Hand-written JSON escaping | Roughly 8 lines and easy to get wrong for control characters. Do not hand-roll |
| Detect via `tier: str \| None = None` | `model_fields_set` | Changing the default alters the OpenAPI schema and every `event.tier` reader. `model_fields_set` changes nothing for other sources |

**Installation:** none. No package is added to the repo.

**Version verification:** pydantic 2.14.4 and pytest 9.2.0 were read from the venv this session (`pydantic.VERSION`, `pytest --version`). Newtonsoft and System.Net.Http are Streamer.bot's, not ours.

## Package Legitimacy Audit

No external package is installed by this phase, so the legitimacy gate has nothing to check. `Newtonsoft.Json` is referenced from inside Streamer.bot's own folder (`.\Newtonsoft.Json.dll` in the official `wsgs.utils.json.parse.sb` example, decoded this session) and is not a dependency of the repo.

**Packages removed due to [SLOP] verdict:** none
**Packages flagged as suspicious [SUS]:** none

## Q1: Streamer.bot Kick variables (the answer)

All of this was read from the documentation source on `main` of `github.com/streamerbot/docs` on 2026-12-20, raw files under `streamerbot/3.api/`. The rendered pages at `docs.streamer.bot/api/triggers/kick/subscriptions/*` carry the same data but collapse the shared groups ("View 10 additional variables", "View 4", "View 8"), which is why the first read of them missed the names. Last commit touching the four trigger pages: `c6c0c1f94f` on 2026-05-23. Last commit touching the shared Kick variable files: `538dbedbe3` on 2026-06-03. The rendered pages show no date or version. `[VERIFIED: raw.githubusercontent.com/streamerbot/docs/main, read this session]`

### Shared by all four triggers (`commonVariables: KickBroadcaster, KickUser`)

Kick User (`.variables/kick/KickUser.md`), verbatim names and descriptions:

| Variable | Type | Description (quoted) |
| :-- | :-- | :-- |
| `user` | string | "The display name of the user" (example `KickUser123`) |
| `userName` | string | "The login name of the user" (example `kickuser123`) |
| `userId` | string | "Unique user identifier" |
| `userType` | string | "Streaming service of this user" (example `kick`) |
| `userGroups` | string | "Comma-delimited list of groups the user is in" |
| `isSubscribed` | boolean | "Is this user subscribed?" |
| `isModerator` | boolean | "Is this user a moderator?" |
| `userPreviousActive` | DateTime | "When was this user last active?" |

Kick Broadcaster: `broadcastUser`, `broadcastUsername`, `broadcastUserId`, `broadcastUserProfileImage`.

General (all triggers): `actionId`, `actionName`, `runningActionId` ("The unique ID of this running action instance within the queue"), `queueName` (version 1.0.5), `actionQueuedAt`, `triggerId`, `triggerName`, `triggerCategory`, `__source` ("requires C# to access"), `eventSource`.

### Per trigger

| Trigger | Own variables (verbatim names) | Notes |
| :-- | :-- | :-- |
| Subscription | `expiresAt` (DateTime, "Subcription expiration timestamp (subscribedAt + 1 month)"), `duration` (number), `monthsSubscribed` (number), `badgeCount` (number), `badge` (List with `badge.#.id`, `badge.#.name`, `badge.#.info`) | No `subscribedAt` here |
| Resubscription | the same five as Subscription | The page title in the source is "Gift Resubscription", a docs typo; its description reads "Trigger for a Kick Resubscription" |
| Gift Subscription | `recipient.userName`, `recipient.userLogin`, `recipient.userId`, `recipient.profilePicture`, `recipient.platform`, `subscribedAt` (DateTime), `expiresAt` | One recipient |
| Mass Gift Subscription | `recipient.#.userName`, `recipient.#.userLogin`, `recipient.#.userId`, `recipient.#.profilePicture`, `recipient.#.platform` ("# is a number starting at 0"), `subscribedAt`, `expiresAt`, `count` ("The number of subs that were gifted", `version: 1.0.5`) | Also a trigger parameter `Range` (a count filter) |

### What is not there (verified absent in all four files plus the shared files)

- No tier variable. Kick subs carry no tier, as CONTEXT says.
- No anonymous variable on the trigger pages. The WebSocket event schemas for Kick gift and mass gift (`docs.streamer.bot/api/websocket/events/kick/gift-subscription` and `.../mass-gift-subscription`) do carry `isAnonymous` ("Indicates whether the gift was anonymous") and allow `user` to be null. Whether `isAnonymous` is also an argument inside an action is not documented. `[CITED: docs.streamer.bot websocket pages, fetched 2026-12-20]`
- No "this gift is part of a mass gift" flag. Twitch has `fromGiftBomb`; Kick has nothing equivalent.
- No message id. See Q6.
- The WebSocket Subscription schema has no gift or recipient field either, so a recipient's Subscription event cannot be told apart by a flag.

### Version facts

- `count` on Mass Gift: the docs file says `version: 1.0.5`. The v1.0.5 changelog page is marked "Upcoming Release" and "Early-Access Release (Beta)" with no date and lists "Add missing `%count%` to `Kick Mass Gift Subscription` trigger" and "Add `%count%` argument to `Kick Mass Gift Subscription` trigger test method". The v1.0.7 page, "August 06, 2026", repeats those lines. Pages for 1.0.6 and 1.0.8 returned 404, so 1.0.7 is the newest I could confirm. Recipe minimum: Streamer.bot 1.0.5. The C# below falls back to counting `recipient.N.userName` so an older build still works. `[CITED: streamer.bot/changelogs/v1.0.5, /v1.0.7]`
- Kick's own webhook payloads (what Streamer.bot receives): `channel.subscription.new` and `.renewal` carry `broadcaster`, `subscriber`, `duration`, `created_at`, `expires_at`; `channel.subscription.gifts` carries `broadcaster`, `gifter`, `giftees` (array), `created_at`, `expires_at`, no `duration`. User objects have `is_anonymous`, and when it is true `user_id`, `username` and the rest are null. None of the three has an id field in the body. `[CITED: docs.kick.com/events/event-types.md, fetched 2026-12-20]`

### Anonymous gifts, what to send

The trigger gives no flag, so the recipe sends `user: "anonymous"` when `user` is empty or missing (and also when `isAnonymous` is true, tried as a harmless extra). `InboundEvent.user` is `Field("anonymous", ...)` and intake already maps an empty name to `anonymous` (`encodable(event.user).strip() or "anonymous"`, events.py line 186), but a JSON `null` would fail validation, so the C# must never send null.

## Q2: Which triggers fire together, and what the intake must tolerate

**Documented:** nothing. The docs list the four triggers independently and never say Gift Subscription fires per recipient, never say Mass Gift also fires it, and never say a gift recipient fires Subscription. Kick's webhook docs list `channel.subscription.gifts` with a `giftees` array and also never say whether `channel.subscription.new` fires per giftee. Kick's issue tracker has reports about wrong `expires_at` for gifted and new subs (issue 368, April 2026) but nothing about overlap. Searches for community reports found none. `[VERIFIED: absence checked in the four trigger files, the Kick guide, docs.kick.com event-types, KickDevDocs issue 368]`, so treat the answer as **unknown**, confidence LOW, and design for every order. The strongest hint is structural: Kick has a separate `gifts` event with a `giftees` array, which maps naturally to one Mass Gift trigger carrying `recipient.#`, so a single gift (`giftees` of length 1) probably maps to Gift Subscription. `[ASSUMED]`

How the current intake treats each possibility. I ran every row against `EventIntake.receive` this session with `source="kick"`, default settings, a gift of 5 by "Gifter":

| Case | Today (verified by running) | Double counts? | After the planned change |
| :-- | :-- | :-- | :-- |
| Mass gift only | one unit, count 5 | no | same |
| Mass gift, then 5 recipient gifts whose `user` is the gifter | mass `accepted`, children `suppressed` (budget 5), total 5 | no | same |
| 5 recipient gifts, then the mass gift (window 1500 ms) | 5 `batched`, mass `accepted`, total **10** | **yes** | the open batch is absorbed into the mass gift, total 5 |
| 5 recipient gifts with the batch window 0, then the mass gift | all `accepted`, total **10** | yes | still 10: documented limit, needs a window above 0 |
| Recipient gifts that already flushed (more than 1500 ms earlier), then the mass gift | double | yes | still double: cannot retract a dropped ball. Documented limit |
| Mass gift, then children, with "Ignore per-recipient gifts after a bomb" off | total 10 | yes | the owner chose that; README says so |
| Gift events whose `user` is the recipient (if Streamer.bot fills `user` that way) | each recipient is its own key, total 10 | yes | not fixable in intake. The recipe sends `user` for the gifter; the owner's live check confirms |
| Mass gift of count 1 and a single gift for the same sub | both `batched`, total **2** | yes | not fixable without a marker. Open question 3 |
| Gift recipients also fire Subscription (`type: sub`, `user` = recipient) | each counts 1 | yes, N extra | **not handled**, see below |
| Kick sub then native Twitch sub with the same name within a minute | second is `duplicate`, total 1 (the Twitch sub is lost) | wrongly merges | never merge: Kick skips the ledger |
| Other-source bomb of 5, then Kick singles for the same gifter | Kick singles `suppressed` by the other source's budget | wrongly eaten | a Kick lane in the keys keeps budgets apart |

**Decision for the plan (Claude's discretion item):**
1. Mass gift first: no change needed beyond the Kick lane.
2. Recipients first: build `absorbEarlyRecipients` (about 12 lines, Q5). It is cheap, local to the Kick lane, and turns the one reorder that doubles within the batch window into a correct count. Gate it on `cfg.suppressBombChildren`.
3. Gift recipients firing Subscription: **do not build recipient memory in v1.** It needs a new `recipients` field on the API, a name memory with expiry, and symmetric credit handling, all resting on an unverified premise. State it in the README as an unverified risk, queue a live check ("send a 3 gift on a test channel, then read Streamer.bot's action history for which triggers ran"), and record the design sketch below in `docs/handoff.md` so it can be added if the check shows double firing: the C# sends `recipients` (names), intake keeps `giftRecipients[name.lower()] = expiresAt` for 60 s, a Kick `sub` whose name is in it is `suppressed` once, and a gift naming a recipient who just counted as a Kick sub reduces its count by one (safe because a Kick sub and a Kick gift share the same base time).

## Q3: Import strings

**Format `[VERIFIED: decoded three official examples this session]`:** the docs call it "a UUEncoded string". It is not. It is standard base64 whose first four decoded bytes are the ASCII text `SBAE`, followed by a gzip stream (`1f 8b 08`) of UTF-8 JSON. I decoded `chatbot-commands.sb`, `wsgs.utils.curl.sb` and `wsgs.utils.json.parse.sb` from `streamerbot/4.examples/.imports/` with `base64.b64decode`, dropped 4 bytes, `gzip.decompress`, `json.loads`. Every one has the same envelope:

```
{"meta": {"name","author","version","description","autoRunAction","minimumVersion"},
 "data": {"actions","queues","commands","websocketServers","websocketClients","timers"},
 "version": 23, "exportedFrom": "1.0.4", "minimumVersion": "1.0.0-alpha.1"}
```

An action holds `id`, `queue` (all zeros GUID for the default), `enabled`, `excludeFromHistory`, `excludeFromPending`, `name`, `group`, `alwaysRun`, `randomAction`, `concurrent`, `triggers`, `subActions`, `collapsedGroups`. A trigger is `{"id","type": <int>,"enabled","exclusions":[]}` (the curl example has `"type": 702`, the chatbot example `401`). The Execute C# Code sub-action is `{"name","description","references":[...],"byteCode":"<base64 of the C# text>","precompile":false,"delayStart":false,"saveResultToVariable":false,"saveToVariable":"","id","weight":0.0,"type":99999,"parentId":null,"enabled":true,"index":0}`. Observed `references` values: `C:\Windows\Microsoft.NET\Framework64\v4.0.30319\mscorlib.dll`, `...\System.dll`, `.\Newtonsoft.Json.dll`. A "Streamer.bot import is too old" FAQ exists (`faq/28.old-import.md`), so import versions are enforced.

**Can one be generated without the product?** The bytes, yes: it is a dozen lines of Python and it round-trips (decode and compare the C# text). **Can it be validated?** Only structurally, against three samples. Two things block an honest "importable" claim:
1. The integer `type` of the four Kick triggers is not in the documentation (searched the whole docs repo: the `EventType` enum lists names only, `KickSubscription`, `KickResubscription`, `KickGiftSubscription`, `KickMassGiftSubscription`, with no numbers). A guessed number would import as a different trigger or none.
2. Nothing here can show real Streamer.bot accepts the string. Format version 23 comes from an 1.0.4 export and the owner's version may differ.

**Verdict:** do not ship an import string now, and do not ship one with no triggers either (never imported, same problem). The README says: "There is no import string yet. Build the action from the steps below (about five minutes)." Fallback deliverables:
- `examples/streamerbotKick.cs`, the one source of truth, with the SPDX line as a comment.
- README steps with exact UI paths, each marked as taken from documentation and not run.
- A HUMAN-QUEUE `verify` item for the owner: build the action from the README, press the trigger's Test option (UI wording unverified), check Streamer.bot's log line and the Plinkathon feed, then Export (top toolbar), right-click the action > Add to Export, set Name and Version and leave Author as a generic word, **Export to Clipboard**, and paste the string into a file `docs/streamerbot/plinkathon-kick.sb`. `[CITED: docs.streamer.bot/guide/import-export, source 2.guide/01.core/09.import-export.md]`
- Once the owner supplies a real export, add one test that decodes it and asserts the C# in it equals `examples/streamerbotKick.cs` and that the four trigger `type` values are present. Scrub the export for names before it is committed (phase 8 scan covers `.planning/` and tracked files).

Risk if shipped anyway: a broken import, or worse an action that imports but sits on the wrong trigger and silently never fires. For a subathon that is lost time and no error. Honest fallback wins.

## Q4: The C# action

**Documented API `[VERIFIED: docs source files read this session]`:**
- `CPH.TryGetArg<T>(name, out T value)`: "best practice fetch args"; "Do not access the `args` property directly" (`0.guide/1.variables.md`, `try-get-arg.md`, since 0.2.3).
- `CPH.GetEventType()` returns `EventType`; the page says it fetches `__source`. The enum contains `EventType.KickSubscription`, `EventType.KickResubscription`, `EventType.KickGiftSubscription` and `EventType.KickMassGiftSubscription` (`5.enums/event-type.md`, lines 341, 343, 345, 351). This is how one action knows which trigger ran it: bind all four triggers to the one action and switch on the enum.
- `CPH.LogInfo`, `CPH.LogWarn`, `CPH.LogError` (all used in official examples).
- Minimum class shape: `public class CPHInline { public bool Execute() { ... return true; } }`; returning false stops further sub-actions.
- HttpClient: official example `4.examples/http-post.md`, a `private static readonly HttpClient`, a `StringContent(json, Encoding.UTF8, "application/json")`, `.GetAwaiter().GetResult()`, `JsonConvert.SerializeObject`. The "Using HTTPClient" recipe page itself is marked work in progress. Never `async void`.
- References: the dialog has a **Find Refs** button that "attempt to automatically find some common references based on your using directives", and the References pane takes manual additions by right-click (`0.guide/0.intro.md`, `5.debugging.md`). Needed: `System.Net.Http.dll` and `Newtonsoft.Json.dll`. `C:\Windows\Microsoft.NET\Framework64\v4.0.30319\System.Net.Http.dll` exists on this PC. `[VERIFIED: ls]`

**JSON escaping:** `JsonConvert.SerializeObject(new { type, user, count, source = "kick" })` escapes quotes, ampersands and control characters. The Plinkathon side then treats `user` as plain text (events.py `encodable`).

**Token:** the README says "On the same PC, requests to 127.0.0.1 or localhost need no token". `security.py` `isLocal` needs a loopback client address, a Host of `127.0.0.1`, `localhost` or `[::1]` (with optional port), no forwarded headers, and no `Origin: null`. An HttpClient POST to `http://127.0.0.1:8777/api/events` sends none of the blocked headers, so it passes while "Trust this PC" (`allowLocalWithoutToken`, default True) is on. If it is off or a tunnel is used, paste the API token into the `token` line; the code sends `Authorization: Bearer <token>`, one of the three forms `presentedToken` accepts. `[VERIFIED: plinkathon/security.py lines 46-62]`

**Smallest correct code, compile-checked** with Roslyn (dotnet SDK 10.0.404 `csc.dll`, `-langversion:7.3`) against the .NET Framework 4 reference DLLs, with stubs for `CPH`, `EventType` and `JsonConvert`. It compiled with no warnings after the final edit. That proves syntax and that the HttpClient calls exist in .NET Framework 4; it does **not** prove Streamer.bot's own compiler, `GetEventType` returning the Kick values, `TryGetArg<int>("count")` converting, or that `isAnonymous` is an argument. Not run against Streamer.bot.

```csharp
// SPDX-License-Identifier: AGPL-3.0-or-later
using System;
using System.Net.Http;
using System.Text;
using Newtonsoft.Json;

public class CPHInline
{
    // Leave empty for Plinkathon on this PC. Paste the API token here only if "Trust this PC" is off.
    private static readonly string token = "";
    private static readonly string url = "http://127.0.0.1:8777/api/events";
    private static readonly HttpClient client = new HttpClient { Timeout = TimeSpan.FromSeconds(10) };

    public bool Execute()
    {
        string type;
        int count = 1;
        switch (CPH.GetEventType())
        {
            case EventType.KickSubscription: type = "sub"; break;
            case EventType.KickResubscription: type = "resub"; break;
            case EventType.KickGiftSubscription: type = "gift"; break;
            case EventType.KickMassGiftSubscription:
                type = "gift";
                if (!CPH.TryGetArg("count", out count) || count < 1) count = CountRecipients();
                break;
            default:
                CPH.LogWarn("Plinkathon: this action only handles the four Kick subscription triggers");
                return false;
        }

        CPH.TryGetArg("user", out string user);
        CPH.TryGetArg("isAnonymous", out bool isAnonymous);
        if (isAnonymous || string.IsNullOrWhiteSpace(user)) user = "anonymous";

        string json = JsonConvert.SerializeObject(new { type, user, count, source = "kick" });
        var request = new HttpRequestMessage(HttpMethod.Post, url) { Content = new StringContent(json, Encoding.UTF8, "application/json") };
        request.Headers.ExpectContinue = false;
        if (token != "") request.Headers.TryAddWithoutValidation("Authorization", "Bearer " + token);

        try
        {
            HttpResponseMessage response = client.SendAsync(request).GetAwaiter().GetResult();
            string body = response.Content.ReadAsStringAsync().GetAwaiter().GetResult();
            CPH.LogInfo("Plinkathon: " + type + " x" + count + " from " + user + " -> " + (int)response.StatusCode + " " + body);
            return response.IsSuccessStatusCode;
        }
        catch (Exception error)
        {
            CPH.LogError("Plinkathon: could not reach " + url + ": " + error.Message);
            return false;
        }
    }

    private int CountRecipients()
    {
        int found = 0;
        while (CPH.TryGetArg("recipient." + found + ".userName", out string name)) found++;
        return Math.Max(found, 1);
    }
}
```

Design notes for the plan: no `tier` is sent (that is the point); no `id` is sent (Q6); it logs the response body so the owner sees `{"results":["accepted"]}`, `batched`, `suppressed` or `duplicate` in the Streamer.bot log, which is also the live verification aid; `ExpectContinue = false` avoids a 100-continue round trip that .NET Framework adds to POSTs by default `[ASSUMED]`. The `user` of the Gift and Mass Gift triggers is assumed to be the gifter, because the trigger pages list the shared Kick User group plus `recipient.*` and the WebSocket schema names the two fields `user` and `recipient`. `[ASSUMED]`, confirm live.

UI steps for the README (menu wording taken from the docs' sub-action path `Core > C# > Execute C# Code` and trigger paths `Kick > Subscriptions`; labels not run, say so):
1. In Streamer.bot sign in at the bottom left, open Platforms > Kick, log in the Broadcaster Account, and connect the same Kick account on the Streamer.bot website (Account Settings > Connections). Streamer.bot must stay online and signed in. `[CITED: docs.streamer.bot/guide/platforms/kick]`
2. Actions tab: add an action named `Plinkathon Kick`.
3. Add four triggers: Kick > Subscriptions > Subscription, Resubscription, Gift Subscription, Mass Gift Subscription.
4. Add a sub-action Core > C# > Execute C# Code, paste the code, click Find Refs, then Save and Compile. If Find Refs misses them, add `System.Net.Http.dll` and `Newtonsoft.Json.dll` in the References pane.
5. Use each trigger's test option once and read the Streamer.bot log and the Plinkathon feed.

## Q5: The intake change

### Telling "no tier" from tier 1

`[VERIFIED: plinkathon/events.py lines 24, 34-37, 71-78]`: `tier: str = "1"`, validator `normalizeTier` runs `mode="before"`, and `normalizeTier(None)` and `normalizeTier("")` both return `"1"`. Pydantic does not run a field validator on a default, but a missing tier and a sent `"1"` look identical after validation. I checked on the installed pydantic 2.14.4:

```
InboundEvent(source='kick', user='x')                    -> tier '1', 'tier' in model_fields_set: False
InboundEvent(source='kick', user='x', tier='1')          -> tier '1', True
validate({'tier': None}) and validate({'tier': ''})      -> tier '1', True
```

So `"tier" in event.model_fields_set` is the signal. Blank values count as sent, which would make a hand-written recipe that posts `"tier": ""` fall back to tier 1 rules (a safe default: the two bases are both 60 s unless changed). To keep "blank means not sent", add a `model_validator(mode="before")` that drops `tier` when it is `None` or blank. That is a three line change and does not alter any non-Kick result, because a blank tier was already tier 1. Recommended.

### Where the Kick base applies

`baseMsFor(unit, cfg)` (events.py lines 90-93) is the only place a unit's base time is computed (`planDrops` calls it). Add, after the `custom` branch:

```python
if unit.get("tierless"):
    return int(cfg.kickSecondsPerSub * unit["count"] * cfg.globalMultiplier * 1000)
```

`unit["tierless"]` is set in `receive`: `isKickSource(event.source) and not event.hasTier`. `unit.get` keeps `tests/test_core.py::testPlanDropsGroupedVsSplit` and `testBaseMsUsesTierAndHappyHour` passing, because those units lack the key. The happy hour multiplier applies (CONTEXT). Tier multipliers and `secondsPerSub` do not.

New setting, right after `primeMultiplier` in `EventSettings` (config.py line 198):

```python
kickSecondsPerSub: float = Field(
    60, ge=0, title="Base time per Kick sub",
    description="Kick sends no tier. A Kick sub, resub or gift with no tier is worth this, times its count.",
    json_schema_extra=widget("duration"),
)
```

The dashboard renders it with no JS change. Old files: `testOldSettingsKeepValuesAndTakeNewDefaults` is generic and `testSettingsFrom020LoadUnchanged` only checks old keys exist in the new dump, so a new field with a default does not break either `[VERIFIED: tests/test_sounds.py lines 405-444]`. Add one explicit assertion that an old file loads `kickSecondsPerSub == 60`.

### Effects on queue.json, results, templates, overlay

Keep `unit["tier"] = "1"` for a tierless Kick event (do not invent a tier called `kick`). Then:
- `makeDrop` copies `tier` ("1"), `source` ("kick"), `count` and the rolled `baseMs`; `tierless` is not copied, so `queue.json` has no new key and a restart replays the same persisted result (invariant 2).
- Results and `/ws`: `tier: "1"`, `source: "kick"`. Templates keep `{tier}` as "1, 2, 3 or prime" and `{source}` gives "kick" for anyone who wants to tell them apart (README line it).
- Overlay: `overlay.js` lines 287-288 and 661-666 key on `"2"`, `"3"` and `"prime"`, so a Kick ball looks like a tier 1 ball and the feed says "subbed" or a gift line. Dashboard line 229-230 likewise. No JS change.
- `engine.testOutput` (line 403) uses `secondsPerSub` for the Send test sample: unchanged.
- The tier 1 helper sentence in `dashboard.js` `updateEv` (line 642) is unchanged; no test reads `evBox`.

### Keeping Kick out of the ledger and in its own lane

- `CrossSourceLedger.keyFor` (lines 119-126): return `None` when `isKickSource(unit["source"])`. Kick events then skip `consume` and `credit`, so a Kick sub never merges with a Twitch sub (probe above shows today they do).
- Add module helper `isKickSource(source: str) -> bool: return source.strip().lower() == "kick"`. `unit["source"]` is `encodable(event.source)` and is not lowercased, and `sideOf` compares `== "twitch"` exactly, so the helper does the case-insensitive match once.
- Batch and bomb keys. Today `key = (unit["user"].lower(), unit["tier"])` (line 193) feeds `recordBombBudget`, `route`, `eatenByBomb`, `addToBatch`, `openBatches` and `bombBudget`, all typed `tuple[str, str]`. Change to `(user.lower(), tier, lane)` with `lane = "kick" if isKick else ""` and retype to `tuple[str, str, str]`. No test reads `openBatches` or `bombBudget` keys (grep of `tests/`), so no existing test changes.

### `absorbEarlyRecipients`

```python
def absorbEarlyRecipients(self, key: tuple[str, str, str], bombCount: int) -> int:
    """Kick: recipient gifts that came before their mass gift sit in an open batch. They belong to it."""
    batch = self.openBatches.get(key)
    if not batch:
        return 0
    taken = min(batch["unit"]["count"], bombCount)
    batch["unit"]["count"] -= taken
    if batch["unit"]["count"] == 0:
        del self.openBatches[key]
    return taken
```

In `receive`, when `isKick and event.type == "gift" and event.count > 1 and cfg.suppressBombChildren`, call it before `recordBombBudget` and pass `early` so the budget becomes `count - early` (the children still to come). The mass gift stays one unit of N, so the success criterion "one batch worth N subs" holds.

### Function and test inventory

Source that changes:
- `plinkathon/events.py`: `InboundEvent` (add a `hasTier` property and the blank-tier `model_validator`), new `isKickSource`, `baseMsFor`, `CrossSourceLedger.keyFor`, `EventIntake.__init__` (type hints), `EventIntake.receive`, `EventIntake.recordBombBudget`, `EventIntake.route`, `EventIntake.eatenByBomb`, `EventIntake.addToBatch` (key type), new `EventIntake.absorbEarlyRecipients`.
- `plinkathon/config.py`: `EventSettings` (one field).
- `examples/streamerbotKick.cs` (new), `README.md` ("Send events in", a Kick subsection, the Gift bombs section gets a Kick line), `docs/handoff.md` (backlog line "YouTube memberships and Kick subs", status table, Not verified yet), `docs/decisions.md` (number 24), `docs/architecture.md` (one line in the diagram text if it lists sources), `.planning/HUMAN-QUEUE.md`.

Unchanged on purpose: `planDrops`, `Engine.handleEvent`, `enqueueUnit`, `makeDrop`, `templates.py`, `outputs.py`, `app.py` (`postEvents`, `getHook`), `overlay.js`, `dashboard.js`, `twitchmap.py`.

Existing tests expected to stay green without edits: `tests/test_core.py` (all), `tests/test_ledger.py` (all), `tests/test_twitchmap.py`, `tests/test_api.py`, `tests/test_sounds.py::testOldSettingsKeepValuesAndTakeNewDefaults` and `testSettingsFrom020LoadUnchanged`. Baseline run this session: `tests/test_core.py tests/test_ledger.py tests/test_api.py`, 81 passed in 4.6 s. The Phase 6 record says 582 passed and 2 skipped for the full suite.

New tests, one new file `tests/test_kick.py` (keep it under about 14 tests, per the project's test discipline):
1. `testKickWithoutTierDropsTheKickBase` (pure, `baseMsFor` and a unit from `receive`)
2. `testKickBaseTimesCountAndHappyHour`
3. `testKickWithATierUsesTierRules`
4. `testOtherSourceWithoutTierStaysTierOne` (an `api` event keeps `secondsPerSub`)
5. `testBlankTierCountsAsNotSent`
6. `testKickSourceMatchIgnoresCase` (`Kick`, ` KICK `)
7. `testKickResubFollowsTheResubsSwitch`
8. `testMassGiftThenRecipientsCountsOnce` (mass 5 plus 5 singles, total 5, children `suppressed`)
9. `testRecipientsThenMassGiftCountsOnce` (the absorb case, total 5, one unit of 5)
10. `testRecipientsOutsideTheBatchWindowAreAKnownDoubleCount` (documents the limit with `giftBatchWindowMs=0`)
11. `testKickNeverMatchesNativeTwitch` (Kick sub then Twitch sub, both accepted)
12. `testKickAndOtherSourcesKeepSeparateBudgetsAndBatches`
13. `testAnonymousKickGiftsShareOneLane` (documents the known limit)
14. API through `client`: post a list shaped exactly like the C# output, assert the queued drop has `baseMs` equal to the Kick base and `source == "kick"`, `tier == "1"`
Plus one in `tests/test_sounds.py` or `test_kick.py`: an old settings file loads `kickSecondsPerSub == 60`, and one drift test: the C# block in README equals `examples/streamerbotKick.cs` and names the four `EventType.Kick...` values.

## Q6: Is there an id to dedupe on?

No. `[VERIFIED: the four trigger files and the shared General, Kick User and Kick Broadcaster files]` None exposes Kick's message id (Kick's `Kick-Event-Message-Id` header is documented in `docs.kick.com/events/webhook-security.md` but Streamer.bot does not surface it). The only unique values are `runningActionId` and `triggerId`: `runningActionId` is unique per action run, so it dedupes nothing across deliveries, and `triggerId` is constant. A content id such as `kick:sub:{userId}:{expiresAt}` is possible but risky: Streamer.bot's test triggers may emit fixed values (the docs' examples are literal `KickUser123`), so the second test press would be silently dropped as a `duplicate` until restart, and gift events from several recipients share `expiresAt`. **Recommendation:** send no `id` in v1. Kick delivers at least once, so a duplicate delivery would double count; list that as an unverified risk in the README limits and Open Question 5. If the owner's live check shows duplicates, add a content id then.

## Architecture Patterns

### System Architecture Diagram

```
Kick webhook (public HTTPS, Kick to Streamer.bot website integration)
        |
        v
Streamer.bot (online, signed in, Kick account connected on the website)
        |  trigger fires: Subscription | Resubscription | Gift Subscription | Mass Gift Subscription
        v
action "Plinkathon Kick": Execute C# Code
        |  CPH.GetEventType() -> type; TryGetArg user / count; no tier, no id
        |  POST http://127.0.0.1:8777/api/events  {"type","user","count","source":"kick"}
        v
FastAPI postEvents (requireAuth: loopback skips the token) -> Engine.handleEvent -> EventIntake.receive
        |
        |-- isDuplicate(id)            id absent: skipped
        |-- resub and resubsCount off  -> "ignored"
        |-- unit built: tier "1", tierless = kick and tier not sent, lane "kick"
        |-- gift, count > 1 (Kick):    absorbEarlyRecipients, then recordBombBudget(count - early)
        |-- ledger: keyFor -> None for Kick (never merges with Twitch)
        |-- route: gift not bomb -> eatenByBomb? "suppressed" : addToBatch (key includes lane)
        v
Engine.enqueueUnit -> planDrops -> baseMsFor (tierless: kickSecondsPerSub x count x happy hour)
        v
queue.json (drop keeps tier "1", source "kick", persisted baseMs) -> overlay -> outputs
```

### Recommended Project Structure
```
plinkathon/events.py            # Kick lane, tierless, absorbEarlyRecipients
plinkathon/config.py            # kickSecondsPerSub
examples/streamerbotKick.cs     # the one source of the C#, quoted into the README
tests/test_kick.py              # pure intake and API tests
README.md                       # "Send events in" > Kick (Streamer.bot)
```

### Anti-Patterns to Avoid
- **Inventing a tier called `kick`.** It leaks into overlay colours, templates and the documented "1, 2, 3 or prime" contract. Keep `"1"` and carry a flag.
- **Changing `tier`'s default to `None`.** It changes the OpenAPI schema and every reader of `event.tier`. `model_fields_set` needs no change.
- **Letting Kick into the ledger "because it is just another bot".** It would merge with native Twitch for a multi-platform streamer who uses one name.
- **Repurposing `fromBomb`.** The field is parsed but unused in intake, and its alias `fromGiftBomb` means "this is a child of a bomb" on Twitch. Marking the Kick parent with it would invert the meaning.
- **Shipping a generated import string** that was never imported.
- **Claiming a live Kick event.** None was run.

## Don't Hand-Roll

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| JSON for a viewer name with quotes, backslashes or control characters | String concatenation or a custom escaper in C# | `JsonConvert.SerializeObject` on an anonymous object | The official HTTP example does it; escaping rules are easy to get wrong |
| Telling which trigger ran the action | Parsing `triggerName` text | `CPH.GetEventType()` and the `EventType.Kick...` enum | Names are display text; the enum is documented |
| Detecting an unsent field | A new sentinel default or a second flag from the sender | `model_fields_set` | Pydantic records it |
| Merging gift batches and bomb children | A second matching engine for Kick | The existing `openBatches` and `bombBudget` with a lane in the key | Same behaviour, tested already |
| Decoding an import string (when the owner supplies one) | A custom parser | `base64`, `gzip`, `json` from the standard library | Three known layers |

**Key insight:** every behaviour Kick needs already exists in the intake; the work is keying it apart and pricing it, not new machinery.

## Common Pitfalls

### Pitfall 1: Recipients before the mass gift
**What goes wrong:** the recipient gifts sit in an open batch, the mass gift is then accepted as N, and the batch flushes as k more.
**Why it happens:** `route` treats `count > 1` as a bomb and only eats children that arrive after it.
**How to avoid:** `absorbEarlyRecipients` in the Kick lane; test 9.
**Warning signs:** the feed shows two balls for one gift, totals of 2N.

### Pitfall 2: `tier` sent as an empty string
**What goes wrong:** `""` counts as "sent" and the event is priced as tier 1.
**How to avoid:** the blank-tier `model_validator`; test 5. The C# never sends `tier`.

### Pitfall 3: A null name
**What goes wrong:** an anonymous gift with no `user` variable becomes JSON `null` and the API answers 422.
**How to avoid:** the C# sends `"anonymous"`; the same on the Python side is already handled for empty strings.

### Pitfall 4: Kick merging with Twitch
**What goes wrong:** the ledger swallows the second report of a same-named viewer. Confirmed by running it.
**How to avoid:** `keyFor` returns `None` for Kick; test 11.

### Pitfall 5: A stale Streamer.bot
**What goes wrong:** before 1.0.5 `count` is missing on Mass Gift, so a gift of 50 would count 1.
**How to avoid:** README names the minimum version; the C# counts `recipient.N.userName` when `count` is missing.

### Pitfall 6: Test trigger repeats look like duplicates
**What goes wrong:** if an `id` were sent from fixed test values, the second test press is dropped.
**How to avoid:** send no `id` (Q6).

### Pitfall 7: Forgetting the happy hour
**What goes wrong:** pricing the Kick base without `globalMultiplier` contradicts the setting's own text ("Applied to every event").
**How to avoid:** the formula above includes it; test 2.

## Code Examples

Intake sketch (shape only; the plan finalises names). `isKickSource` and the lane in `receive`:

```python
def isKickSource(source: str) -> bool:
    return source.strip().lower() == "kick"

# in EventIntake.receive, replacing the unit and key lines
isKick = isKickSource(event.source)
unit = {..., "tier": event.tier, ..., "tierless": isKick and event.hasTier is False}
key = (unit["user"].lower(), unit["tier"], "kick" if isKick else "")
early = 0
if isKick and event.type == "gift" and event.count > 1 and cfg.suppressBombChildren:
    early = self.absorbEarlyRecipients(key, event.count)
if event.type == "gift":
    self.recordBombBudget(unit, key, cfg, now, early)   # adds unit["count"] - early
```

Test payloads shaped like the recipe (what the C# sends; `tier` and `id` absent):

```python
{"type": "sub", "user": "KickUser123", "count": 1, "source": "kick"}
{"type": "resub", "user": "KickUser123", "count": 1, "source": "kick"}
{"type": "gift", "user": "KickGifter", "count": 1, "source": "kick"}
{"type": "gift", "user": "KickGifter", "count": 5, "source": "kick"}
{"type": "gift", "user": "anonymous", "count": 3, "source": "kick"}
```

README limits to state (CONTEXT specifics plus findings): no native Kick receiver in v1; Streamer.bot must stay online, signed in and have the Kick account connected on its website; a gift whose card payment failed may still add balls and time, so correct the timer by hand (owner supplied, not independently verified); Kick sends no tier so every Kick sub uses the Kick base time; minimum Streamer.bot 1.0.5; which triggers fire for a gift is undocumented and nothing was run against live Kick; a viewer with the same name on Twitch and Kick is two viewers.

## State of the Art

| Old Approach | Current Approach | When Changed | Impact |
|--------------|------------------|--------------|--------|
| Kick events through an unofficial pusher websocket | Official Kick webhooks, relayed by Streamer.bot's website integration | Kick public API (docs checked 2026-12) | Localhost cannot receive Kick directly, so Streamer.bot is the v1 route |
| Mass gift without a count in Streamer.bot | `%count%` on Mass Gift | 1.0.5 (beta), repeated in 1.0.7 dated 2026-08-06 | Recipe needs 1.0.5 or later |
| Streamer.bot docs rendering shared variables | Collapsed groups on the website, full lists in the source repo | current | Read the source repo for variable names |

**Deprecated/outdated:** the docs describe imports as "UUEncoded"; the real format is base64 of `SBAE` plus gzip.

## Assumptions Log

| # | Claim | Section | Risk if Wrong |
|---|-------|---------|---------------|
| A1 | On Gift and Mass Gift triggers, `user` is the gifter and `recipient.*` the receivers | Q2, Q4 | If `user` is the recipient, every gift counts under the wrong key and totals double; the owner's live check shows it |
| A2 | A real Kick gift fires Mass Gift (or Gift) but a gift recipient does not also fire Subscription | Q2 | N extra subs per gift; recipient memory (sketched) would then be needed |
| A3 | A gift of one sub arrives as Gift Subscription only, not as Mass Gift of count 1 plus Gift | Q2 | Single gifts count twice |
| A4 | `isAnonymous` is available as an argument on gift triggers, and an anonymous gift leaves `user` empty or missing | Q1, Q4 | An anonymous gift shows a stale or empty name; the C# already defaults to `anonymous` for an empty name |
| A5 | `CPH.TryGetArg("count", out int)` converts the numeric `count` argument | Q4 | The fallback counting `recipient.N.userName` covers it |
| A6 | Streamer.bot's C# compiler accepts C# 7 syntax used here (inline `out` declarations are used in official samples) | Q4 | Compile error shown in the Compiling Log; rewrite two lines |
| A7 | `Expect: 100-continue` is added by default to a .NET Framework HttpClient POST | Q4 | None harmful; the line is a no-op |
| A8 | UI menu wording (Core > C# > Execute C# Code, Kick > Subscriptions, the trigger Test option) | Q4 | README steps need a wording fix after the owner's run |
| A9 | A gift whose card payment failed may still add balls and time | README limit | Owner statement in CONTEXT, not checked against Kick |
| A10 | Streamer.bot's Kick test triggers may send fixed values | Q6 | Only relevant if an id is added later |

## Open Questions

1. **Which triggers fire for a real Kick gift, and in what order?**
   - Known: the docs list four independent triggers; nothing about per-recipient firing or recipient Subscription.
   - Unclear: everything about real behaviour.
   - Recommendation: queue a `verify` item. The C# log line makes the answer visible. Intake tolerates mass gift first and early recipients within the batch window; the rest is stated as a limit.
2. **Is `user` on gift triggers the gifter?** Same live check; A1.
3. **Does a gift of one sub fire Mass Gift of 1 as well as Gift?** If it does, add a rule then (for example, treat a Kick gift with the same gifter inside the window as part of the first). Not worth guessing now.
4. **Which Streamer.bot build does the owner run, and what are the real Kick trigger `type` numbers?** Needed for an honest import string. Task for the owner (Q3).
5. **Does Streamer.bot deliver duplicate Kick events?** Kick is at-least-once. No id is available, so a duplicate would double count. Watch for it in the first live stream.
6. **Should the API access tab get a Kick snippet?** Discretion. Recommend no: the recipe is a C# action, not a URL, and the tab's snippets are copy-paste URLs and curl.

## Environment Availability

| Dependency | Required By | Available | Version | Fallback |
|------------|------------|-----------|---------|----------|
| Python venv | tests | yes | pydantic 2.14.4, pytest 9.2.0 | none needed |
| `dotnet` SDK with Roslyn | optional compile check of the C# | yes | SDK 10.0.404 (also 5, 6 SDKs present) | skip; the check is optional |
| .NET Framework 4 reference DLLs | the same | yes | `C:\Windows\Microsoft.NET\Framework64\v4.0.30319` | skip |
| Streamer.bot | real trigger check | not run (forbidden here) | unknown | owner task, queued |
| Kick account with live gifts | live check | no | none | owner task, never claimed |
| PowerShell 5.1 and 7 | the phase-end frozen exe smoke test | existing from earlier phases | per handoff.md | none |

**Missing dependencies with no fallback:** a real Streamer.bot and Kick channel, for the live check only. Does not block building.
**Missing dependencies with fallback:** none.

## Validation Architecture

### Test Framework
| Property | Value |
|----------|-------|
| Framework | pytest 9.2.0 (venv), FastAPI `TestClient` with the `client` fixture |
| Config file | none beyond `tests/conftest.py` (`FakeClock`, `client`, `Receiver`) |
| Quick run command | `E:/repos/plinkathon/.venv/Scripts/python.exe -m pytest -q -p no:cacheprovider tests/test_kick.py tests/test_core.py tests/test_ledger.py` |
| Full suite command | `E:/repos/plinkathon/.venv/Scripts/python.exe -m pytest -q -p no:cacheprovider` |

### Phase Requirements to Test Map
| Req ID | Behavior | Test Type | Automated Command | File Exists? |
|--------|----------|-----------|-------------------|-------------|
| KICK-01 | The README C# equals `examples/streamerbotKick.cs` and names the four `EventType.Kick...` values; a payload shaped like the C# output validates and is queued | unit and API | `pytest -q tests/test_kick.py -k "recipe or api"` | Wave 0 (new file) |
| KICK-02 | Tierless Kick event drops with exactly `kickSecondsPerSub` times count times happy hour; explicit tier uses tier rules; other sources keep tier 1; blank tier is unsent; old settings load default 60 | unit | `pytest -q tests/test_kick.py -k "base or tier or settings"` | Wave 0 |
| KICK-03 | Mass gift plus N recipients counts N once, in both orders; Kick never enters the ledger; lanes keep budgets and batches apart | unit | `pytest -q tests/test_kick.py -k "mass or recipients or ledger or lane"` | Wave 0 |
| KICK-01 (limits) | README states no native receiver, Streamer.bot online and signed in, failed-payment gifts, no live Kick event claimed, minimum version, no import string | docs check | `rtk grep -n "native" README.md` plus the done-means em dash check | manual read plus grep |
| Regression | Existing intake and ledger behaviour unchanged | unit | `pytest -q tests/test_core.py tests/test_ledger.py tests/test_twitchmap.py` | exists |

### Sampling Rate
- **Per task commit:** the quick command (under 10 s).
- **Per wave merge:** the full suite.
- **Phase gate:** full suite green, the em dash grep from CLAUDE.md clean, and the frozen exe smoke test in PowerShell 5.1 and 7 (`packaging\smokeTest.ps1`), as every phase since phase 1.

### Wave 0 Gaps
- [ ] `tests/test_kick.py`: all KICK tests above; reuse `Tally`-style helpers from `tests/test_ledger.py` or copy the 10 line helper rather than importing across test modules
- [ ] `examples/streamerbotKick.cs`: the source the README test compares against
- Framework install: none

Manual only (end of phase, queued, never claimed done): a real Streamer.bot test trigger and a real Kick gift; the export of an import string; the README steps' menu wording.

## Security Domain

`security_enforcement` is true, ASVS level 1, block on high (`.planning/config.json`).

### Applicable ASVS Categories

| ASVS Category | Applies | Standard Control |
|---------------|---------|-----------------|
| V2 Authentication | no change | token or loopback, unchanged |
| V3 Session Management | no | none |
| V4 Access Control | yes | `POST /api/events` keeps `requireAuth`; the C# sends the token when "Trust this PC" is off. Invariant 5 unchanged |
| V5 Input Validation | yes | pydantic `InboundEvent` (count 1 to 10000, `encodable` names); `JsonConvert` escaping on the sender; `source` is free text but only compared, never used as a path |
| V6 Cryptography | no | none added |
| V8 Data Protection | yes, small | the C# file holds a `token` line the owner may fill in: the README says not to share an exported action that contains it |
| V13 API | yes | no new endpoint, no new field on the wire |

### Known Threat Patterns for this stack

| Pattern | STRIDE | Standard Mitigation |
|---------|--------|---------------------|
| Another site posts Kick events to the local port | Spoofing | existing `checkOrigin` and the strict `isLocal` rule |
| Anyone on the LAN posts `source=kick` | Tampering | the API binds to 127.0.0.1 by default; a non-loopback request needs the token |
| A viewer name carrying JSON, quotes or control characters | Tampering | Newtonsoft escaping in C#, `encodable` and template escaping on the way out (invariant 6) |
| Token left inside an exported Streamer.bot action | Information disclosure | the shipped C# has an empty token; README and the export checklist warn; scrub before commit |
| A name built to collide with another viewer's batch | Tampering | known and low (the Twitch ledger has the same property); Kick lane limits it to Kick |
| Duplicate delivery doubling time | Repudiation / integrity | no id available; stated in the limits |

## Sources

### Primary (HIGH confidence)
- `raw.githubusercontent.com/streamerbot/docs/main/streamerbot/3.api/2.triggers/kick/subscriptions/{subscription,resubscription,gift-subscription,mass-gift-subscription}.md`, `.variables/kick/{KickUser,KickBroadcaster}.md`, `.variables/General.md` (read 2026-12-20)
- `.../3.api/3.csharp/3.methods/core/{try-get-arg.md,events/get-event-type.md}`, `3.csharp/5.enums/event-type.md`, `3.csharp/0.guide/{0.intro,1.variables,4.threading-best-practices,5.debugging}.md`, `1.sub-actions/core/csharp/execute-csharp-code.md`, `4.examples/http-post.md`, `2.guide/01.core/09.import-export.md`, `2.guide/02.platforms/2.kick.md`, `faq/28.old-import.md`
- Three official import strings in `4.examples/.imports/*.sb`, decoded locally
- `docs.kick.com/events/event-types.md`, `docs.kick.com/changelog.md`
- In-repo files read this session: `plinkathon/events.py`, `config.py` (EventSettings, AccessSettings), `security.py`, `engine.py`, `templates.py`, `app.py`, `tests/test_ledger.py`, `tests/test_core.py`, `README.md`

### Secondary (MEDIUM confidence)
- `streamer.bot/changelogs/v1.0.5` (undated beta page) and `/v1.0.7` (August 06, 2026)
- `docs.streamer.bot/api/websocket/events/kick/{subscription,gift-subscription,mass-gift-subscription}` (schemas with `isAnonymous`)
- `github.com/KickEngineering/KickDevDocs/issues/368` (gifted and new subscription expiry dates)
- Earlier research: `.planning/research/FEATURES.md`, `ARCHITECTURE.md`

### Tertiary (LOW confidence)
- Web searches for community reports about per-recipient firing: found none, so that question stays unknown

## Metadata

**Confidence breakdown:**
- Standard stack: HIGH, nothing new is installed
- Variable names: HIGH, read from the docs source and quoted
- Architecture and intake change: HIGH, probed against the running intake and the installed pydantic
- Trigger firing order and recipient Subscription behaviour: LOW, undocumented
- Import string: HIGH that it cannot be shipped honestly now, HIGH on the format, LOW on trigger `type` numbers (unknown)
- Pitfalls: MEDIUM, several depend on the unverified firing behaviour

**Research date:** 2026-12-20
**Valid until:** 2027-01-19 for the docs findings (Streamer.bot's Kick support changed in 1.0.5 and 1.0.7 within months); re-read the four trigger files before executing if the plan is delayed.
