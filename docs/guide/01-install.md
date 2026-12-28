# Install Plinkathon

This page gets Plinkathon running on your PC. On Windows it needs no typing.

## What you need

* A Windows PC for the main route below. macOS, Linux and Docker are covered under "Other ways".
* About fifteen minutes, most of it Python downloading and Plinkathon setting itself up the first time.
* A ZIP of the Plinkathon source files, which you get from the project page on GitHub.

## Windows, today

<!-- release: when the first Windows zip is published, move the section "Windows, without Python (the zip)" to the top and shorten this paragraph. It is true before and after that day. -->
Look at `https://github.com/thezoid/plinkathon/releases` first. If it lists a file that ends in `windows.zip`, use [Windows, without Python (the zip)](#windows-without-python-the-zip) below. If not, Plinkathon starts from its source files with Python, and you never type a command: you install Python, download the ZIP, and double-click `run.bat`.

1. Install Python 3.10 or newer from `python.org/downloads`. On the Windows page, *python.org* offers the *Python install manager* first and the *Windows installer (64-bit)* second. Either works. The installer has an option to add Python to your PATH, which lets Plinkathon find it, so tick it. The install manager adds the `py` command, which `run.bat` looks for first.

   You should see the installer say it finished without an error. If you are not sure, go on: step 4 tells you when Python is missing.

2. Open the Plinkathon page on GitHub, at `https://github.com/thezoid/plinkathon`. Press *Code*, then *Download ZIP*.

   You should see a ZIP file with Plinkathon in its name arrive in your downloads folder.

3. Extract the ZIP to a folder you will keep. Do not double-click `run.bat` inside the ZIP window, and do not use your downloads folder if you clear it out now and then. *File Explorer* can extract it from the right-click menu.

   You should see a folder that holds `run.bat`, `run.ps1`, `README.md` and a folder called `plinkathon`. If you see only one folder, open it. *Windows* may hide the ends of file names, so two files are both called `run`: the right one is listed as *Windows Batch File* in the *Type* column.

4. Double-click `run.bat`. Windows may ask before it runs a file that came from the internet. Go on only if the ZIP came from the project page, and do not turn off any Windows protection to get past a warning.

   You should see a black window that says `Setting up Plinkathon for the first time...`. After about half a minute it prints the dashboard line and the data folder line, then a line saying it is ready, and your browser opens the dashboard. The next page, "First run", explains those lines.

5. Keep the black window open while you stream. Closing it stops Plinkathon.

   You should see the window stay open and quiet. Next time, double-click `run.bat` again: it skips the first-time setup and starts.

If something goes wrong:

| You see | What it means | What to do |
| :-- | :-- | :-- |
| The window says `Python 3.10 or newer is required` and waits for a key | `run.bat` found no usable Python | Install Python from `python.org/downloads`, then double-click `run.bat` again |
| `Another window is setting up Plinkathon already` | `run.bat` was started twice | Wait for the first window, or close it and double-click `run.bat` again |
| `Plinkathon can't run from a network folder` | The Plinkathon folder is on another PC or a NAS | Copy the folder to this PC and start it there |
| `Files of Plinkathon are missing next to run.bat` | `run.bat` was opened inside the ZIP window, where Windows unpacks only that one file | Extract the whole ZIP, then double-click `run.bat` in the new folder |
| Windows opens the Microsoft Store, or says Python was not found | Windows has a placeholder named Python that is not Python | Install Python from `python.org/downloads` instead |

Python versions: `run.bat` and `run.ps1` were run with Python 3.14.4 on 2026-12-20, and Plinkathon's tests have run on Python 3.13. Python 3.15 was not run, and 3.10 to 3.12 were not run through `run.bat`.

## Windows, without Python (the zip)

Use this when a Windows zip exists, or if you build one yourself with `packaging\build.ps1` (the [README quick start](../../README.md#quick-start) says what that needs). It holds `plinkathon.exe`, which carries its own Python.

1. Unzip it anywhere.

   You should see `plinkathon.exe` and a text file called `START-HERE.txt` in the folder, with the license files.

2. Double-click `plinkathon.exe`. If Windows shows *Windows protected your PC*, choose *More info*, then *Run anyway*, but only for a zip you downloaded from the project page. The README shows [how to check the zip](../../README.md#check-the-windows-download) first.

   You should see a window open with the dashboard line and the data folder line, and your browser open the dashboard.

3. Keep the window open while you stream. If it looks stuck after you clicked inside it, press Enter.

   You should see the window stay open, and the dashboard keep working.

*Smart App Control*, a setting on some new Windows PCs, can block an unsigned program outright, with no way past. The Python route above may work on such a PC, but *Microsoft* says it can block a downloaded `run.bat` as well, and neither was tried there. Never turn a protection off to run Plinkathon.

## Other ways

* macOS and Linux: open a terminal in the project folder and run `./run.sh`. It needs `python3` and sets itself up the same way `run.bat` does. You should see a line that starts with `[plinkathon] dashboard:`, and the dashboard open in your browser.
* With pip: in the project folder run `pip install .`, then `plinkathon`. Always start it from the same folder, because Plinkathon puts its `data` folder in whichever folder it starts from. You should see the same `[plinkathon] dashboard:` line and the dashboard open.
* With Docker, below.

## Docker

Docker starts Plinkathon in a container. Because requests reach the container from Docker's own network and not from this PC, the dashboard asks for the API token the first time. **Trust this PC** does not apply there. The overlay needs no token, so OBS works without one.

1. In the project folder, run `docker compose up -d`.

   You should see Docker build the image and start a container named `plinkathon`. The first build takes a few minutes.

2. Open `http://127.0.0.1:8777/dashboard` in your browser yourself, because Docker starts no browser.

   You should see a box titled **Paste your API token** over the dashboard.

3. Print only the token. Do this when you are not streaming, and keep the output off screen. Run:

   ```
   docker compose exec plinkathon python -c "import json; print(json.load(open('/data/settings.json'))['access']['apiToken'])"
   ```

   You should see one line of 32 characters: letters, digits, and sometimes `-` or `_`. That is your token, so copy the whole line. This prints the token and nothing else, because the whole settings file can hold other passwords.

4. Paste the token into the box and press **Use token**.

   You should see the box close and the dashboard load its settings.

## What was checked

Checked on 2026-12-20.

* Run: `run.bat` and `run.ps1`, each from a fresh copy of the project, in Windows PowerShell 5.1 with Python 3.14.4. Both started and served the dashboard in about 28 seconds. The token command's Python part also ran, against a scratch settings file, and printed one 32 character line. The Windows zip passed its smoke test earlier, as recorded in `docs/handoff.md`. On 2026-12-28 `run.sh` set itself up in a Linux container with Python 3.13, with a stand-in for Plinkathon.
* Read but not run: the pages for the *Python install manager* and the *Windows installer (64-bit)*, *GitHub*'s steps for *Code* and *Download ZIP*, and Microsoft's pages on SmartScreen and Smart App Control.
* Not run: `docker compose up` (the image itself was started in WSL on 2026-12-08), extracting a ZIP in *File Explorer*, the *More info* and *Run anyway* buttons (their names come from the project's own `START-HERE.txt` and user reports), `run.sh` with the real Plinkathon or on a Mac, `pip install .`, the project page address, and the token box appearing in Docker.
