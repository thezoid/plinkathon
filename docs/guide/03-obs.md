# Put the board in OBS

This page gets you from a running Plinkathon to the first ball dropping on your stream.

## What you need

* Plinkathon running, with the dashboard open. If it is not, follow [Install Plinkathon](01-install.md) and [First run](02-first-run.md) first.
* *OBS Studio* on the same PC, with the scene you stream from.
* About ten minutes.

The steps below use `http://127.0.0.1:8777`. If your Plinkathon window prints a different number after the colon, use that number.

## Steps

1. In the dashboard, find the **Widget** panel on the right. Press **Copy** next to **Board and list**. The box holds an address that ends in `/overlay`. If the browser blocks copying, click the box and copy its text by hand.

   You should see **Copied** appear for a moment.

   ![The Widget panel of the dashboard with the board preview, the Show on stream for 10 s button and the four links, each with a Copy button.](images/widget-links.png)

2. In *OBS*, find the *Sources* box and press the + under it. The next step depends on your version:

   * *OBS* 33: pick *Browser* in the *Source Type* list, then press *Add a new Browser*.
   * *OBS* 32 and older: choose *Browser* in the menu. A window named *Create/Select Source* asks for a name. Any name works, so confirm it.

   You should see a window with fields named *URL*, *Width* and *Height*, among others.

3. Paste the address into *URL*. Set *Width* to `640` and *Height* to `900`. That size fits the default board with the list of recent drops below it.

   You should see the address, `640` and `900` in those three fields.

4. Tick *Control audio via OBS* if you want the sound effects in your stream. Leave *Shutdown source when not visible* off.

   You should see *Control audio via OBS* ticked and *Shutdown source when not visible* empty.

5. Confirm the window.

   You should see a source in your scene that looks empty. That is right: the board hides itself while nothing is happening, so there is nothing to draw yet, and the background is transparent.

6. Look at the top bar of the dashboard.

   You should see `1 overlay open` where it said **No overlay open** before. If it still says **No overlay open**, see the table below.

7. Press **Show on stream for 10 s**, under **Widget**. While the board is showing, drag the source in *OBS* to where you want it, and resize it if you like.

   You should see `On stream for 10 seconds` in the dashboard and the board appear in your *OBS* preview for about ten seconds. Press the button again if the board disappears before you are done.

8. Under **Try it**, press **Sub**.

   You should see the board come in, a ball drop through the pegs and land in a slot with the time it added, a row with the viewer's name and that time appear below the board, and the board leave a few seconds later. That is your first ball on stream. The same ball also shows in the dashboard preview and under **Recent results**.

If you ticked *Control audio via OBS*, the source should now appear in *OBS*'s audio mixer.

If something looks wrong:

| You see | What it means | What to do |
| :-- | :-- | :-- |
| **No overlay open** in the dashboard after you added the source | Plinkathon sees no page loaded at that address | Check that *URL* matches the address from **Copy**, with the same number after the colon as your Plinkathon window prints, and that the source is in the scene you have on screen |
| The board is cut off or too small | The source is not 640 by 900 | Open the source's settings and set *Width* to `640` and *Height* to `900` |
| No sound on stream | The source's audio is not coming through *OBS* | Tick *Control audio via OBS* in the source's settings, then check that the source is not muted in the mixer. A link that ends in `?mute` or `&mute` plays no sound at all |

## Other links and keeping the board on screen

The **Widget** panel has four links. **Board and list** is the one above. **Board only** shows just the board, and **List only** shows just the list of recent drops, so you can place them as two sources. **Demo loop** plays a loop of fake drops in your current look and sends nothing anywhere, which is handy for judging colors. For no sound, add `?mute` to the end of **Board and list**, or `&mute` to the end of any of the other three. The [README](../../README.md#add-it-to-obs) has the full table.

If you would rather have the board on screen all the time, open the **Animations** tab, turn off **Hide the widget when nothing is happening** and press **Save changes**. You should see **Settings saved**, and the board stays in your source between balls.

If the source stays blank, shows an error or has no sound, [When something is wrong](11-troubleshooting.md#the-board-in-obs) lists the causes.

## What was checked

Checked on 2026-12-28.

* Run in real *OBS*, 30.2.3 and 33.0.3, on *Windows 11*, by a script that puts the browser source into a scene file and starts *OBS* with it: 640 by 900, *Control audio via OBS* on and *Shutdown source when not visible* off. In both versions the source was fully transparent while the board was hidden, the board came in, balls dropped and landed with sound, and it was transparent again after the board left. Pictures from both versions were looked at. In 30.2.3 they came from *OBS* itself, and so did the sound level. In 33.0.3 they came from the page inside *OBS*, and the sound level was not read.
* Run on 2026-12-20: the dashboard steps (**Copy**, the top bar, **Show on stream for 10 s**, **Sub**, and turning off **Hide the widget when nothing is happening**), with a script-driven Chromium browser standing in for the *OBS* source.
* Read but not run: the clicks in *OBS*. The names are from the English text files that come with 30.2.3 and 33.0.3, and the order of the clicks in step 2 is from the source code of 33.0.3. The window in step 2 changed between 32.1.0 and 33.0.0.
* The *OBS* documentation does not say why to leave *Shutdown source when not visible* off, so this page gives no reason.
