# Human queue

UAT board: https://claude.ai/artifact/AkzaxCMUC5dgSKriAF2f6w

## Run summary
Autonomous run started 2026-12-20 on branch `worktree-auto-20261220-171904` (stacked on gsd/phase-06-native-twitch-intake).
Phase 6 (native Twitch intake) is built, reviewed and verified 6/6 against fakes: 582 passed, 2 skipped, frozen exe smoke 62 ok in PowerShell 5.1 and 7. Nothing ran against real Twitch. Phase 7 (Kick through Streamer.bot) is built: Kick events price at their own base time and a mass gift counts once, and the README has the recipe with `examples/streamerbotKick.cs`. It was tested through the API only, with no Streamer.bot run and no live Kick event, and it has no import string yet, so roadmap criterion 1 is partial until you build, test and export the action (two items below).
Phases 1, 3, 4 and 5 are built and wait on the owner items below. Phase 2 waits on real OBS and Streamer.bot runs.
Nothing is pushed to main, merged or published.

### Release: open the phase 1 pull request to main
- Type: publish
- Why it waits for Zoid: a merge to main needs an explicit yes; phase branches 03, 04, 05, 06 and this session branch stack on it.
- Step: Say "yes, open the phase 1 PR" in this session, or open it yourself in a terminal at the repo root.
  - Run: `gh pr create --base main --head gsd/phase-01-foundations-and-windows-download --draft --fill`
  - Expect: a draft PR URL on github.com/thezoid/plinkathon.
- Step: After it merges, the stacked branches follow in order 03, 04, 05, 06.
- Status: later

### 1: Settings import and secrets
- Type: decision
- Why it waits for Zoid: importing a hand-made file can replace the API token, OBS password and signing secret (01-SECURITY.md UF-1).
- Step: Pick one option below.
- Options: protect | ask | leave
- My recommendation: protect (import keeps the secrets already on this PC; a hand-made file cannot replace them).

### 1: Real-PC checks for the Windows download
- Type: verify
- Why it waits for Zoid: needs a clean Windows 11 PC, a Restricted execution policy and a physical Ctrl+C; none can be scripted here.
- Step: On a PC with Smart App Control or Defender on, unzip `dist\plinkathon-v0.2.0-windows.zip` from this worktree and double-click `plinkathon.exe`.
  - Expect: a console opens, the dashboard opens in the browser, the warning matches START-HERE.txt.
- Step: Press Ctrl+C in the exe window, then do the same in a `run.bat` window.
  - Expect: a quiet close, no traceback.
- Step: Read `THIRD-PARTY-NOTICES` in the zip once.
  - Expect: nothing that conflicts with AGPL-3.0-or-later.
- Status: later

### 3: Sound and slot effect questions
- Type: decision
- Why it waits for Zoid: three choices from 03-07-SUMMARY.md; the build follows the first option of each.
- Step: Q1, may `/sounds/{name}` stay readable without the token like `/themes/{name}`? yes | no
- Step: Q2, when a slot's landing sound cannot play, what comes next? global | builtin
- Step: Q3, ship starter sounds? no | yes
- Options: all recommended | answer each
- My recommendation: all recommended (yes, global, no).

### 4: Bigger moments questions
- Type: decision
- Why it waits for Zoid: five choices from 04-07-SUMMARY.md; the build follows the first option of each.
- Step: Q1, ghost paths chosen by the server or rolled by the overlay? server | overlay
- Step: Q2, keep the authenticated keyframe check route? keep | save
- Step: Q3, keep `moment` nested under `drop` on /ws? nested | flat
- Step: Q4, keep the auto-hide sentence in the Ghost balls description? keep | drop
- Step: Q5, custom events (bits, tips) never count as big? never | count
- Options: all recommended | answer each
- My recommendation: all recommended (server, keep, nested, keep, never).

### 5: Timer preset questions
- Type: decision
- Why it waits for Zoid: five choices from 05-05-SUMMARY.md and decision 20; the build follows the first option of each.
- Step: Q1, keep the Stagetimer preset (paid cloud vendor)? keep | remove
- Step: Q2, keep the Subathon Manager preset (AGPL-3.0-only app, HTTP only)? keep | remove
- Step: Q3, no retry after a timeout for every output that is not Safe to resend? wide | narrow
- Step: Q4, Skip results of 0 seconds on for Subathon Manager? on | off
- Step: Q5, Mix It Up `IgnoreRequirements`? false | true
- Options: all recommended | answer each
- My recommendation: all recommended (keep, keep, wide, on, false).

### 5: Replay timer presets against the real apps
- Type: verify
- Why it waits for Zoid: the presets were checked against documentation only; Subathon Manager and Mix It Up are not installed for the agent.
- Step: With Subathon Manager running, add its preset in the dashboard Outputs tab, then use Test send.
  - Expect: the timer gains the test seconds once.
- Step: Repeat with the Mix It Up preset and a command named as in the README.
  - Expect: the command runs once and adds the time.
- Status: later

### 2, 3, 4, 5: OBS and Streamer.bot checks
- Type: verify
- Why it waits for Zoid: real OBS 30 playback, idle cost and Streamer.bot hand-offs need the desktop apps (phase 2).
- Step: Run `/gsd-autonomous --only 2` in a session on this PC with OBS 30 portable (`local\obs30`) and Streamer.bot 1.0.7 installed.
  - Expect: the phase 2 plan runs the real-product checks and records versions.
- Status: later

### 6: Live Twitch login and events
- Type: verify
- Why it waits for Zoid: needs your own Twitch app and channel; nothing in the build contacts real Twitch.
- Step: In a terminal at the repo root, start a scratch copy on another port.
  - Run: `$env:PLINKATHON_DATA="$env:TEMP\pkTwitch"; $env:PLINKATHON_PORT="8788"; python -m plinkathon`
  - Expect: the dashboard at http://127.0.0.1:8788/dashboard.
- Step: Register a test app by following `docs/guide/twitch.md` in the Twitch developer console. Note any label that differs from the page.
  - Expect: a Client ID for a Public app with redirect http://localhost:3000.
- Step: In the dashboard Twitch tab paste the Client ID, Save, press Connect Twitch, approve the code as the channel owner.
  - Expect: the card reads Connected and the top bar pill reads Twitch connected.
- Step: Leave it connected past 4 hours.
  - Expect: still Connected without a new login.
- Step: With a second account, do a sub, a shared resub and a gift of at least 2.
  - Expect: balls match the README rules (Prime as tier 1, a returning subscriber once, a gift of N as one gift of size N).
- Step: Press Disconnect Twitch, confirm, then check the token file.
  - Run: `Test-Path "$env:TEMP\pkTwitch\tokens.json"`
  - Expect: `False`, and the app is gone from Connections in your Twitch settings.
- Status: later

### 6: Twitch card screenshots
- Type: verify
- Why it waits for Zoid: spacing, copy tone and clipping are a visual judgement.
- Step: Open the folder with the 12 card screenshots.
  - Run: `explorer "$env:TEMP\plinkathonGate\checkTwitchCard"`
  - Expect: six states at 1280 and 560 wide, nothing clipped, copy reads plainly.

### 6: Twitch intake questions
- Type: decision
- Why it waits for Zoid: eight choices from 06-07-SUMMARY.md; the build follows the first option of each.
- Step: Q1, keep the 10 minute same-viewer and 60 second cross-source windows? keep | change
- Step: Q2, keep both extra ball switches off by default? keep | change
- Step: Q3, keep Twitch as its own tab after Subs and gifts? keep | move
- Step: Q4, keep the Twitch pill in the top bar? keep | drop
- Step: Q5, match a bot and Twitch by display name only? name | alias
- Step: Q6, are the two extra toast wordings fine? fine | edit
- Step: Q7, add a debug capture of raw Twitch payloads for fixtures? no | yes
- Step: Q8, keep the gap note with no minimum length? keep | minimum
- Options: all recommended | answer each
- My recommendation: all recommended (keep, keep, keep, keep, name, fine, no, keep).

### 6: Twitch card UI fixes
- Type: decision
- Why it waits for Zoid: the UI review scored the card 19/24 with no blockers. All three fixes below are now in the build, so the setup guide's screenshots show the final card. Say if you want any of them back out.
- Step: Fix 1, when the first status check fails the card stays on "Checking Twitch" until a reload. Add an in-card message with a Check again button.
- Step: Fix 2, the disabled Connect Twitch button still looks like the main action. Give it a muted style.
- Step: Fix 3, the dot beside the gap note sits about 2 px low.
- Options: keep all three | keep only fix 1 | undo all
- My recommendation: keep all three (small dashboard changes, no server change, one commit to revert).

### 6: Accepted token-holder risk
- Type: decision
- Why it waits for Zoid: the plan accepted this risk without asking you (06-SECURITY.md AR-01). Someone holding your API token could post a fake sub that hides one real Twitch sub inside 60 seconds.
- Step: Pick one option below.
- Options: accept | mitigate
- My recommendation: accept (whoever holds the token can already add balls at will).

### 7: Kick event questions
- Type: decision
- Why it waits for Zoid: four choices taken for phase 7 without you (07-CONTEXT.md); the build follows the first option of each.
- Step: Q1, recognise a Kick event by the source word `kick` in the event? source | platform field
- Step: Q2, give Kick its own base time, default 60 seconds? own | tier 1
- Step: Q3, apply the happy hour multiplier to Kick too? yes | no
- Step: Q4, let Kick resubs follow the existing Resubs drop a ball switch? yes | own switch
- Options: all recommended | answer each
- My recommendation: all recommended (source, own, yes, yes).

### 7: Build and test the Kick action in Streamer.bot
- Type: verify
- Why it waits for Zoid: only the desktop app proves the documented variable names and menu labels, and its export closes roadmap criterion 1 (the import string).
- Step: Close any running copy of Plinkathon, then start a scratch one on port 8777, because the action posts to that port.
  - Run: `$env:PLINKATHON_DATA="$env:TEMP\pkKick"; $env:PLINKATHON_PORT="8777"; python -m plinkathon`
  - Expect: the dashboard at http://127.0.0.1:8777/dashboard.
- Step: On the Subs and gifts tab set Base time per Kick sub to 90 seconds and save.
  - Expect: Settings saved.
- Step: In Streamer.bot 1.0.5 or later, build the action from the README section "Kick, through Streamer.bot". Note any menu label or variable name that differs from the page.
  - Expect: Save and Compile shows no error.
- Step: Use the test option of each of the four triggers once.
  - Expect: one Plinkathon line with 200 per trigger in the Streamer.bot log, and Recent results in the dashboard shows a base of 1:30 per sub.
- Step: With the token line in the C# still empty, export the action to the clipboard with a generic author name, and send the string back in this session.
  - Expect: text that a later run can decode, test and ship as the import string.

### 7: Watch one real Kick gift
- Type: verify
- Why it waits for Zoid: Streamer.bot's documentation does not say which Kick triggers fire together, and only a real gift shows it.
- Step: At the next real gift on your channel, or a paid gift of 3 on a test channel, open Streamer.bot's action history and note which triggers ran and in what order.
  - Expect: one ball or batch worth the size of the gift.
- Step: Do the same for a gift of one.
  - Expect: one sub, not two.
- Status: later

### 07.1: Setup guide questions
- Type: decision
- Why it waits for Zoid: five choices taken for phase 07.1 without you (07.1-CONTEXT.md); the guide follows the first option of each.
- Step: Q1, make `docs/guide/README.md` the guide index? yes | main README
- Step: Q2, keep the Twitch page at `docs/guide/twitch.md` because older copies link to it? keep | rename
- Step: Q3, keep the reference sections in the main README and link the guide from it? keep | move
- Step: Q4, screenshots of the dashboard only, with OBS and other apps described in words? dashboard | all apps
- Step: Q5, link the guide from the Windows zip instead of shipping the pages in it? link | ship
- Options: all recommended | answer each
- My recommendation: all recommended (yes, keep, keep, dashboard, link).

### 8: Windows profile name in branch history
- Type: decision
- Why it waits for Zoid: five old versions of planning notes (phases 3 and 6) contain your Windows profile folder name. Current files are clean and `main` never had it, but the repo is public and the phase branches are pushed, so it can be read there today. gitleaks found no secrets and a search for your work email found nothing; other real names have not been searched for yet. Changing pushed history needs your yes.
- Step: Pick one option below.
- Options: squash merge | rewrite | leave
- My recommendation: squash merge (merge each phase branch as one commit and delete the branch after, so main stays clean with no force push; a rewrite gives the same result sooner but force pushes every stacked branch).

### 8: GitHub files bundle for the repo root
- Type: dependency
- Why it waits for Zoid: phase 8 needs `plinkathon-github-files.zip`, which is not to be recreated from memory.
- Step: Put `plinkathon-github-files.zip` in the repo root of the main checkout (`E:\repos\plinkathon`) and say "bundle ready" in the session.
  - Expect: the next phase 8 run unpacks it into `.github`.
- Status: blocked

### Signing after v1
- Type: next
- Why it waits for Zoid: v1 ships unsigned; signing later costs money or adds a vendor.
- Step: Pick how to sign later releases.
- Options: signpath | artifact | unsigned
- My recommendation: signpath (free for open source; publisher shows as SignPath Foundation).
- Status: later
