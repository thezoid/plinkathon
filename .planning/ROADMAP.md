# Roadmap: Plinkathon

## Overview

Milestone v1.0 takes Plinkathon from a tested 0.2.0 first pass to a public release. It starts with the plumbing every later phase leans on (a predictable data folder, one source of truth for secrets, local trust that survives tunnels) and the Windows zip, so every later phase finishes with the frozen-build smoke test passing. Verification against real OBS and Streamer.bot comes next, as soon as the owner has installed them. Then come the visual features (slot effects, sound packs, bigger moments), timer presets, native Twitch intake and the Kick recipe. The public repo, README media and first release come last, because they need the finished product and the owner's explicit approvals.

## Phases

**Phase Numbering:**
- Integer phases (1, 2, 3): Planned milestone work
- Decimal phases (2.1, 2.2): Urgent insertions (marked with INSERTED)

Decimal phases appear between their surrounding integers in numeric order.

- [ ] **Phase 1: Foundations and Windows download** - Predictable data folder, one secret list, local trust that survives tunnels, and a Windows zip that runs without Python
- [ ] **Phase 2: Real-world verification** - Overlay, obs-websocket and Streamer.bot proven against the real products, with findings fixed
- [ ] **Phase 3: Slot effects and sound packs** - Streamer audio files replace the synthesized sounds, and each slot lands with its own sound, confetti and number color
- [ ] **Phase 4: Bigger moments** - Alternate entrance for large events, ghost balls, jackpot zoom and validated custom keyframes
- [ ] **Phase 5: Timer presets** - Subathon Manager, Mix It Up and Stagetimer presets, with a warning before a resend can double time
- [ ] **Phase 6: Native Twitch intake** - Connect Twitch from the dashboard and get subs, resubs and gifts as balls without a bot
- [ ] **Phase 7: Kick through Streamer.bot** - README recipe and base time so Kick subs, resubs and gifts reach the board
- [ ] **Phase 07.1: Setup guide** - A step-by-step guide in `docs/guide/` that a streamer can follow from download to first ball, for every feature
- [ ] **Phase 8: Public repo and release** - Public repo with CI, README media and a tag-triggered release

## Phase Details

### Phase 1: Foundations and Windows download
**Goal**: On Windows, however Plinkathon is started (unzipped exe, `run.bat`, `run.ps1`), it finds its files, keeps its data in one predictable folder, never mistakes a tunnel or a Host-spoofing page for this PC, and runs from a zip without Python
**Depends on**: Nothing (first phase)
**Requirements**: FND-01, FND-02, FND-03, VER-05, REL-02, REL-04
**Success Criteria** (what must be TRUE):
  1. The exe always uses its one data folder, and `run.ps1` and `run.bat` always use the project's `data` folder, even from a shortcut with a different "Start in" folder; settings, queue and results all land there, and `PLINKATHON_DATA` still overrides it
  2. A test adds a field with the `secret` widget hint, and that field is missing from the settings export and from the defaults endpoint without editing any second list
  3. A request that carries forwarded headers, a null Origin, or a Host header outside 127.0.0.1, localhost and ::1, is asked for the token even with "Trust this PC" on, while a plain local dashboard or Streamer.bot request still works; a regression test covers both
  4. From a fresh clone with no `.venv`, `run.bat` and `run.ps1` start the app in Windows PowerShell 5.1 and in PowerShell 7, with the result recorded per shell (a shell that is not installed is recorded as not checked)
  5. A streamer can unzip the Windows zip and start Plinkathon with Python removed from PATH; the zip holds the license, a SOURCE.txt naming the exact tag URL and commit, and third-party notices (Python runtime, native libraries, fonts); a smoke script builds the zip, starts the exe on a scratch data folder and fetches `/api/health`, `/overlay` and `/static/overlay.js` (checked on this PC; a clean machine with Smart App Control is not claimed)
**Plans:** 5/5 plans executed

Plans:
**Wave 1**
- [x] 01-01-PLAN.md: Only a strict local request skips the token (wave 1)
- [x] 01-02-PLAN.md: The schema hint defines secrets, export and import without header values (wave 1)

**Wave 2** *(blocked on Wave 1 completion)*
- [x] 01-03-PLAN.md: One data folder rule, and a failed start that says why (wave 2)

**Wave 3** *(blocked on Wave 2 completion)*
- [x] 01-04-PLAN.md: Windows zip with license, source and notices, and its smoke test (wave 3)

**Wave 4** *(blocked on Wave 3 completion)*
- [x] 01-05-PLAN.md: Run scripts checked per shell, docs and the full check of the phase (wave 4)

### Phase 2: Real-world verification
**Goal**: The overlay, the obs-websocket client and the Streamer.bot hand-offs work against the real products on Windows, with product versions recorded and the findings fixed
**Depends on**: Phase 1 (checks run against the app as it ships, after the hardening, with the frozen build available)
**Requirements**: VER-01, VER-02, VER-03, VER-04, VER-06
**Owner input**: install OBS 30 (portable) and current OBS, plus Streamer.bot, on the test PC. Code fixes already identified by research (cache headers, OBS client caching, ordering and retry on a wrong password) can be built and tested against the fake server first and do not wait for the installs. Phases 3 to 7 do not depend on this phase, so they can run first if the installs are not ready.
**Success Criteria** (what must be TRUE):
  1. In OBS 30 (Chromium 103) and in current OBS, the overlay added as a browser source shows a transparent background and plays entrance, drops, sound and exit with no console errors; both OBS versions are recorded in `docs/handoff.md`
  2. The overlay's idle CPU cost in OBS, with the widget hidden and with it shown and idle, is measured and recorded with the OBS version
  3. Against real OBS with password auth, a result updates a text source (GDI+ and FreeType), restarts a media source and broadcasts a custom event; a wrong password or a wrong source name shows a readable error, a wrong password stops the retry loop, and the app recovers after OBS restarts
  4. A sub sent from a real Streamer.bot action drops a ball, and the result arrives in a Streamer.bot action with the right seconds; the variable names in the README match what Streamer.bot actually provides
  5. After the app is upgraded to a new version, OBS shows the new overlay without the streamer using "Refresh cache of current page"
**Plans:** 3 plans

Plans:
**Wave 1**
- [x] 02-01-PLAN.md: OBS client order, memory, refused login and missing sources, no-cache files and the overlay's own reload (wave 1)

**Wave 2** *(blocked on Wave 1 completion)*
- [x] 02-02-PLAN.md: tests/checkObs.py and the runs on OBS 30.2.3 and 33.0.3 (wave 2)

**Wave 3** *(blocked on Wave 2 completion)*
- [x] 02-03-PLAN.md: Records, guide pages, owner queue and the phase gate (wave 3)

### Phase 3: Slot effects and sound packs
**Goal**: A streamer can make the board sound and look their own: audio files replace the synthesized sounds, and each slot can land with its own sound, confetti and floating number color
**Depends on**: Phase 1 (the data folder resolver and the frozen-build smoke test)
**Requirements**: SND-01, SND-02, SND-03, SLOT-01, SLOT-02, SLOT-03
**Success Criteria** (what must be TRUE):
  1. A streamer can drop WAV or Ogg files into `data/sounds`, see them listed in the dashboard and choose them for tick, land and jackpot
  2. Each of the three sounds has its own volume, and changing it in the dashboard changes what the overlay plays
  3. A missing, corrupt, oversized or oddly named file (for example `NUL.wav`) leaves the board playing the synthesized sound with no error on stream, and a 0.2.0 `settings.json` still loads unchanged
  4. In the slot table, an expandable row per slot lets the streamer pick a landing sound, set confetti to auto, on or off, and pick a floating number color; the next ball landing in that slot uses them, and a flood of instant results does not stack sounds
  5. The frozen exe serves a sound from its data folder and the overlay makes no third-party requests; playback inside real OBS is recorded by Phase 2 if it has run, otherwise this phase is checked in headless Chromium and the frozen exe only, and says so
**Plans:** 7/7 plans executed

Plans:
**Wave 1**
- [x] 03-01-PLAN.md: Sound files in data/sounds are served safely and listed with a status (wave 1)

**Wave 2** *(blocked on Wave 1 completion)*
- [x] 03-02-PLAN.md: Settings fields for sound files, volumes and per-slot effects, 0.2.0 settings still load (wave 2)

**Wave 3** *(blocked on Wave 2 completion)*
- [x] 03-03-PLAN.md: The overlay plays chosen files at their volumes and falls back quietly (wave 3)

**Wave 4** *(blocked on Wave 3 completion)*
- [x] 03-04-PLAN.md: Each slot's landing sound, confetti and number color in the overlay, flood caps (wave 4)
- [x] 03-05-PLAN.md: Look tab sound fields with file list, status line and Play sound (wave 4)

**Wave 5** *(blocked on Wave 4 completion)*
- [x] 03-06-PLAN.md: Slot table detail row for per-slot effects (wave 5)

**Wave 6** *(blocked on Wave 5 completion)*
- [x] 03-07-PLAN.md: Frozen exe serves sounds, docs, and the phase gate (wave 6)
**UI hint**: yes

### Phase 4: Bigger moments
**Goal**: Large events get bigger moments and the board stays alive while idle, with the server still deciding timing and results
**Depends on**: Phase 3 (jackpot zoom builds on the landing and confetti code reworked there)
**Requirements**: MOM-01, MOM-02, MOM-03, MOM-04
**Success Criteria** (what must be TRUE):
  1. A streamer sets a size threshold, and an event at or above it uses the alternate entrance, a longer pause and an incoming banner while smaller events keep the normal ones; no ball launches before the longer entrance finishes (covered by fake-clock tests of the server's choice)
  2. With ghost balls on, a ball rolls at the chosen interval while the widget is shown and idle, with no name tag, sound or output; results, outputs and auto-hide are unchanged, and idle cost stays near zero (measured the same way as Phase 2, in OBS if it is installed, otherwise in a browser, and the record says which)
  3. With jackpot zoom on, a jackpot briefly zooms toward the winning slot and returns, and with reduced motion on there is no zoom
  4. A streamer can paste custom entrance or exit keyframes, preview them in the dashboard, and gets a plain message for invalid ones (bad JSON, `url(`, unsupported property); a hand-edited or imported settings file with bad keyframes cannot leave the board invisible, because it falls back and still appears
**Plans:** 7/7 plans executed

Plans:
**Wave 1**
- [x] 04-01-PLAN.md: Custom keyframe fields, one validator on every load path, the disk fallback and the check route (wave 1)

**Wave 2** *(blocked on Wave 1 completion)*
- [x] 04-02-PLAN.md: The server picks big moments, waits for the big entrance and pause, and sends the moment message (wave 2)

**Wave 3** *(blocked on Wave 2 completion)*
- [x] 04-03-PLAN.md: The overlay plays the big entrance, the incoming banner and guarded custom keyframes (wave 3)

**Wave 4** *(blocked on Wave 3 completion)*
- [x] 04-04-PLAN.md: Server-sent ghost balls, a self-stopping render loop and the idle cost record (wave 4)
- [x] 04-05-PLAN.md: Dashboard keyframe check line, preview gate, big moment timeline and Play big entrance (wave 4)

**Wave 5** *(blocked on Wave 4 completion)*
- [x] 04-06-PLAN.md: Jackpot zoom on a wrapper around the canvas, gated by Reduce motion (wave 5)

**Wave 6** *(blocked on Wave 5 completion)*
- [x] 04-07-PLAN.md: Frozen exe check, docs, decisions 18 and 19, and the phase gate (wave 6)
**UI hint**: yes

### Phase 5: Timer presets
**Goal**: A streamer can point the board at their subathon timer from a preset instead of hand-writing requests, and is warned before a resend could add time twice
**Depends on**: Phase 1 (frozen-build smoke test and the settings baseline)
**Requirements**: TMR-01, TMR-02, TMR-03, TMR-04
**Success Criteria** (what must be TRUE):
  1. The dashboard offers a Subathon Manager preset whose output sends the exact seconds of each result (amount 1, a numeric seconds value, a fresh id per result), asserted by a contract test against a recorded request shape from the documented v2.0.5 API
  2. The dashboard offers a Mix It Up preset and a Stagetimer preset, each with a contract test of its exact request shape
  3. Each preset's README entry and dashboard note say which product version and date it was checked and whether it was replayed against the real product on this PC or checked against its documentation only; no preset ships for a timer with no documented API
  4. Before resending a result to a target where a resend could add the time twice, the dashboard says so and asks the streamer to confirm
**Plans:** 5/5 plans executed

Plans:
**Wave 1**
- [x] 05-01-PLAN.md: Presets as server data in the schema, dropGuid, and contract tests for the Subathon Manager, Mix It Up and Stagetimer requests (wave 1)

**Wave 2** *(blocked on Wave 1 completion)*
- [x] 05-02-PLAN.md: Skip results of 0 seconds and Safe to resend in deliver, the skipped record and no retry after a read timeout (wave 2)

**Wave 3** *(blocked on Wave 2 completion)*
- [x] 05-03-PLAN.md: Dashboard preset select from the schema, the check note, the toast and the empty list copy (wave 3)

**Wave 4** *(blocked on Wave 3 completion)*
- [x] 05-04-PLAN.md: Resend warning dialog from saved settings, the Escape fix and the skipped badge (wave 4)

**Wave 5** *(blocked on Wave 4 completion)*
- [x] 05-05-PLAN.md: Frozen exe check, README timer recipes, decision 20 and the phase gate (wave 5)
**UI hint**: yes

### Phase 6: Native Twitch intake
**Goal**: A streamer can connect their Twitch account from the dashboard and have subs, resubs and gifts become balls without a bot, each counted once, surviving drops and token expiry, with no tokens exposed anywhere
**Depends on**: Phase 1 (schema-derived secret hygiene, the data folder resolver and hardened write endpoints)
**Requirements**: TWI-01, TWI-02, TWI-03, TWI-04, TWI-05, TWI-06
**Owner input**: none to build. Everything is built against a fake EventSub server and a fake token endpoint. The live check on the owner's channel uses the owner's own test app, registered by following `docs/guide/twitch.md` (owner decision 2026-12-09: Plinkathon ships no Client ID).
**Success Criteria** (what must be TRUE):
  1. From the dashboard a streamer starts a Twitch login, gets a code and a link, approves it on Twitch and sees the connection go live, with no bot and no client secret (covered against the fake Twitch servers; the live login on the owner's channel is recorded as owner UAT and marked done or still pending in `docs/handoff.md`)
  2. A Twitch sub, a shared resub and a gift of N subs reach the board at the right size (a gift of 5 is one batch worth 5 subs, which drops one ball or splits according to the existing gift setting, and recipient subscribe events add nothing); mapping is tested with payload shapes from Twitch's documentation and with any real captured payloads, and the record says which were used
  3. One real sub, resub or gift bomb counts once: a repeated message id, a gift event plus its per-recipient subscribe events, a returning subscriber who triggers both a subscribe and a resub message, and a bot reporting the same sub are each counted once, while two separate anonymous gifts of the same tier and size both count
  4. After a dropped socket, a keepalive timeout, a reconnect request or an expired access token, the connection recovers by itself with one refresh attempt, and the dashboard shows "needs login" only when that refresh fails, plus a possible-gap note for missed events (fake server tests)
  5. A sentinel token never appears in settings exports, API responses, `/ws` or logs, and Disconnect removes the stored tokens and returns the status to off; the token file lands in the data folder of the frozen exe
  6. Plinkathon ships no Twitch app or Client ID: the streamer registers their own Public Twitch app and pastes its Client ID into the dashboard, guided by `docs/guide/twitch.md`, which the dashboard's not-set-up state links to
**Plans:** 7/7 plans executed

Plans:
**Wave 1**
- [x] 06-01-PLAN.md: A Twitch sub on a fake EventSub server drops a ball, with token store, mapping and settings (wave 1)

**Wave 2**
- [x] 06-02-PLAN.md: One sub counts once: same-viewer memory, opt-in switches, cross-source ledger (wave 2)
- [x] 06-03-PLAN.md: Connect and Disconnect routes with the device code login (wave 2)

**Wave 3**
- [x] 06-04-PLAN.md: The connection survives drops, reconnects, revocations and token expiry, and reports gaps (wave 3)
- [x] 06-05-PLAN.md: Dashboard Twitch tab, connection card and pill (wave 3)

**Wave 4**
- [x] 06-06-PLAN.md: Sentinel sweep for token leaks and the frozen exe token file check (wave 4)

**Wave 5**
- [x] 06-07-PLAN.md: Twitch setup guide, README, decisions, handoff, and the phase gate (wave 5)
**UI hint**: yes

### Phase 7: Kick through Streamer.bot
**Goal**: A Kick streamer can follow a README recipe so Kick subs, resubs and gifts reach the board through Streamer.bot, with a base time they control and mass gifts counted once
**Depends on**: Phase 1 (frozen-build smoke test and the settings baseline)
**Requirements**: KICK-01, KICK-02, KICK-03
**Success Criteria** (what must be TRUE):
  1. The README has a Kick recipe with an importable Streamer.bot action that sends Kick sub, resub, gift and mass gift triggers to `/api/events`; the variable names are checked against Streamer.bot's documentation, and against a test trigger in a real Streamer.bot if Phase 2 has installed it, and the recipe says which
  2. Kick events carry no tier, so the dashboard has a base time for Kick events, and an event from Kick with no tier drops with exactly that time (test)
  3. A Kick mass gift of N counts once, as one batch worth N subs and not 2N when per-recipient triggers also fire (test with a mass gift plus recipient events); a live Kick gift is not claimed unless it was actually run
  4. The README states the known Kick limits plainly: no native receiver in v1, and a gift whose card payment failed may still add balls and time, so the streamer can correct the timer by hand
**Plans:** 2/2 plans executed

Plans:
**Wave 1**
- [x] 07-01-PLAN.md: A Kick event with no tier drops with its own base time, and a mass gift counts once (wave 1)

**Wave 2** *(blocked on Wave 1 completion)*
- [x] 07-02-PLAN.md: Streamer.bot action, README recipe, decision 24, handoff, owner queue and the phase gate (wave 2)

### Phase 07.1: Setup guide (INSERTED)
**Goal**: A streamer who has never seen Plinkathon can follow a written guide from download to the first ball on stream, and set up every v1 feature, without reading code or asking anyone
**Depends on**: Phase 6 and Phase 7 (the guide documents the finished features; Phase 6 writes its own Twitch page, which this phase links in)
**Requirements**: DOC-01, DOC-02, DOC-03
**Success Criteria** (what must be TRUE):
  1. `docs/guide/` holds a numbered set of pages linked from the README and from a guide index: install (Windows zip, Python, Docker), first run and the data folder, adding the overlay to OBS, sending subs in (Streamer.bot, native Twitch, Kick, the HTTP API), outputs and timer presets, customizing the board (slots, sounds, effects, bigger moments, themes), OBS websocket, backup and moving to a new PC, upgrading, and troubleshooting
  2. Every page is a numbered list of steps with the exact button, field or menu names the app and the third-party products show, and each step says what the streamer should see when it worked; dashboard names are checked against the running app (a test fails if a page names a settings title that the schema no longer has)
  3. The Twitch page walks through registering the streamer's own Public Twitch app (Plinkathon ships no Client ID): console address, each form field, Client Type Public, copying the Client ID into the dashboard, and the first Connect; third-party steps record the product version or the date they were checked against
  4. Screenshots of the dashboard steps come from the finished build and are kept local to the repo (no hotlinks); pages follow the project copy rules (sentence case, plain verbs, no em dashes, no horizontal rules)
**Plans:** 5/5 plans executed

Plans:
**Wave 1**
- [x] 07.1-01-PLAN.md: The drift test, the guide index, and the install and first run pages (wave 1)

**Wave 2** *(blocked on Wave 1 completion)*
- [x] 07.1-02-PLAN.md: OBS, sending subs in, Twitch, Kick and outputs pages (wave 2)

**Wave 3** *(blocked on Wave 2 completion)*
- [x] 07.1-03-PLAN.md: Customizing, OBS websocket, backup and moving, upgrading and troubleshooting pages (wave 3)

**Wave 4** *(blocked on Wave 3 completion)*
- [x] 07.1-04-PLAN.md: Dashboard pictures, README and START-HERE links, handoff, owner queue and the phase gate (wave 4)

**Wave 5** *(gap closure)*
- [x] 07.1-05-PLAN.md: The missing steps on page 07 and the Twitch page in Twitch's words (wave 5)

**UI hint**: no

### Phase 8: Public repo and release
**Goal**: The project is public at `thezoid/plinkathon` with passing CI, a tag-triggered release that ships the wheel and the Windows zip, and a README that shows what the finished product looks like
**Depends on**: Phase 1, Phase 2, Phase 3, Phase 4, Phase 5, Phase 6, Phase 7 (the scrub covers the whole history, the media shows the finished product, and the release reuses Phase 1's build scripts)
**Requirements**: REL-01, REL-03, REL-05
**Owner input**: `plinkathon-github-files.zip` for the repo root (CI, issue forms, PR template, Dependabot; not recreated from memory), an explicit yes to merge to main and to publish the first release. The public repo was created on 2026-12-08, ahead of this phase. README media needs no approval, so it comes first.
**Success Criteria** (what must be TRUE):
  1. The README shows an overlay GIF (entrance, drops, jackpot, exit) and a dashboard screenshot of the finished build, and explains the SmartScreen "More info, Run anyway" warning and how to check the zip against its published checksum
  2. Before the release, no real names, personal emails, user profile paths or secrets appear in tracked files (including `.planning/`) or in git history, gitleaks is clean, source links point at `thezoid/plinkathon`, and `data/` is absent from the zip
  3. The public repo has CI from the owner's bundle passing on Windows and Ubuntu, secret scanning and push protection on, and the source links in the app, README and SECURITY file resolving
  4. A dry run of the release workflow builds the wheel and the Windows zip, checks that the built exe starts, and uploads them without publishing; after the owner approves, pushing the first `v*` tag, which equals `plinkathon.__version__`, publishes a GitHub release with the wheel, the zip, checksums, release notes and provenance attestation
**Plans:** 4 plans

Plans:
**Wave 1**
- [x] 08-01-PLAN.md: README media and how to check the download (wave 1)
- [x] 08-02-PLAN.md: The release workflow and its dry run (wave 1)

**Wave 2** *(blocked on Wave 1 completion)*
- [x] 08-03-PLAN.md: The search for private data, the links and the gate (wave 2)

**Wave 3** *(waits for the owner: the bundle, the merges to main, the first tag)*
- [ ] 08-04-PLAN.md: CI from the owner's bundle and the first release (wave 3)

## Progress

**Execution Order:**
Phases execute in numeric order: 1 → 2 → 3 → 4 → 5 → 6 → 7 → 8

Phase 2 needs the owner to have installed OBS and Streamer.bot, and no later phase depends on it, so if the installs are not ready when it is reached, run Phases 3 to 7 first and come back. Phase 6's live check and everything in Phase 8 after the README media wait on the owner. Every phase from Phase 1 on ends with the frozen-build smoke test passing.

| Phase | Plans Complete | Status | Completed |
|-------|----------------|--------|-----------|
| 1. Foundations and Windows download | 5/5 | In Progress | - |
| 2. Real-world verification | 3/3 | In Progress | - |
| 3. Slot effects and sound packs | 7/7 | In Progress | - |
| 4. Bigger moments | 7/7 | In Progress | - |
| 5. Timer presets | 5/5 | In Progress | - |
| 6. Native Twitch intake | 7/7 | In Progress | - |
| 7. Kick through Streamer.bot | 2/2 | In Progress | - |
| 07.1 Setup guide | 5/5 | In Progress | - |
| 8. Public repo and release | 3/4 | In Progress | - |

Phases 1 to 7 and 07.1 are built, and each waits for checks only the owner can do. Plan 08-04 waits for the owner too. `.planning/v1.0-MILESTONE-AUDIT.md` has the state per requirement.
