# Plinkathon

## What This Is

A plinko board for subathons. A sub comes in, a ball drops on an OBS overlay, the slot it lands in modifies how much time that sub is worth, and the result goes out to whatever timer or bot the streamer already uses. It is a small FastAPI app with a simple dashboard that runs on the streamer's own PC, free and copyleft (AGPL-3.0-or-later), published under the `thezoid` GitHub account.

## Core Value

A streamer can make the board their own without touching code, and every sub reliably becomes a ball on stream and the right number of seconds in their timer.

## Requirements

### Validated

Built in the 0.2.0 first pass and covered by tests or headless browser checks. None of it has run against real OBS or real Streamer.bot yet.

- ✓ Event intake over HTTP with dedupe, gift grouping and gift bomb suppression (existing)
- ✓ Server-decided results, rolled at enqueue and persisted so a restart replays the same ball (existing)
- ✓ Canvas overlay for an OBS browser source, with configurable entrance, exit and board effects (existing)
- ✓ Templated HTTP outputs with retries, HMAC signing, delivery tracking and resend (existing)
- ✓ obs-websocket v5 client: text, media and CustomEvent, tested against a fake server (existing)
- ✓ Schema-driven dashboard with live preview, themes, import and export (existing)

### Active

- [ ] Verified against real OBS, obs-websocket, Streamer.bot and Docker, with findings fixed
- [ ] Public repo at `thezoid/plinkathon` with CI, README media and a tagged release workflow
- [ ] Windows download that runs without Python, alongside the existing Python install
- [ ] Per-slot effects: each slot picks its own landing sound, confetti and floater color
- [ ] Sound packs: streamer audio files replace the synthesized sounds, with fallback
- [ ] Bigger moments: alternate entrance for large events, attract mode, jackpot camera zoom, custom keyframes
- [ ] Output presets for popular subathon timers, each checked against the real product or its documented API
- [ ] Native Twitch subs without a bot
- [ ] Kick subs through Streamer.bot into the existing intake

### Out of Scope

- A countdown, timer state or timer UI: streamers already have timers they trust (docs/decisions.md, 1)
- Microservices, a database or a frontend build step: one process a streamer can double-click (docs/decisions.md, 2 and 8)
- Hosted or multi-tenant service: this is a local tool
- Native Kick receiver: Kick delivers events only to a public webhook URL and every token request needs a client secret, so a localhost app can't receive them. Revisit if Kick ships WebSocket events or the owner approves a public endpoint
- YouTube memberships: not chosen for v1
- Multiple boards, translations and other P2 backlog items: after v1 (docs/handoff.md)

## Context

- The first pass was built in a Claude chat session and staged here without git. `docs/handoff.md` holds status and backlog, `docs/architecture.md` the design, `docs/decisions.md` the structural decisions. Read those instead of a separate codebase map.
- On 2026-12-08 all 41 tests passed on this Windows PC with Python 3.13.
- winget lists OBS 27.1.3 on this PC, outside the default path. It must be upgraded first: obs-websocket v5 is built in from OBS 28, and the overlay targets OBS 30+. Streamer.bot was not found. Docker runs inside WSL. The owner chose to install what verification needs here.
- `.github/` (CI, issue forms, PR template, Dependabot) is missing. The owner has it in `plinkathon-github-files.zip`; do not recreate it from memory.
- A streaming community suggested the idea, and the owner is scoping it out in the open. The public repo comes early, with branch protection, instead of at release time.
- Docker was verified on 2026-12-08 under WSL: the image builds, reports healthy, runs as a non-root user on a read-only root filesystem and refuses unauthenticated events.
- Research and its fact-check are in `.planning/research/`. Start with SUMMARY.md.

## Constraints

- **Tech stack**: Python 3.10+, FastAPI, plain HTML, CSS and JS. No frameworks, bundler or CDN, so streamers and forkers can edit and refresh
- **Compatibility**: the overlay must run in OBS 30's browser (Chromium 103)
- **Platform**: Windows is the daily driver. Scripts must work in PowerShell 5.1, and `run.sh` keeps working
- **OBS**: must work as a scene source (browser source) and over obs-websocket v5
- **License**: AGPL-3.0-or-later, SPDX header in every source file. Dependencies and bundled assets must be compatible
- **Ownership**: personal project under `thezoid`
- **Security**: the invariants in `CLAUDE.md` hold. `/ws` stays public and secret free, every write endpoint uses `requireAuth`
- **Configurability**: settings are defined once in `plinkathon/config.py` and the dashboard renders them
- **Style**: camelCase, no em dashes, no horizontal rules

## Key Decisions

| Decision | Rationale | Outcome |
|----------|-----------|---------|
| v1 includes per-slot effects, sound packs, bigger moments, timer presets, native Twitch and Kick | Owner's choice on 2026-12-08 | Pending |
| Ship both a Windows exe zip and the Python install | Exe for streamers, Python for tinkerers | Pending |
| Verify on this PC | Most OBS checks can be scripted here | Pending |
| Commit `.planning/` to the public repo | Versioned, backed up, visible roadmap | Pending |
| Repo lives at `thezoid/plinkathon` | Owner's instruction, matches claude-wiki decision 0007 | Pending |
| Keep "Plinkathon contributors" as the copyright line | Already in place, and this is a personal community project | Pending |
| Kick comes in through Streamer.bot, not natively | The official API can't reach a localhost app. Reverse by adding a native Kick phase after approving a public endpoint | Pending |
| Phases follow features, without GSD MVP mode | The app already works, so there is no walking skeleton to build | Pending |
| Token-free access only for a strict local check | Owner's choice on 2026-12-08: loopback client, loopback Host, no proxy headers, no null origin | Pending |
| The exe keeps data in `%LOCALAPPDATA%\Plinkathon`, or in a `data` folder next to it if one exists | Owner's choice on 2026-12-08: settings survive unzipping a new version | Pending |
| Skip the GSD codebase map | `docs/architecture.md` already covers a small codebase. Run `/gsd-map-codebase` to reverse | Pending |

## Evolution

This document evolves at phase transitions and milestone boundaries.

**After each phase transition** (via `/gsd-transition`):
1. Requirements invalidated? Move to Out of Scope with reason
2. Requirements validated? Move to Validated with phase reference
3. New requirements emerged? Add to Active
4. Decisions to log? Add to Key Decisions
5. "What This Is" still accurate? Update if drifted

**After each milestone** (via `/gsd-complete-milestone`):
1. Full review of all sections
2. Core Value check: still the right priority?
3. Audit Out of Scope: reasons still valid?
4. Update Context with current state

*Last updated: 2026-12-08 after initialization*
