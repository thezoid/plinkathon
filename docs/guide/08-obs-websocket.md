# Let Plinkathon change things in OBS

This page connects Plinkathon to OBS's built-in WebSocket server, so each landing can write the last drop into a text source, play a sound or video, and tell other OBS tools about the result. The board itself does not need this. It already shows on stream through the browser source from [Put the board in OBS](03-obs.md).

## What you need

* Plinkathon running, with the dashboard open ([First run](02-first-run.md)).
* *OBS Studio* 28 or newer, on the same PC. The WebSocket server is built in from version 28.
* Optional: a text source and a sound or video source in *OBS* for the extras in step 3.
* About ten minutes.

## In OBS

1. Open *Tools*, then *WebSocket Server Settings*. The *OBS* documentation calls the same window *obs-websocket Settings*, so look under *Tools* for either name.

   You should see a window with *Enable WebSocket server*, *Server Port* and *Enable Authentication* in it.

2. Tick *Enable WebSocket server*. Leave *Server Port* at `4455` and keep *Enable Authentication* on, so only programs that know the password can control *OBS*. Confirm the window.

   You should see the window close with the server turned on.

3. Open the window again and press *Show Connect Info*, then copy the password. Do not do this while you are live: the password is on screen. *OBS* shows a warning if you are streaming or recording.

   You should see a window with the server address, port and password, each with a *Copy* button.

## In Plinkathon

The **OBS** tab looks like this before you turn anything on:

![The OBS tab of the dashboard with Connect to OBS off, the host and port, the password field and the Fetch OBS sources button.](images/settings-obs.png)

1. In the dashboard, open the **OBS** tab. Turn on **Connect to OBS**. Leave **Host** at `127.0.0.1` and **Port** at `4455`. Paste the password into **Password** (press **Show** to check it), then press **Save changes**.

   You should see **Settings saved**, and within a few seconds the label at the top change from **OBS off** to `OBS connected`, with the *OBS* version after it when Plinkathon has read it. The `Status:` line under **Pick sources from OBS** reads `Status: connected`. If *OBS* is closed, Plinkathon tries again about every five seconds, so it connects by itself once *OBS* is up. A wrong password is tried once, and then again each time you save settings or press **Fetch OBS sources**.

2. Under **Pick sources from OBS**, press **Fetch OBS sources**.

   You should see a message such as `Found 2 sources`. From now on, the fields in step 3 offer your source names as you click them.

3. Pick **Text source for the last drop**. It takes the name of a text source in *OBS*, and **Last drop text** is the line written into it. It starts as `{user}  {label}  +{result}`, and the README's [Template variables](../../README.md#template-variables) list what else you can use. If you want a sound or video on each landing, pick it under **Media source to play on each landing**, and a different one under **Media source to play on a jackpot**. All three are optional. Press **Save changes**.

   You should see **Settings saved**.

4. Under **Try it**, press **Sub**.

   You should see the ball land, and your text source change to the line for that drop, for example `test_viewer  0.5x  +0:30`. A media source starts from the beginning.

**Broadcast results to other OBS WebSocket apps** is on by default. Every landing is sent through *OBS* as a *CustomEvent* with its `realm` set to `plinkathon`, which tools such as *Streamer.bot*, *SAMMI* or *Advanced Scene Switcher* can react to. Turn it off if you do not use that. The README's [Other ways](../../README.md#other-ways) section has the details.

If Plinkathon runs in Docker, set **Host** to `host.docker.internal`, the name the compose file gives the PC.

If something looks wrong:

| You see | What it means | What to do |
| :-- | :-- | :-- |
| **OBS not reachable** in the top bar, and `error: can't reach OBS. Is it open with the WebSocket server on?` in the `Status:` line | *OBS* is closed, its WebSocket server is off, or **Host** or **Port** does not match | Open *OBS*, check *Enable WebSocket server* under *Tools*, and make **Port** the same number in both places |
| **Check the OBS password** in the top bar, and a `Status:` line that starts `error: OBS wants a password.` | Authentication is on in *OBS* and **Password** is empty | Copy the password from *Show Connect Info*, paste it into **Password** and save. If you turned authentication off in *OBS*, press **Fetch OBS sources** |
| **Check the OBS password** in the top bar, and a `Status:` line that starts `error: OBS refused the password.` | The password is wrong | Copy the password again from *Show Connect Info*, paste it into **Password** and save. If it is already right, press **Fetch OBS sources** |
| `OBS isn't connected` when you press **Fetch OBS sources** | Plinkathon is not connected yet | Save with **Connect to OBS** on and wait for `OBS connected`, then press it again |
| `OBS has no source named "Last drop".` under the `Status:` line, with the name you typed | A name in step 3 does not match a source in *OBS* | Press **Fetch OBS sources**, pick the name from the list and save |

Point at the label in the top bar, or read the `Status:` line, for the exact words.

## What was checked

Checked on 2026-12-28.

* Run against real *OBS* 30.2.3 with its WebSocket server and a password on, by a script: the login, the version in the top bar's data, the last drop written into a *Text (GDI+)* source and a *Text (FreeType 2)* source, a clip that starts from the beginning on a landing, one *CustomEvent* for a landing, and eight landings close together that end on the last one. A source name that does not exist was named. A wrong password was tried once in 12 seconds and gave the text in the table, and the right one connected after a save. After *OBS* was closed and opened again, Plinkathon connected by itself and the next landing updated the text.
* Run on 2026-12-20: the dashboard side, against a stand-in server: **OBS off**, `OBS connected`, the `Status:` line and **Fetch OBS sources** with two names offered. A port where nothing listens gave the not reachable text.
* Read but not run: the *OBS* names, in the English text files that come with 30.2.3 and 33.0.3. They are the same in both. The clicks in the *OBS* window were not done by hand. The `host.docker.internal` name is from the comment in `docker-compose.yml`.
* Not run: the steps on this page against *OBS* 33. The board itself was run there, see [Put the board in OBS](03-obs.md#what-was-checked). *Streamer.bot*, *SAMMI* and *Advanced Scene Switcher* were not run either.
