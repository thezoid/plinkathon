---
phase: "06"
slug: native-twitch-intake
status: verified
# threats_open = count of OPEN threats at or above workflow.security_block_on severity (the blocking gate)
threats_open: 0
asvs_level: 1
block_on: high
created: "2026-12-20"
---

# Phase 6: Security

Per-phase security contract for native Twitch intake. Checked at ASVS L1: a mitigation counts when it is present in the code at the cited place. Blocking on high.

Register source: the `<threat_model>` block of 06-01 to 06-07 PLAN.md (authored at plan time). Checked at 6577193, after the code review fixes. With a plan-time register, L1 and nothing open, the workflow skips the separate auditor; the orchestrating session did this check itself.

## Trust Boundaries

| Boundary | Description |
|----------|-------------|
| Twitch to Plinkathon | Login answers, EventSub frames and the reconnect address are outside input |
| Plinkathon to disk | `tokens.json` in the data folder holds the login |
| Dashboard to `/api/sources/twitch/*` | Writes that start or end a login, behind `requireAuth` |
| Server to `/ws` | Public and read only: status words, never a token, code or link |

## Threat Register

32 rows, all closed. The supply chain row repeats once per plan.

| Threat ID | Category | Component | Severity | Disposition | Evidence | Status |
|-----------|----------|-----------|----------|-------------|----------|--------|
| T-06-01 | Information disclosure | `TokenSet` repr and log lines in `tokens.py`, `twitch.py`, `engine.py` | high | mitigate | `tokens.py:21-22` and `twitchauth.py:62-64` use `field(repr=False)`; `test_secrets.py:280` checks the reprs | closed |
| T-06-02 | Tampering | `tokens.json` half-written or corrupt | medium | mitigate | `tokens.py:94-98`: fsync, `os.replace`, delete of an unreadable file; `tests/test_tokens.py`. An `OSError` on read keeps the file (review WR-02) | closed |
| T-06-03 | Spoofing | tokens issued to another Client ID used with the saved one | medium | mitigate | `tokens.py:77` compares the Client ID on load; `twitch.py:102` `clientIdChanged`, called at `engine.py:183` | closed |
| T-06-04 | Denial of service | oversized or malformed EventSub frames and payloads | medium | mitigate | `eventsub.py:87` `max_size=2**20`; malformed payload cases in `tests/test_twitchmap.py` | closed |
| T-06-05 | Tampering | odd characters in a pasted Client ID reaching request headers | low | mitigate | `config.py` `checkClientId`: letters and digits, 64 at most | closed |
| T-06-SC (06-01) | Tampering | npm/pip/cargo installs | high | mitigate | `pyproject.toml` and `packaging/requirements.lock` unchanged against `origin/gsd/phase-05-timer-presets` | closed |
| T-06-06 | Repudiation | double-counted subs from resends, recipient events, the subscribe and message pair, and bot plus native reports (`twitchmap.py`, `events.py`) | medium | mitigate | `twitchmap.py:69` `SubMemory`, `events.py:101` `CrossSourceLedger`, windows at `config.py:590-591`; `tests/test_ledger.py`, `tests/test_twitchmap.py` | closed |
| T-06-07 | Denial of service | unbounded `SubMemory` or ledger growth during a long stream | medium | mitigate | `maxEntries` 5000 in both classes (`twitchmap.py:77`, `events.py:110`) | closed |
| T-06-08 | Tampering | a token-holding sender posts a fake sub for a viewer to swallow a real native sub inside the window | low | accept | Accepted, see AR-01 | closed |
| T-06-SC (06-02) | Tampering | npm/pip/cargo installs | high | mitigate | `pyproject.toml` and `packaging/requirements.lock` unchanged against `origin/gsd/phase-05-timer-presets` | closed |
| T-06-09 | Elevation of privilege | `/api/sources/twitch/*` in `twitchapi.py` | high | mitigate | `twitchapi.py:19`: `requireAuth` on the router, so all three routes have it; `tests/test_twitchapi.py` | closed |
| T-06-10 | Information disclosure | connect and status responses, log lines | medium | mitigate | `twitchapi.py:21,34,44` answers fixed codes only; `test_secrets.py:238` sweeps the channels and console | closed |
| T-06-11 | Spoofing | a login for another app, a user without a channel, or a token without the scope | medium | mitigate | `twitchauth.py:24` one scope; rejection cases in `tests/test_twitchauth.py` | closed |
| T-06-12 | Spoofing | a Twitch 401 passed through as our 401 makes the dashboard ask for the API token | low | mitigate | `twitchapi.py:21`: 409, 400 and 502, plus the fixed 500 `deleteFailed`; never 401 | closed |
| T-06-SC (06-03) | Tampering | npm/pip/cargo installs | high | mitigate | `pyproject.toml` and `packaging/requirements.lock` unchanged against `origin/gsd/phase-05-timer-presets` | closed |
| T-06-13 | Spoofing | a login revoked on Twitch, or a wrong account (403), keeps being used | medium | mitigate | `twitch.py:28,233` `deadLogin` calls `endLogin`; `eventsub.py:134`; `tests/test_eventsub.py` | closed |
| T-06-14 | Tampering | a `reconnect_url` that downgrades the scheme | low | mitigate | `eventsub.py:139-142` compares the URL scheme with the base URL | closed |
| T-06-15 | Denial of service | refresh rotation lost by a crash or two refreshes racing, locking the streamer out | high | mitigate | `twitch.py:71` lock, `twitchtokens.py:25-28` shielded rotate; `tests/test_refresh.py`. A stale refresh answer is ignored (review WR-04) | closed |
| T-06-16 | Denial of service | a tight reconnect loop against Twitch, or 429 from a second copy | medium | mitigate | `eventsub.py:52` `backoffDelay` with cap and jitter; 429 mapped at `eventsub.py:25` | closed |
| T-06-17 | Information disclosure | TLS checks switched off on the socket or the HTTP client | high | mitigate | Grep of `plinkathon` for switches that turn TLS checks off: no match | closed |
| T-06-SC (06-04) | Tampering | npm/pip/cargo installs | high | mitigate | `pyproject.toml` and `packaging/requirements.lock` unchanged against `origin/gsd/phase-05-timer-presets` | closed |
| T-06-18 | Information disclosure | the device code in the page (`twitchcard.js`) | medium | mitigate | Grep of `static/twitch*.js` for browser storage calls: no match; `checkTwitchCard.py` passed | closed |
| T-06-19 | Tampering | the verification address, gap times or copy turned into markup or a non-https link | medium | mitigate | Grep of `static/twitch*.js` for markup string APIs: no match; https tests at `twitchcard.js:43,71` | closed |
| T-06-20 | Denial of service | an accidental Disconnect mid-stream | low | mitigate | `twitchcopy.js:62` Keep connected; `checkTwitchCard.py` passed | closed |
| T-06-SC (06-05) | Tampering | npm/pip/cargo installs | high | mitigate | `pyproject.toml` and `packaging/requirements.lock` unchanged against `origin/gsd/phase-05-timer-presets` | closed |
| T-06-21 | Information disclosure | every API answer, /ws frame, export, results.jsonl, console output and repr | high | mitigate | `test_secrets.py:238,259,280` | closed |
| T-06-22 | Information disclosure | tokens.json shipped in the zip, or read from a folder other than the data folder | medium | mitigate | `smokeTest.ps1:206` bad file list, `:545-546` foreign file discarded | closed |
| T-06-SC (06-06) | Tampering | npm/pip/cargo installs | high | mitigate | `pyproject.toml` and `packaging/requirements.lock` unchanged against `origin/gsd/phase-05-timer-presets` | closed |
| T-06-23 | Spoofing | device code phishing (a stranger's code approved by the streamer) | medium | mitigate | `docs/guide/twitch.md:37` | closed |
| T-06-24 | Information disclosure | home paths or personal details in committed docs | low | mitigate | Home path grep over README, docs and `plinkathon`: no match | closed |
| T-06-25 | Repudiation | docs claiming live Twitch checks that never ran | medium | mitigate | `docs/handoff.md:48` says against fakes, `:65` lists the live checks as not verified | closed |
| T-06-SC (06-07) | Tampering | npm/pip/cargo installs | high | mitigate | `pyproject.toml` and `packaging/requirements.lock` unchanged against `origin/gsd/phase-05-timer-presets` | closed |

## Accepted Risks Log

| Risk ID | Threat Ref | Rationale | Accepted By | Date |
|---------|------------|-----------|-------------|------|
| AR-01 | T-06-08 | A sender holding the API token can already add or forge balls, so swallowing one native sub inside 60 s gives it nothing new | 06-02 PLAN.md, not yet confirmed by the owner | 2026-12-20 |

## Residual Notes

* After a sign-out with a locked `tokens.json`, the stale file stays on disk and is ignored in memory only (`fileStuck`). A restart reads it again. Reviewed in 06-REVIEW.md, iteration 2.
* Info findings IN-01 to IN-08 in 06-REVIEW.md are open and not blocking.
* Not checked here: anything against real Twitch, and semgrep (not installed).

## Security Audit Trail

| Audit Date | Threats Total | Closed | Open | Run By |
|------------|---------------|--------|------|--------|
| 2026-12-20 | 32 | 32 | 0 | orchestrating session, L1 grep depth |
