# Phase 6: Native Twitch intake - Discussion Log

> **Audit trail only.** Do not use as input to planning, research, or execution agents.
> Decisions are captured in CONTEXT.md; this log preserves the alternatives considered.

**Date:** 2026-12-09
**Phase:** 06-native-twitch-intake
**Areas discussed:** Client ID, token storage, upgrades and switches

## Client ID

| Option | Description | Selected |
|--------|-------------|----------|
| Built-in, override | Ship the project's Public app Client ID as default, advanced override field | ✓ |
| Bring your own | Each streamer registers an app and pastes its Client ID | |

**User's choice:** Built-in, override

## Token storage

| Option | Description | Selected |
|--------|-------------|----------|
| tokens.json plain | Separate file in the data folder, written only by the Twitch source | ✓ |
| DPAPI on Windows | Encrypted on Windows, plain on Linux and Docker | |

**User's choice:** tokens.json plain

## Upgrades and switches

| Option | Description | Selected |
|--------|-------------|----------|
| No extra ball | Count once inside the same-user window | |
| Drop a ball | Treat upgrades and switches as new paid subs | |
| You decide | Claude picks, provisional | |

**User's choice (free text):** "option to turn on extra balls for different sub types"
**Notes:** Recorded as per-type switches, default off, split as finely as Twitch payloads allow.

## Decided autonomously

[auto] [Auth] Q: "Which OAuth flow and scopes?" → Selected: "Device code, Public client, channel:read:subscriptions" (reversible technical, locked by TWI-01 and research)
[auto] [EventSub] Q: "Library or hand-rolled?" → Selected: "Hand-rolled on websockets and httpx" (reversible technical, local module)
[auto] [EventSub] Q: "Which subscriptions?" → Selected: "subscribe, subscription.gift, subscription.message v1" (reversible technical, one call to add)
[auto] [Mapping] Q: "Twitch to InboundEvent mapping?" → Selected: "per research PITFALLS mapping" (reversible technical, pure function)
[auto] [Mapping] Q: "Prime subs?" → Selected: "tier 1, documented" (reversible technical, documentation)
[auto] [Dedupe] Q: "Count once how?" → Selected: "message id, ignore recipient subscribes, same-user and cross-source windows" (reversible technical, constants)
[auto] [Lifecycle] Q: "Refresh behavior?" → Selected: "locked single refresh, save first, needsLogin on refresh failure" (reversible technical, internal)
[auto] [Lifecycle] Q: "Status vocabulary?" → Selected: "off, connecting, connected, needsLogin, error, gap note" (reversible technical, one module)
[auto] [API] Q: "Endpoint shape?" → Selected: "/api/sources/twitch/connect, disconnect, status behind requireAuth" (reversible technical, local app)
[auto] [Testing] Q: "How tested?" → Selected: "fake EventSub and token servers" (reversible technical, test code)
