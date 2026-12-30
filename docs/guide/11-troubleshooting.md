# When something is wrong

This page starts from what you see and takes you to the cause and the fix. Each fix ends with a link to the page that has the full steps.

## What you need

* The Plinkathon window, open. Its text is the first place Plinkathon explains itself.
* The dashboard, in your browser.
* A few minutes. None of the checks below changes anything.

## First, three checks

These tell you whether the problem is in front of Plinkathon (events are not arriving), inside it, or after it (results or OBS).

1. Look at the Plinkathon window. Near the top it should show the dashboard address, the `data folder:` line and a line that starts `[plinkathon] v` and says `ready`. Later lines are about one connection, and Plinkathon itself is running: for `[plinkathon] OBS:` go to "The board in OBS" below, for `[plinkathon] Twitch:` to "Subs coming in" and for `[plinkathon] output` to "Results going out". Open the dashboard address in your browser.

   You should see the dashboard. If the window is closed, or stopped with an error before the line that says `ready`, go to "Starting" below.

2. Read the four labels at the top of the dashboard.

   You should see one of these on each, when all is well:

   * Outputs: `1 output on` (or more) once you have set one up, or **No outputs yet** if you have not. A name followed by `failing` is a problem.
   * *OBS* connection: **OBS off** if you do not use the WebSocket connection, or `OBS connected`. **OBS not reachable** and **Check the OBS password** are problems.
   * *Twitch*: **Twitch off** if you do not use the Twitch connection, or `Twitch connected`. **Twitch needs login** or **Twitch not reachable** is a problem.
   * The board source: **No overlay open** until a browser source is loaded, then `1 overlay open`. The preview in the dashboard does not count.

3. Under **Try it**, press **Sub**.

   You should see the ball fall in the **Widget** preview and a row appear under **Recent results**. If it does, Plinkathon itself works. A real sub that drops nothing is a problem in front of it ("Subs coming in"), a ball that is missing on stream is a problem in OBS ("The board in OBS"), and a row with no time in your timer is a problem after it ("Results going out").

## Starting

| You see | Why | What to do |
| :-- | :-- | :-- |
| The browser says it can't reach the page | Plinkathon is not running, or it uses another port | Check that its window is open and use the address it prints. [First run](02-first-run.md) |
| `Port 8777 is already in use or not allowed.` followed by `If Plinkathon is already running, use http://127.0.0.1:8777/dashboard.` | Another copy of Plinkathon, or another program, holds that port | Use that address if it is a copy of Plinkathon and close the one you just started. To use another port, set `PLINKATHON_PORT`: in a Command Prompt run `set PLINKATHON_PORT=8800` and then start Plinkathon from the same window, or run `.\run.ps1 -Port 8800`. `set` lasts until you close that window and `-Port` lasts for that one start, so do the same every time you start Plinkathon. Change the port in your OBS source address too, and in every Plinkathon address in *Streamer.bot*, including the `url` line of the Kick action. [Put the board in OBS](03-obs.md) |
| `PLINKATHON_PORT must be a number from 1 to 65535.` | The port setting is not a number | Fix the number, or remove the setting to go back to 8777 |
| `Plinkathon can't write to` followed by a folder name | Plinkathon cannot save files in its data folder | Move that folder somewhere you can write to, or set `PLINKATHON_DATA` to another folder. [Back up, and move to another PC](09-backup-and-move.md) |
| A message, then `Press Enter to close this window.` (the Windows zip) | Plinkathon stopped, and the window waits so you can read why | Read the lines above it, which name the cause, then press Enter. The other rows on this page cover the messages |
| The window looks stuck (the Windows zip) | Windows pauses a console when you click inside it | Press Enter in the window. [Install Plinkathon](01-install.md) |
| `Python 3.10 or newer is required.` in the window from `run.bat` or `run.ps1` | There is no Python on this PC, it is older than 3.10, or it is not on the PATH | Install Python from python.org and tick the option to add it to PATH, then double-click `run.bat` again. [Install Plinkathon](01-install.md) |
| `settings.json could not be opened`, and Plinkathon does not start | Another program, such as a backup or a virus scanner, has the file open, or your Windows user may not read it. Your settings are as they were | Wait a moment or close that program, then start Plinkathon again |
| Your settings are gone after a restart or an upgrade | Plinkathon started with a different data folder, or `settings.json` was damaged and was moved to `settings.broken.json` | Compare the `data folder:` line with the one from before, and copy the old folder back. [Upgrade Plinkathon](10-upgrade.md) |

## The board in OBS

| You see | Why | What to do |
| :-- | :-- | :-- |
| The source is blank right after you set it up | **Hide the widget when nothing is happening** is on, so the board only shows while a ball is queued and for a few seconds after | Press **Show on stream for 10 s** to place it, or turn that setting off on the **Animations** tab and save. [Put the board in OBS](03-obs.md) |
| An error page in the source instead of the board | The address has the wrong port or `https`, or Plinkathon is not running | Start Plinkathon, press **Copy** next to **Board and list**, and paste it into the source's address again. [Put the board in OBS](03-obs.md) |
| **No overlay open** while *OBS* has the source | The source is hidden, or its scene is not the one on screen. If *Shutdown source when not visible* is ticked, *OBS* unloads the page in both cases | Show the scene, and leave that option off. [Put the board in OBS](03-obs.md) |
| No sound on stream | *Control audio via OBS* is off, **Sound effects** is off, **Sound volume** is 0, or the link ends in `?mute` or `&mute` | Check those four, in that order. [Put the board in OBS](03-obs.md), [Make the board yours](07-customize.md#your-own-sounds) |
| The board is cut off | The source is not 640 by 900 | Set *Width* to `640` and *Height* to `900`. [Put the board in OBS](03-obs.md) |
| **OBS not reachable** | *OBS* is closed, or its WebSocket server is off or on another port | Open *OBS* and check the server. [Let Plinkathon change things in OBS](08-obs-websocket.md) |
| **Check the OBS password** | The password in Plinkathon is empty or wrong | Copy it again from *OBS* and save. If it is already right, press **Fetch OBS sources** on the **OBS** tab. [Let Plinkathon change things in OBS](08-obs-websocket.md) |
| `OBS has no source named` on the **OBS** tab, with a name after it, and the text or clip in *OBS* does not react | The name on the **OBS** tab does not match a source in *OBS* | Press **Fetch OBS sources**, pick the source from the list and save. [Let Plinkathon change things in OBS](08-obs-websocket.md) |
| The board still looks or acts like the old version after an upgrade | The board was loaded by version 0.2.0 or older, which does not update itself | Press *Refresh cache of current page* in the source's settings once. [Upgrade Plinkathon](10-upgrade.md#the-board-in-obs) |

## Subs coming in

| You see | Why | What to do |
| :-- | :-- | :-- |
| **Sub** under **Try it** works, but real subs do nothing | The event never reaches Plinkathon: the token is missing or wrong, the *Streamer.bot* trigger or its *Fetch URL* is not set up, or the **Twitch** tab says it needs a login | Copy the address from the **API access** tab again, run the action's test in *Streamer.bot*, and for Twitch check the card on the **Twitch** tab. [Send subs in](04-send-subs-in.md), [Connect Twitch](twitch.md) |
| *Streamer.bot*'s log shows a 401, or `Missing or wrong API token. Find it in the dashboard under API access.` | The token is missing or wrong | Paste the token into the address. An address that is called from a hook always needs it, even on this PC: `GET hooks always need ?token=. Find it in the dashboard under API access.` [Send subs in](04-send-subs-in.md) |
| **Sub** under **Try it** says `Worth 0 seconds, so nothing drops.`, or the API answers `zero` to a real sub | The base time for that sub comes out as 0 seconds: **Base time per tier 1 sub** is 0, or the multiplier for that tier is 0, or **Happy hour multiplier** is 0. Plinkathon has nothing to drop | Open the **Subs and gifts** tab and set those above 0, then save. For Kick, check **Base time per Kick sub**. A result of 0 seconds comes from the slot, never from the base time: a `multiply` slot at 0, or an `add seconds` slot that takes away at least as much as the sub was worth. [Make the board yours](07-customize.md#slots-and-odds) |
| **Resub** under **Try it** says `Ignored by your settings (resubs are off).`, or real resubs drop nothing (the API answers `ignored`) | **Resubs drop a ball** is off | Turn it on, on the **Subs and gifts** tab |
| A row says `board off` and no ball fell | **Drop balls** is off, so events go out at their base time at once. A custom event does the same when **Custom events drop a ball** is off | Turn the switch on, on the **Board** or **Subs and gifts** tab |
| A row says `no animation (queue full)` | More balls were waiting than **Max balls waiting** allows. The result was rolled at once with the same odds and sent as usual | Nothing was lost. Raise the limit on the **Board** tab if you want to see every ball |
| A sub counted twice | Two sources reported it, such as a bot and native Twitch. A bot and Twitch count once inside a minute, but not an anonymous gift, nor a viewer whose name differs. Kick can send an event twice | Use one source per platform. [Send subs in](04-send-subs-in.md), and the README on [Twitch](../../README.md#twitch-without-a-bot) and [Kick](../../README.md#kick-through-streamerbot) |

## Results going out

| You see | Why | What to do |
| :-- | :-- | :-- |
| Balls drop, but your timer gets nothing | The output failed (its name and `failing` at the top, a red badge in **Recent results**), the receiving program is not running, or the result was 0 seconds and skipped | Press **Send test** on the output's card to see the error (it uses the card as it is on screen, saved or not, with your saved base time), start the receiving program, and read the badge. [Send results to your timer](06-outputs.md) |
| *Streamer.bot* receives nothing | Its HTTP server is off after a restart (*Auto Start* is off by default), or the action is not named `Plinko Result` | Turn on *Auto Start* and match the name. [Send results to your timer](06-outputs.md) |
| A name followed by `skipped` | The ball landed on 0 seconds and **Skip results of 0 seconds** is on | Nothing to fix. [Send results to your timer](06-outputs.md) |

## The dashboard

| You see | Why | What to do |
| :-- | :-- | :-- |
| **Paste your API token** | The page was opened from another PC, through a tunnel or in Docker, where requests do not come from this PC. **Trust this PC** being off does the same | Paste the value after `apiToken` from `settings.json` in your data folder, and press **Use token**. Do it off stream. In Docker, [Install Plinkathon](01-install.md) has a command that prints only the token |
| Nothing falls and no row appears after **Sub** | The page lost its connection to Plinkathon | Reload the page and press **Sub** again. [First run](02-first-run.md) |

## Windows warnings

Nothing on this page asks you to turn off *SmartScreen*, *Smart App Control* or an antivirus. If a fix here seems to need that, stop there and ask on the project page.

| You see | Why | What to do |
| :-- | :-- | :-- |
| *Windows* says it protected your PC when you start `plinkathon.exe` | The exe is not signed yet, so *Windows* has no history for it | Choose *More info*, then *Run anyway*, but only if the zip came from the project page. `SOURCE.txt` in the zip has the link. [Install Plinkathon](01-install.md) |
| The exe is blocked and there is no *Run anyway* | *Smart App Control* blocks unsigned programs it does not know, or a policy on a work PC does. The *Microsoft* page read for this guide gives no way past it for one program | Try the Python route, which runs from source files. [Install Plinkathon](01-install.md). *Smart App Control* can block a downloaded `run.bat` as well, and neither was tried on a PC that has it on. If it blocks both, use a PC without it |
| If your antivirus removes `plinkathon.exe` or a file next to it | An unsigned program it does not know can look suspicious to it. This was not seen | Do not turn the antivirus off. Download the zip again from the project page, or use the Python route. [Install Plinkathon](01-install.md) |
| *PowerShell* refuses to run `run.ps1` | *Windows* refuses scripts that came from the web, and many PCs refuse every script by default | Double-click `run.bat` instead. It works either way, so leave the execution policy as it is. `Unblock-File .\run.ps1` helps only on a PC that already allows local scripts, and only use it for a file you downloaded from the project page. [Install Plinkathon](01-install.md) |

## Still stuck

Open an issue on the project page, `https://github.com/thezoid/plinkathon/issues`. Write down:

* What you did and what you expected.
* The text of the Plinkathon window, copied from it. Read it before you post it. Take out your Windows user name wherever a folder path shows it (the `data folder:` line, the line that says `ready` and any error text), and anything after `token=`. In lines that start with `[plinkathon] output`, take out viewer names and anything that looks like a key.
* The version, from the dashboard footer or from `http://127.0.0.1:8777/api/health` (use your own port if it is not 8777).

Never post `settings.json`, `settings.broken.json` (an older copy with the same secrets), `tokens.json`, `results.jsonl` (it names your viewers), your API token, an *OBS* password, or an address or header that holds a key.

## What was checked

Checked on 2026-12-20. The rows about the password and the source name were checked on 2026-12-28.

* Run: the three checks, the labels at the top and the **Sub** test, in a Chromium browser driven by a script against a copy of Plinkathon on a spare port. The base time of 0 answered `zero`, dropped nothing and gave no row, and automatic tests cover the same answer for the happy hour multiplier and the tier 2 multiplier at 0. **Drop balls** off gave a row marked `board off`, **Resubs drop a ball** off answered `ignored`, and the token dialog appeared with **Trust this PC** off. A second copy on a port in use, a bad `PLINKATHON_PORT` and a data folder that is a file gave the messages quoted above.
* Run on 2026-12-28: `run.bat` and `run.ps1` on a PC whose `py` command was made to find no Python, and `run.ps1` with every script refused (the *Restricted* policy). Both also ran in a folder whose first setup was cut off, and in one whose Python had been removed: they set themselves up again. A second start during the first setup, and `run.bat` from a network folder, gave the messages on [Install Plinkathon](01-install.md).
* Read but not run: the rest of the rows, from the code (`no animation (queue full)`, the two token messages), from the zip's own `START-HERE.txt` (the *Windows* warning, port and Enter), and from *Microsoft*'s *SmartScreen*, *Smart App Control* and *Unblock-File* pages and *OBS*'s browser source page, on 2026-12-20. *More info* and *Run anyway* are the names in `START-HERE.txt` and in users' reports.
* Run in real *OBS* 30.2.3 by a script on 2026-12-28: a wrong password, and a source name that *OBS* does not have.
* Not run: the exe, *Windows* warnings, the other *OBS* rows, *Streamer.bot*, any timer or an antivirus, so those rows say what the sources say and not what was seen. The antivirus row is a possibility and not a finding.
