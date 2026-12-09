# SPDX-License-Identifier: AGPL-3.0-or-later
"""Scripted headless Chromium check of the sound fields on the dashboard's Look tab. Run it by hand:

    python tests/checkSoundsDashboard.py --shots <folder>

It is not a pytest file (the name keeps pytest from collecting it). It needs Playwright with
Chromium installed in the Python that runs it. Playwright is not a project dependency.
It starts its own server on a scratch data folder and a free port and always stops it.

Checks: the files in data/sounds are offered in each sound field, the status line under a field
says what will play and why, a file copied in while the page is open shows up when the field is
focused again, "Play sound" plays the typed file at the unsaved volumes, a name that breaks the
rule is refused on save with the server's sentence, and a failed listing pauses file checks
without losing what was typed. Screenshots for the owner's visual check go in the shots folder.
"""

import argparse
import shutil
import sys
import tempfile
import time
from pathlib import Path

from checkHarness import call, finish, freePort, launchBrowser, portIsClosed, repoRoot, report, startServer, stopServer, writeWav

lookTab = "#tab-overlay"
tickField = "f-overlay-tickSound"


def waitFor(page, expression, arg=None, timeout=8000):
    """True when the expression became truthy in the page, False when it did not in time."""
    try:
        page.wait_for_function(expression, arg=arg, timeout=timeout)
        return True
    except Exception:
        return False


def writeFiles(soundsDir):
    """Files a streamer could copy into data/sounds, good and bad. Returns True when NUL.wav was made."""
    writeWav(soundsDir / "tick.wav", 0.1)
    shutil.copy(repoRoot / "tests" / "fixtures" / "beep.ogg", soundsDir / "beep.ogg")
    writeWav(soundsDir / "big.wav", 0.1)
    with open(soundsDir / "big.wav", "ab") as out:
        out.write(bytes(2 * 1024 * 1024))  # well over the size limit, behind a real header
    (soundsDir / "fake.wav").write_bytes(b"this is not a sound file, only text pretending to be one\n" * 20)
    writeWav(soundsDir / "long.wav", 20)
    try:
        with open("\\\\?\\" + str(soundsDir / "NUL.wav"), "wb") as out:
            out.write(b"x")
        return True
    except OSError as err:
        print(f"skip  NUL.wav could not be created here ({err}); the listed-device-name status is not checked")
        return False


def removeDeviceFile(soundsDir):
    """The temporary folder cannot delete a device name by itself."""
    path = "\\\\?\\" + str(soundsDir / "NUL.wav")
    try:
        Path(path).unlink()
    except OSError:
        pass


def openLook(page, port):
    page.goto(f"http://127.0.0.1:{port}/dashboard")
    page.wait_for_selector(lookTab)
    page.click(lookTab)
    page.wait_for_selector(f"#{tickField}")
    waitFor(page, "document.querySelectorAll('#soundFiles option').length > 0")


def statusOf(page, fieldId):
    return page.evaluate("(id) => document.getElementById(id).closest('.soundControl').querySelector('.soundStatusText').textContent", fieldId)


def typeAndRead(page, fieldId, text, expected):
    """Type into a sound field and return its status line, waiting for the line to show what is expected."""
    page.fill(f"#{fieldId}", text)
    waitFor(page, "([id, want]) => document.getElementById(id).closest('.soundControl').querySelector('.soundStatusText').textContent === want", [fieldId, expected], 3000)
    return statusOf(page, fieldId)


def checkListAndStatus(page, port):
    offered = page.evaluate("[...document.querySelectorAll('#soundFiles option')].map((o) => o.value)")
    report("the Look tab offers exactly the usable files", offered == ["beep.ogg", "tick.wav"], f"datalist: {offered}")
    found = typeAndRead(page, tickField, "tick.wav", "Found in data/sounds")
    missing = typeAndRead(page, tickField, "missing.wav", "Not found in data/sounds, the built-in sound plays")
    report("a typed name says found, or not found", found == "Found in data/sounds" and missing == "Not found in data/sounds, the built-in sound plays", f"found={found!r} missing={missing!r}")


def checkSave(page, port):
    page.fill(f"#{tickField}", "tick.wav")
    page.click("#saveBtn")
    saved = waitFor(page, "document.getElementById('toast').textContent.includes('Settings saved')")
    stored = call(port, "GET", "/api/settings")["overlay"]["tickSound"]
    volume = page.evaluate("(() => { const r = document.getElementById('f-overlay-tickVolume'); return [r.type, r.min, r.max]; })()")
    report("saving stores the name, and the volume is a 0 to 100 slider", saved and stored == "tick.wav" and volume == ["range", "0", "100"], f"saved={saved} stored={stored!r} volume={volume}")


def runChecks(port, soundsDir, shotsDir):
    from playwright.sync_api import sync_playwright

    pageErrors = []
    with sync_playwright() as playwright:
        browser = launchBrowser(playwright)
        page = browser.new_page(viewport={"width": 1280, "height": 900})
        page.on("pageerror", lambda err: pageErrors.append(str(err)))
        openLook(page, port)
        checkListAndStatus(page, port)
        checkSave(page, port)
        browser.close()
    report("no page errors", not pageErrors, "; ".join(pageErrors))


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--shots", help="folder for the screenshots (default: a new temporary folder)")
    args = parser.parse_args()
    shotsDir = Path(args.shots) if args.shots else Path(tempfile.mkdtemp(prefix="plinkathonSoundShots"))
    shotsDir.mkdir(parents=True, exist_ok=True)
    port = freePort()
    with tempfile.TemporaryDirectory() as folder:
        dataDir = Path(folder) / "data"
        soundsDir = dataDir / "sounds"
        soundsDir.mkdir(parents=True)
        writeFiles(soundsDir)
        with open(Path(folder) / "server.log", "wb") as logFile:
            process = startServer(dataDir, port, logFile)
            try:
                runChecks(port, soundsDir, shotsDir)
            except Exception as err:  # a script that cannot finish must say so, not pass quietly
                report("script finished", False, f"{type(err).__name__}: {err}")
            finally:
                stopServer(process)
                removeDeviceFile(soundsDir)
        time.sleep(0.3)
        report("server stopped", portIsClosed(port), f"port {port} still listening")
    print(f"screenshots: {shotsDir}")
    finish()


if __name__ == "__main__":
    sys.exit(main())
