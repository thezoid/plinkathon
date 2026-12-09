# SPDX-License-Identifier: AGPL-3.0-or-later
"""Scripted headless Chromium check of the overlay's sound files. Run it by hand:

    python tests/checkSounds.py

It is not a pytest file (the name keeps pytest from collecting it). It needs Playwright with
Chromium installed in the Python that runs it. Playwright is not a project dependency.
It starts its own server on a scratch data folder and a free port and always stops it.

Checks: a WAV chosen as the landing sound plays in the overlay when a ball lands.
"""

import sys
import tempfile
import time
from pathlib import Path

from checkHarness import auditScript, call, finish, freePort, launchBrowser, portIsClosed, report, startServer, stopServer, writeWav

waitMs = 15000


def audit(page):
    return page.evaluate("window.__audit")


def waitReady(page, name):
    page.wait_for_function("(name) => soundFiles.isReady(name)", arg=name, timeout=waitMs)


def landingFilePlays(page, port):
    call(port, "POST", "/api/events", {"type": "sub", "user": "tracer"})
    try:
        page.wait_for_function("window.__audit.files.length > 0", timeout=waitMs)
    except Exception:
        pass
    files = audit(page)["files"]
    report("landing file plays when a ball lands", any(abs(seconds - 0.3) < 0.05 for seconds in files), f"buffers started: {files}")


def runChecks(port, soundsDir):
    from playwright.sync_api import sync_playwright

    writeWav(soundsDir / "land.wav", 0.3)
    call(port, "PUT", "/api/settings", {"overlay": {"landSound": "land.wav"}, "board": {"dropDurationMs": 800, "jackpotAt": 0}})
    call(port, "POST", "/api/widget/peek?seconds=600")
    pageErrors = []
    with sync_playwright() as playwright:
        browser = launchBrowser(playwright)
        page = browser.new_page()
        page.add_init_script(auditScript)
        page.on("pageerror", lambda err: pageErrors.append(str(err)))
        page.goto(f"http://127.0.0.1:{port}/overlay?bg")
        waitReady(page, "land.wav")
        landingFilePlays(page, port)
        browser.close()
    report("no page errors", not pageErrors, "; ".join(pageErrors))


def main():
    port = freePort()
    with tempfile.TemporaryDirectory() as folder:
        dataDir = Path(folder) / "data"
        soundsDir = dataDir / "sounds"
        soundsDir.mkdir(parents=True)
        with open(Path(folder) / "server.log", "wb") as logFile:
            process = startServer(dataDir, port, logFile)
            try:
                runChecks(port, soundsDir)
            except Exception as err:  # a script that cannot finish must say so, not pass quietly
                report("script finished", False, f"{type(err).__name__}: {err}")
            finally:
                stopServer(process)
        time.sleep(0.3)
        report("server stopped", portIsClosed(port), f"port {port} still listening")
    finish()


if __name__ == "__main__":
    sys.exit(main())
