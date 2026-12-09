# SPDX-License-Identifier: AGPL-3.0-or-later
"""Scripted headless Chromium check of the overlay's per-slot effects. Run it by hand:

    python tests/checkSlotEffects.py

It is not a pytest file (the name keeps pytest from collecting it). It needs Playwright with
Chromium installed in the Python that runs it. Playwright is not a project dependency.
It starts its own server on a scratch data folder and a free port and always stops it.

Checks: a ball landing in a slot with its own landing sound plays that file (animated, instant and
jackpot landings), and falls back to the global sound when the slot has none or its file cannot play.

Every drop lands in one slot (the others have weight 0), and the sound that played is told apart by
the length of the buffer it started, read from window.__audit.files.
"""

import sys
import tempfile
import time
from pathlib import Path

from checkHarness import auditScript, call, finish, freePort, launchBrowser, portIsClosed, report, startServer, stopServer, writeWav
from checkSounds import audit, hasDuration, resetAudit, waitFor, waitForFiles

weightedIndex = 3
quietLook = {
    "soundEnabled": True, "soundVolume": 40, "tickSound": "", "tickVolume": 100,
    "landSound": "", "landVolume": 100, "jackpotSound": "", "jackpotVolume": 100,
}
counter = {"events": 0}
normalSlots = []  # the slots the server started with


def weightedSlots(effects):
    """Every other slot has weight 0, so every drop lands in the one slot that carries these effects."""
    cleared = {"landSound": "", "confetti": "auto", "floaterColor": ""}
    slots = [{**slot, **cleared, "weight": 0} for slot in normalSlots[0]]
    slots[weightedIndex] = {**slots[weightedIndex], "weight": 1, **effects}
    return slots


def configure(port, look=None, board=None, slot=None, animation=None):
    """Save the settings; anything not given goes back to quiet defaults, the weighted slot to no effects."""
    boardPatch = {"dropDurationMs": 800, "jackpotAt": 0, "maxQueuedBalls": 100, "slots": weightedSlots(slot or {}), **(board or {})}
    animationPatch = {"confetti": True, "confettiAmount": 110, "reduceMotion": False, "jackpotFlash": True, "jackpotShake": True, **(animation or {})}
    call(port, "PUT", "/api/settings", {"overlay": {**quietLook, **(look or {})}, "board": boardPatch, "animation": animationPatch})
    time.sleep(0.3)


def sendSub(port):
    counter["events"] += 1
    call(port, "POST", "/api/events", {"type": "sub", "user": f"viewer{counter['events']}"})


def settle(page):
    """Wait for every ball to finish, then for more than the longest minimum gap."""
    waitFor(page, "state.balls.length === 0")
    time.sleep(0.5)


def waitReady(page, *names):
    for name in names:
        waitFor(page, "(n) => soundFiles.isReady(n)", name)


def landAndRead(page, port):
    """Send one sub, wait for a file to start (or give up), and return the buffer lengths started."""
    resetAudit(page)
    sendSub(port)
    waitForFiles(page)
    time.sleep(0.3)
    settle(page)
    return audit(page)["files"]


def checkSlotSounds(page, port):
    slotLook = {"landSound": "global.wav", "jackpotSound": "jackpot.wav"}
    configure(port, slotLook, slot={"landSound": "slot.wav"})
    waitReady(page, "slot.wav", "global.wav", "jackpot.wav")
    files = landAndRead(page, port)
    report("a slot's own landing sound plays on an animated landing", hasDuration(files, 0.3) and not hasDuration(files, 0.5), f"buffers started: {files}")

    configure(port, slotLook, {"maxQueuedBalls": 0}, {"landSound": "slot.wav"})
    waitReady(page, "slot.wav")
    files = landAndRead(page, port)
    report("a slot's own landing sound plays on an instant result", hasDuration(files, 0.3) and not hasDuration(files, 0.5), f"buffers started: {files}")

    configure(port, slotLook)
    waitReady(page, "global.wav")
    files = landAndRead(page, port)
    report("a slot with no landing sound plays the global one", hasDuration(files, 0.5) and not hasDuration(files, 0.3), f"buffers started: {files}")


def checkJackpotSounds(page, port):
    look = {"landSound": "global.wav", "jackpotSound": "jackpot.wav"}
    board = {"jackpotAt": 2, "maxQueuedBalls": 0}
    configure(port, look, board, {"value": 5, "landSound": "slot.wav"})
    waitReady(page, "slot.wav", "jackpot.wav")
    files = landAndRead(page, port)
    report("a slot's own sound wins over the jackpot sound on that slot", hasDuration(files, 0.3) and not hasDuration(files, 0.7), f"buffers started: {files}")

    configure(port, look, board, {"value": 5})
    files = landAndRead(page, port)
    report("a jackpot in a slot with no sound plays the jackpot sound", hasDuration(files, 0.7) and not hasDuration(files, 0.3), f"buffers started: {files}")

    configure(port, look, board, {"value": 5, "landSound": "missing.wav"})
    waitFor(page, "soundFiles.entries.get('missing.wav')?.status === 'failed'")
    files = landAndRead(page, port)
    report("a slot file that cannot play falls back to the jackpot sound", hasDuration(files, 0.7), f"buffers started: {files}")


def runChecks(port, soundsDir):
    from playwright.sync_api import sync_playwright

    for name, seconds in (("slot.wav", 0.3), ("global.wav", 0.5), ("jackpot.wav", 0.7)):
        writeWav(soundsDir / name, seconds)
    normalSlots.append(call(port, "GET", "/api/settings")["board"]["slots"])
    configure(port)
    call(port, "POST", "/api/widget/peek?seconds=600")
    pageErrors = []
    with sync_playwright() as playwright:
        browser = launchBrowser(playwright)
        page = browser.new_page()
        page.add_init_script(auditScript)
        page.on("pageerror", lambda err: pageErrors.append(str(err)))
        page.goto(f"http://127.0.0.1:{port}/overlay?bg")
        waitFor(page, "state.config !== null")
        checkSlotSounds(page, port)
        checkJackpotSounds(page, port)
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
