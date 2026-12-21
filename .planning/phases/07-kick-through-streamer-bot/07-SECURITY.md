---
phase: "07"
slug: kick-through-streamer-bot
status: verified
# threats_open = count of OPEN threats at or above workflow.security_block_on severity (the blocking gate)
threats_open: 0
asvs_level: 1
block_on: high
created: "2026-12-20"
---

# Phase 7: Security

Per-phase security contract for Kick through Streamer.bot. Checked at ASVS L1: a mitigation counts when it is present in the code at the cited place. Blocking on high.

Register source: the `<threat_model>` blocks of 07-01 and 07-02 PLAN.md. Checked at 207b56f, after the code review fixes. With a plan-time register, L1 and nothing open, the workflow skips the separate auditor; the orchestrating session did this check itself.

## Trust Boundaries

| Boundary | Description |
|----------|-------------|
| Any sender to `POST /api/events` | `source`, `user`, `tier` and `count` are untrusted |
| Kick viewer names through Streamer.bot | Text chosen by strangers becomes JSON and a log line |
| The repo to streamers' Streamer.bot | People paste and run this C# |

## Threat Register

| Threat ID | Category | Component | Severity | Disposition | Evidence | Status |
|-----------|----------|-----------|----------|-------------|----------|--------|
| T-07-01 | Spoofing | `POST /api/events` with source kick from a web page or another PC | medium | mitigate | No route changed. `testWritesNeedToken` and `testCrossSiteBlocked` in tests/test_api.py, and tests/test_trust.py, pass | closed |
| T-07-02 | Tampering | a Kick event spending another source's gift budget, or hiding a Twitch sub | medium | mitigate | `events.py:118` lane, `events.py:156` no ledger key; `test_kick.py:201`, `test_kick.py:194` | closed |
| T-07-03 | Tampering | a hostile `source` or `tier` value | low | mitigate | `events.py:41` acts on dicts only, `events.py:82` only compares, `encodable` still cleans the text | closed |
| T-07-04 | Denial of service | a very large Kick gift | low | accept | AR-01 | closed |
| T-07-05 | Spoofing | a Kick viewer sharing another gifter's display name, or gifting anonymously | low | accept | AR-02 | closed |
| T-07-06 | Information disclosure | an API token inside a shared or committed export | medium | mitigate | `streamerbotKick.cs:12` is empty and tested at `test_kick.py:236`; README and queue say to keep it empty before an export | closed |
| T-07-07 | Tampering | a viewer name with quotes, backslashes or control characters | medium | mitigate | `streamerbotKick.cs:40` builds the body | closed |
| T-07-08 | Repudiation | docs claiming a run that never happened | medium | mitigate | `test_kick.py:249` checks the words "not run"; handoff "Not verified yet" item 12 | closed |
| T-07-09 | Tampering | an action bound to the wrong trigger | medium | mitigate | `streamerbotKick.cs:31` refuses any other trigger; no import string ships | closed |
| T-07-10 | Repudiation | a duplicate Kick delivery counts twice | low | accept | AR-03 | closed |
| T-07-11 | Information disclosure | the token over plain HTTP | low | accept | AR-04 | closed |
| T-07-12 | Information disclosure | a home path or personal name in committed files | low | mitigate | The home path gate of 07-02 task 3 printed nothing | closed |
| T-07-SC | Tampering | npm/pip/cargo installs | high | mitigate | `pyproject.toml` and `packaging/requirements.lock` unchanged against `e556ade` | closed |

## Accepted Risks

Accepted in the plan by the autonomous session, not yet confirmed by the owner. All low.

| ID | Threat | Why accepted |
|----|--------|--------------|
| AR-01 | T-07-04 | `count` keeps its 1 to 10000 bound and the queue cap applies |
| AR-02 | T-07-05 | Every existing source has the same property; stated in the README and pinned by a test |
| AR-03 | T-07-10 | Streamer.bot passes no event id; stated in the README |
| AR-04 | T-07-11 | The URL is loopback and needs no token by default |

## Not run

`semgrep` and `bandit` are not installed on this PC, so no SAST tool ran. The action was never run in Streamer.bot.
