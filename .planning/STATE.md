---
gsd_state_version: "1.0"
milestone: v1.0
current_phase: 8
current_phase_name: Public repo and release
status: executing
stopped_at: "Paused at 08-04, 44/45 plans: pull request 1 waits for the owner's choice about the email address on the merge"
last_updated: "2026-12-31T00:11:27.727Z"
last_activity: 2026-12-30, pull request 1 opened for phases 1 to 8, and branch `fix/faults-after-v1` on top of it. 36 of 40 requirements met, the other 4 wait for the owner
state_head: a57a379416be7b5b88ae1520184cab9e076223cf
progress:
  total_phases: 9
  completed_phases: 0
  total_plans: 45
  completed_plans: 44
last_activity_desc: Pull request 1 open for phases 1 to 8, two faults fixed after it
---

# Project State

## Project Reference

See: .planning/PROJECT.md (updated 2026-12-08)

**Core value:** A streamer can make the board their own without touching code, and every sub reliably becomes a ball on stream and the right number of seconds in their timer.
**Current focus:** Phase 8, the owner's part of the first release

## Current Position

Phase: 08 (Public repo and release), waiting for the owner
Plan: 4 of 4
Status: Plan 08-04 needs the GitHub files bundle and the first tag (see .planning/HUMAN-QUEUE.md). The approved merge (pull request 1, a draft) waits for the owner's choice about the email address GitHub would write into it
Last activity: 2026-12-30, pull request 1 opened for phases 1 to 8, and branch `fix/faults-after-v1` on top of it. 36 of 40 requirements met, the other 4 wait for the owner

Progress: [█████████░] 97%

## Performance Metrics

**Velocity:**
- Total plans completed: 0
- Average duration: - min
- Total execution time: 0.0 hours

**By Phase:**

| Phase | Plans | Total | Avg/Plan |
|-------|-------|-------|----------|
| - | - | - | - |

**Recent Trend:**
- Last 5 plans: none yet
- Trend: n/a

*Updated after each plan completion*
**Per-Plan Metrics:**

| Plan | Duration | Tasks | Files |
|------|----------|-------|-------|
| Phase 01 P01 | 7min | 2 tasks | 5 files |
| Phase 01 P02 | 13min | 3 tasks | 8 files |
| Phase 01 P03 | 11min | 2 tasks | 5 files |
| Phase 01 P04 | 28min | 3 tasks | 7 files |
| Phase 01 P05 | 80min | 3 tasks | 9 files |
| Phase 03 P01 | 35min | 3 tasks | 9 files |
| Phase 03 P02 | 25min | 3 tasks | 6 files |
| Phase 03 P03 | 30min | 2 tasks | 6 files |
| Phase 03 P04 | 12min | 2 tasks | 4 files |
| Phase 03 P05 | 20min | 2 tasks | 5 files |
| Phase 03 P06 | 40min | 2 tasks | 5 files |
| Phase 03 P07 | 40min | 3 tasks | 6 files |
| Phase 04 P01 | 35min | 3 tasks | 8 files |
| Phase 04 P02 | 30min | 3 tasks | 7 files |
| Phase 04 P03 | 45min | 3 tasks | 6 files |
| Phase 04 P04 | 40min | 3 tasks | 8 files |
| Phase 04 P05 | 50min | 3 tasks | 7 files |
| Phase 4 P06 | 25min | 2 tasks | 5 files |
| Phase 04 P07 | 45min | 3 tasks | 6 files |
| Phase 5 P01 | 40min | 2 tasks | 8 files |
| Phase 5 P02 | 25min | 2 tasks | 6 files |
| Phase 05 P03 | 25min | 2 tasks | 5 files |
| Phase 05 P04 | 35min | 2 tasks | 7 files |
| Phase 05 P05 | 55min | 3 tasks | 7 files |
| Phase 6 P01 | 12min | 3 tasks | 21 files |
| Phase 6 P02 | 14min | 3 tasks | 5 files |
| Phase 6 P03 | 25min | 3 tasks | 8 files |
| Phase 6 P04 | 40min | 3 tasks | 10 files |
| Phase 6 P05 | 55min | 3 tasks | 11 files |
| Phase 06 P06 | 45min | 3 tasks | 5 files |
| Phase 06 P07 | 55min | 3 tasks | 5 files |
| Phase 07 P01 | 25min | 3 tasks | 3 files |
| Phase 07 P02 | 40min | 3 tasks | 8 files |
| Phase 07.1 P01 | 30min | 2 tasks | 5 files |
| Phase 07.1 P02 | 28min | 3 tasks | 9 files |
| Phase 07.1 P03 | 75min | 3 tasks | 12 files |
| Phase 07.1 P04 | about 6 h elapsed | 3 tasks | 30 files |

## Accumulated Context

### Decisions

Decisions are logged in PROJECT.md Key Decisions table.
Recent decisions affecting current work:

- [Roadmap]: Foundations and the Windows build share Phase 1, so every later phase is checked against the frozen build
- [Roadmap]: Verification is Phase 2 but nothing depends on it; if OBS and Streamer.bot are not installed when it is reached, run Phases 3 to 7 first
- [Roadmap]: Kick stays a Streamer.bot recipe in v1; native Kick is v2 (KICK-04)
- [Phase 1, Tier 2]: exe data folder order is `PLINKATHON_DATA`, then a `data` folder next to the exe if it exists, then `%LOCALAPPDATA%\Plinkathon`, then the working directory for the Python install. Reverse in `paths.py`
- [Phase 01]: [Phase 1, Tier 2]: local trust header list is forwardedHeaders in security.py plus the x-forwarded- prefix; reverse by editing it
- [Phase 01]: [Phase 1, Tier 2]: export stripping runs on the server (POST /api/settings/export through redact.withoutSecrets); reverse by porting stripNode to JS
- [Phase 01]: [01-03] Port is probed before the app is imported, so a second copy never creates an Engine
- [Phase 01]: [01-03] A failed exe start waits for Enter once, only on a terminal, then exits 1
- [Phase 01]: [01-04] Zip is written with ZipArchive and forward slash names, because Compress-Archive in 5.1 writes backslashes
- [Phase 01]: [01-04] setuptools, pkg_resources and _distutils_hack excluded from the exe; the lock file keeps build tools below a marker line
- [Phase 01]: [01-05] Docs name the tunnel that sends localhost as Host and adds no header as a gap the trust rule cannot see, and advise turning Trust this PC off before any tunnel or proxy
- [Phase 01]: [01-05] The second-copy check covers one port; two copies on different ports must not share a data folder
- [Phase 03]: findSound is the single place deciding what /sounds/{name} serves; scandir listing match, never a joined client path
- [Phase 03]: Bad sound names, slot sounds, floaterColor and theme names are cleared on disk load (fromDisk context) and refused on every save path
- [Phase 03]: Overlay sound goes through one playKind: master volume times per-sound volume, a zero level returns before any audio node, a full file voice cap stays quiet
- [Phase 03]: A slot's own landing sound wins over the jackpot sound on that slot and plays at the landing volume
- [Phase 03]: Sound status lines take their limits from the listing and show the cut-off note after every status
- [Phase 03]: 03-06: open slot effects rows are tracked by index in the slot editor closure and reset on save, discard and import
- [Phase 03]: Decision 17: /sounds/{name} served without the token, provisional, narrower fallback is serving only referenced names
- [Phase 04]: 04-02: moment message nests its fields under drop; custom events never count as big; unitCount carries the whole batch to the banner
- [Phase 04]: Custom keyframes are built once per play and every failure path ends in settle, with one warning
- [Phase 04]: Ghost balls: server-picked paths sent as attract, interval from last landing, launch or ghost, only when they land before the widget hides
- [Phase 04]: Overlay render loop schedules frames only while something moves (requestDraw, redraw, keepAnimating)
- [Phase 04]: 04-05: keyframe check state is derived per paint; stale answers dropped by ticket plus text comparison
- [Phase 4]: Jackpot zoom animates the canvas inside the clipping .boardView, because a scale on an overflow:hidden element scales its clip box too
- [Phase 04]: 04-07: frozen exe proven by the same keyframe message as the source; decisions 18 and 19 stay provisional with a narrower option each
- [Phase 5]: Presets are server data in presets.py, handed to the dashboard through the targets schema hint; dropGuid is a uuid5 of the dropId
- [Phase 5]: 05-02: only read and write timeouts stop the retry; skipZero and resendSafe default off
- [Phase 05]: Add output pushes preset.target only, so check info and help never reach the draft or saved settings
- [Phase 05]: Resend warning decided from saved settings; confirmAction clears returnValue before showModal
- [Phase 05]: Decision 20: timer presets are schema data with skipZero and resendSafe switches and a dashboard-only resend warning (provisional, five owner questions)

- [Phase 07.1 inserted 2026-12-09]: Setup guide in `docs/guide/`, owner request; a GitHub Wiki was not used because it is not versioned with the code or reviewed through PRs (reverse: mirror `docs/guide/` to the wiki in Phase 8)
- [Phase 6]: 06-01: tokens.json is version 1 from the first write; a corrupt token file is deleted, never backed up
- [Phase 6]: 06-01: Client ID validated in a before-validator so a bad on-disk value is cleared without losing the rest of settings.json
- [Phase 6]: 06-01: first Client ID paste with no tokens reads off; needsLogin only when a login existed (Tier 2)
- [Phase 6]: 06-02: bomb versus single is decided on the original gift count; native Twitch gifts add no bombBudget and are never suppressed by it
- [Phase 6]: 06-02: the cross-source ledger matches native Twitch against any other source only, never two non-Twitch sources
- [Phase 6]: 06-03: a login is kept only when validate names the saved Client ID, a user id and channel:read:subscriptions
- [Phase 6]: 06-03: Disconnect deletes tokens.json and sets off before the best-effort revoke; Cancel login reuses it
- [Phase 6]: 06-03: Twitch failures map to 409, 400 and 502 only, never our 401
- [Phase 6]: 06-04: A session that ends after being live is a drop (connecting, gap starts); one that never got live is an error and stays error across retries
- [Phase 6]: 06-04: A dead login (revocation, subscribe 403, refused refresh, second subscribe 401 after a good refresh) is handled in TwitchSource.endLogin: tokens.json deleted, needsLogin, no retry
- [Phase 6]: 06-04: Refresh runs shielded behind refreshLock and is saved before use; a rotation that lands after Disconnect is dropped
- [Phase 6]: 06-05: the Twitch card takes its state only from the status answer, drops answers that left before the last user action, and shows only fixed copy (no Twitch text)
- [Phase 6]: 06-05: Cancel login keeps the code box until the server confirms the cancel; a failed cancel leaves it on screen
- [Phase 06]: 06-06: the Twitch sentinel sweep checks exact issued values across every API answer, /ws frame, console output and data file except tokens.json; the exe smoke seeds a token file for another Client ID so no Twitch traffic is needed
- [Phase 06]: Decisions 21 and 22 recorded in docs/decisions.md: Twitch tokens live in tokens.json outside Settings, and each streamer brings their own Public Twitch app (owner decided 2026-12-09)
- [Phase 06]: Decision 23 recorded (provisional): a sub counts once in three layers with a 10 minute same-viewer window and a 60 second cross-source window; the owner confirms via the 06-07 SUMMARY list
- [Phase 06]: The phase 6 gate ran once at commit 4fdc82a against fakes and stubs; every live Twitch check is Not verified yet item 11 and the 06-07 For UAT list
- [Phase 07]: 07-01: stored tier of a tierless Kick event stays 1; Kick has its own lane in batch and bomb keys and never enters the cross-source ledger
- [Phase 07]: Kick recipe ships as a C# file and README steps, with no import string until a real export supplies the Kick trigger numbers
- [Phase 07]: The Kick action sends no id: Streamer.bot does not expose Kick's message id, so a duplicate delivery counts twice and the README says so
- [Phase 07.1]: [07.1-01] Dashboard literals come from .js (whole quoted strings) and .html (whole tag text) only; an HTML attribute is not a name
- [Phase 07.1]: [07.1-01] Install page leads with Python and run.bat; one release comment marks the paragraph phase 8 changes
- [Phase 07.1]: [07.1-02] twitch.md keeps every instruction word: only marks, Save changes, a result per step and the closing section changed
- [Phase 07.1]: [07.1-02] Sending subs in is one hub page linking twitch.md and 05-kick.md; What was checked is a date and three bullets everywhere
- [Phase 07.1]: [07.1-03] Troubleshooting is grouped by where the problem is, after three checks that tell front, inside and after Plinkathon apart
- [Phase 07.1]: [07.1-03] A base time of 0 drops nothing and says nothing: documented as a troubleshooting row and queued as a backlog candidate, the app is unchanged
- [Phase 07.1]: A Tier 2 fix on twitch.md against the plan's lock: two false sentences corrected, the path stays: 07.1-CONTEXT.md only fixes the page's path; restore it from 3c79c20 to reverse
- [Phase 07.1]: Tests that start a real process wait up to 90 seconds (startLimitS), a ceiling and not a target: This PC took 6 to 24 seconds to import the packages on 2026-12-21

### Pending Todos

Owner actions. None of these block the autonomous run; each phase notes when it needs one.
- Done 2026-12-09: OBS 30.2.3 portable at `local/obs30` (gitignored, portable_mode.txt set, SHA-256 matches the release notes). Launch with `local\obs30\bin\64bit\obs64.exe`. OBS 33.0.3 (installed and portable), Streamer.bot 1.0.7 and PowerShell 7 are ready on the test PC
- Changed 2026-12-09: Plinkathon ships no Twitch app or Client ID; each streamer registers their own. For the Phase 6 live check, the owner registers a personal test app by following `docs/guide/twitch.md` once it exists. Nothing to send to the agent
- Provide `plinkathon-github-files.zip` for the repo root in Phase 8. It is not to be recreated from memory
- Give an explicit yes to each merge to main and to the first release. The public repo exists since 2026-12-08, with a ruleset on main; add required CI checks to it once the `.github` bundle is in

Owner decisions. The run proceeds with the default shown; each is reversible:
- Local trust (Phase 1): decided on 2026-12-08, see 01-CONTEXT.md
- Twitch tokens in a separate `tokens.json`, plain JSON (Phase 6): decided by the owner on 2026-12-09, see 06-CONTEXT.md
- Twitch tier upgrades and gift or Prime to paid switches (Phase 6): decided by the owner on 2026-12-09, opt-in extra-ball switches, default off
- Signing after v1: apply to SignPath Foundation (free for open source, publisher shows as SignPath Foundation), pay for Artifact Signing (about $9.99 per month, individuals in the USA and Canada), or stay unsigned. v1 ships unsigned in every case (REL-06 is v2)
- Research listed two smaller items as owner calls: a licensing check on the Subathon Manager preset beside AGPL (Phase 5), and wording of invariant 1 for ghost balls (Phase 4 defaults to server-driven ghost balls, so the wording stays as is)

Known verification limits, so nobody is surprised later:
- Live checks of Mix It Up, Stagetimer, a live Kick gift and a clean Windows 11 with Smart App Control may not be possible on this PC; phase criteria say what was run live and what was checked against documentation only

### Blockers/Concerns

None.

## Deferred Verification

| Phase | State | Resume |
|-------|-------|--------|
| 01 | verification_deferred_human: waits on the owner's settings import choice (protect, ask or leave) and the real-PC checks in 01-VERIFICATION.md | /gsd-verify-work 1 |
| 02 | executing: portable OBS 30.2.3 and 33.0.3 run on the test PC; Streamer.bot (VER-04) and OBS 33 with its WebSocket server on wait for the owner | /gsd-autonomous --only 2 |
| 03 | human_needed: code, review, security, validation and smoke done at 01481d3; waits on owner question 1 (token-free /sounds/{name}), the fallback order answer, the provisional design picks and real OBS playback (phase 2) | /gsd-verify-work 3 |
| 04 | human_needed: 4/4 criteria verified in headless Chromium and the full suite; waits on OBS 30 playback and idle cost (phase 2), the owner's looks-and-feel UAT, a frozen-exe smoke rerun at the current head and the five owner questions in 04-07-SUMMARY.md | /gsd-verify-work 4 |
| 05 | human_needed: 4/4 criteria verified at b3d4442 (423 passed, all check scripts, frozen exe smoke 54 ok in 5.1 and 7); waits on real-product replays of Subathon Manager and Mix It Up, the owner's looks-and-copy pass, the five owner questions in 05-05-SUMMARY.md and OBS 30 (phase 2) | /gsd-verify-work 5 |
| 06 | human_needed: 6/6 criteria verified against fakes at 6577193 (582 passed, Twitch card check, frozen exe smoke 62 ok in 5.1 and 7); waits on the live Twitch login, the 4 hour refresh, real payloads, certificates from the exe, the card look and the eight owner questions in 06-07-SUMMARY.md | /gsd-verify-work 6 |
| 07 | human_needed: 3/4 criteria verified at 207b56f (611 passed, frozen exe smoke 62 ok in 5.1 and 7); criterion 1 waits on the owner's real Streamer.bot build, test and export (no import string can be made without it), one real Kick gift and the four Kick questions | /gsd-verify-work 7 |
| 07.1 | human_needed: 25/33 must-haves verified at 581e5df, none failed; waits on the cold read, the third-party steps in the real apps, five guide choices and one secret-in-error-text decision (07.1-UAT.md) | /gsd-verify-work 07.1 |

## Deferred Items

Items acknowledged and deferred at milestone close, most recent first:

| Category | Item | Status | Deferred At | Milestone |
|----------|------|--------|-------------|-----------|
| *(none)* | | | | |

## Session Continuity

Last session: 2026-12-31T00:09:49.176Z
Stopped at: Paused at 08-04, 44/45 plans: pull request 1 waits for the owner's choice about the email address on the merge
Resume file: None
