---
phase: 06-native-twitch-intake
verified: 2026-12-20T00:00:00Z
status: human_needed
score: 6/6 must-haves verified
covered_files:
  - ".planning/phases/06-native-twitch-intake/06-01-PLAN.md"
  - ".planning/phases/06-native-twitch-intake/06-01-SUMMARY.md"
  - ".planning/phases/06-native-twitch-intake/06-02-PLAN.md"
  - ".planning/phases/06-native-twitch-intake/06-02-SUMMARY.md"
  - ".planning/phases/06-native-twitch-intake/06-03-PLAN.md"
  - ".planning/phases/06-native-twitch-intake/06-03-SUMMARY.md"
  - ".planning/phases/06-native-twitch-intake/06-04-PLAN.md"
  - ".planning/phases/06-native-twitch-intake/06-04-SUMMARY.md"
  - ".planning/phases/06-native-twitch-intake/06-05-PLAN.md"
  - ".planning/phases/06-native-twitch-intake/06-05-SUMMARY.md"
  - ".planning/phases/06-native-twitch-intake/06-06-PLAN.md"
  - ".planning/phases/06-native-twitch-intake/06-06-SUMMARY.md"
  - ".planning/phases/06-native-twitch-intake/06-07-PLAN.md"
  - ".planning/phases/06-native-twitch-intake/06-07-SUMMARY.md"
  - "docs/guide/twitch.md"
  - "packaging/smokeTest.ps1"
  - "plinkathon/config.py"
  - "plinkathon/engine.py"
  - "plinkathon/events.py"
  - "plinkathon/eventsub.py"
  - "plinkathon/static/twitchcard.js"
  - "plinkathon/static/twitchcopy.js"
  - "plinkathon/tokens.py"
  - "plinkathon/twitch.py"
  - "plinkathon/twitchapi.py"
  - "plinkathon/twitchauth.py"
  - "plinkathon/twitchmap.py"
  - "plinkathon/twitchtokens.py"
  - "tests/test_secrets.py"
  - "tests/test_twitchapi.py"
covered_digest: "v4:sha256:3cf6a9cf99902fe6453fb76958657d18e4d746086739b3cf93a3b0628b811526"
behavior_unverified: 0
overrides_applied: 0
human_verification:
  - test: "Live device login on the owner's channel with the owner's own Public Twitch app, following docs/guide/twitch.md"
    expected: "Paste the Client ID, press Connect Twitch, approve the code on twitch.tv, the card says Connected and the pill reads Twitch connected"
    why_human: "Needs a real Twitch account and app. Everything so far ran against fake token, validate and EventSub servers"
  - test: "Stay connected past 4 hours, then send a test sub"
    expected: "Status stays Connected (the refresh worked) and the test sub still drops a ball. If Twitch refuses a Public client's refresh, the card goes to Needs login about every 4 hours and that is a real gap to plan"
    why_human: "A January 2025 forum report says a Public client's refresh may fail. A fake server cannot show it"
  - test: "Record one real sub, resub and gift bomb payload and compare with tests/fixtures/twitch/"
    expected: "Real shapes match the documentation-shape fixtures, or the fixtures and mapper are corrected"
    why_human: "The fixtures are documentation shapes, not live captures (the fixtures README says so)"
  - test: "Frozen exe contacts Twitch over wss:// and https://"
    expected: "Certificates verify and a login completes from the exe"
    why_human: "The smoke test never contacts Twitch"
  - test: "Check the guide's console wording against the live Twitch developer console, and review the 12 Twitch screenshots at 1280 and 560 px"
    expected: "Labels match or the guide is corrected; the card layout and copy read well"
    why_human: "Guide wording came from Twitch documentation; layout and copy are taste"
---

# Phase 6: Native Twitch intake Verification Report

**Phase Goal:** A streamer can connect their Twitch account from the dashboard and have subs, resubs and gifts become balls without a bot, each counted once, surviving drops and token expiry, with no tokens exposed anywhere
**Verified:** 2026-12-20
**Status:** human_needed
**Re-verification:** No, initial verification

Every roadmap success criterion is met in code and in tests against fakes. The status is human_needed only because nothing has run against real Twitch, which the roadmap and the project record already name as owner UAT. No source file changed between the last source commit 6577193 and the current HEAD c70a53f (only planning docs), so the recorded browser and exe results still apply.

## Goal Achievement

### Observable Truths

| # | Truth (ROADMAP success criterion) | Status | Evidence |
|---|-----------------------------------|--------|----------|
| 1 | Dashboard login: code and link, approve on Twitch, connection goes live, no bot, no client secret | VERIFIED (against fakes) | `twitchapi.py` connect route behind `requireAuth`; `twitchauth.py` device flow sends only `client_id` and `scopes`, no secret (grep for `client_secret`/`clientSecret` in `plinkathon/` finds nothing); `keepLogin` accepts only a login for the saved Client ID, a real user id and the one scope. `testConnectShowsCodeAndGoesLive`, `test_twitchauth.py`, `checkTwitchCard.py` (recorded). Live login is owner UAT, listed below and in `docs/handoff.md` item 11 |
| 2 | Sub, shared resub and gift of N map at the right size; recipient events add nothing; fixtures from Twitch docs, record says which | VERIFIED | `twitchmap.py`: `mapSub` returns None for `is_gift`; `mapGift` count is `total` capped at 10000 with `fromBomb`; `mapResub` keeps the shared message. `events.planDrops` gives one ball or a split by `groupGiftBatches`. Tests: `testGiftOfFiveIsOneBomb`, `testGiftCountComesFromTotalNeverFromTheMonthsField`, `testGiftOfFiveIsOneUnit`, `testRecipientSubscribeAddsNothing`. Fixtures in `tests/fixtures/twitch/` (8 files), `tests/fixtures/README.md` says they are documentation shapes, not live captures |
| 3 | Counted once: repeated message id, gift plus recipient events, subscribe plus resub message, bot plus native; two anonymous gifts both count | VERIFIED | Message id: `InboundEvent.id = twitch:{messageId}` and `EventIntake.isDuplicate`. Recipient events and the subscribe/message pair: `SubMemory` keyed by Twitch user_id with a 5000 entry cap (`testSubscribeThenMessageIsOneBall`, `testMessageThenSubscribeIsOneBall`, `testRecipientSubscribeAddsNothing`). Bot plus native: `CrossSourceLedger` (`testBotBombThenItsSinglesThenNativeGiftIsFive`, `testNativeGiftThenTheBotBombAndItsSinglesIsFive`, `testBotThenNativeSubIsOne`). Anonymous: `keyFor` returns None for `anonymous` so they never match (`testAnonymousGiftsOfTheSameSizeBothCount`) |
| 4 | After a dropped socket, keepalive timeout, reconnect request or expired token, recovers by itself with one refresh; "needs login" only when refresh fails; gap note | VERIFIED (against fakes) | `eventsub.py`: watchdog, any close code ends as `lost` then backoff reconnect, `session_reconnect` hand-off without resubscribe (scheme checked). `twitchtokens.py`: one refresh behind `refreshLock`, shielded, save before use; `endLogin` only on a `rejected` refresh, 403 or revocation; `unreachable` keeps the tokens and retries. Gap in `markConnected`. Tests: `testSilentSocketReconnectsAndReportsGap`, `testSessionReconnectHandsOverWithoutResubscribing`, `testEveryCloseCodeLeadsToAFreshConnect`, `testTwoCallersWithTheSameStaleTokenMakeOneRefresh`, `testARefusedRefreshNeedsANewLoginAndStopsTrying`, `testARefreshThatCouldNotBeAnsweredKeepsTheTokensAndRetries`, `testAHourlyValidateRefreshesWithoutDroppingTheSocket`, `testGapShowsInStatusRoute` |
| 5 | Sentinel token never in exports, API answers, `/ws` or logs; Disconnect removes tokens and goes off; token file in the frozen exe's data folder | VERIFIED (exe part recorded) | `TokenSet` and `DeviceStart` use `repr=False`; tokens never enter `Settings`. `test_secrets.py` sweeps every issued sentinel over API answers, `/ws` frames, exports, `results.jsonl`, queue file and console output through connect, refresh, gap and Disconnect, and asserts `tokens.json` is gone (`testTwitchSecretsReachNoChannel`, `testTwitchSecretsStayOutOfExportsAndResults`, `testTwitchObjectsHideSecretsInRepr`). Disconnect: `testDisconnectWhileConnectedClosesTheSocketDeletesTokensAndRevokes`, plus the locked-file cases from WR-03 and WR-05. Exe: `smokeTest.ps1` lines 206, 545, 546, 564 (recorded in 06-VALIDATION.md, 62 ok in 5.1 and in 7, not re-run here) |
| 6 | No Twitch app or Client ID shipped; streamer pastes their own, guided by `docs/guide/twitch.md`, linked from the not-set-up state | VERIFIED | `TwitchSettings.clientId` defaults to `""`, validated to letters and digits, 64 at most. `docs/guide/twitch.md` exists (register a Public app, no secret, only approve your own code). `twitchcard.js:40-51` and `twitchcopy.js:22-25` draw the guide link in the not-set-up state, https only. `checkTwitchCard.py` recorded 74 ok |

**Score:** 6/6 truths verified (0 present but behavior-unverified). All six rest on fakes; live behavior is listed under Human Verification.

### Required Artifacts

| Artifact | Expected | Status | Details |
|----------|----------|--------|---------|
| `plinkathon/tokens.py` | atomic token file, repr hidden | VERIFIED | fsync and `os.replace`; foreign or corrupt file discarded; an unreadable file is kept (WR-02) |
| `plinkathon/twitchauth.py` | HTTP seam, device login, validate, refresh, revoke | VERIFIED | 245 lines, no secret, TLS at library default |
| `plinkathon/eventsub.py` | socket session | VERIFIED | client never sends, `max_size` 1 MiB, close and revocation handling |
| `plinkathon/twitch.py`, `twitchtokens.py` | source, status, refresh | VERIFIED | wired from `engine.py:62` and `:96`; `onTwitchStatus` feeds `/ws` as one of five words |
| `plinkathon/twitchmap.py`, `events.py` | mapping, memory, ledger | VERIFIED | bounded by age and 5000 entries |
| `plinkathon/twitchapi.py` | three routes | VERIFIED | router-level `requireAuth`, included at `app.py:48`, never answers 401 for a Twitch failure |
| `static/twitchcard.js`, `twitchcopy.js`, `twitchcard.css` | Twitch tab and pill | VERIFIED | wired in `dashboard.js` (lines 181, 182, 746) and `dashboard.html` |
| `docs/guide/twitch.md`, README section, decisions 21 to 23, `docs/handoff.md` | docs | VERIFIED | handoff states fakes only and lists live checks as not verified |
| `tests/faketwitch.py`, `fakeeventsub.py`, `fixtures/twitch/` | fakes and fixtures | VERIFIED | in use by the suite |

### Key Link Verification

| From | To | Status | Details |
|------|----|--------|---------|
| `EventSubSession.deliver` | `TwitchMapper.interpret` then `Engine.handleEvent` | WIRED | `twitch.py:onNotification` |
| `TwitchSource.onStatus` | `Engine.broadcastStatus` and `/ws` | WIRED | `engine.py:165`, `:138` |
| settings save | `clientIdChanged` | WIRED | `engine.py:178-183` |
| dashboard card | `/api/sources/twitch/*` | WIRED | `twitchRefresh` in `dashboard.js`; `checkTwitchCard.py` uses stubs for the routes |

### Data-Flow Trace (Level 4)

| Artifact | Data | Source | Real data | Status |
|----------|------|--------|-----------|--------|
| Ball drop from a sub | `InboundEvent` | EventSub notification, mapped | Yes (fake server frames in `testTwitchSubBecomesABall`) | FLOWING |
| Card status and gap | status route | `TwitchSource.statusView` | Yes | FLOWING |

### Behavioral Spot-Checks

| Behavior | Command | Result | Status |
|----------|---------|--------|--------|
| Whole suite | `E:/repos/plinkathon/.venv/Scripts/python.exe -m pytest -q -p no:cacheprovider` | 582 passed, 2 skipped in 61 s (run in this verification, once) | PASS |
| No em dash in tracked files | `git ls-files` piped to grep for U+2014 | no matches | PASS |
| Clean tree | `git status --short` | empty before this report | PASS |

Recorded, not re-run here (no `.venv` in this worktree): `checkTwitchCard.py` 74 ok, the other standalone browser checks, and `smokeTest.ps1 -Build` in 5.1 and 7 (62 ok each, built at 471423e) from `06-VALIDATION.md`. No file under `plinkathon/` changed after 6577193.

### Probe Execution

No probe scripts declared. Step 7c skipped.

### Requirements Coverage

| Requirement | Source Plan | Description | Status | Evidence |
|-------------|-------------|-------------|--------|----------|
| TWI-01 | 06-03, 06-05, 06-07 | Connect from the dashboard with a device code, no bot, no secret | SATISFIED (fakes) | Truth 1 |
| TWI-02 | 06-01, 06-07 | Subs, shared resubs and gifts drop balls without a bot | SATISFIED (fakes) | Truth 2 |
| TWI-03 | 06-02, 06-07 | One real event counts once | SATISFIED | Truth 3 |
| TWI-04 | 06-04, 06-05, 06-07 | Recovers from drops and token expiry, says when a new login is needed | SATISFIED (fakes) | Truth 4 |
| TWI-05 | 06-01, 06-06, 06-07 | Tokens never in exports, API, `/ws`, logs | SATISFIED | Truth 5 |
| TWI-06 | 06-03, 06-05, 06-06, 06-07 | Disconnect removes stored tokens | SATISFIED | Truths 5 and 6 |

All six IDs appear in plan frontmatter and in REQUIREMENTS.md (marked Complete). No orphaned requirement maps to Phase 6.

### Review Findings

WR-01 to WR-05 are fixed in f1eb8c9, d6f96ab, daa570b, ed3f30a and 6577193, each with a test; I read the current `twitch.py` and `twitchtokens.py` and the fixes are in place (file deleted first and the failure raised only when still signed in; a stale refresh answer ignored through the `self.tokens is not current` guard). IN-01 to IN-08 are open, info only, and none contradicts a success criterion. Two worth planning later: IN-01 (409 on subscribe treated as success could hide an unbound subscription after a silent drop) and IN-02 (an unrecognised revocation status is ignored, so a subscription could die while the card says Connected).

### Anti-Patterns Found

| File | Pattern | Severity | Impact |
|------|---------|----------|--------|
| `plinkathon/twitch.py:27` | `statusWords` defined and unused (IN-03) | Info | None |
| `plinkathon/static/twitchcard.js` | 294 lines, near the 300 line rule | Info | Recorded in the handoff backlog |
| debt markers (TBD, FIXME, XXX) | none found in the phase files | none | |

Known limits recorded in the handoff, not gaps against the criteria: an anonymous gift reported by both a bot and Twitch counts twice (the criterion requires two separate anonymous gifts to count), and the ledger matches by lowercased display name.

### Human Verification Required

1. **Live login.** Follow `docs/guide/twitch.md` with the owner's own Public app. Paste the Client ID, press Connect Twitch, approve the code. Expected: Connected, and the Twitch pill reads Twitch connected. Why human: real account and app.
2. **Refresh after 4 hours.** Stay connected past 4 hours, then send a test sub. Expected: still Connected and the sub drops. If it goes to Needs login about every 4 hours, Twitch refuses a Public client's refresh and the phase needs a follow-up.
3. **Real payloads.** Capture one real sub, resub and gift bomb, compare with `tests/fixtures/twitch/`, and add the capture with personal fields replaced. Why human: fixtures are documentation shapes.
4. **Exe over the network.** Run the frozen exe against real Twitch and confirm the `wss://` and `https://` certificates verify. Why human: the smoke test never contacts Twitch.
5. **Guide wording and card look.** Compare the guide's console labels with the live Twitch console, and review the Twitch screenshots at 1280 and 560 px. Why human: wording came from documentation, and layout and copy are taste.

### Gaps Summary

No gaps. All six success criteria hold in the code and the 582-test suite. The phase cannot be called live-verified until items 1 to 4 are done on the owner's channel.

---

_Verified: 2026-12-20_
_Verifier: Claude (gsd-verifier)_
