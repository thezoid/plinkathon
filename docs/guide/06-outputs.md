# Send results to your timer

When a ball lands, Plinkathon sends the seconds it decided to every output that is on. It keeps no timer of its own, so this page gets those seconds into the timer you already use: *Streamer.bot*, *Subathon Manager*, *Mix It Up* or *Stagetimer*.

## What you need

* Plinkathon running, with the dashboard open ([First run](02-first-run.md)).
* The program you are sending to, running on the same PC. *Stagetimer* is a cloud service, and its API needs a paid plan.
* A timer that can add seconds when it is told to. Results arrive as a number of seconds.
* About ten minutes for the first output, less for each one after it.

A test in these steps adds real time to your timer. Do them before you stream, or take the time off by hand afterwards. A test sends the best slot on your board at your base time, so with the default settings it is 5:00.

## Into Streamer.bot

This is the way for any timer that *Streamer.bot* can drive.

1. In *Streamer.bot*, open *Servers/Clients*, then *HTTP Server*. Start the server and turn on *Auto Start*. *Auto Start* is off by default, so without it the server is off again after *Streamer.bot* restarts. The port is 7474.

   You should see *Streamer.bot* show the HTTP server as started.

2. Make an action named exactly `Plinko Result` that adds `%resultSeconds%` seconds to your timer.

   You should see the action in your list of actions.

3. In the dashboard, open the **Send results** tab. In the list under the outputs, pick **Streamer.bot action**, then press **Add output**.

   You should see a card named `Streamer.bot` with **Not tested yet** on it.

   ![The new Streamer.bot card on the Send results tab, with its address, headers and the start of its body.](images/settings-outputs.png)

4. Press **Send test** on the card.

   You should see `Worked: HTTP 204` followed by the time it took, and the test seconds arrive in your timer.

5. Press **Save changes**.

   You should see **Settings saved** for a moment, and `1 output on` in the top bar.

## Into a timer program

Each of these is one output. The note under the list says how its preset was checked, and a message appears when you add it.

### Subathon Manager

This was checked against the *Subathon Manager* v2.0.5 documentation and source code on 2026-12-09. It was not run with *Subathon Manager*.

1. In *Subathon Manager*, check which port it uses: 14040 unless you changed it. If it also listens to your subs itself, turn off its own time for the events that go through Plinkathon, or the time is added twice.

   You should see the port you will use in the next step.

2. In the dashboard, on **Send results**, pick **Subathon Manager** in the list and press **Add output**. If your port is not 14040, change it in **URL**.

   You should see a card named `Subathon Manager` and a message that says it was added, with the date it was checked and that **Send test** adds real time to your timer.

3. Press **Send test**, then **Save changes**.

   You should see a line that starts with `Worked:` on the card, then **Settings saved**.

**Skip results of 0 seconds** is on for this output, so a ball that lands on 0 seconds sends nothing. The README's [Subathon Manager](../../README.md#subathon-manager) section has the details.

### Mix It Up command

This was checked against the *Mix It Up* Developer API v2.0.0 documentation on 2026-12-09. It was not run with *Mix It Up*.

1. In *Mix It Up*, turn on the Developer API (*Services*, *Developer API*, *Connect*). Make a command that adds `$arg1text` seconds to your timer, with no cooldown and no cost. `$arg2text` is the viewer's name.

   You should see your command in *Mix It Up*.

2. While *Mix It Up* is running, open `http://localhost:8911/api/v2/commands` in your browser and find your command's id.

   You should see a list of commands that includes yours, with its id.

3. In the dashboard, pick **Mix It Up command** in the list and press **Add output**. Paste your command's id over `PASTE_COMMAND_ID` in **URL**.

   You should see a card named `Mix It Up`, and your id in place of `PASTE_COMMAND_ID`.

4. Press **Send test**, then **Save changes**.

   You should see a line that starts with `Worked:` on the card, then **Settings saved**.

The README's [Mix It Up](../../README.md#mix-it-up) section has the details.

### Stagetimer (cloud, paid plan)

This was checked against the *Stagetimer* API v1 documentation on 2026-12-09. It was not run with *Stagetimer*, whose API needs a paid plan.

This is the one output that sends results to someone else's servers. It sends only your room id and the seconds, over HTTPS, and nothing about the viewer.

1. In *Stagetimer*, copy your room id and make an API key.

   You should see both values on your screen, ready to paste.

2. In the dashboard, pick **Stagetimer (cloud, paid plan)** in the list and press **Add output**. Paste the room id over `PASTE_ROOM_ID` in **URL** and the API key over `PASTE_API_KEY` in **Headers**. Settings exports leave the key out.

   You should see a card named `Stagetimer` with your room id in **URL**.

3. Press **Send test**, then **Save changes**.

   You should see a line that starts with `Worked:` on the card, then **Settings saved**.

*Stagetimer*'s API allows about 100 requests a minute, so keep **One ball per gift batch** on for big gift bombs. The README's [Stagetimer](../../README.md#stagetimer) section has the details.

### The rest

**Webhook (full JSON)**, **Simple GET link** and **Blank** are for tools without a preset. They build a request from a template: see [Template variables](../../README.md#template-variables) and [Other ways](../../README.md#other-ways) in the README.

## When a result does not arrive

| You see | What it means | What to do |
| :-- | :-- | :-- |
| The top bar says an output's name and `failing`, and a message says `Stagetimer didn't accept a result` (with your output's name) | That output's last try did not work | Point at its red name in **Recent results** to read the error |
| A name in **Recent results** that is red | That try failed | The error shows when you point at it. Fix the cause, then press **Resend failed** on that row |
| `Plinkathon stopped while it sent this` when you point at a red name | Plinkathon was closed, or the PC went off, before your timer answered | Check your timer. If the time is missing, press **Resend failed** on that row |
| `the address has moved` in the error | Your timer answers at another address, often the same one with `https` | Change the start of **URL** to the address in the error, press **Send test**, then save |
| `this address wants another path` in the error | Your timer answers, but not at exactly this address | Compare the end of **URL** with your timer's own instructions. A `/` at the end is often missing or too much |
| **Resend failed** asks a question first | An output that would be resent is not **Safe to resend**, so the timer may already have added the time | Check your timer first. Choose **Resend result** to send it again, or **Don't resend** |
| A name followed by `skipped` | The ball landed on 0 seconds and **Skip results of 0 seconds** is on, so nothing was sent | Nothing to fix. Turn that setting off on the output's card if you want 0 second results sent |

**Safe to resend** tells Plinkathon the receiver ignores a repeated request. Leave it off unless your timer does, because a resend would otherwise add the time twice. The README's [Resends and retries](../../README.md#resends-and-retries) section says when an output is retried by itself.

If a result does not reach your timer, [When something is wrong](11-troubleshooting.md#results-going-out) lists more causes.

## What was checked

Checked on 2026-12-20.

* Run: the dashboard steps, against a small stand-in server on a free port that answers 204. Each output was added and its address pointed at the stand-in before **Send test**. The card, the message, the top bar, the badges, a failing output (the stand-in answered 500) and the **Resend failed** question were all read from the app. The row about an address that has moved was run on 2026-12-28 by the project's tests, against a stand-in too.
* Read but not run: *Streamer.bot*'s *Servers/Clients*, *HTTP Server*, *Auto Start* and its 204 answer, in its documentation on 2026-12-20. The timers, on 2026-12-09: *Subathon Manager* v2.0.5 (documentation and source), *Mix It Up* Developer API v2.0.0 and *Stagetimer* API v1 (documentation only).
* Not run: *Streamer.bot*, *Subathon Manager*, *Mix It Up* and *Stagetimer*. What each really answers to a test is not known, so `Worked:` on your card is the first real proof for your setup.
