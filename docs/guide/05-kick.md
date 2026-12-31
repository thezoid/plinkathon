# Kick, through Streamer.bot

This page gets Kick subs, resubs and gifts into Plinkathon. Kick sends its events only to a public web address, and Plinkathon runs on your PC, so *Streamer.bot* receives them and passes them on.

## What you need

* Plinkathon running, with the dashboard open ([First run](02-first-run.md)).
* *Streamer.bot* 1.0.5 or later. That version added the count to its Mass Gift Subscription trigger.
* A *Kick* account that owns the channel.
* About ten minutes. There is no import string, so you build the action by hand.

If you are not sure which source to use, [Send subs in](04-send-subs-in.md) lists them all. Use one source per platform.

## Steps

A test in these steps drops a real ball and sends real time to your outputs, the same as a real sub does.

1. In *Streamer.bot*, open *Platforms*, then *Kick*, and log in with your broadcaster account. On the *Streamer.bot* website, connect the same *Kick* account.

   You should see *Streamer.bot* show your *Kick* account as logged in.

2. On the *Actions* tab in *Streamer.bot*, add an action named `Plinkathon Kick`.

   You should see the action in the list.

3. Add four triggers to it, from *Kick*, then *Subscriptions*: *Subscription*, *Resubscription*, *Gift Subscription* and *Mass Gift Subscription*.

   You should see all four triggers listed on the action.

4. Add the sub-action *Core*, *C#*, *Execute C# Code*. Open [examples/streamerbotKick.cs](../../examples/streamerbotKick.cs) and paste the whole file into it. Press *Find Refs*, then *Save and Compile*. If *Find Refs* misses them, add `System.Net.Http.dll` and `Newtonsoft.Json.dll` under *References*.

   You should see the code compile without an error.

5. In the dashboard, open the **Subs and gifts** tab. Set **Base time per Kick sub** and press **Save changes**. *Kick* sends no tier, so every *Kick* sub, resub and gift is worth this, times its count.

   You should see **Settings saved** for a moment.

6. Use each trigger's test option in *Streamer.bot* once, before you go live. Test *Mass Gift Subscription* last: for 60 seconds after a mass gift, a single gift from the same name counts as part of it and drops no ball.

   You should see one Plinkathon line per trigger in the *Streamer.bot* log that says 200, and a ball and a row under **Recent results** in the dashboard for each. A line that says refused means that event did not count, and 401 means the token is missing or wrong.

## Two lines in the file

* The `token` line is empty. That is right for Plinkathon on this PC while **Trust this PC** is on. Paste your API token there only if **Trust this PC** is off, and empty the line again before you export or share the action, because an export carries it.
* The `url` line uses port 8777. If your Plinkathon window prints another number after the colon, change it in that line.

## Know the limits

* Nothing arrives while *Streamer.bot* is closed or signed out, because Plinkathon has no *Kick* receiver of its own.
* A gift whose card payment failed may still add a ball and time. Correct your timer by hand.
* *Streamer.bot*'s documentation does not say which triggers fire together, so a gift may count extra. Check the log on your first real gift.

The README's [Kick, through Streamer.bot](../../README.md#kick-through-streamerbot) section has the trigger table and the full list of what to expect.

If Kick events do not arrive or count twice, [When something is wrong](11-troubleshooting.md#subs-coming-in) lists the causes.

## What was checked

Checked on 2026-12-20.

* Run: the Plinkathon side. **Base time per Kick sub** set to `2:00` and saved, then a script posted a *Kick* sub and a gift of 3 the way the file does (`source` set to `kick`) to a scratch copy of Plinkathon. The sub added 2:00, and the gift of 3 added 3:00 after the board's 0.5x.
* Read but not run: the *Streamer.bot* menu names and the 1.0.5 note, in *Streamer.bot*'s documentation on 2026-12-20.
* Not run: *Streamer.bot*, the C# file inside it (it was compiled only against stand-in code), and any live *Kick* event. No import string exists, so the action is built by hand.
