# Plinkathon guide

These pages take you from starting Plinkathon to a ball dropping on your stream, one step at a time. Each step says what you should see, so you know it worked before you go on.

The reference tables (template variables, every setting, the API) stay in the [main README](../../README.md). The guide links to them instead of copying them.

## How to read these pages

* Bold text is the exact name of something on a Plinkathon screen: a button, a tab, a field or a message. If a page says press **Save changes**, look for those words.
* Italic text is a name in another product, such as *OBS*, *Streamer.bot*, *Windows* or *Twitch*. Those screens can change without Plinkathon knowing, so each page says when its steps were checked and whether they were run or only read in the product's own documentation.
* Code style is text to type, an address, a file or a folder, or text a window prints.

Nothing else is bold, so a bold word is always safe to look for on your screen.

## Pages

### Get started

* [Install Plinkathon](01-install.md): get it running on Windows with a double-click, from the Windows zip or from the source files with Python, plus pip and Docker.
* [First run](02-first-run.md): start Plinkathon, send a test sub, watch the ball drop in the preview, save a setting and find your data folder.
* [Put the board in OBS](03-obs.md): add the overlay as a browser source and see your first ball on stream.

### Send events in

* [Send subs in](04-send-subs-in.md): pick one source per platform, then connect *Streamer.bot* or anything that can send an HTTP request.
* [Connect Twitch](twitch.md): let Plinkathon listen to your Twitch channel itself, with no bot in between.
* [Kick, through Streamer.bot](05-kick.md): build one *Streamer.bot* action that passes Kick subs, resubs and gifts to Plinkathon.

### Send results out

* [Send results to your timer](06-outputs.md): point results at *Streamer.bot*, *Subathon Manager*, *Mix It Up* or *Stagetimer*, and find out why one did not arrive.

### Make it yours

* [Make the board yours](07-customize.md): change slots and odds, add your own sounds, set effects per slot, set up bigger moments, ghost balls and the jackpot zoom, write your own entrance, and pick a look.
* [Let Plinkathon change things in OBS](08-obs-websocket.md): connect to *OBS*'s WebSocket server to write the last drop into a text source and play a sound or video on a landing.

### Keep it running

* [Back up, and move to another PC](09-backup-and-move.md): copy your data folder, set up a new PC and share a setup without sharing your passwords.
* [Upgrade Plinkathon](10-upgrade.md): move to a new version from a ZIP, the Windows zip, pip or Docker and keep your settings.

### When something is wrong

* [When something is wrong](11-troubleshooting.md): start from what you see (a blank source, no sound, subs not arriving, a timer that does not move, a *Windows* warning, settings gone) and find the cause and the fix.
