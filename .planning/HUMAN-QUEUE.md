# Human queue

UAT board: https://claude.ai/artifact/1YJiLZbe5F9sRaiuEgcckL#plinkathon

## Run summary
Autonomous run on branch `worktree-auto-20261220-171904`, checked at `089cd5b`: 700 tests, 16 browser scripts and the smoke test of the Windows zip pass. Everything that can be built without you is built: 36 of 40 requirements are met. The other four need Streamer.bot on your PC, your GitHub files bundle and the first tag.
Phase 2 is done for OBS: the board runs in real OBS 30.2.3 and 33.0.3. Phase 8 is done up to your part: the README has its clip and picture, and the release workflow builds on GitHub without publishing.
The reviews found faults a streamer would have met, all fixed: the first ball of a stream could hang on the first peg, a restart during a drop could lose or double its time without a word, a file held by a backup or antivirus could cost results, and `run.bat` never recovered from a first start that was cut off.
You approved the merge on 2026-12-30. Pull request 1 is open, checked and ready, and waits only for "8: Your email address on the merge". Nothing is tagged or released.
After it, branch `fix/faults-after-v1` fixes small faults: a settings file that another program has open, and a sub worth 0 seconds that was called queued.
Nothing ran in Streamer.bot, against real Twitch or against a live Kick channel. Those checks are below.
Start with "8: Your email address on the merge": one checkbox, and then the merge can go. The first release waits for "8: GitHub files bundle for the repo root". Most decisions below are taken and in the build, so they can wait.

### 8: Your email address on the merge
- Type: decision
- Why it waits for Zoid: GitHub writes the author of a merge itself, and for your account it uses your Gmail address, not the noreply address that every commit in this repo has. The commit would be public on main for good. Your Gmail address is already public in the commits of ShopPyBot and burrow. GitHub refused the noreply address when the agent asked for it. A test commit that GitHub made when the pull request was opened has the Gmail address too, and someone who has its id can read it.
- Step: Pick one option below. For hide, open your GitHub email settings.
  - Run: `start https://github.com/settings/emails`
  - Expect: a page with the checkbox Keep my email addresses private.
- Step: Tick Keep my email addresses private. The other checkbox, which blocks pushes, can stay as it is. Then say "email hidden, merge" in the session.
  - Expect: the box is still ticked when you reload the page. The agent checks which address GitHub will use before it merges.
- Options: hide | merge as it is
- My recommendation: hide (one checkbox, and it covers every later merge in all your repos. Merging as it is adds nothing new to what is public, but it can't be taken back without rewriting main).

### 1: Settings import and secrets
- Type: decision
- Why it waits for Zoid: importing a hand-made file could replace the API token, OBS password and signing secret (01-SECURITY.md UF-1).
- Step: Pick one option below.
- Options: protect | ask | leave
- My recommendation: protect (import keeps the secrets already on this PC; a hand-made file cannot replace them).
- Decided: protect (8330dd3). Pick another option to change it.
- Status: later

### 1: Real-PC checks for the Windows download
- Type: verify
- Why it waits for Zoid: needs a clean Windows 11 PC and a physical Ctrl+C. Neither can be scripted here. The Restricted policy and the `py` launcher without Python were tried by script on 2026-12-28 and are done.
- Step: On a PC with Smart App Control or Defender on, unzip `dist\plinkathon-v0.2.0-windows.zip` from this worktree and double-click `plinkathon.exe`.
  - Expect: a console opens, the dashboard opens in the browser, the warning matches START-HERE.txt.
- Step: Press Ctrl+C in the exe window, then do the same in a `run.bat` window.
  - Expect: a quiet close, no traceback.
- Step: Read `THIRD-PARTY-NOTICES` in the zip once.
  - Expect: nothing that conflicts with AGPL-3.0-or-later.
- Status: later

### 3: Sound and slot effect questions
- Type: decision
- Why it waits for Zoid: two choices from 03-07-SUMMARY.md; the build follows the first option of each.
- Step: Q2, when a slot's landing sound cannot play, what comes next? global | builtin
- Step: Q3, ship starter sounds? no | yes
- Options: all recommended | answer each
- My recommendation: all recommended (global, no).
- Decided: all recommended (67a60b0). Pick another option to change it.
- Status: later

### 3: Sound files readable without the token
- Type: decision
- Why it waits for Zoid: `/sounds/{name}` answers without the API token, like `/themes/{name}`, because an OBS browser source has no token to send. It is a new public read path, so your rules make it your call. It is in the build (decision 17).
- Step: Pick one option below.
- Options: keep open | only used files
- My recommendation: keep open (it serves only WAV and Ogg files from your sounds folder, and the app listens on this PC only. The other option serves only the files your settings name, which is one more condition).
- Status: later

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
- Decided: all recommended (3a223ee). Pick another option to change it.
- Status: later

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
- Decided: all recommended (03faff7). Pick another option to change it.
- Status: later

### 5: Replay timer presets against the real apps
- Type: verify
- Why it waits for Zoid: the presets were checked against documentation only; Subathon Manager and Mix It Up are not installed for the agent.
- Step: With Subathon Manager running, open Send results in the dashboard, add its preset, save, and press Send test.
  - Expect: the timer gains the test seconds once.
- Step: With Mix It Up running, follow steps 1 to 5 of the README section on Mix It Up. One of them pastes your command's id over PASTE_COMMAND_ID in the address. Then press Send test.
  - Expect: the command runs once and adds the time.
- Status: later

### 2: Streamer.bot sends a sub and gets the result
- Type: verify
- Why it waits for Zoid: Streamer.bot 1.0.7 is on this PC, but building actions in its window needs a person, and only the real app proves its menu names, variable names and HTTP server. This is the last open part of phase 2 (VER-04). The OBS part is done.
- Step: Stop your subathon timer or note its time first. The tests below add real seconds to whatever `Plinko Result` controls.
- Step: Close any running copy of Plinkathon, then start a scratch one on port 8777 in PowerShell, because the actions post to that port.
  - Run: `Set-Location E:\repos\plinkathon\.claude\worktrees\auto-20261220-171904; $env:PLINKATHON_DATA="$env:TEMP\pkBot"; $env:PLINKATHON_PORT="8777"; E:\repos\plinkathon\.venv\Scripts\python.exe -m plinkathon`
  - Expect: the dashboard at http://127.0.0.1:8777/dashboard.
- Step: In Streamer.bot, build the Subscription, Resubscription, Gift Subscription and Gift Bomb actions from page 04 of the guide, with the token from the scratch copy's API access tab. Note any name that differs from the page.
  - Run: `start https://github.com/thezoid/plinkathon/blob/main/docs/guide/04-send-subs-in.md`
  - Expect: four actions, one for each trigger.
- Step: Use the test option on each trigger, with Gift Bomb last. For a minute after a bomb, single gifts from the same name count as part of it and drop nothing.
  - Expect: each test drops a ball and adds a row under Recent results.
- Step: In Streamer.bot open Servers/Clients, then HTTP Server, start it and turn on Auto Start. Make the action `Plinko Result` that adds `%resultSeconds%` to your timer, as on page 06.
  - Expect: the server shows as started, and the action is in the list.
- Step: In the dashboard, on Send results, add the Streamer.bot action output, save, and press Send test.
  - Expect: Worked: HTTP 204, and the test seconds arrive in your timer.
- Step: The full loop: test the Subscription trigger in Streamer.bot once more. When the ball has landed, open Streamer.bot's action history and compare `resultSeconds` of `Plinko Result` with the row under Recent results.
  - Expect: the same number of seconds, and your timer went up by it.
- Step: At the next real Subscription, Gift Subscription and Gift Bomb on your channel, open the action history and read what `%user%`, `%tier%`, `%gifts%` and `%fromGiftBomb%` came through as.
  - Expect: every variable page 04 uses for that trigger has a value.
- Step: Before you stream with your own copy of Plinkathon, replace the token in the four Fetch URL addresses with the one from that copy's API access tab, and add the Streamer.bot output there too.
  - Expect: the test option on Subscription drops a ball in your own copy.

### 2: OBS 33 with its WebSocket server on
- Type: decision
- Why it waits for Zoid: text sources, clips, custom events and the sound level in the OBS mixer are proven against OBS 30.2.3 only. OBS's WebSocket server always listens on every network interface, so starting the test copy of OBS 33.0.3 with it on makes Windows ask about the firewall. If you refuse, Windows adds two rules that block that copy, and the test goes on. If you allow it, other PCs on your network could reach that test copy while it runs, behind a made-up password. The test copy is in the gitignored `local\obs33`, with a made-up password. Your installed OBS is not touched.
- Step: Pick one option below.
- Options: run it | leave it
- My recommendation: run it (about 10 minutes for me, one Windows question for you to refuse, and the claim then covers current OBS too. Leaving it means the docs say 30.2.3 only).

### 2: Clean up after the test runs in Windows Firewall
- Type: verify
- Why it waits for Zoid: test runs of `plinkathon.exe` and the test copy of OBS made Windows ask about the firewall, and 58 rules for those test copies are left (56 for programs that no longer exist). All 58 allow the program, on public networks too. The 56 do nothing while those programs are gone. The two for the test copy of OBS 30 would let other PCs reach its WebSocket server, so the test script now keeps that server off while they exist. For `plinkathon.exe` the cause was the test script, which started it open to the network in PowerShell 7. That is fixed, so new runs should not ask. OBS's WebSocket server always listens on the network. Removing them needs an administrator window, and changing the firewall is your call. Two of the questions may still be open on your desktop.
- Step: If a Windows Security question about plinkathon.exe or OBS Studio is open on this PC, refuse it.
  - Expect: it closes. The test programs it asks about are not running, so nothing else changes.
- Step: List the leftover rules in PowerShell opened as administrator. This changes nothing.
  - Run: `$old = Get-NetFirewallApplicationFilter | Where-Object { $_.Program -match 'plinkathon-smoke-.+\\plinkathon\.exe$|\\auto-20261220-171904\\local\\obs30\\' }; $old.Program | Sort-Object -Unique; $old.Count`
  - Expect: only paths with `plinkathon-smoke-` or `local\obs30` in them, and a count of about 58. Your installed OBS is not in the list.
- Step: Remove them, in the same window.
  - Run: `$old | Get-NetFirewallRule | Remove-NetFirewallRule`
  - Expect: no output. The list command then prints a count of 0.
- Status: later

### 6: Live Twitch login and events
- Type: verify
- Why it waits for Zoid: needs your own Twitch app and channel; nothing in the build contacts real Twitch.
- Step: In PowerShell, start a scratch copy on another port.
  - Run: `Set-Location E:\repos\plinkathon\.claude\worktrees\auto-20261220-171904; $env:PLINKATHON_DATA="$env:TEMP\pkTwitch"; $env:PLINKATHON_PORT="8788"; E:\repos\plinkathon\.venv\Scripts\python.exe -m plinkathon`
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
- Step: Once more with the Windows download, because it carries its own certificates: close the scratch copy, unzip `dist\plinkathon-v0.2.0-windows.zip` from this worktree to a new folder, open PowerShell in that folder and start the exe there. Paste the Client ID, save, press Connect Twitch and approve the code.
  - Run: `$env:PLINKATHON_DATA="$env:TEMP\pkTwitchExe"; $env:PLINKATHON_PORT="8789"; .\plinkathon.exe`
  - Expect: the card reads Connected. Press Disconnect Twitch after it.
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
- Decided: all recommended (4fdc82a). Pick another option to change it.
- Status: later

### 6: Twitch card UI fixes
- Type: decision
- Why it waits for Zoid: the UI review scored the card 19/24 with no blockers. All three fixes below are now in the build, so the setup guide's screenshots show the final card. Say if you want any of them back out.
- Step: Fix 1, when the first status check fails the card stays on "Checking Twitch" until a reload. Add an in-card message with a Check again button.
- Step: Fix 2, the disabled Connect Twitch button still looks like the main action. Give it a muted style.
- Step: Fix 3, the dot beside the gap note sits about 2 px low.
- Options: keep all three | keep only fix 1 | undo all
- My recommendation: keep all three (small dashboard changes, no server change, one commit to revert).
- Decided: keep all three (10b2caf). Pick another option to change it.
- Status: later

### 3, 4 and 5: Looks and feel
- Type: verify
- Why it waits for Zoid: scripts proved that nothing overflows and the agent looked at the pictures, but whether it looks right on your stream is taste.
- Step: Open the folder with the pictures of the last test run.
  - Run: `explorer "E:\repos\plinkathon\.claude\worktrees\auto-20261220-171904\build\checks\looks"`
  - Expect: a folder of PNG files.
- Step: Look at `incomingSample.png`, `incomingLong560.png` and `incomingLong360.png` (the banner), `ghostInAir.png` (a ghost ball) and `zoomMidSlot3.png` (the jackpot zoom).
  - Expect: the banner reads well and is smaller than a jackpot, the ghost is faint but still a ball, and the board stays inside its box.
- Step: Look at the slot table at 560 px (`boardSlots560.png`) and at `resendDialogLong560.png`.
  - Expect: every field of a slot can be reached, the disabled buttons are readable, and the dialog is not crowded.
- Step: Start a scratch copy in PowerShell. Open http://127.0.0.1:8790/overlay?bg in a second browser tab. On the Animations tab of the dashboard press Play big entrance, then turn on Ghost balls and the jackpot zoom and watch for a minute.
  - Run: `Set-Location E:\repos\plinkathon\.claude\worktrees\auto-20261220-171904; $env:PLINKATHON_DATA="$env:TEMP\pkLooks"; $env:PLINKATHON_PORT="8790"; E:\repos\plinkathon\.venv\Scripts\python.exe -m plinkathon`
  - Expect: the entrance, the pause, the banner and the ball feel like one moment, and a ghost every 8 seconds is alive and not noisy.
- Status: later

### 5: API docs page
- Type: decision
- Why it waits for Zoid: the page at `/docs` ran a script from another company's server on Plinkathon's own address, where it could have read your API token and OBS password. It is off now, without asking you.
- Step: Pick one option below.
- Options: README list | own copy
- My recommendation: README list (the dashboard links the list of endpoints in the README. An own copy brings the try-it page back, for about 1.5 MB more in the download and one more license notice).
- Decided: README list (c3276f3). Pick another option to change it.
- Status: later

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
- Decided: all recommended (207b56f). Pick another option to change it.
- Status: later

### 7: Build and test the Kick action in Streamer.bot
- Type: verify
- Why it waits for Zoid: only the desktop app proves the documented variable names and menu labels, and its export closes roadmap criterion 1 (the import string).
- Step: Close any running copy of Plinkathon, then start a scratch one on port 8777, because the action posts to that port.
  - Run: `Set-Location E:\repos\plinkathon\.claude\worktrees\auto-20261220-171904; $env:PLINKATHON_DATA="$env:TEMP\pkKick"; $env:PLINKATHON_PORT="8777"; E:\repos\plinkathon\.venv\Scripts\python.exe -m plinkathon`
  - Expect: the dashboard at http://127.0.0.1:8777/dashboard.
- Step: On the Subs and gifts tab set Base time per Kick sub to 90 seconds and save.
  - Expect: Settings saved.
- Step: In Streamer.bot 1.0.5 or later, build the action from the README section "Kick, through Streamer.bot". Note any menu label or variable name that differs from the page.
  - Expect: Save and Compile shows no error.
- Step: In Streamer.bot, use the test option of each of the four triggers once, Mass Gift Subscription last. For 60 seconds after it, a single gift from the same name drops no ball.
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
- Decided: all recommended (948eb2e). Pick another option to change it.
- Status: later

### 07.1: Cold read of the guide
- Type: verify
- Why it waits for Zoid: only someone who has never used Plinkathon can show where the pages lose a new reader.
- Step: Find one person who has never used Plinkathon and sit them at a PC with OBS. Tell them only: "start at the guide index and get a ball falling in OBS". Do not help.
- Step: Open the guide index for them on GitHub.
  - Run: `start https://github.com/thezoid/plinkathon/blob/main/docs/guide/README.md`
  - Expect: the guide index opens in the browser, and its pages show their pictures.
- Step: Watch without speaking. Write down the first step where they stopped, and any name on a page that they could not find on screen.
  - Expect: they reach a ball falling in OBS, or you have the step and the name where they got stuck.
- Step: Send the notes in this session, or paste them on the card.
- My recommendation: do this before the first release, because the install page is the one place a new reader cannot ask anyone.
- Status: later

### 07.1: Follow the third-party steps in the real apps
- Type: verify
- Why it waits for Zoid: the guide's steps in other products come from their documentation, read on 2026-12-20 (the timers on 2026-12-09). None was run, and each page says so under What was checked. Note any name or label that differs from the page.
- Step: OBS source, page 03. Follow steps 2 to 5 of the page in OBS. A script already ran the board in OBS 30.2.3 and 33.0.3, so this is about the clicks and names only.
  - Expect: the names match the page, the top bar of the dashboard says 1 overlay open, and Sub under Try it drops a ball in OBS that you can hear.
- Step: OBS WebSocket, page 08. Follow both lists of the page while you are not live.
  - Expect: the names match the page, the top bar says OBS connected, and after Sub your text source shows the last drop.
- Step: Streamer.bot, pages 04 and 06. This is the existing item "2: Streamer.bot sends a sub and gets the result".
  - Expect: see that item.
- Step: Twitch console, `docs/guide/twitch.md`. This is the existing item "6: Live Twitch login and events". Do its register-an-app steps from the page.
  - Expect: the console labels match the page.
- Step: Kick, page 05. This is the existing item "7: Build and test the Kick action in Streamer.bot".
  - Expect: see that item.
- Step: Timers, page 06. These are the existing item "5: Replay timer presets against the real apps". Stagetimer needs a paid plan, so skip it unless you have one.
  - Expect: see that item.
- Step: Windows warning, pages 01 and 11. Download the Windows zip in a browser on a PC with Smart App Control or SmartScreen on, then open plinkathon.exe. A zip you built yourself has to be uploaded somewhere private and downloaded first, because Windows checks files that came from the web.
  - Expect: the page's words match what Windows shows (More info, Run anyway), or a block with no way past that the page tells the reader to get around with the Python route.
- Step: Python install, page 01. On a PC with no Python, install it as the page says and double-click run.bat from the downloaded source ZIP.
  - Expect: the first start takes about half a minute, prints the dashboard line, and the browser opens by itself.
- Step: Downloaded script, page 11. If run.ps1 from a downloaded ZIP is refused, run the unblock command from the page.
  - Run: `Unblock-File .\run.ps1`
  - Expect: run.ps1 then starts.
- Step: Docker, page 01. Windows on this PC has no `docker` command, so do the Docker steps in Ubuntu, or on a PC with Docker Desktop. Close any running copy of Plinkathon first, because the container uses port 8777. Open Ubuntu in the source folder.
  - Run: `wsl -d Ubuntu-24.04 --cd E:\repos\plinkathon\.claude\worktrees\auto-20261220-171904`
  - Expect: a Linux prompt whose path ends in auto-20261220-171904. Type the next commands there.
- Step: Docker, page 01. Start the container.
  - Run: `docker compose up -d`
  - Expect: Docker builds the image and starts a container named plinkathon.
- Step: Docker token, page 01 and the README. Open http://127.0.0.1:8777/dashboard. Do this when you are not streaming.
  - Expect: a box titled Paste your API token.
- Step: Docker token, page 01 and the README. Print only the token.
  - Run: `docker compose exec plinkathon python -c "import json; print(json.load(open('/data/settings.json'))['access']['apiToken'])"`
  - Expect: one line of 32 characters: letters, digits, and sometimes hyphens or underscores. Paste the whole line, press Use token, and the dashboard loads.
- Step: Docker backup, page 09. In the source folder, stop the container.
  - Run: `docker compose stop`
  - Expect: the container plinkathon is stopped.
- Step: Docker backup, page 09. Copy the data out.
  - Run: `docker compose cp plinkathon:/data ../plinkathon-backup`
  - Expect: a folder plinkathon-backup next to the source folder, with settings.json in it.
- Step: Docker backup, page 09. Start the container again.
  - Run: `docker compose start`
  - Expect: the dashboard loads with your settings.
- Step: Docker upgrade, page 10. Stop the container from the old folder name first, because the old container keeps the name plinkathon.
  - Run: `docker compose down`
  - Expect: the container is removed. The volume with your data stays.
- Step: Docker upgrade, page 10. Rename the source folder, open a terminal in it and start the container again.
  - Run: `docker compose up -d`
  - Expect: either your settings or a fresh board. Tell me which. If it is a fresh board, run docker compose down, give the folder its old name and start again to get your settings back.
- Step: A real move, page 09. Copy a stopped Plinkathon data folder to a second PC and start Plinkathon there.
  - Expect: your settings, results and API token carry over. Tell me whether Connect Twitch has to be pressed again.
- Step: macOS or Linux, page 01. If you have one, run ./run.sh from the source folder.
  - Expect: the dashboard line prints and the dashboard opens.
- My recommendation: do the OBS and Streamer.bot steps first, since every streamer needs them, and the Windows warning once there is a zip.
- Status: later

### 07.1: Settings error text can quote a secret
- Type: decision
- Why it waits for Zoid: when `settings.json` had a value Plinkathon does not accept, the line it printed in the window quoted that value, passwords and the API token included. People paste that window into issues or show it on stream. It is a security fix made without asking you, so look at it once.
- Step: Pick one option below.
- Options: name the setting only | leave
- My recommendation: name the setting only (the line says which setting is wrong and why, without the value. One line of code and one test).
- Decided: name the setting only (b3213ea). Pick another option to change it.
- Status: later

### 8: Windows profile name in branch history
- Type: decision
- Why it waits for Zoid: five old versions of planning notes (phases 3 and 6) contain your Windows profile folder name. `main` is clean, and so is the pull request: it was made from a fresh branch with one commit, because GitHub keeps every commit of a pull request for good, also after its branch is deleted. The old notes can still be read in five pushed branches. Deleting a pushed branch or changing its history needs your yes.
- Step: Wait until pull request 1 is merged. Then pick one option below. For delete, say "delete the old branches" in the session, or run this yourself.
  - Run: `git -C E:\repos\plinkathon push origin --delete gsd/phase-03-slot-effects-and-sound-packs gsd/phase-04-bigger-moments gsd/phase-05-timer-presets gsd/phase-06-native-twitch-intake worktree-auto-20261220-171904`
  - Expect: five lines that say deleted. Your local copies of the branches stay.
- Options: delete | rewrite | leave
- My recommendation: delete (once pull request 1 is merged, every file in them is on main. The cost: the notes name commits by their short id, and those then open only in your local copy. GitHub can still show a commit to someone who has its id until it cleans up. A rewrite needs a force push of every branch and gains nothing over deleting them).

### 8: GitHub files bundle for the repo root
- Type: dependency
- Why it waits for Zoid: phase 8 needs `plinkathon-github-files.zip`, which is not to be recreated from memory.
- Step: Put `plinkathon-github-files.zip` in the repo root of the main checkout (`E:\repos\plinkathon`) and say "bundle ready" in the session.
  - Expect: the next phase 8 run unpacks it into `.github`.
- Status: blocked

### 8: The first release
- Type: publish
- Why it waits for Zoid: a tag and a public download need your yes. The build is proven by a dry run on GitHub. The publish step runs only for a tag, so nothing has proven it yet.
- Step: Wait until CI from your bundle is green on main. Then read `THIRD_PARTY_NOTICES.txt` and `packaging/nativeNotices.txt` once, because they ship with the download.
- Step: Pick the version below and say "release it" in the session. The agent sets the version, pushes the tag and watches the run.
  - Expect: a release page with the wheel, the Windows zip, SHA256SUMS.txt and notes.
- Step: Check the download in PowerShell, in the folder with the zip.
  - Run: `gh attestation verify (Get-ChildItem plinkathon-*-windows.zip).Name --repo thezoid/plinkathon`
  - Expect: a line that says verification succeeded.
- Step: On a PC without Python, download the zip from the release page in a browser, unzip it and double-click `plinkathon.exe`.
  - Expect: the dashboard opens, and Sub under Try it drops a ball in the preview.
- Options: v0.3.0 | v1.0.0
- My recommendation: v0.3.0 (the app calls itself 0.2.0 today and its notes call this work v0.3. Streamer.bot, Twitch and Kick have not run for real yet, and 1.0 should mean they have).
- Status: blocked

### After v1: What to build next
- Type: next
- Why it waits for Zoid: everything the roadmap planned is built up to your part, and what comes next is a product choice.
- Step: Pick one option below. The agent plans and builds it after the merge.
- Options: release first | sound upload | YouTube memberships | several boards
- My recommendation: release first (Streamer.bot, Twitch and Kick have not run for real yet, and what those runs show matters more than a new feature. After that sound upload from the dashboard, the smallest of the three. YouTube needs a new sign-in with Google, and several boards touch the settings, the overlay and the API).
- Status: later

### Signing after v1
- Type: next
- Why it waits for Zoid: v1 ships unsigned; signing later costs money or adds a vendor.
- Step: Pick how to sign later releases.
- Options: signpath | artifact | unsigned
- My recommendation: signpath (free for open source; publisher shows as SignPath Foundation).
- Status: later
