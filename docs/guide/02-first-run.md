# First run

This page gets you from a running Plinkathon to a test ball falling in the dashboard preview, a saved setting, and the folder where your settings live.

## What you need

* Plinkathon started. If it is not running yet, follow [Install Plinkathon](01-install.md) first.
* A browser on the same PC.
* About ten minutes. Nothing here touches OBS, Twitch or your stream.

## Steps

1. Look at the window Plinkathon opened. Keep it open for the rest of this page, because closing it stops Plinkathon. Read the two lines it prints. The first holds the dashboard address, and the second names your data folder.

   You should see lines like these, with your own folder in the second one:

   ```
   [plinkathon] dashboard: http://127.0.0.1:8777/dashboard   overlay: http://127.0.0.1:8777/overlay
   [plinkathon] data folder: ... (from ...)
   ```

   A third line says it is ready. If your browser did not open by itself, copy the dashboard address into the address bar. If the number after the colon is not 8777, use the number your window shows.

2. Look around the dashboard. On the left are **So far**, **Try it** and **Recent results**. On the right is **Widget**, a live preview of what OBS will show. Along the top are four small labels that say what is connected.

   You should see **No outputs yet**, **OBS off**, **Twitch off** and **No overlay open** in the top bar, and under **Recent results** the words "Nothing yet". All four labels are expected now. They change as you set things up on later pages. The preview does not count as an open overlay.

3. Under **Try it**, press **Sub**.

   You should see the line **Queued. Watch the preview.** under the buttons. A ball falls through the pegs in **Widget** and lands in one slot. A few seconds later a row appears under **Recent results** with the viewer name, the multiplier of the slot it landed in and the time it added. The board decides the multiplier, so your numbers will differ from anyone else's. **So far** now counts one drop. A test counts like a real event: once you set up outputs, they receive it too.

   ![The dashboard after four test events from made-up viewers: the stats, the Try it buttons, four rows under Recent results and the board in the Widget preview.](images/dashboard-first-run.png)

4. Press **Gift 5**.

   You should see the line under the buttons say the gift was queued, or grouped with other gifts. Plinkathon waits a moment for more gifts from the same person, so one bigger ball drops after a second or two, and a row that says the viewer gifted 5 appears under **Recent results**.

5. Under **Settings**, open the **Subs and gifts** tab. Click in **Base time per tier 1 sub** and type `1:30`. It also takes `90s` or a plain number of seconds.

   You should see a bar appear with **Unsaved changes**, **Discard** and **Save changes**.

6. Press **Save changes**.

   You should see **Settings saved** for a moment, and the bar goes away.

7. Close the Plinkathon window, then start Plinkathon again the same way you did the first time. Open the dashboard and the **Subs and gifts** tab.

   You should see `90` in **Base time per tier 1 sub**. The box shows seconds, so `1:30` comes back as `90`. Your setting was kept in the data folder.

If something looks wrong:

| You see | What it means | What to do |
| :-- | :-- | :-- |
| The browser says it can't reach the page | Plinkathon is not running, or it uses another port | Check that its window is open, and use the address the window prints |
| The window says the port is already in use | Another copy of Plinkathon is already running | Use the address in that message, or close the other copy |
| Nothing falls and no row appears | The page may have lost its connection to Plinkathon | Reload the page, then press **Sub** again |
| Your saved setting is gone after a restart | Plinkathon started with a different data folder this time | Compare the `data folder:` line with the one from before |

## Why the board disappears

The widget is not always on screen. With **Hide the widget when nothing is happening** on (it is on by default, on the **Animations** tab), the board animates in before the first ball and leaves a few seconds after the last one lands. In OBS the board is not there between events, which is what you want on stream. In the dashboard preview it fades to a faint outline so you can still see where it sits. Turn the setting off and the board stays on screen all the time.

## Where your files are

Plinkathon picks its data folder once, when it starts, and prints it on the `data folder:` line. That folder holds your settings, the queue of balls waiting to drop, the log of results, your themes and your sounds. The folder depends on how you started Plinkathon:

* Started with `run.bat`, `run.ps1` or `run.sh`: the `data` folder inside the Plinkathon folder.
* Started with `python -m plinkathon` or `plinkathon`: a `data` folder in whichever folder you were in. Start it from the same folder every time.
* Started from the Windows zip: your Windows profile, unless you made a `data` folder next to `plinkathon.exe`.
* Started with Docker: `/data`, a volume that lives inside Docker.

The [main README](../../README.md#your-data) has the full table and the list of files.

Do not share or show `settings.json` on stream. It holds your API token, which lets anyone who has it control Plinkathon.

If something else goes wrong, [When something is wrong](11-troubleshooting.md#starting) starts from what you see and ends at a fix.

## What was checked

Checked on 2026-12-20, against version 0.2.0.

* Run: every step on this page, in a Chromium browser driven by a script, against a copy of Plinkathon on a spare port with a scratch data folder, including closing it and starting it again.
* Read but not run: that the board is gone from OBS between events (from the README).
* Not run: a browser opening by itself after a double-click start, and the Windows zip and Docker starts.
