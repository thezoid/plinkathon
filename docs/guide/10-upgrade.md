# Upgrade Plinkathon

This page moves you to a newer version of Plinkathon and keeps your settings, queue and results. The one rule: read the `data folder:` line in the window before you upgrade and again after, because that folder is where your setup lives. It should name the same folder, with one exception: if your `data` folder sits inside the Plinkathon folder and you move to a new folder, the line names the `data` folder in the new one, so copy your old `data` there before the first start.

## What you need

* The new version, from the project page you installed from ([Install Plinkathon](01-install.md)).
* Ten minutes, and a moment when you are not streaming.
* Optional but wise: a copy of your data folder ([Back up, and move to another PC](09-backup-and-move.md)).

Pick the section that matches how you start Plinkathon today.

## Source folder with run.bat (a downloaded ZIP)

The data folder here is the `data` folder inside the Plinkathon folder, so a new folder starts empty. You bring your `data` folder along.

1. Look at the window of the running copy and note the `data folder:` line. Then close the window.

   You should see a folder path on that line, ending in `data`, and the window gone.

2. Download the new ZIP and extract it into a new folder, not over the old one.

   You should see the new folder with `run.bat` in it, and no `data` folder yet.

3. Copy the `data` folder from the old Plinkathon folder into the new one, next to `run.bat`.

   You should see `data` beside `run.bat` in the new folder, with `settings.json` in it.

4. Double-click `run.bat` in the new folder. The first start sets up the private Python environment again, which takes about half a minute.

   You should see the dashboard line and the `data folder:` line in the window, and that second line names the `data` folder inside the new Plinkathon folder. Open the dashboard: your settings, slots and earlier results are all there.

If you skip step 3, the first start works but shows a fresh board with default settings and a new API token. Close it, copy `data` in, and start again.

With git instead of a ZIP, run `git pull` in the same folder. The data stays where it is, so there is nothing to copy.

## Windows zip with plinkathon.exe

The exe keeps your settings in your Windows profile by default, outside the unzipped folder, so a new version finds them again.

1. Look at the window of the running copy and note the `data folder:` line. Then close the window.

   You should see a line ending in `(from your Windows profile)` and a folder named `Plinkathon` inside your Windows profile, which is `%LOCALAPPDATA%\Plinkathon` written out in full. If it says `(from next to the exe)`, you keep a `data` folder beside the exe. If it says `(from PLINKATHON_DATA)`, you chose the folder yourself and nothing here changes it.

2. Extract the new zip into a new folder, anywhere you like. If your line said `(from next to the exe)`, copy the old `data` folder next to the new `plinkathon.exe` first.

   You should see `plinkathon.exe` in the new folder, and `data` beside it if you keep one there.

3. Double-click `plinkathon.exe` in the new folder.

   You should see the same `data folder:` line as in step 1, or the `data` folder beside the new exe if you keep one there, and your settings in the dashboard.

## pip

The data folder is a `data` folder in whichever folder you start Plinkathon from.

1. Close the running copy. In a terminal, go to the new source folder and run `pip install .`.

   You should see pip finish without an error.

2. Go to the same folder you always start Plinkathon from, and run `plinkathon`.

   You should see the same `data folder:` line as before. A different folder means a different place you started it from.

## Docker

Docker Compose names a project after the folder it runs from, and your data volume belongs to that project. Keep running compose from a folder with the same name, or the new copy may start with an empty volume. If the new folder has another name, run `docker compose down` in the old folder, rename the old folder, and give the new folder the old one's name before you start it. The volume with your data stays, and the container name `plinkathon` is free again.

1. In the source folder, which you have updated, run `docker compose build`, then `docker compose up -d`.

   You should see Docker rebuild the image and start the container again.

2. Run `docker compose logs plinkathon` to read the window's text.

   You should see the `data folder:` line name `/data`, and your settings in the dashboard.

## The board in OBS

You do not have to touch the browser source. When the new version starts, the board in *OBS* connects again, sees that the version changed and loads itself once.

There is one exception: the first upgrade from version 0.2.0 or older, because that version's board does not know how. After that upgrade, open the source's settings in *OBS* and press *Refresh cache of current page* once. You should see the board work as before after the next **Sub** under **Try it**.

A dashboard that was open during the upgrade does not load itself, so nothing you typed is lost. Reload that page yourself.

## What happens to your data

* Balls that were waiting when you closed the old copy drop again in the new one, with the same results they had before.
* New settings that did not exist in your old version take their defaults. A file name, slot number color, keyframe text or Twitch **Client ID** the new version does not accept is cleared, and the window prints a line with `settings.json:` and `was cleared` in it, naming the setting.
* If another program has `settings.json` open, Plinkathon does not start, prints a line with `settings.json could not be opened` in it, and leaves the file as it is. Start it again when the file is free.
* If `settings.json` is damaged, or any other value in it is not accepted, Plinkathon moves the file to `settings.broken.json` in the same folder, prints a line with `settings.json was invalid` in it, and starts with defaults and a new API token. The old file is still there to look at, or to copy back after a fix. Keep a second copy of it before you try a fix, because the next file that is not accepted replaces `settings.broken.json`.

## What was checked

Checked on 2026-12-20, against version 0.2.0. The part about *OBS* was checked on 2026-12-28.

* Run in real *OBS* 30.2.3 and 33.0.3 by a script: a copy with the made-up version 0.0.1 was replaced by one with 0.0.2 on the same port, and the open board loaded the new one by itself.
* Run: two scratch data folders and two spare ports. A new, empty folder started with a default base time and a new API token. The same folder with the old one copied in before the first start kept the base time and the API token. A `settings.json` that was not valid JSON was moved to `settings.broken.json` and Plinkathon started with defaults. Three balls waiting at a stop dropped again after a restart. All three were 1x before and after, so this shows little about other results. The run scripts were started from a fresh copy and their data folder read by `packaging/checkRunScripts.ps1` earlier today, and the exe by its smoke test, `packaging/smokeTest.ps1`, in the phase that built it.
* Read but not run: the exception for 0.2.0 and older (from the code), the folder rules for the exe and for pip (from `plinkathon/paths.py` and the README), what pip prints, and the Docker steps (from `docker-compose.yml`). That Compose ties the volume to the folder name was read in the Compose documentation, and the volume name was not looked at on a running install.
* Not run: a real upgrade from one published version to the next, since there is no earlier release. The `git pull` route was not run.
