# Stack Research

**Domain:** Local plinko widget for OBS subathons (FastAPI monolith, plain JS), adding a Windows download, release automation, native Twitch subs and Kick
**Researched:** 2026-12-08
**Confidence:** HIGH for packaging, Twitch and release automation. HIGH for the Kick facts, MEDIUM for how Kick should be scoped (it is a product call).

Scope: this covers only the new Active requirements (Windows exe zip, release workflow, native Twitch, Kick). The existing stack (FastAPI, uvicorn, websockets, httpx, plain JS) is not re-researched. Version numbers were read from PyPI and the GitHub releases API on 2026-12-08. Claims carry a source tag like [S3] that maps to the Sources list. "Unverified" means I could not check it against an official source.

## Recommended Stack

### Core Technologies

| Technology | Version | Purpose | Why Recommended |
| :-- | :-- | :-- | :-- |
| PyInstaller | 6.22.3 (2026-09-12) [S1] | Freeze the app into a Windows one-folder bundle with an exe | Supports Python 3.13 (`<3.16`) [S1]. Output may ship under any license as long as dependency licenses are honoured [S2]. Community hooks already exist for uvicorn, websockets, certifi, anyio and pydantic [S3]. Most widely used, so most documented failure modes |
| Python (build only) | 3.13 | Interpreter frozen into the bundle | The version the 41 tests already pass on. In the supported range of PyInstaller 6.22.3 [S1] |
| websockets | `>=13` already a dependency (latest 17.4) | Twitch EventSub WebSocket client | Already used by `obs.py`. No new dependency. BSD-3-Clause [S4] |
| httpx | `>=0.27` already a dependency (latest 0.29.0) | Twitch OAuth device flow and Helix subscription calls | Already a dependency. BSD-3-Clause [S4] |
| GitHub CLI `gh release create` | preinstalled on GitHub-hosted runners (unverified, check on first run) | Create the release and attach assets | No third-party action in the release path. Has `--verify-tag`, `--generate-notes`, `--prerelease`, asset globs [S5] |
| actions/checkout | v7.0.1 | Checkout in workflows | Latest release per the GitHub API [S6] |
| actions/setup-python | v7.1.0 | Pinned Python 3.13 on the runner | Latest release per the GitHub API [S6] |
| actions/upload-artifact / download-artifact | v7.0.2 / v8.0.2 | Pass the wheel and the Windows zip between jobs | Latest releases per the GitHub API [S6] |
| actions/attest | v4.2.2 | Build provenance for the zip and wheel | `actions/attest-build-provenance` is now a thin wrapper, new setups should call `actions/attest` [S7]. Free for public repositories on all current plans [S7] |

### Supporting Libraries

| Library | Version | Purpose | When to Use |
| :-- | :-- | :-- | :-- |
| pyinstaller-hooks-contrib | 2026.11 (pulled in by PyInstaller) | Hooks for uvicorn (`collect_submodules('uvicorn')`), websockets, certifi, anyio, pydantic [S3] | Automatic. Do not hand-write hidden imports for those |
| pip-licenses | 6.0.1, MIT [S4] | Generate `THIRD_PARTY_LICENSES.txt` for the zip (`--with-license-file`) | Release build only, to meet dependency license notices |
| build | latest | Build wheel and sdist in the release job | Release job only. Wheel packaging already verified in handoff |
| Twitch client code | none (own module, about 200 lines) | Device flow, token refresh, EventSub socket | Hand-rolled on websockets and httpx. See "What NOT to Use" for twitchAPI |

### Development Tools

| Tool | Purpose | Notes |
| :-- | :-- | :-- |
| `packaging/plinkathon.spec` | Single committed PyInstaller spec | Part of the AGPL Corresponding Source. Needs the SPDX header. One-folder build, console enabled, `upx=False` |
| `packaging/build.ps1` | PowerShell 5.1 compatible build and zip script | Same script runs locally and in CI so the release is reproducible by anyone |
| `packaging/smokeTest.ps1` | Start the frozen exe on a scratch data dir and hit `/api/health`, `/overlay` and `/static/overlay.js` | Catches missing data files, the main failure mode of frozen apps |
| `requirements.lock` (or constraints file) | Exact versions used for the release build | Needed for a verifiable build and for SignPath later [S9] |

## Installation

```bash
# Build machine or CI, Windows, Python 3.13
pip install -r requirements.txt
pip install pyinstaller==6.22.3 pip-licenses==6.0.1 build

# Build
pyinstaller packaging/plinkathon.spec --noconfirm
```

No new runtime dependencies are needed for Twitch. The runtime stays at fastapi, uvicorn, websockets and httpx.

## 1. Windows zip with an exe

**Recommendation (HIGH):** PyInstaller one-folder build, zipped. Not one-file.

Why one-folder:
- One-file extracts into a `_MEIxxxxxx` temp folder on every launch and starts slower [S10]. One-folder is "compress the folder and transmit it" [S10].
- Extract-and-run behaviour is what antivirus heuristics dislike. Community reports are mixed on whether one-folder avoids detections: one thread found the one-folder exe was flagged just as often, and a PyInstaller developer said the bootloader is the common factor [S11]. Treat the AV benefit as LOW confidence. The startup and debuggability benefits are documented, so one-folder wins regardless.
- The `data` folder, `sounds` folder and themes stay visible next to the exe, which fits "streamer drops audio files in a folder".

**Bundled static files (HIGH, verify in smoke test):**
- `app.py` and `engine.py` use `Path(__file__).parent / "static"` and `/ "themes"`. PyInstaller sets `__file__` for bundled modules relative to the bundle, and in one-folder mode `sys._MEIPASS` is the `_internal` folder [S12].
- Add data in the spec: `datas=[("plinkathon/static", "plinkathon/static"), ("plinkathon/themes", "plinkathon/themes")]`. `datas` tuples are (source, destination folder) [S13].
- `uvicorn.run("plinkathon.app:app")` imports by string, which PyInstaller's static analysis does not follow. Add `hiddenimports=["plinkathon.app"]` in the spec (no code change), or import the app object in `__main__`.

**Where the data directory lives (MEDIUM, owner decision, Tier 2):**
- Today `dataDir` defaults to `Path.cwd() / "data"` (`config.py`). A frozen exe launched from a shortcut or elevated can have a different working directory, so do not rely on cwd.
- Recommend: when `sys.frozen` is set, default to `Path(sys.executable).parent / "data"` (portable, discoverable, matches the Python install's `./data`). Keep `PLINKATHON_DATA` as the override. If that folder is not writable (zip opened in place, `Program Files`), fall back to `%LOCALAPPDATA%\Plinkathon` and print which one is used.
- Upgrade story to document: unzip the new version beside the old one and copy the `data` folder. If that proves annoying, switching the default to `%LOCALAPPDATA%` is a one-line change.
- `sys.executable` in a frozen app is the exe itself, not Python [S12].

**Console or windowed (HIGH):** Keep the console build. It shows the dashboard URL, gives a visible way to quit, and avoids the windowed-mode trap where `sys.stdout` and `sys.stderr` are `None` and uvicorn's logging can raise [S14]. A tray icon can be a later nicety, but pystray is LGPL, which is a Tier 3 license question, so it is not recommended now.

**Antivirus and SmartScreen (HIGH on the Microsoft facts, LOW on AV vendors):**
- Unsigned exes show "Windows protected your PC" and need "Run anyway". Self-signed is treated the same as unsigned [S15].
- Reputation builds per file hash for unsigned files, so every new release starts from zero. It can take weeks and hundreds of clean installs. There is no manual submission path for consumer SmartScreen [S15].
- Windows 11 Smart App Control "will block execution of unsigned files unless the file has a positive reputation" [S15]. This means an unsigned download may not be runnable at all for some streamers, not just warned. The Python install must stay documented as the fallback.
- EV certificates no longer bypass SmartScreen, so do not pay for EV [S15].
- Detections on PyInstaller output are a long-running, vendor-specific problem. Maintainers' answer is to report false positives and sign the exe. Rebuilding the bootloader is a gamble [S11]. Microsoft has no consumer SmartScreen submission path [S15]; the portal only helps with actual Defender detections.
- Mitigations to build into the release (all cheap): no UPX in the spec (disabling it is harmless, the AV benefit is unverified), set exe icon and Windows version resource (product name, version), publish `SHA256SUMS.txt`, publish a build provenance attestation, and put a README note explaining the SmartScreen prompt and the Python alternative.

**Signing options (Tier 3, owner decision, cost or vendor):**
1. SignPath Foundation: free certificate for OSI-licensed open source. Conditions that matter: the project must already be released in the form to be signed, builds must be verifiable and automated from source, every release needs manual approval, MFA for all members, a published code signing policy page naming SignPath, product name and version metadata set [S9]. AGPL qualifies as OSI-approved. This is the recommended route because it is free. Plan it after the first unsigned release exists.
2. Microsoft Artifact Signing (formerly Trusted Signing): from $9.99 per month, no hardware token, works from GitHub Actions, identity validation required, reputation still builds over time [S15]. Individual developers are currently limited to the USA and Canada (confirmed on the primary page, 2026-11-10) [S16].
3. Microsoft Store: avoids SmartScreen entirely [S15] but adds a store submission process. Out of proportion for v1.

**AGPL obligations when shipping the exe (HIGH on the license text, MEDIUM on practice):**
- Conveying object code requires conveying Corresponding Source. The easy compliant route is 6(d): offer the exe from a designated place and offer equivalent access to the source "in the same way through the same place at no further charge", with clear directions next to the object code if hosted elsewhere [S17]. A GitHub release page already serves source archives for the tag, so the release itself satisfies this.
- Belt and braces: put `LICENSE`, `SOURCE.txt` (tag URL and commit SHA) and `THIRD_PARTY_LICENSES.txt` inside the zip, and say in the release notes where the source for that tag is.
- Corresponding Source includes the scripts that control the build [S17], so the spec, `build.ps1` and workflow must be committed to the same repo and tag. This is already the plan.
- Keep the dashboard footer source link (decision 12, section 13). `sourceUrl` must point at the real repo before the first release.
- PyInstaller's own license lets the frozen output ship under any license; the only condition is complying with dependency licenses, and credit to PyInstaller is not required [S2].
- Bundled dependency licenses (PyPI, 2026-12-08) [S4]: certifi MPL-2.0, typing-extensions PSF-2.0, everything else in the fastapi, uvicorn[standard] and httpx tree is MIT or BSD-3-Clause (starlette, h11, httpcore, anyio, idna, click, python-dotenv, PyYAML, watchfiles, httptools, pydantic and pydantic-core, websockets, httpx, uvicorn). certifi is MPL-2.0, which is file-level copyleft and not a problem for this bundle as long as its license text ships and its source stays available from PyPI. This is my reading and not legal advice, MEDIUM. No GPL or LGPL component is bundled, which is why pystray and Qt-based toolkits stay out.
- Fonts are OFL (already tracked in `pyproject.toml` license-files). Ship the OFL text in the zip too.

## 2. Twitch native subs (EventSub over WebSocket)

**Verdict (HIGH):** Feasible with no server, no client secret and no new dependency, using the OAuth device code flow with a public client type, and EventSub WebSocket with a user access token.

**Auth:**
- Register one Twitch application as client type Public. Twitch says client IDs "are considered public and can be embedded", and registration requires 2FA on the owner's account [S18]. The Client ID can therefore ship in the open source repo. Forks should register their own (Twitch: each application needs its own Client ID, sharing can lead to suspension [S18]), so make it a setting with the project's ID as the default.
- Device code flow: `POST https://id.twitch.tv/oauth2/device` with `client_id` and `scopes`, returns `device_code`, `user_code`, `verification_uri`, `expires_in` (1800) and `interval` (5). Then poll `POST https://id.twitch.tv/oauth2/token` with `client_id`, `scopes`, `device_code`, `grant_type=urn:ietf:params:oauth:grant-type:device_code`. No `client_secret` appears in the flow. Public clients may only obtain tokens through device code or PKCE authorization code [S19].
- Poll responses: `authorization_pending` (400) until the user approves. Device codes are one time use [S19].
- Refresh: `POST https://id.twitch.tv/oauth2/token` with `grant_type=refresh_token`, `refresh_token` (URL encoded) and `client_id`. `client_secret` is not required for public clients [S20].
- Lifetimes: access token 4 hours. Public client refresh tokens expire 30 days after generation [S20] (the device flow page words it as 30 days of inactivity [S19]; plan for the stricter reading). Refresh tokens may change on every refresh, so persist the new one immediately with the existing atomic write, or a crash during refresh locks the streamer out [S19, S20].
- Validate on start and every hour with `GET https://id.twitch.tv/oauth2/validate` (`Authorization: OAuth <token>`). Twitch audits this and can throttle or revoke the key. Use the response `user_id` as `broadcaster_user_id` and check `scopes` [S21]. On 401, try one refresh; ask for a new login only if the refresh returns 400 or 401.
- Not verified: whether the Twitch console demands an OAuth redirect URL even for a device-flow-only app (the registration page does not say) [S18]. Enter `http://localhost:3000` (the value Twitch documents) as a placeholder when registering.

**Scope (HIGH):** only `channel:read:subscriptions`. It covers `channel.subscribe`, `channel.subscription.gift`, `channel.subscription.message` and `channel.subscription.end` [S22]. Avoid `user:read:chat` (needed for `channel.chat.notification`) because it is a broader permission [S22].

**Subscription types to create (all version 1, condition `broadcaster_user_id`, transport `websocket`) [S23, S24]:**

| Type | Fires when | Fields to map |
| :-- | :-- | :-- |
| `channel.subscribe` | A new sub starts, including gifts. Auto renewals do not fire it | `user_name`, `tier` ("1000", "2000", "3000"), `is_gift` |
| `channel.subscription.gift` | A viewer gifts one or more subs | `user_name` (null if anonymous), `total`, `tier`, `is_anonymous`, `cumulative_total` |
| `channel.subscription.message` | A resub notice is posted in chat. Also fires with empty text for automatic notices | `user_name`, `tier`, `cumulative_months`, `streak_months`, `message.text` |

**Mapping rules the roadmap must carry (derived from the docs, covered by recorded payload tests):**
- Gift bomb of N: one `channel.subscription.gift` (total N) plus N `channel.subscribe` events with `is_gift` true, one per recipient. Emit one `InboundEvent` with `count = total` from the gift event and drop `channel.subscribe` where `is_gift` is true. Otherwise every gift is counted twice. Anonymous gifters have null user fields, map to the existing "anonymous" default.
- `channel.subscribe` with `is_gift` false becomes a plain sub. `channel.subscription.message` becomes a resub.
- Twitch delivers at least once and resends keep the same `metadata.message_id` [S25]. Pass it as the event id so the existing intake dedupe absorbs duplicates.
- The `channel.subscribe` docs say tier "1000" is the first paid level or Prime. Prime is not distinguishable on this type. Fine for plinko, note it in docs.

**WebSocket mechanics [S26, S25]:**
- Connect to `wss://eventsub.wss.twitch.tv/ws`. First frame is `session_welcome` with `session.id` and `keepalive_timeout_seconds`.
- Subscribe within 10 seconds of the welcome via `POST https://api.twitch.tv/helix/eventsub/subscriptions` with `Authorization: Bearer <user token>`, `Client-Id`, and `transport.session_id` [S27]. App access tokens fail for WebSocket [S26, S27].
- Message types: `session_keepalive`, `notification`, `session_reconnect`, `revocation`. If nothing arrives within the keepalive window, reconnect and resubscribe. On `session_reconnect`, connect to `reconnect_url` unchanged, wait for its welcome, then close the old socket. No resubscribe needed on that path. Missed events are not replayed on a fresh session [S26].
- Close codes worth handling: 4001 (client sent inbound traffic, only pongs allowed), 4002 (ping-pong failure), 4003 (no subscription in time), 4004 (reconnect grace expired) [S25]. Because 4001 says only pongs may be sent, connect with `ping_interval=None` so the websockets library does not send its own keepalive pings. The library answers Twitch's pings automatically. This is derived from the doc wording and should be proven in the first real test (MEDIUM).
- Limits: 3 connections per user token, 300 subscriptions per connection, and `max_total_cost` 10. Subscriptions for an authorized user cost 0, so three subs are fine [S26, S28]. Keep one connection.
- A `revocation` message (user removed or revoked authorization) should surface as "reconnect Twitch" on the dashboard [S25].

**Storage and security fit:**
- Store Twitch tokens in a separate `data/tokens.json` written only by the Twitch source (refresh tokens are single use, and the dashboard round-trips the whole settings object). Needs a decisions.md entry. They must never reach `/ws` or the public config view (invariant 4).
- The device flow UI is two dashboard calls behind `requireAuth` (start, poll), so no new public endpoint is exposed and invariant 5 holds. The "input source creates InboundEvents and nothing else" shape from the handoff matches this.
- Twitch calls go outbound only, so nothing about this requires a public URL.

## 3. Kick

**Verdict (HIGH on facts):** Kick's official API delivers events by webhook only, needs a publicly reachable URL, and needs a client secret. A localhost app cannot receive Kick sub events directly. Native Kick in the same shape as Twitch is not feasible without something outside the streamer's PC.

**Facts:**
- Events are delivered as HTTP POST webhooks. The docs say the URL must be accessible over the public internet and that localhost does not work without a tunnel such as Cloudflare Tunnel or ngrok. WebSockets are not mentioned [S29]. The "WebSocket events" request in the official docs repo is open with the labels `feature` and `planned`, project status Backlog, and the last staff reply (2025-11-17) says only that it is on the roadmap. Comments continue into September 2026 without a ship announcement [S30].
- Subscription events: `channel.subscription.new`, `channel.subscription.renewal`, `channel.subscription.gifts`. New and renewal carry `subscriber`, `duration`, `created_at`, `expires_at`. Gifts carry `gifter` (null fields when anonymous), `giftees[]`, `created_at`, `expires_at`. Headers include `Kick-Event-Type` and `Kick-Event-Version` [S31]. The documented fields show no tier and no count, so a gift's size would be `len(giftees)` (inference, unverified).
- Subscribing: `POST https://api.kick.com/public/v1/events/subscriptions`, scope `events:subscribe`, `method` must be `webhook`. App tokens may subscribe to any channel by `broadcaster_user_id`. Limit 10,000 subscriptions per event type per app [S32].
- Webhook security: RSA PKCS#1 v1.5 with SHA-256 over `Kick-Event-Message-Id + "." + Kick-Event-Message-Timestamp + "." + raw body`, signature in `Kick-Event-Signature` (Base64), public key fetched at runtime from `https://api.kick.com/public/v1/public-key` and never hardcoded. A webhook that keeps failing for over a day is unsubscribed automatically [S33].
- OAuth 2.1 at `https://id.kick.com`: authorize with PKCE (S256), token exchange, app token via client credentials. `client_secret` is required for the code exchange, the client credentials grant and refresh. `localhost` redirect URIs are recommended [S34]. There is no device flow and no public-client mode. Scopes include `events:subscribe`, `channel:read`, `user:read` [S35].
- Streamer.bot already supports Kick: Kick sends webhooks, and the Streamer.bot Website Integration forwards them, so no public URL on the streamer's PC. There are Kick Subscription, Resubscription, Gift Subscription and Mass Gift Subscription triggers [S36, S37]. Subscription, Resubscription, Gift and Mass Gift trigger variables are documented (fact check); confirm the shared user name variable and whether a mass gift also fires per-recipient triggers in the app.

**Why not a native receiver in v1 (HIGH):**
1. Client secret: every streamer would have to register their own Kick developer app and paste the secret, because a secret in an AGPL repo is public. Kick's developer settings also need the streamer's own account.
2. Public URL: a tunnel puts the app on the internet. The dashboard and write API would need path-restricted ingress so only the webhook path is reachable. A new public endpoint plus a signature-based auth model is a compliance-scope change (new exposure, authn model) that needs an explicit owner decision.
3. A hosted relay that holds the secret and forwards to the local app would work but is a hosted service, which PROJECT.md puts out of scope.
4. Unofficial routes (scraping kick.com's internal Pusher feed) are outside the official API, break without notice and are not recommended.

**Recommendation:** For v1, ship Kick as a documented path through Streamer.bot (and SAMMI or a script) into the existing `POST /api/events` intake, with a README recipe and payload mapping (gift size from the count variable). Revisit native Kick if and when Kick ships client-initiated WebSocket or SSE events [S30]. If the owner wants a native receiver anyway, it is an opt-in "advanced" input source: user-supplied app credentials, user-supplied tunnel URL, signature verification per [S33], a webhook route that is the only unauthenticated write path, and tests with recorded payloads. Treat that as its own phase with its own security review, not part of the Twitch phase.

## 4. Release automation (GitHub Actions, tags `v*`)

**Recommendation (HIGH):** One workflow, `.github/workflows/release.yml`, triggered on `push` of tags matching `v*`. Three jobs. No third-party release action.

1. `wheel` (ubuntu-latest): checkout, setup-python 3.13, `python -m build`, run the test suite, `upload-artifact`.
2. `windows` (windows-latest): checkout, setup-python 3.13, install `requirements.lock` plus pinned PyInstaller, run tests, run `packaging/build.ps1`, run `packaging/smokeTest.ps1`, generate `THIRD_PARTY_LICENSES.txt`, zip as `plinkathon-<tag>-windows.zip`, write `SHA256SUMS.txt`, `upload-artifact`.
3. `release` (ubuntu-latest, `needs: [wheel, windows]`): `download-artifact`, attest, then `gh release create "$GITHUB_REF_NAME" --verify-tag --generate-notes --title "$GITHUB_REF_NAME" dist/*` (add `--prerelease` when the tag contains a hyphen) [S5].

Rules:
- Top-level `permissions: contents: read`. Only the `release` job gets `contents: write`, `id-token: write`, `attestations: write` and `artifact-metadata: write` (the permission set `actions/attest` documents) [S7].
- First step of the release job fails if the tag does not equal `v` plus `plinkathon.__version__`, so tag and package never drift. Matches the owner's `v<release>.<major>.<minor>` convention.
- Attest the zip and wheel with `actions/attest@v4`. Users can run `gh attestation verify <file> --repo <owner>/plinkathon`. Attestations give provenance, not a safety guarantee [S7, S38]. This also covers part of what SignPath will ask for (verifiable automated build) [S9].
- Pin third-party actions to a full commit SHA if any are added later. First-party `actions/*` can stay on major tags, with Dependabot (already in the owner's `.github` bundle) keeping them current. Do not recreate that bundle from memory.
- `workflow_dispatch` with a dry-run input that builds and uploads artifacts but skips `gh release create`, so the Windows build can be tested without cutting a tag.
- Release notes: `--generate-notes` plus a short fixed footer (source location, SmartScreen note, checksum command). Keep it a file passed with `--notes-file` if the footer grows [S5].

## Alternatives Considered

| Recommended | Alternative | When to Use Alternative |
| :-- | :-- | :-- |
| PyInstaller one-folder | PyInstaller one-file | Only if streamers insist on a single exe. Slower start, temp extraction, nothing to edit next to it [S10] |
| PyInstaller | Nuitka 4.4.2 (AGPL-3.0, active) [S1, S39] | If PyInstaller detections stay unmanageable after signing. Compiles to C so needs MSVC, builds are slow, and AV benefit is anecdotal. License is compatible with an AGPL project |
| PyInstaller | cx_Freeze 8.7.4 (PSF-2.0) [S1] | If a PyInstaller hook breaks. Same class of tool, smaller ecosystem |
| PyInstaller | python.org embeddable package plus a launcher [S40] | If a frozen exe is rejected by AV outright. Ships real Python, no pip, needs a custom launcher exe or batch file. Batch launcher shows up as "Python" in process lists [S40]. More work for streamers to update |
| PyInstaller | Briefcase 0.4.7 (BSD-3, needs Python 3.11 or newer) [S1] | If an MSI installer is wanted. Heavier, app-store oriented, not a double-click folder |
| Hand-rolled Twitch client | pyTwitchAPI (`twitchAPI` 4.6.1, MIT) [S1] | If the Twitch surface grows past subs (chat, redemptions). Not needed for three subscriptions and it pulls a large dependency tree into the frozen bundle |
| `gh release create` | `softprops/action-gh-release` v3.0.5 [S6] | If you need features `gh` lacks. It is a third-party action with write access to releases |
| Streamer.bot path for Kick | Native Kick webhook receiver | Only with explicit owner approval of the exposure change, see section 3 |

## What NOT to Use

| Avoid | Why | Use Instead |
| :-- | :-- | :-- |
| PyInstaller `--onefile` | Temp extraction on every launch, slower start, hides the data folder [S10] | One-folder zip |
| PyInstaller `--windowed` / `--noconsole` | stdout and stderr are `None`, so uvicorn logging can crash, and the streamer cannot see or stop the process [S14] | Console build |
| UPX compression in the spec | Adds nothing for a small app and unverified AV downside | `upx=False` |
| PyOxidizer | Last push 2024-12-24, effectively dormant (GitHub API) | PyInstaller |
| Self-signed certificate | SmartScreen treats it like no signature [S15] | SignPath Foundation or Artifact Signing |
| EV code signing certificate | No longer bypasses SmartScreen [S15] | OV via SignPath or Artifact Signing |
| App access tokens for Twitch WebSocket | Subscriptions fail [S26] | User access token from the device flow |
| Twitch authorization code flow with a client secret | Cannot embed a secret in an AGPL repo, and a local app has no secure place for one | Device code flow, public client [S19] |
| `channel.chat.notification` for subs | Needs the broader `user:read:chat` scope and per-recipient gift events you must regroup [S22, S24] | `channel.subscribe` plus `.gift` plus `.message` |
| Counting both `channel.subscription.gift` and gift `channel.subscribe` | Doubles every gift [S23] | Count the gift event, drop `is_gift` subscribes |
| Client pings on the Twitch socket | Docs say only pongs may be sent, 4001 otherwise [S25] | `ping_interval=None` |
| Kick via unofficial Pusher scraping | Not the official API, can break or violate terms | Streamer.bot forwarding, or the official webhook with a tunnel |
| Kick client secret in the repo | Public by definition in an AGPL repo | Per-streamer credentials, or do not ship native Kick |
| Shared tunnel pointing at the whole app | Exposes the dashboard and write API | Path-restricted ingress for the webhook route only |
| pystray, PyQt, other LGPL or GPL GUI toolkits for a tray icon | Copyleft license question, and new vendor surface | Console build for now |
| Third-party release actions with write tokens | Supply chain surface for no gain | `gh` CLI in the job |

## Stack Patterns by Variant

**If the owner wants a signed exe quickly and has a US or Canadian identity:**
- Use Artifact Signing from the release job, about $9.99 per month [S15].
- Because it needs no hardware token and works from GitHub Actions, and signed files can accumulate reputation per publisher [S15].

**If the owner wants free signing:**
- Ship v1 unsigned, apply to SignPath Foundation after the first release exists, add the code signing policy page and signing step [S9].
- Because SignPath requires a released, automated, verifiable build.

**If Kick matters before Kick ships WebSockets:**
- Document the Streamer.bot recipe first. Build the native receiver only as an opt-in advanced input source behind its own security review.
- Because the native route needs a public URL and per-streamer secret [S29, S34].

**If the exe is flagged by AV on a release:**
- Submit the file to Microsoft's portal [S15], keep the build identical and signed, and point users at the Python install meanwhile.

## Version Compatibility

| Package A | Compatible With | Notes |
| :-- | :-- | :-- |
| PyInstaller 6.22.3 | Python 3.8 to 3.15 (`<3.16`) [S1] | Build on 3.13 |
| fastapi 0.165.2, websockets 17.4, uvicorn 0.56.0 | Python 3.11 or newer [S1] | `pyproject.toml` says `requires-python >=3.10`. Pip on 3.10 resolves older releases, so the lowest-Python CI job is testing different versions than the exe. Pin the exe build with `requirements.lock` |
| httpx 0.29.0 | Python 3.10 or newer [S1] | Fine |
| websockets `connect` | Same call as `obs.py` | Reuse the reconnect pattern from `obs.py` (event-driven reconnect with a wait) rather than a second design |
| `actions/attest` v4 | Public repos on all current plans [S7] | Private repos would need Enterprise Cloud |
| Twitch EventSub WebSocket | User token for the broadcaster, scope `channel:read:subscriptions` [S22, S23] | The token's user must match `broadcaster_user_id` |

## Claims the roadmap depends on

| # | Claim | Confidence | Source |
| :-- | :-- | :-- | :-- |
| 1 | Twitch device code flow works for a public client with no secret, and refresh also needs no secret | HIGH | S19, S20 |
| 2 | Public client refresh tokens expire after 30 days, so streamers who skip a month must re-authorize | HIGH | S19, S20 |
| 3 | EventSub over WebSocket needs a user token with `channel:read:subscriptions` for the broadcaster and no public URL | HIGH | S22, S23, S26 |
| 4 | Gift bombs produce one gift event plus one `is_gift` subscribe per recipient, so intake must drop the latter | HIGH | S23 |
| 5 | Kick delivers events only by webhook to a public URL, with no WebSocket yet | HIGH | S29, S30 |
| 6 | Kick token exchange requires a client secret, so native Kick needs per-streamer credentials | HIGH | S34 |
| 7 | Streamer.bot already forwards Kick sub, resub, gift and mass gift events, so Kick works through the existing intake | MEDIUM (trigger variable names need confirming in the app) | S36, S37 |
| 8 | One-folder PyInstaller bundle with `datas` for `static` and `themes` resolves `__file__` paths correctly | HIGH on docs, must be proven by the CI smoke test | S12, S13 |
| 9 | Unsigned exes get SmartScreen warnings and may be blocked by Smart App Control, so the Python install stays a supported path and signing is a tracked follow-up | HIGH | S15 |
| 10 | SignPath Foundation is free for OSI open source but needs a prior release, MFA, manual approvals and a policy page | HIGH | S9 |
| 11 | AGPL 6(d) is met by hosting exe and source at the same release page, plus `SOURCE.txt` in the zip | HIGH on text, MEDIUM on practice, not legal advice | S17 |
| 12 | The `.github` bundle is still missing from the working tree, so the release workflow must be added next to the owner's CI files, not instead of them | HIGH (observed) | repo |

## Gaps

- Whether the Twitch console requires a redirect URL for a device-flow-only app (unverified).
- Whether the Twitch client must avoid sending its own WebSocket pings (inferred from close code 4001 wording, prove in the real test).
- Whether `gh` is present on the runner image used (very likely, verify on first run).
- Real behaviour of PyInstaller output against Windows Defender cannot be predicted. Test the first release build on a clean Windows 11 install with Smart App Control on.
- Kick base Subscription trigger variable names in Streamer.bot (docs marked missing [S37]).
- Whether Kick gifts carry a tier or explicit count (not in the documented payload [S31]).
- Artifact Signing individual eligibility is from a search summary, not the primary page [S16].

## Sources

- [S1] PyPI JSON API (pyinstaller 6.22.3, nuitka, cx_Freeze, briefcase, fastapi, uvicorn, websockets, httpx, twitchAPI, pip-licenses), read 2026-12-08: https://pypi.org/project/pyinstaller/ (HIGH)
- [S2] PyInstaller license page: https://pyinstaller.org/en/stable/license.html (HIGH)
- [S3] pyinstaller-hooks-contrib hook listing and `hook-uvicorn.py` (`collect_submodules('uvicorn')`): https://github.com/pyinstaller/pyinstaller-hooks-contrib (HIGH)
- [S4] PyPI license metadata for each dependency, read 2026-12-08: https://pypi.org (HIGH)
- [S5] GitHub CLI manual, `gh release create`: https://cli.github.com/manual/gh_release_create (HIGH)
- [S6] GitHub releases API for each action, read 2026-12-08: https://api.github.com/repos/actions/checkout/releases/latest and siblings (HIGH)
- [S7] actions/attest and attest-build-provenance READMEs: https://github.com/actions/attest and https://github.com/actions/attest-build-provenance (HIGH)
- [S9] SignPath Foundation conditions: https://signpath.org/terms (HIGH)
- [S10] PyInstaller operating mode: https://pyinstaller.org/en/stable/operating-mode.html (HIGH)
- [S11] Community thread on PyInstaller false positives, mixed evidence: https://discuss.python.org/t/pyinstaller-false-positive/43171 (LOW)
- [S12] PyInstaller run-time information: https://pyinstaller.org/en/stable/runtime-information.html (HIGH)
- [S13] PyInstaller spec files: https://pyinstaller.org/en/stable/spec-files.html (HIGH)
- [S14] PyInstaller common issues and pitfalls: https://pyinstaller.org/en/stable/common-issues-and-pitfalls.html (HIGH)
- [S15] Microsoft, SmartScreen reputation for Windows app developers: https://learn.microsoft.com/windows/apps/package-and-deploy/smartscreen-reputation (HIGH)
- [S16] Microsoft Learn code signing options, via search summary: https://learn.microsoft.com/en-us/windows/apps/package-and-deploy/code-signing-options (MEDIUM, individual eligibility not read on the primary page)
- [S17] GNU AGPL-3.0 text, section 6: https://www.gnu.org/licenses/agpl-3.0.txt (HIGH)
- [S18] Twitch, registering an app: https://dev.twitch.tv/docs/authentication/register-app/ (HIGH)
- [S19] Twitch, getting OAuth tokens (device code grant, public clients): https://dev.twitch.tv/docs/authentication/getting-tokens-oauth/ (HIGH)
- [S20] Twitch, refreshing tokens: https://dev.twitch.tv/docs/authentication/refresh-tokens/ (HIGH)
- [S21] Twitch, validating tokens: https://dev.twitch.tv/docs/authentication/validate-tokens/ (HIGH)
- [S22] Twitch, scopes: https://dev.twitch.tv/docs/authentication/scopes/ (HIGH)
- [S23] Twitch, EventSub channel reference (subscribe, gift, message): https://dev.twitch.tv/docs/eventsub/reference/channel/ (HIGH)
- [S24] Twitch, EventSub chat reference (`channel.chat.notification`): https://dev.twitch.tv/docs/eventsub/reference/chat/ (HIGH)
- [S25] Twitch, EventSub WebSocket reference (message types, close codes): https://dev.twitch.tv/docs/eventsub/websocket-reference/ (HIGH)
- [S26] Twitch, handling WebSocket events: https://dev.twitch.tv/docs/eventsub/handling-websocket-events/ (HIGH)
- [S27] Twitch, Create EventSub Subscription: https://dev.twitch.tv/docs/api/reference/eventsub.md (HIGH)
- [S28] Twitch, managing subscriptions and cost: https://dev.twitch.tv/docs/eventsub/manage-subscriptions/ (HIGH)
- [S29] Kick docs, events introduction: https://docs.kick.com/events/introduction (HIGH)
- [S30] Kick docs repo, WebSocket events issue 20, read 2026-12-08: https://github.com/KickEngineering/KickDevDocs/issues/20 (HIGH)
- [S31] Kick docs, event types and payloads: https://docs.kick.com/events/event-types (HIGH)
- [S32] Kick docs, subscribe to events: https://docs.kick.com/events/subscribe-to-events (HIGH)
- [S33] Kick docs, webhook security: https://docs.kick.com/events/webhook-security (HIGH)
- [S34] Kick docs, OAuth 2.1 flow: https://docs.kick.com/getting-started/generating-tokens-oauth2-flow (HIGH)
- [S35] Kick docs, scopes: https://docs.kick.com/getting-started/scopes (HIGH)
- [S36] Streamer.bot, Kick platform guide: https://docs.streamer.bot/guide/platforms/kick (HIGH)
- [S37] Streamer.bot, Kick subscription triggers: https://docs.streamer.bot/api/triggers/kick/subscriptions/gift-subscription (MEDIUM, base subscription page marked missing)
- [S38] GitHub, artifact attestations concepts: https://docs.github.com/en/actions/concepts/security/artifact-attestations (HIGH)
- [S39] Nuitka repository metadata (AGPL-3.0, active), GitHub API: https://github.com/Nuitka/Nuitka (HIGH)
- [S40] Python docs, Windows embeddable package: https://docs.python.org/3/using/windows.html (HIGH)

*Stack research for: Plinkathon 0.2.0 to v1 (Active requirements)*
*Researched: 2026-12-08*
