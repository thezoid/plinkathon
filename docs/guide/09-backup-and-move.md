# Back up, and move to another PC

This page keeps a safe copy of your setup, moves it to another PC, and shares your settings with someone else without sharing your passwords.

## What you need

* Plinkathon installed. On a new PC, install it first ([Install Plinkathon](01-install.md)).
* A place for the copy that only you can reach, such as a second drive.
* About ten minutes.

## What is in your data folder

Everything Plinkathon remembers is in one folder, your data folder. The `data folder:` line in the Plinkathon window names it ([First run](02-first-run.md#where-your-files-are) says how it is chosen). Inside it:

* `settings.json`: your settings, including your API token.
* `queue.json`: balls waiting to drop, with their results already decided. If Plinkathon cannot read it, it keeps the old copy as `queue.broken.json`.
* `results.jsonl`: the log of every result and where it was sent.
* `tokens.json`: your Twitch login. It is only there while Twitch is connected.
* `themes` and `sounds`: your own files.

Treat `settings.json`, `settings.broken.json` (the old copy Plinkathon keeps when it cannot read the file) and `tokens.json` like passwords. Anyone who has your API token can control Plinkathon, and `tokens.json` holds your Twitch login. Never share them, post them or show them on stream. The README's [Your data](../../README.md#your-data) has the full table.

## Back up

With Docker there is no window to close and no folder to open, because your data is in a Docker volume. Open a terminal in the project folder:

1. Run `docker compose stop`.

   You should see Docker say that the container `plinkathon` stopped.

2. Run `docker compose cp plinkathon:/data ../plinkathon-backup`.

   You should see a new folder `plinkathon-backup` next to the project folder, with `settings.json` in it, and `tokens.json` if Twitch is connected.

3. Run `docker compose start`.

   You should see the dashboard load again with your settings.

Treat the whole folder like a password: move it to your backup place, and do not leave it inside a git repository or in a folder other people can open. Use a new folder name for each backup. Putting a backup into a new Docker volume is not covered here.

For every other install:

1. Look at the Plinkathon window and find the `data folder:` line. Note the folder it names.

   You should see a line like `[plinkathon] data folder: ... (from ...)`, with your own folder where the dots are.

2. Close the Plinkathon window. Plinkathon writes to this folder while it runs, so copy it while it is stopped.

   You should see the window close, and the dashboard page stop answering.

3. In *File Explorer*, click the address bar, type the folder you noted in step 1 and press Enter. Typing it matters for the Windows zip, because its folder is inside one that *Windows* hides. For that one you can type `%LOCALAPPDATA%` and look for the `Plinkathon` folder. Go up one level if you are inside your data folder, and copy the whole folder to your backup place.

   You should see the same files in the copy: `settings.json`, `queue.json`, `results.jsonl`, and the `sounds` and `themes` folders, plus `tokens.json` if Twitch is connected.

4. Start Plinkathon again the way you always do.

   You should see the same `data folder:` line as before, and your settings in the dashboard.

## Move to a new PC

1. On the new PC, install Plinkathon, start it once and close it.

   You should see the `data folder:` line in its window. Note the folder it names: this is where your old files go.

2. Open that folder by typing it into the address bar of *File Explorer*, as in the backup steps. Copy the contents of your backup folder into it, and agree to replace the files that are already there. Plinkathon must be closed while you do this.

   You should see your old `settings.json` and the other files in the new data folder.

3. Start Plinkathon on the new PC.

   You should see your slots and settings in the dashboard, your earlier results under **Recent results**, and the same `data folder:` line as in step 1. Your API token came along in `settings.json`, so addresses that hold the token, such as the ones in *Streamer.bot*, keep working as long as Plinkathon uses the same port. If the top bar says **Twitch needs login**, open the **Twitch** tab and press **Connect Twitch** again.

4. In OBS on the new PC, add the browser source again ([Put the board in OBS](03-obs.md)). OBS keeps its sources by itself, not in Plinkathon's folder.

   You should see the board in the new source after you press **Sub** under **Try it**.

Do not run two copies of Plinkathon on the same data folder, on one PC or two. Each would overwrite the other's settings and queue.

## Share a setup

**Export** and **Import** pass your settings to someone else, or between your own PCs, as one file. This is the way to share a board or a look.

1. Above the tab names, press **Export**.

   You should see a file named `plinkathon-settings.json` download, and the message **Exported without your secrets or output header values. Output URLs and bodies are included and may hold keys, so check them before you share the file.**

2. Open the file in Notepad and check it before you share it. It leaves out your API token, your signing secret, your *OBS* password and the values of output headers (the header names stay). Your Twitch login is not in it either, because that lives in `tokens.json`. It does keep the addresses and bodies of your outputs, and some timer services put a key in an address.

   You should see no token or password in the file. If an output address holds a key, remove the key from the file before you pass it on.

3. On the other copy of Plinkathon, press **Import** and pick the file.

   You should see a message that starts `Imported`, the number of sections, and `Check them, then save`, and **Unsaved changes** at the bottom. Nothing is saved yet. **Discard** drops the import, and **Save changes** keeps it. Your own API token, signing secret and *OBS* password, host and port stay as they are, even if the file has others in it. So does your Twitch **Client ID** if you have one, because changing it signs Twitch out. The message then says what stayed, for example `This PC keeps its own token and passwords.` The outputs in the file replace yours.

4. If your outputs had headers, the message tells you to fill in the header values. Open **Send results**, type the values again, and press **Save changes**.

   You should see **Settings saved**. Check **Trust this PC** on the **API access** tab as well. A file can set it, and you should know which way it is set.

Theme and sound files are not in the export. Copy them by hand into the `themes` and `sounds` folders inside the other PC's data folder.

## What was checked

Checked on 2026-12-20, against version 0.2.0.

* Run: a stopped copy of a scratch data folder, started again on a spare port, showed the same settings, API token, **OBS** password and earlier results. **Export** and **Import** ran in a Chromium browser driven by a script: the file had no token, signing secret or **OBS** password, and **Import** ended on **Unsaved changes**. Balls that were waiting when the server was stopped dropped again after a restart. All three were 1x before and after, so this shows little about other results.
* Run on 2026-12-28, in the same way: a file with another token, signing secret, *OBS* password, host, port and Twitch **Client ID** changed none of them, and a file with a setting the form cannot show changed nothing.
* Read but not run: copying in File Explorer, and the README's table of what the folder holds. A Twitch login moved to another PC was not tried, so **Twitch needs login** is what to look for, not something seen.
* Not run: the three `docker compose` backup commands, a real move between two PCs, and *Streamer.bot* with a moved token.
