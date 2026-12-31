# Send subs in

This page helps you pick how subs reach Plinkathon, then walks through *Streamer.bot* and through any tool that can send an HTTP request.

## What you need

* Plinkathon running, with the dashboard open. A first ball in the preview or in *OBS* is a good sign it is ready ([First run](02-first-run.md), [Put the board in OBS](03-obs.md)).
* The tool you will send from: *Streamer.bot*, or something that can send an HTTP request.
* About fifteen minutes.

The steps below use `http://127.0.0.1:8777`. If your Plinkathon window prints a different number after the colon, use that number.

## Pick one way per platform

* Twitch, with no bot: [Connect Twitch](twitch.md).
* Twitch, through *Streamer.bot*: "From Streamer.bot" below.
* Kick, through *Streamer.bot*: [Kick, through Streamer.bot](05-kick.md).
* Anything that can send an HTTP request, such as a script or another bot: "From anything else" below.

Connecting Twitch starts on the **Twitch** tab, which looks like this before a Client ID is set:

![The Twitch tab of the dashboard in its first state, with Not set up, a Connect Twitch button and an empty Client ID field.](images/settings-twitch.png)

Use one source per platform, so a sub is not counted twice. Plinkathon does match a sub that a bot and Twitch itself both report within a minute, but two cases still count twice, and it is simpler not to rely on it. The README explains how in [Twitch, without a bot](../../README.md#twitch-without-a-bot).

## From Streamer.bot

A test in these steps drops a real ball and sends real time to your outputs, the same as a real sub does.

1. In the dashboard, open the **API access** tab. Under **Send events in**, press **Copy** next to **Streamer.bot Fetch URL on the Subscription trigger**. Treat this address like a password: your token is in it, so keep it off stream and out of anything you share.

   You should see **Copied** appear for a moment.

2. In *Streamer.bot*, make a new action and add the *Twitch* *Subscription* trigger to it.

   You should see the trigger listed on the action.

3. Add the sub-action *Core*, *Network*, *Fetch URL* to the action. Paste the address into *URL*. Type any word into *Variable Name*, which *Fetch URL* requires.

   You should see the address in *URL* and your word in *Variable Name*.

4. Make a second action for gift bombs. Back in the dashboard, press **Copy** next to **Streamer.bot Fetch URL on the Gift Bomb trigger**. In *Streamer.bot*, add the *Twitch* *Gift Bomb* trigger and the same *Fetch URL* sub-action, and paste that address into *URL*.

   You should see **Copied**, then the second address in *URL* of the second action.

5. For *Resubscription* and *Gift Subscription* the dashboard has no ready address. Take each one from the table in the README's [Streamer.bot](../../README.md#streamerbot) section and replace the word `TOKEN` at the end with your token. Your token is the value of **API token**, on the same **API access** tab, which has its own **Copy** button. Make one action per trigger, as in step 3.

   You should see an address that ends in `token=` followed by your long token, with no word `TOKEN` left in it.

6. Use the trigger's test option in *Streamer.bot*.

   You should see a ball drop in Plinkathon and a row appear under **Recent results**.

If something looks wrong:

| You see | What it means | What to do |
| :-- | :-- | :-- |
| No ball and no row after a test | The address did not reach Plinkathon, or the token is wrong | Check that Plinkathon is running, that the address starts with the same port as your Plinkathon window, and that the token is the one under **API token** |
| No ball for a single gift tested right after a gift bomb | For 60 seconds after a gift bomb, single gifts from the same name count as part of it, so nothing counts twice | Wait a minute and test the single gift again |
| An answer that says GET hooks need a token | The token at the end of the address is missing or wrong, or the word `TOKEN` is still there | Copy the address again from **API access**. For *Resubscription* and *Gift Subscription*, copy **API token** again and paste it after `token=` |

## From anything else

Anything that can send an HTTP request to Plinkathon can send a sub. This takes one line on Windows.

1. Open *Windows PowerShell* from the Start menu.

   You should see a window that waits for you to type.

2. Paste this line and press Enter. It sends a gift of 5 from a made-up name called `alice`.

   ```
   Invoke-RestMethod -Method Post -Uri http://127.0.0.1:8777/api/events -ContentType "application/json" -Body '{"type":"gift","user":"alice","tier":"1","count":5}'
   ```

   You should see the answer `results` with `{accepted}` under it. A moment later a ball drops in Plinkathon, and a row that says `alice gifted 5` appears under **Recent results**. This gift drops one ball without waiting, because it already says how many subs it holds. Single gifts from the same person that arrive within 1.5 seconds of each other are joined into one bigger ball.

On macOS and Linux, the **API access** tab has a ready `curl` line under **POST from any tool or script**. Press **Copy** next to it and paste it into a terminal. It is written for those shells, so it does not work as it is in *PowerShell*. You should see `{"results":["accepted"]}` as the answer.

The README's [field table](../../README.md#anything-else) lists the other fields, such as `resub`, `custom` and `source`, and says how to send several events at once.

### When the token is needed

* A POST from this PC never needs the token while **Trust this PC** is on, which it is by default. That is why the line above has no token.
* A link that starts with `/api/hook` always needs the token, because it is a GET. That is the kind *Streamer.bot* uses above.
* A POST from another PC, or through a tunnel or proxy, always needs the token, as `Authorization: Bearer` followed by the token. With **Trust this PC** off, even this PC needs it, and without it Plinkathon answers that the API token is missing or wrong.

The README's [Security](../../README.md#security) section explains the rules and the one case where a tunnel can look like this PC. Nothing on this page asks you to open Plinkathon to your network.

If subs do not arrive, drop nothing or count twice, [When something is wrong](11-troubleshooting.md#subs-coming-in) lists the causes.

## What was checked

Checked on 2026-12-20.

* Run: the Plinkathon side of every step. The **API access** tab's labels and buttons, the `Invoke-RestMethod` line in *Windows PowerShell* 5.1 (answer `{accepted}`, then a ball and the row `alice gifted 5`), the ready `curl` line in Git Bash on Windows, not on macOS or Linux (answer `{"results":["accepted"]}`), a GET address with the token (accepted) and without it (refused with a message that GET hooks need a token), and a POST with **Trust this PC** off (refused with a message that the token is missing or wrong). All against a copy of Plinkathon on a spare port with a scratch data folder.
* Read but not run: the *Streamer.bot* names *Core*, *Network*, *Fetch URL*, *URL* and *Variable Name*, in *Streamer.bot*'s documentation on 2026-12-20. The trigger names come from the README's own recipes.
* Not run: *Streamer.bot*, so no trigger was fired and the variable names in the addresses (`%user%`, `%tier%`, `%gifts%`, `%fromGiftBomb%`) were not tried in a running *Streamer.bot*. If one comes through empty, check that trigger's variable list.
