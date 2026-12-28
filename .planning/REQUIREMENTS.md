# Requirements: Plinkathon

**Defined:** 2026-12-08
**Core Value:** A streamer can make the board their own without touching code, and every sub reliably becomes a ball on stream and the right number of seconds in their timer.

## v1 Requirements

### Foundations

- [x] **FND-01**: Settings, queue and results land in a predictable data folder however the app was started, and `PLINKATHON_DATA` still overrides it
- [x] **FND-02**: Every setting marked secret in the schema is masked or left out of exports without a second hand-kept list
- [x] **FND-03**: A request that arrives through a tunnel or with an unexpected Host header never counts as coming from this PC

### Verification

- [x] **VER-01**: The overlay runs as a browser source in OBS 30 and in current OBS with transparency, entrance, drops, sound and exit working
- [x] **VER-02**: The overlay's idle CPU cost in OBS is measured and recorded
- [x] **VER-03**: Text updates, media triggers and custom events work against real OBS with password auth
- [ ] **VER-04**: A sub sent from a real Streamer.bot action drops a ball, and the result arrives in a Streamer.bot action with the right seconds
- [x] **VER-05**: `run.bat` and `run.ps1` start the app from a fresh clone in Windows PowerShell 5.1 and PowerShell 7
- [x] **VER-06**: After an app upgrade, OBS loads the new overlay without the streamer clearing a cache

### Release

- [ ] **REL-01**: The public repo at `thezoid/plinkathon` has passing CI, real source links and no personal data or secrets in its files or history
- [ ] **REL-02**: A streamer can download a zip, unzip it and start Plinkathon on Windows without Python
- [ ] **REL-03**: Pushing a `v*` tag builds the wheel and Windows zip, checks that the built exe starts, and attaches both to a GitHub release with notes and checksums
- [x] **REL-04**: The Windows zip carries the license, a link to its exact source and third-party notices
- [x] **REL-05**: The README shows an overlay GIF and a dashboard screenshot, and explains the SmartScreen warning

### Setup guide

- [x] **DOC-01**: A streamer can follow a step-by-step guide in `docs/guide/` from download to the first ball on stream
- [x] **DOC-02**: Every v1 feature has a guide page with numbered steps, exact UI names and what success looks like
- [x] **DOC-03**: The guide shows how to register your own Twitch app and connect it, because Plinkathon ships no Client ID

### Slot effects

- [x] **SLOT-01**: Streamer can pick a landing sound for each slot
- [x] **SLOT-02**: Streamer can turn confetti on or off for each slot
- [x] **SLOT-03**: Streamer can pick a floating number color for each slot

### Sound packs

- [x] **SND-01**: Streamer can drop audio files into `data/sounds` and choose them for tick, land and jackpot in the dashboard
- [x] **SND-02**: Streamer can set the volume of each sound
- [x] **SND-03**: A missing or unreadable sound file falls back to the synthesized sound

### Bigger moments

- [x] **MOM-01**: Streamer can set a size threshold above which events use a different entrance, pause and incoming banner
- [x] **MOM-02**: Streamer can turn on ghost balls that roll while the widget is shown and idle, with no effect on results, outputs or hiding
- [x] **MOM-03**: Streamer can turn on a short jackpot zoom toward the winning slot that respects reduced motion
- [x] **MOM-04**: Streamer can paste custom entrance or exit keyframes, preview them, and gets a clear message when they are invalid

### Timer presets

- [x] **TMR-01**: Streamer can add a Subathon Manager output from a preset that applies the exact seconds
- [x] **TMR-02**: Streamer can add a Mix It Up output from a preset
- [x] **TMR-03**: Streamer can add a Stagetimer output from a preset
- [x] **TMR-04**: Streamer is warned before resending to a target where a resend could add the time twice

### Twitch

- [x] **TWI-01**: Streamer can connect a Twitch account from the dashboard with a device code, without a bot or a client secret
- [x] **TWI-02**: Twitch subs, shared resubs and gift subs drop balls without a bot
- [x] **TWI-03**: One real sub, resub or gift bomb counts once, even when Twitch sends several events or a bot reports it too
- [x] **TWI-04**: The connection recovers from drops and token expiry by itself, and the dashboard says when a new login is needed
- [x] **TWI-05**: Twitch tokens never appear in settings exports, API responses, `/ws` or logs
- [x] **TWI-06**: Streamer can disconnect Twitch, which removes the stored tokens

### Kick

- [x] **KICK-01**: Streamer can follow a README recipe that sends Kick subs, resubs and gifts from Streamer.bot to the board
- [x] **KICK-02**: Kick events, which carry no tier, get a base time the streamer can set
- [x] **KICK-03**: A Kick mass gift counts once

## v2 Requirements

- **KICK-04**: Native Kick intake, once Kick offers events a local app can receive or a public endpoint is approved
- **REL-06**: Signed Windows builds
- **SND-04**: Upload sounds from the dashboard
- **PLAT-01**: YouTube memberships
- **BRD-01**: Multiple boards chosen per event type
- **DASH-01**: Dashboard screen reader pass and translations

## Out of Scope

| Feature | Reason |
|---------|--------|
| Countdown, timer state or timer UI | Streamers already have timers they trust |
| Hosted relay or multi-tenant service | Plinkathon is a local tool |
| Kick's unofficial socket | Kick's terms bar automated access by unauthorized means |
| Results rolled in the browser | The server decides every result |
| Bundled copyrighted audio | License and takedown risk |

## Traceability

Each v1 requirement maps to exactly one phase.

| Requirement | Phase | Status |
|-------------|-------|--------|
| FND-01 | Phase 1 | Complete |
| FND-02 | Phase 1 | Complete |
| FND-03 | Phase 1 | Complete |
| VER-01 | Phase 2 | Complete |
| VER-02 | Phase 2 | Complete |
| VER-03 | Phase 2 | Complete |
| VER-04 | Phase 2 | Pending |
| VER-05 | Phase 1 | Complete |
| VER-06 | Phase 2 | Complete |
| REL-01 | Phase 8 | Pending |
| REL-02 | Phase 1 | Pending |
| REL-03 | Phase 8 | Pending |
| REL-04 | Phase 1 | Complete |
| REL-05 | Phase 8 | Complete |
| DOC-01 | Phase 07.1 | Complete |
| DOC-02 | Phase 07.1 | Complete |
| DOC-03 | Phase 07.1 | Complete |
| SLOT-01 | Phase 3 | Complete |
| SLOT-02 | Phase 3 | Complete |
| SLOT-03 | Phase 3 | Complete |
| SND-01 | Phase 3 | Complete |
| SND-02 | Phase 3 | Complete |
| SND-03 | Phase 3 | Complete |
| MOM-01 | Phase 4 | Complete |
| MOM-02 | Phase 4 | Complete |
| MOM-03 | Phase 4 | Complete |
| MOM-04 | Phase 4 | Complete |
| TMR-01 | Phase 5 | Complete |
| TMR-02 | Phase 5 | Complete |
| TMR-03 | Phase 5 | Complete |
| TMR-04 | Phase 5 | Complete |
| TWI-01 | Phase 6 | Complete |
| TWI-02 | Phase 6 | Complete |
| TWI-03 | Phase 6 | Complete |
| TWI-04 | Phase 6 | Complete |
| TWI-05 | Phase 6 | Complete |
| TWI-06 | Phase 6 | Complete |
| KICK-01 | Phase 7 | Complete |
| KICK-02 | Phase 7 | Complete |
| KICK-03 | Phase 7 | Complete |

**Coverage:**
- v1 requirements: 40 total
- Mapped to phases: 40
- Unmapped: 0

*Requirements defined: 2026-12-08*
*Last updated: 2026-12-08 after roadmap creation*
