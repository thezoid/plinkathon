# Project Research Summary

**Project:** Plinkathon
**Domain:** Local subathon plinko widget for OBS (FastAPI monolith, plain JS overlay), adding a Windows download, release automation, native Twitch subs, Kick, and visual and output features
**Researched:** 2026-12-08
**Confidence:** MEDIUM-HIGH (platform facts fact-checked against primary docs; nothing has run against real OBS, Streamer.bot, Subathon Manager or a frozen build yet)

## Executive Summary

Plinkathon is an existing, tested 0.2.0 local tool: events come in over HTTP, the server rolls the result, an OBS overlay animates it, and templated outputs push the modified time to the streamer's own timer. The remaining v1 work attaches cleanly to existing seams. Input sources only build `InboundEvent`s and call `Engine.handleEvent`. Per-slot effects and sound packs are overlay-side lookups by `slotIndex`. Alternate entrances are a server-chosen variant of the existing presence transition. Twitch needs no new dependency (websockets and httpx are already present). Packaging is a PyInstaller one-folder zip built in CI.

Recommended approach: verify against real OBS first, lay small foundations (paths, token store, schema-derived secret list, security hardening), freeze early with a CI smoke test, then add overlay features, timer presets and native Twitch. Kick ships in v1 as a Streamer.bot recipe only. Kick's official events are webhook-only to a public URL and every token request needs a client secret, so a localhost app cannot receive them natively. Native Kick waits for Kick WebSocket events or an owner decision on a public endpoint.

Main risks: double counting (bot plus native, gift event plus per-recipient subscribes, a returning subscriber firing two Twitch events), Twitch token lifecycle (single-use refresh tokens, 4 hour access tokens), the OBS 30 Chromium 103 floor, untrusted keyframes and audio, unsigned exe friction (SmartScreen, Smart App Control), and a public-repo scrub before the first push. Every preset request shape must be replayed against the real product before it ships.

## Corrections

Applied from the independent fact check. STACK.md, ARCHITECTURE.md and PITFALLS.md were edited to match. FEATURES.md was not, so this list wins over it.

- **Native Kick needs no user OAuth login.** An app token (client credentials) plus the broadcaster's user id can subscribe. It still needs a public URL and a client id and secret held by whoever runs the receiver. HTTPS is sensible but not stated as required.
- **"Any tunnel defeats Trust this PC" is overstated.** uvicorn trusts proxy headers from 127.0.0.1 by default, so tunnels that send X-Forwarded-For (ngrok does) are treated as remote. Tunnels that send none (raw TCP, SSH forwards) still bypass the token. Keep the hardening work (webhook-only listener, explicit forwarded-header handling, regression test) and call it a fragile default.
- **Kick payload fields are documented:** `subscriber.username`, `gifter.username`, `giftees[].username`. Do not rely on `is_anonymous` being true for anonymous gifts (open bug 340).
- **Kick delivery is not confirmed at-least-once.** Dedupe on the message id, do not plan on redelivery. Whether a gift also fires `channel.subscription.new` per recipient is unverified.
- **New Kick pitfall:** open bug 315 reports gift webhooks firing when the card payment was declined. A failed gift may still drop balls and add time. It probably affects the Streamer.bot relay too (inference). Note it in the README recipe and let the streamer correct time by hand.
- **Streamer.bot Kick trigger variables are documented** (Subscription, Resubscription, Gift, Mass Gift). FEATURES.md was right. Still confirm the shared user name variable and whether a mass gift also fires per-recipient triggers.
- **SAMMI is not a confirmed Kick path.** Promise only Streamer.bot for Kick in v1.
- **Kick's unofficial Pusher socket is the highest risk route.** Kick Terms of Service 1.4(b) and (k) bar automated access and unauthorized means. Do not build on it.
- **Kick Developer Terms were not publicly readable.** Before any native or hosted Kick work, someone signed in to Kick must read them at https://kick.com/settings/developer.
- **Twitch gift `total` is the number of subs in the gift** (including matched subs). Only `cumulative_total` counts months. There is no duration field. `count = total` is right.
- **Twitch double count for returning subscribers.** `channel.subscribe` also fires for resubscribe after a lapse, tier upgrades and gift/Prime-to-paid switches. `channel.subscription.message` also fires with an empty message when Twitch posts its own notice. One returning subscriber can fire both, with different message ids. Add a same-user dedupe window (length set from recorded payloads) and decide whether upgrades and switches should drop a ball.
- **Twitch matching gifts** can arrive as a separate gift event, so one viewer gift can produce two legitimate gift events. Fingerprint dedupe must not merge two anonymous gifts with the same tier and count.
- **`channel.subscription.gift` fields are documented** (`user_*` null if anonymous, `total`, `tier`, `cumulative_total`, `is_anonymous`). The FEATURES.md open item is closed.
- **`message_id` dedupe on the WebSocket is required** (Twitch documents at-least-once).
- **Register the Twitch app as Public.** Use `http://localhost:3000` as the redirect placeholder.
- **Refresh tokens are single use and rotate.** Store them in a separate `tokens.json` written only by the Twitch source, not in Settings (the dashboard PUTs the whole draft and would write back a dead token). Needs a `decisions.md` entry because it departs from `docs/handoff.md`.
- **On 401, try one refresh before asking for login.** Access tokens last 4 hours. Set `needsLogin` only when the refresh returns 400 or 401.
- **Limits:** 3 connections per user token, 300 subscriptions per connection, and at most 3 subscriptions with the same type and condition. WebSocket Ping frames do not reset the keepalive timer. Keep `ping_interval=None` as a precaution.
- **Prime subs** are indistinguishable from tier 1 here, so `primeMultiplier` has no effect on native Twitch events. Say so in the README or dashboard.
- **Subathon Manager preset is unsafe as drafted.** In v2.0.5, `ExternalSub` with seconds 0 and points 0 falls back to the seeded DEFAULT (60 s, 1 point), and active multipliers alter the result. Send `amount` 1 and an unquoted numeric `seconds`. Consider `Command` with `AddTime` or `SubtractTime` (exact seconds, no multiplier, zero rejected), but that path ignores `id`, so a retry can double-add. REST is `http://127.0.0.1:14040/api/data/control` by default, configurable, loopback only, no auth. The fixed test id works once; use a new GUID per result.
- **Chat-command timers may be reachable** through Mix It Up's `POST /chat/message`, untested. Do not ship them as verified presets.
- **README wording:** "no documented API found", not "has no API", for closed timers. The tawmae page could not be read (expired certificate). Streamer.bot Subathon Countdown Timer: "no documented API; DoAction bridge untested".
- **Microsoft's submission portal does not clear consumer SmartScreen warnings.** Use it only for real Defender detections. Artifact Signing is confirmed at about $9.99 per month, individuals limited to USA and Canada, first releases still warn. SignPath signs with SignPath Foundation as the publisher, not the owner.
- **Briefcase can also output a zip.** This does not change the PyInstaller choice.
- **"One-folder reduces antivirus detections" is unverified.** Choose one-folder for startup and diagnosis.
- **Frozen bundle notices:** the pip license report does not cover the Python runtime and native libraries. Add those notices separately.
- **Default data dir (STACK.md vs ARCHITECTURE.md) is not settled by sources.** Recommend the ARCHITECTURE.md order: `PLINKATHON_DATA`, then a `data` folder next to the exe if it exists, then `%LOCALAPPDATA%\Plinkathon`, then cwd for the Python install. Tier 2, log it.
- **Streamer.bot DoAction:** no documented HTTP auth, and how `args` surface in the action is undocumented. Confirm `%seconds%` in a real action.
- PyInstaller 6.22.3 supports Python 3.13 (metadata level, no build run).

## Key Findings

### Recommended Stack

No new runtime dependencies. Detail in `STACK.md`.

**Core technologies:**
- PyInstaller 6.22.3, one-folder, console build, `upx=False`, Python 3.13: Windows zip without Python. One-file is slower and extracts to temp each launch. Windowed mode breaks uvicorn logging.
- pyinstaller-hooks-contrib (automatic) and pip-licenses 6.0.1 (release only): hooks for uvicorn and others, and `THIRD_PARTY_LICENSES.txt`.
- Twitch EventSub over WebSocket with device code flow, Public client, scope `channel:read:subscriptions` only. Three version 1 subscriptions (`channel.subscribe`, `channel.subscription.gift`, `channel.subscription.message`), cost 0. Hand-rolled module of about 200 lines, not twitchAPI.
- `.github/workflows/release.yml` on `v*` tags: wheel, windows and release jobs, `gh release create --verify-tag`, `actions/attest` v4 provenance, `contents: write` only on the release job, tag must equal `plinkathon.__version__`, `workflow_dispatch` dry run.
- Kick: Streamer.bot relay only for v1.
- Signing (Tier 3): ship v1 unsigned, apply to SignPath Foundation after the first release (free, OSI, per-release approval). Artifact Signing is the paid alternative. EV and self-signed do not help.

**Critical requirements:** the zip carries `LICENSE`, `SOURCE.txt` (tag URL and commit), `THIRD_PARTY_LICENSES.txt` and the OFL text. Build scripts live in the same repo and tag. `sourceUrl` must point at the real repo before release. Build from a pinned `requirements.lock`.

### Expected Features

**Must have (v1):**
- Real OBS, obs-websocket and Streamer.bot verification with fixes.
- Streamer.bot DoAction preset, and Streamer.bot as the documented Twitch and Kick intake path.
- Sound packs (local files, per-sound volume, synth fallback) and per-slot effects.
- Windows download, public repo, CI and release.

**Should have (differentiators):**
- Bigger moments: server-chosen alternate entrance, incoming banner, server-driven attract mode, jackpot camera zoom, validated custom keyframes.
- Timer presets only where a documented API exists (Subathon Manager with the corrected shape, Mix It Up, Stagetimer), each replayed live.
- Native Twitch intake.

**Defer (v1.x and v2+):** native Kick, dashboard sound upload, more timer presets, text to speech, multiple boards, translations.

**Anti-features:** built-in timer UI, hosted relay, bundled copyrighted audio, browser upload to arbitrary paths, browser-side result randomness, unofficial Kick scraping.

### Architecture Approach

Flat modules and one call seam. A source is a pure `mapNotification()` plus a thin async transport that calls `Engine.handleEvent`, wired like `ObsClient`. No base class or plugin loader. The server decides results and sequences, and the overlay maps names to effects. Detail in `ARCHITECTURE.md`.

**Major components:**
1. `paths.py` (new): the only module that checks `sys.frozen`; lazy data dir; also pass the app object to `uvicorn.run`.
2. `tokens.py` (new): `tokens.json` via `atomicWriteJson`, written before the new access token is used, never returned by any API, `/ws` or logs.
3. `sources.py` and `twitch.py` (new): small registry, fixed public status vocabulary (`off`, `connecting`, `connected`, `needsLogin`, `error`), device flow behind `requireAuth`.
4. `keyframes.py` (new): pure allowlist validator (no `url(`, `var(`, or individual `translate`/`rotate`/`scale`, which Chromium 103 lacks), plus a mandatory overlay try/catch fallback that always calls `settle`.
5. `config.py` and `engine.py` (changed): derive `secretPaths` from the schema `secret` hint (server and dashboard lists currently drift), `AnimationSettings.sequence(name)` as the single timing resolver, `widget.sequence`, a server-sent `attract` message that never touches `lastActivityMs`.
6. `overlay.js` and `dashboard.js` (changed): slot lookup at landing by `slotIndex`, `sound.playFile` with synth fallback, hand-built slot detail row (the preset loader would drop new fields).

### Critical Pitfalls

1. **Double counting** across bot and native, gift event plus per-recipient `channel.subscribe`, and returning-subscriber double events. Drop `is_gift` subscribes, use `count = total`, dedupe on `message_id` (required), add a cross-source fingerprint window and a same-user window, add a per-type source-of-truth setting, and use per-event keys for anonymous gifts. Test with recorded real payloads.
2. **Twitch token lifecycle.** One refresh at a time behind a lock, save before use, try one refresh on 401, `needsLogin` only on refresh failure, validate at start and hourly. A crash between rotation and write still forces a re-login, so offer a one-click device flow. 30 days unused means a new login.
3. **OBS 30 is Chromium 103.** Keep an OBS 30 portable install as the floor and re-test on OBS 33 (CEF 150). Feature-detect. Document only WAV and Ogg until formats are proven in real OBS.
4. **Untrusted keyframes and audio.** Validate in the Pydantic model on every load path. Derive timing from duration fields only. Serve sounds by directory listing id, with size caps, Windows reserved names handled, decode once, no `url()`.
5. **Unsigned exe friction and the public-repo scrub.** SmartScreen and Smart App Control can block an unsigned exe, so the Python install stays supported. Scrub personal names and local paths from tracked docs (including `.planning/`), run gitleaks, replace `OWNER` placeholders and confirm `data/` is not in the zip before the first public push.

Also: Kick tunnel exposure (only if native Kick is built), `obs.py` caching optimistic state and swallowing failures, stale OBS cache after upgrade (send `Cache-Control: no-cache`), preset drift and non-idempotent retries.

## Implications for Roadmap

### Phase 1: Real-world verification
**Rationale:** Settles audio autoplay, Chromium 103 behavior, transparent canvas, obs-websocket shapes and the Streamer.bot request shapes later phases lean on.
**Delivers:** Verified OBS (upgrade from 27.1.3 first), obs-websocket, Streamer.bot (HTTP server, DoAction args, Kick trigger variables); `obs.py` fixes (cache after success, ordered worker, stop retry on 4009); cache headers; version matrix in `docs/handoff.md`.
**Avoids:** Pitfalls 6, 8, 9, 10, 11, 15, 16.

### Phase 2: Foundations and security hardening
**Rationale:** Small enablers every later phase uses. Hardening precedes any tunnel documentation.
**Delivers:** `paths.py` and `uvicorn.run(app)`; schema-derived secret list with a test; `tokens.py` and source registry stub; `Host` allowlist and explicit forwarded-header handling with a regression test (Tier 3); `decisions.md` entry for `tokens.json`.

### Phase 3: Public repo, CI and Windows exe
**Rationale:** Freeze early so every later phase is frozen-checked. The scrub gates any push.
**Delivers:** Scrub, gitleaks, `OWNER` replaced, owner's `.github` bundle installed (do not recreate), PyInstaller spec, `build.ps1`, `smokeTest.ps1`, release workflow with dry run and attestation, SHA256SUMS, license notices, README SmartScreen note. Unsigned v1, SignPath after the first release.
**Avoids:** Pitfalls 9, 13, 14.

### Phase 4: Per-slot effects and sound packs
**Rationale:** Overlay and config only, lowest risk, shared audio loader and `soundFile` widget.
**Delivers:** `PlinkoSlot` fields, `/sounds/{name}`, `/api/sounds` behind `requireAuth`, `sound.playFile` with fallback, instant-flood rate limit, slot detail row.
**Avoids:** Pitfalls 7 (audio), 8.

### Phase 5: Bigger moments
**Rationale:** Internal order: sequence resolver refactor with tests first, `keyframes.py` plus overlay guard, alternate entrance, incoming hold, attract, camera zoom.
**Delivers:** Server-chosen sequences, validated custom keyframes, attract via server message, zoom on an inner wrapper, reduced motion honored.
**Avoids:** Pitfalls 7 (keyframes), 10; keeps invariants 1 and 3.

### Phase 6: Output presets
**Rationale:** Independent of overlay work, can run parallel to Phase 4 or 5. Needs Phase 1 verification.
**Delivers:** Streamer.bot DoAction, Subathon Manager (corrected shape), Mix It Up and Stagetimer presets with contract tests, labeled resend for non-idempotent targets, README recipes and an importable Streamer.bot action.
**Avoids:** Pitfall 12.

### Phase 7: Native Twitch intake
**Rationale:** Depends on `tokens.py`, the registry and secret hygiene. Start the human action (register a Public Twitch app, get the client id) as soon as the roadmap is approved.
**Delivers:** Device flow, refresh with lock, EventSub state machine, `mapNotification`, cross-source and same-user dedupe, source-of-truth setting and conflict banner, dashboard status with gap reporting, fake EventSub server tests, a recorded real gift bomb.
**Avoids:** Pitfalls 1 to 4.

### Phase 8: Kick via Streamer.bot recipe
**Rationale:** No server code. Kick has no tier field, so intake needs a default tier. Use Mass Gift `count` for gift size.
**Delivers:** README recipe, verified Streamer.bot action, note on bug 315 and manual time correction.
**Deferred:** native Kick receiver, as its own phase with its own security review, only after the owner approves a public endpoint, an RSA verify dependency (such as `cryptography`) and a per-streamer secret, and after the Developer Terms are read.

### Phase Ordering Rationale

- Verification first because audio, Chromium 103 and request shapes gate several later phases.
- Foundations before the exe and Twitch because both consume `paths.py`, `tokens.py` and the secret derivation.
- Exe before feature phases so the CI smoke test checks every later file path.
- Twitch after presets and visual work, but register the Twitch app early because it has human lead time.

### Research Flags

Needs `/gsd-plan-phase --research-phase`:
- **Phase 1:** real products, version-specific behavior, OBS audio format decoding.
- **Phase 6:** each preset shape must be replayed live (Subathon Manager seconds 0 fallback, DoAction args, Mix It Up auth).
- **Phase 7:** gift and resub ordering and timing need recorded payloads; the same-user window length is data driven.
- **Phase 8 (native Kick, if approved):** Developer Terms, per-recipient events, signature handling.

Standard patterns (skip research-phase):
- **Phase 2:** local refactors.
- **Phase 3:** PyInstaller and GitHub release flow are documented; the smoke test settles unknowns.
- **Phases 4 and 5:** the design is specified in ARCHITECTURE.md; only OBS format checks depend on Phase 1.

## Confidence Assessment

| Area | Confidence | Notes |
|------|------------|-------|
| Stack | HIGH | Versions and licenses read from PyPI and GitHub APIs and re-checked. No build run |
| Features | MEDIUM | Request shapes confirmed from docs and Subathon Manager source, none run live. Closed timers are "no documented API found" |
| Architecture | HIGH | Read at file and line, platform claims fact-checked. Frozen behavior reasoned, not run |
| Pitfalls | MEDIUM-HIGH | Platform facts HIGH. Corrections applied (gift total, returning-subscriber double events, bug 315) |

**Overall confidence:** MEDIUM-HIGH

### Gaps to Address

- Real Twitch event ordering for gifts, resubs and returning subscribers: record payloads on a test channel and set the same-user window from them.
- Kick gift behavior (per-recipient `new` events, failed-payment webhooks) and Streamer.bot mass gift double firing: test live or document the limit.
- OBS 30 audio formats, reduced motion and idle CPU: Phase 1.
- Streamer.bot HTTP auth and arg surfacing: Phase 1.
- Default exe data dir: decide in Phase 2 (recommended order above).
- Twitch console redirect URL requirement: use `http://localhost:3000`, confirm at registration.
- Frozen build and Defender behavior: test on a clean Windows 11 with Smart App Control on.
- Owner Tier 3 decisions: Twitch app registration, signing vendor (SignPath or Artifact Signing), Kick scope (Streamer.bot only recommended), Host and forwarded-header hardening, Subathon Manager preset AGPL confirmation, attract mode wording of invariant 1.

## Sources

### Primary (HIGH confidence)
- Twitch EventSub, authentication and scopes docs (dev.twitch.tv), plus a live WebSocket test on 2026-12-08
- Kick docs (docs.kick.com), KickDevDocs issues 20, 315, 340, 413, Kick Terms of Service 1.4
- Streamer.bot docs, Mix It Up developer API, Stagetimer API docs
- Subathon Manager v2.0.5 source and docs
- PyInstaller docs, PyPI JSON metadata, GitHub releases API, actions/attest
- Microsoft Learn (SmartScreen reputation, code signing options), signpath.org/terms
- OBS release notes 31 to 33, obs-websocket protocol, obs-browser source
- Project code read at file and line (see ARCHITECTURE.md)

### Secondary (MEDIUM confidence)
- Streamlabs and StreamElements alert docs (table stakes)
- Timer vendor pages (Marathon-Timer, Mustached Maniac, Streamer.bot extension)

### Tertiary (LOW confidence)
- PyInstaller false-positive threads, OBS audio forum reports, search-excerpt-only claims

*Research completed: 2026-12-08*
*Ready for roadmap: yes*
