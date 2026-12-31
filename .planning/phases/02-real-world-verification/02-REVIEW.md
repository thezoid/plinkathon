---
phase: 02-real-world-verification
reviewed: 2026-12-28
depth: deep
scope: 67ac140^..da0bd72
findings:
  critical: 0
  warning: 14
  info: 14
  total: 28
  refuted: 1
status: issues_found
---

# Phase 02: Code Review Report

Four reviewers read the phase's changes, one each for the server, the front end, security, and the claims in the documents. A second agent for each then tried to refute every finding by running it. 27 were confirmed and 1 was refuted. What became of each is in `02-REVIEW-DISPOSITION.md`.

## Server

### server-1 (warning)

`plinkathon/engine.py:326`

A file error at the moment a ball lands loses the result for good. In fly(), the ball is removed from the queue and saveQueue() runs before land(), so if os.replace fails, land() never runs. In land(), writeLog() (line 354) runs before the landed broadcast, the outputs and OBS, so a locked results.jsonl skips all three. This code is older than phase 2.

How it shows: Reproduced both ways on Windows with one output set to 'The ball lands'. (a) Another program holds queue.json open without delete sharing when the ball lands: PermissionError WinError 5, nothing sent, nothing in the history, and the next queue save drops the ball from disk. (b) results.jsonl is open in a program that denies writing: every landing while it is open sends nothing to the timer and no 'landed' message goes out. The console shows only 'Task exception was never retrieved', and the dashboard shows no failed output to resend. How often a sync, backup or editor holds these files on a real PC was not measured.

### server-2 (warning)

`plinkathon/engine.py:311`

An output set to send when 'The ball starts falling' gets the same result twice if Plinkathon stops while the ball is in the air. The launch sends it, the restart puts the ball back to 'queued', and the second launch sends it again. This is older than phase 2, but decision 4 calls this setting safe across restarts, and the README's list of double-count cases does not mention it.

How it shows: Reproduced: one sub, output with fireOn 'drop', a normal stop 0.8 s after the event, then a start on the same data folder. The receiver got the same dropId twice. A timer that does not ignore repeated ids adds the time twice, for up to 5 balls in the air (the default maximum), on any restart or upgrade during a drop.

### server-3 (warning)

`plinkathon/engine.py:182`

After a refused password, saving the same password again does nothing, although the error text says to copy it again and save. updateSettings only calls obs.reconnect() when the OBS settings changed, and the refused login waits without a time limit. The dashboard also hides the save bar when nothing changed (dashboard.js line 381).

How it shows: The streamer makes a new password in OBS, pastes it into Plinkathon and saves before pressing OK in the OBS window. OBS still has the old password and refuses. They press OK in OBS, and the password is now right on both sides. Reproduced against the fake OBS: a second PUT with the same settings left the status on 'error: OBS refused the password' with still 1 login after 7 s. The same happens if they switch authentication off in OBS instead. Only Fetch OBS sources or a restart helps, and the error text and the fix rows in guide pages 08 and 11 name only saving.

### server-4 (warning)

`plinkathon/engine.py:291`

After a restart, waiting balls launch before an overlay that was open in OBS can be back, so viewers never see them fall and a big moment's banner can be missed. An open overlay retries only 2 s after its connection closes, and after an upgrade it also reloads the page first (new in phase 2).

How it shows: 8 balls waiting, Plinkathon restarted. Measured on the engine alone: with auto-hide off, 5 balls launched in the first 2 s (at 0.1, 0.53, 0.97, 1.4 and 1.83 s). With auto-hide on and default timings, 2 did (1.18 and 1.61 s). An overlay that reconnects at 2 s gets those only as entries in the list. The results are still sent correctly. docs/handoff.md lists the mid-air case as a known limit, but not that a restart with waiting balls normally causes it. How many are missed depends on where the overlay is in its retry, and this was not run with a browser.

### server-5 (info)

`plinkathon/obs.py:82`

retry() can return when an attempt with the old settings fails, so Fetch OBS sources reports a failure although the new settings are fine and connect a moment later.

How it shows: Host or Port points at something that does not answer, so each attempt hangs for up to 5 s. The streamer corrects it, saves during such an attempt and presses Fetch OBS sources, as the hint on the tab says. Reproduced: the call returned after 4.3 s with status 'connecting' and inputs null, which the dashboard shows as 'OBS isn't connected: connecting'. Half a second later the status was 'connected'.

### server-6 (info)

`plinkathon/engine.py:294`

Launch spacing and presence use the wall clock, so when Windows sets the clock back, no ball launches until the clock passes the old time again. The same applies to presenceUntil during an entrance or exit. This is older than phase 2.

How it shows: The PC clock is ahead at boot (a dual boot with Linux, or an empty clock battery), Plinkathon starts and drops one ball, then Windows corrects the time by 2 hours. Reproduced with a fake clock: 10 minutes after the step back the next ball was still 'queued' with no second launch, while the widget stayed on screen. Restarting Plinkathon clears it.

### server-7 (info)

`plinkathon/obs.py:111`

The OBS connection to 127.0.0.1 goes through the system proxy when one is set, and the error then blames OBS. The websockets library uses the system proxy by default and does not exempt 127.0.0.1 by itself. Outputs to 127.0.0.1 behave the same through httpx. This is older than phase 2.

How it shows: A PC with a proxy set in Windows and only 'Don't use the proxy server for local addresses' ticked. Python's rule for that entry does not cover 127.0.0.1 (checked by calling it with '<local>'; an override that lists 127.* does cover it). With http_proxy set to a dead address, the client that had just connected to the fake OBS reported "can't reach OBS. Is it open with the WebSocket server on?", and an output to a running local server reported 'could not connect'. This was tried with the environment variable only, not with the Windows setting itself.

## Front end

### front-1 (warning)

`plinkathon/static/sound.js:34`

While a normal browser blocks audio, audio() still hands out the sleeping context, so every tick and chime is scheduled at the same frozen currentTime (0). They all play at once when the context finally wakes. This was already there before phase 2, and the new sleep and wake code did not change it. OBS is not affected because it allows autoplay.

How it shows: Open the dashboard's own Demo loop link (/overlay?demo&bg) in Chrome with sound on, watch for 30 s without clicking, then click the page. Measured in Chromium with the default autoplay policy: 128 notes had piled up at time 0. When the context woke right after the click, the output peaked at 1.106 (clipping), against about 0.09 for normal play afterwards. That is a full-scale pop, and it grows with the wait. The scripts from before 67ac140 gave 1.319 in the same test.

### front-2 (warning)

`plinkathon/static/dashboard.js:893`

importSettings writes the file into ui.draft and then calls renderSettings, which clears the tabs before it rebuilds them. If board.slots is not a list of objects, the rebuild throws. The settings form is then gone, the draft holds the bad data, and the message wrongly says the file is not JSON. This predates phase 2, whose import change did not cover it.

How it shows: Import a hand-edited file such as {"board": {"slots": null}}, {"board": {"slots": "abc"}} or {"board": {"slots": [null, null]}}. In all three runs the page ended with 1 tab, 0 panels and a hidden save bar, so there was no Discard button, and the toast read "Couldn't read that file as JSON". Only a page reload brings the settings back, and any other unsaved edits are lost with it. The other malformed cases tried (null or array sections, unknown keys, null fields, bad outputs) left the form intact.

### front-3 (warning)

`plinkathon/static/dashboard.js:215`

New in phase 2: every status push fetches /api/obs/problems while OBS reports a missing source. If the page's token is no longer accepted, each push calls askForToken again. That resets the token box to the stored value (line 147) even while the dialog is open and someone is typing in it.

How it shows: OBS is connected, one source name in the settings does not exist, and the dashboard is open with no token stored. Trust this PC is then turned off (or, on a second PC, the API token is replaced). Measured: the token dialog opened by itself, and text typed into it was wiped to an empty string after 10.8 s by the regular 10 s status push. Deliveries push a status too, so it happens sooner on a busy stream. If the wipe lands between paste and Use token, an empty token is stored and the dialog comes back. With the dashboard script from before phase 2, the dialog did not open in the same test.

### front-4 (info)

`plinkathon/static/dashboard.js:893`

An import keeps this PC's OBS password but takes the OBS host and port from the file, so after a save Plinkathon logs in to the file's address with this PC's password. completeTargets avoids this kind of mix for output headers on purpose. Files without a password already behaved this way before phase 2, and dropSecrets now makes it true for every file.

How it shows: A shared settings file contains {"obs": {"enabled": true, "host": "<their address>", "port": 4455}}. The user imports and saves it. Run against tests/fakeobs.py on a spare port: the server named in the file received one login that was valid for this PC's password, and the import message did not mention OBS. The password itself is not sent. A server that picks its own salt and challenge does get a hash it can use to guess a weak password offline.

## Security

### security-1 (warning)

`plinkathon/app.py:270`

GET /api/obs/sources now has a side effect (engine.obs.retry() makes a login attempt), but it is still a GET behind requireAuth. A no-cors GET from any web page carries no Origin header, so checkOrigin passes it and Trust this PC skips the token. This breaks the T-02-04 mitigation (one login, then wait for a person) and the spirit of invariant 5.

How it shows: OBS refused the password, so the client is waiting for a person. The streamer's browser opens a page that loops new Image().src='http://127.0.0.1:8777/api/obs/sources?'+n. Reproduced with the test client (loopback peer, Host 127.0.0.1:8777, Sec-Fetch-Site: cross-site, no Origin, no token) against the fake OBS: 50 requests all got 200 and the login count went from 1 to 51 in 0.4 s. A cross-site POST to /api/widget/peek got 403. The page cannot read the answer, and browsers that ask before a site may reach the local network (recent Chrome) limit it, so the harm is endless logins and console lines, not disclosure.

### security-2 (warning)

`plinkathon/static/dashboard.js:875`

Import keeps this PC's OBS password but still takes obs.host, obs.port and obs.enabled from the file. After Save, the kept password is used to log in to a host the file's author chose. That host picks the salt and challenge, so it gets a hash it can guess against offline.

How it shows: A shared 'setup' file holds {"obs":{"enabled":true,"host":"evil.example","port":4455}}. Running the real import code on it left password=ownPassword and host=evil.example, and the toast said only 'Imported 1 section. Check them, then save.' The guide's check step names header values and Trust this PC, not the OBS host. With a local stand-in server that sent its own salt and challenge, ObsClient handed over the authentication string, and a three word list recovered the password 'streamer123'. OBS's own long random passwords are not practical to guess, but short self-chosen ones are. The same host also receives every result as a custom event. Using the password still needs a way to reach the streamer's OBS port.

### security-3 (info)

`docs/decisions.md:57`

Decision 27's title, 'An import never changes a secret', is wider than what the code does. It holds for the API token, the signing secret and the OBS password. Output header values, which decision 15 also treats as secret, are still replaced by an import, and the decision does not say so. docs/customizing.md line 14 has the same gap: 'Import goes by the same hints'.

How it shows: This PC has an output with 'Authorization: Bearer ownHeaderKey'. A hand-made file with outputs.targets[0].headers = 'Authorization: Bearer planted' was run through the real importSettings and then validated as a save: the stored header became the planted one and the own key was gone, with only 'Imported 1 section. Check them, then save.' An import with another Twitch Client ID also deletes the saved Twitch login on save (decision 22). 'Only a hand-made file is affected' also misses a copied settings.json, which holds real secrets and is not an export.

### security-4 (info)

`plinkathon/obs.py:167`

T-02-05 was accepted because the websocket ping ends a dead connection within 40 s and drops the queue. That is only true when the socket itself is dead. If OBS still answers pings but not requests, the connection stays up, the unbounded queue keeps growing, and everything is sent late, against the class comment 'nothing is replayed late'.

How it shows: Fake OBS that answers pings (the websockets library does so by itself) but no SetInputSettings or TriggerMediaInputAction. 120 actions were queued. After 70 s the client was still connected with 96 waiting, and once the fake answered again all 96 went out within 4 s. On stream that is a run of old texts and clip restarts after OBS unfreezes. Real OBS was not tried: that it answers pings from a separate thread while its main thread hangs is my reading of obs-websocket's design. Memory use stays small.

### security-5 (info)

`plinkathon/config.py:59`

loadProblem itself never printed a value in my tests, but the neighbouring start-up path still does. clearOrRefuse prints the raw value of clientId, themeFile, the sound names and floaterColor when it clears them. This phase removed the 'take out input_value=' warning from docs/guide/11-troubleshooting.md, and that page asks people to paste the window's text into a public issue.

How it shows: A streamer hand-edits settings.json and puts a Twitch token in the wrong field: "clientId": "oauth:fakeSecret-Zq7". On start the window prints: settings.json: clientId 'oauth:fakeSecret-Zq7' was cleared (Use the Client ID from your Twitch app: letters and digits only). Following page 11, they paste it into an issue. The dashboard refuses such a value on save, so only a hand edit gets here.

### security-6 (info)

`docs/handoff.md:61`

T-02-09: two claims about the OBS runs cannot be traced. The line cites 'the phase 2 row above', but the Verified table has no phase 2 row. It also says the 250 ms frame 'did not come back in six more runs, four of them on 30.2.3', while only four later outputs with that line are saved, two of them on 30.2.3.

How it shows: Someone checks the OBS claim before a release and looks for the row with the commit and the results: the table goes from phase 1 to 'Phase 3 tests'. In build/checkObs the line 'longest frame of the first ball' appears after the failing overlay30a.txt only in obs30.txt, obs33.txt, rerun30.txt and rerun33.txt. The control figures in 02-02-SUMMARY.md (1233 and 1717 ms) are in no saved output either. The other OBS claims I compared match the outputs.

## Claims in documents and check scripts

### claims-1 (warning)

`docs/handoff.md:61`

Item 1 points to "the phase 2 row above", but the results table has no phase 2 row (it goes from phase 1/3 to 07.1). docs/architecture.md line 53 says the measured idle figures from OBS 30.2.3 and 33.0.3 are in docs/handoff.md, and no OBS idle figure is there. The edit also removed the old headless idle figures from item 1.

How it shows: A maintainer follows architecture.md to the handoff to see what the overlay costs in OBS. A search for CPU or ms/s finds only headless Chromium numbers (the phase 4 row and line 154). The OBS table exists only in 02-02-SUMMARY.md, so roadmap criteria 1 and 2 (versions and idle cost recorded) rest on a row that was never written.

### claims-2 (warning)

`docs/guide/03-obs.md:74`

The page says that in both OBS versions the source was fully transparent while hidden and after the exit. For 33.0.3 the script never read OBS's picture: with the WebSocket server off, Stage.picture (tests/checkObs.py line 107) takes Page.captureScreenshot from the page itself. The page, the summary table (02-02-SUMMARY.md line 41) and handoff item 1 do not say so, and handoff item 1 lists only the mixer level as open for OBS 33.

How it shows: If OBS 33 composited the browser source with an opaque or wrongly blended background, the page's own screenshot would still be 100% clear. The script would still print "ok the source is fully transparent while the widget is hidden", the same words as the 30.2.3 run that did ask OBS through GetSourceScreenshot.

### claims-3 (warning)

`docs/guide/08-obs-websocket.md:34`

The page says a wrong password is tried again "when you save". Engine.updateSettings only calls obs.reconnect() when a setting in the OBS section changed. docs/architecture.md line 113 and 02-01-SUMMARY.md make the same claim.

How it shows: A streamer fixes the mismatch on the OBS side, by setting OBS's server password to the one already typed in Plinkathon, then saves any other setting in the dashboard. Nothing is retried and the top bar stays on "Check the OBS password". I ran updateSettings in a scratch script: an OBS change gives 1 reconnect, the same settings give 0, a board change gives 0.

### claims-4 (warning)

`docs/handoff.md:67`

The old item 7 listed per-slot landing sounds and sound gaps in a raid as not verified in OBS. The new item drops them without a result, and the status line says phase 3 was checked in both OBS versions "for sound files". The OBS run played one WAV as the global landing sound, with tick and jackpot volume at 0.

How it shows: The owner reads "Not verified yet" before release and sees nothing about slot sounds, tick or jackpot files, or Ogg files in OBS. None of them ever played there: tests/checkObsSound.py sets only overlay.landSound to land.wav, and no other checkObs part sets a sound file.

### claims-5 (warning)

`tests/checkObsParts.py:144`

The flood line can print ok when the flood threw no confetti. seen.confetti is a maximum kept since the start of checkMoments and is never reset (only seen.ghosts is, line 122), and the first single jackpot already sets it to about 110. The upper bound of 600 is enforced by throwConfetti itself, and the piece count is printed only on failure.

How it shows: If the 100 instant results stopped triggering landing effects, the script would still print "ok a flood of 100 jackpots keeps the confetti under its cap". The line "OBS was late with 0 of 338 frames during the flood", which handoff item 7 quotes, would then describe an almost empty board. The saved logs do not show how many pieces there were.

### claims-6 (info)

`tests/checkObsParts.py:272`

"the page costs nothing to speak of while nothing moves" looks only at the renderer process, and a missing renderer counts as 0. The GPU and utility processes are measured but never judged.

How it shows: A change that keeps OBS's browser compositing a still board could cost 60 ms/s in the GPU process with the renderer near 0, and the line would still print ok. It would also print ok if browserRole could not read a command line, because the process is then filed under "browser" and row.get("renderer", 0) is 0. The saved runs themselves are fine: the full rows were printed and are low.

### claims-7 (info)

`docs/guide/11-troubleshooting.md:109`

"What was checked" says the rows about the password and the source name were checked on 2026-12-28. The page has no row about a source name.

How it shows: A streamer whose text source does not change opens the troubleshooting page. Its OBS table has rows for not reachable, the password and an old board, but nothing for a name OBS does not have, although the page says that row was checked. The row exists only on page 08.

### claims-8 (info, refuted)

`docs/handoff.md:61`

The handoff says the 250 ms frame did not come back in "six more runs, four of them on 30.2.3", and 02-02-SUMMARY.md line 51 says those six were at 17 or 33 ms. The saved evidence shows fewer: four logs with a number (obs30, obs33, rerun30, rerun33) and one more run with pictures only (shots30b). That is five runs, three of them on 30.2.3.

How it shows: Someone judging how rare the hang is counts the files written after overlay30a.txt (00:41). They find two logged 30.2.3 runs and two logged 33.0.3 runs, and cannot confirm the other two. The control run's 1233 and 1717 ms have no saved log either.

### claims-9 (info)

`docs/guide/08-obs-websocket.md:68`

The page says the run showed "one CustomEvent for each landing". The script counted custom events for a single landing only. For the eight landings close together it throws the event list away.

How it shows: If landings in quick succession lost or doubled their CustomEvent, the run would still end with 0 failed: checkActions unpacks that result as `isRight, wanted, _, _`. A Streamer.bot user who relies on one event for each ball in a raid is told this was seen in real OBS.

### claims-10 (info)

`docs/decisions.md:53`

Decision 25 says the overlay, the dashboard and /static are asked for each time and an unchanged file costs one short 304 answer. That holds only for /static. /overlay and /dashboard are plain FileResponses and answer 200 with the whole file. The comment above alwaysAsk in plinkathon/app.py says the same wrong thing.

How it shows: I sent each path a second request with its own ETag and Last-Modified (Starlette 1.10.0): /static/overlay.js gave 304 with 0 bytes, /overlay gave 200 with 1766 bytes and /dashboard gave 200 with 6809 bytes. The upgrade still works and the cost is small, but the record is wrong.

### claims-11 (info)

`docs/handoff.md:87`

The backlog says "OBS is done, with 30.2.3 and 33.0.3" and lists only Streamer.bot as left. Item 2 of the list it points to says none of the obs-websocket part ran against OBS 33, and item 1 still lists the OBS 33 mixer level and the clicks in OBS.

How it shows: Someone planning the release reads the P0 line and announces text sources, clips and custom events as proven on current OBS. They were run only on 30.2.3, and the queue item "2: OBS 33 with its WebSocket server on" is still open.
