# SPDX-License-Identifier: AGPL-3.0-or-later
"""Scripted headless Chromium check of the overlay's per-slot effects. Run it by hand:

    python tests/checkSlotEffects.py

It is not a pytest file (the name keeps pytest from collecting it). It needs Playwright with
Chromium installed in the Python that runs it. Playwright is not a project dependency.
It starts its own server on a scratch data folder and a free port and always stops it.

Checks: a ball landing in a slot with its own landing sound plays that file (animated, instant and
jackpot landings), and falls back to the global sound when the slot has none or its file cannot play;
a slot's confetti choice and number color show on landing; an edit saved while a ball falls applies
when it lands; a flood of instant jackpots stays inside the confetti cap and the jackpot gap.

Every drop lands in one slot (the others have weight 0), and the sound that played is told apart by
the length of the buffer it started, read from window.__audit.files. Screenshots for the end-of-phase
visual check go to the folder given with --shots (a new temporary folder by default); the script
does not judge them.
"""

import argparse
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
# Counts the shakes (a long keyframe list on #boardBlock; the entrance and exit use two keyframes).
shakeScript = """
window.__shakes = 0;
const animate = Element.prototype.animate;
Element.prototype.animate = function (keyframes, options) {
  if (this.id === 'boardBlock' && Array.isArray(keyframes) && keyframes.length > 2) window.__shakes += 1;
  return animate.call(this, keyframes, options);
};
"""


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


def landAnimated(page, port):
    """Send one sub with the board animating and wait until its ball has landed. Pieces from an earlier landing must be gone first."""
    waitFor(page, "state.confetti.length === 0 && state.floaters.length === 0")
    resetAudit(page)
    sendSub(port)
    landed = waitFor(page, "[...state.buckets.values()].some((t) => t > window.__since)")
    time.sleep(0.2)
    return landed


def confettiAfterLanding(page, port, slot, animation, board=None):
    configure(port, board=board, slot=slot, animation=animation)
    landed = landAnimated(page, port)
    return landed, page.evaluate("state.confetti.length")


def checkConfetti(page, port):
    landed, pieces = confettiAfterLanding(page, port, {"confetti": "on"}, {"confetti": False})
    report("slot confetti Always throws confetti with the global toggle off", landed and pieces > 0, f"landed={landed} pieces={pieces}")

    jackpot = {"jackpotAt": 2}
    cases = [
        ("slot confetti Never throws none on a jackpot with the global toggle on", {"value": 5, "confetti": "off"}, {}, jackpot, False),
        ("slot confetti Auto throws confetti on a jackpot", {"value": 5}, {}, jackpot, True),
        ("slot confetti Auto throws none on a normal landing", {}, {}, None, False),
        ("slot confetti Always throws none with Reduce motion on", {"confetti": "on"}, {"reduceMotion": True}, None, False),
    ]
    for name, slot, animation, board, expectConfetti in cases:
        landed, pieces = confettiAfterLanding(page, port, slot, animation, board)
        report(name, landed and (pieces > 0) == expectConfetti, f"landed={landed} pieces={pieces}")


def lastFloaterColor(page):
    waitFor(page, "state.floaters.length > 0")
    return page.evaluate("state.floaters[state.floaters.length - 1]?.color")


def checkFloaterColors(page, port):
    slotColor = normalSlots[0][weightedIndex]["color"]
    for floaterColor, expected, label in (("#00FF00", "#00FF00", "a valid color"), ("notacolor", slotColor, "a word the canvas refuses"), ("", slotColor, "an empty color")):
        configure(port, slot={"floaterColor": floaterColor})
        landAnimated(page, port)
        color = lastFloaterColor(page)
        report(f"the number takes {expected} for {label}", str(color).lower() == expected.lower(), f"floater color: {color}")


def checkEditWhileFalling(page, port):
    board = {"dropDurationMs": 3000}
    configure(port, board=board)
    waitFor(page, "state.floaters.length === 0")
    resetAudit(page)
    sendSub(port)
    time.sleep(0.5)
    configure(port, board=board, slot={"floaterColor": "#0000FF"})
    landed = waitFor(page, "[...state.buckets.values()].some((t) => t > window.__since)")
    color = lastFloaterColor(page)
    report("a color saved while a ball falls applies when it lands", landed and str(color).lower() == "#0000ff", f"landed={landed} floater color: {color}")
    settle(page)


def checkFlood(page, port):
    look = {"jackpotSound": "jackpot.wav"}
    configure(port, look, {"jackpotAt": 2, "maxQueuedBalls": 0}, {"value": 5, "confetti": "on"})
    waitReady(page, "jackpot.wav")
    waitFor(page, "state.confetti.length === 0")
    cap = page.evaluate("tuning.maxConfetti")
    resetAudit(page)
    page.evaluate("window.__shakes = 0")
    call(port, "POST", "/api/events", [{"type": "sub", "user": f"raider{i}"} for i in range(100)])
    peak = 0
    for _ in range(20):
        peak = max(peak, page.evaluate("state.confetti.length"))
        time.sleep(0.1)
    shakes, files = page.evaluate("window.__shakes"), len(audit(page)["files"])
    report("a flood of 100 jackpots keeps confetti under the cap", 0 < peak <= cap, f"peak {peak} of cap {cap}")
    report("a flood of 100 jackpots shakes the board a few times at most", 1 <= shakes <= 3, f"shakes: {shakes}")
    report("a flood of 100 jackpots starts a few sounds at most", 1 <= files <= 3, f"buffers started: {files}")


def takeShots(page, port, shots):
    """The floater over the slot in a pale and a dark number color, for the end-of-phase visual check."""
    for name, color in (("floaterPale", "#FFF4E0"), ("floaterDark", "#1E1433")):
        configure(port, slot={"floaterColor": color})
        landAnimated(page, port)
        lastFloaterColor(page)
        time.sleep(0.4)
        path = shots / f"{name}.png"
        page.screenshot(path=str(path))
        report(f"screenshot of the number in {color} saved", path.exists() and path.stat().st_size > 0, str(path))


def runChecks(port, soundsDir, shots):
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
        page.add_init_script(shakeScript)
        page.on("pageerror", lambda err: pageErrors.append(str(err)))
        page.goto(f"http://127.0.0.1:{port}/overlay?bg")
        waitFor(page, "state.config !== null")
        checkSlotSounds(page, port)
        checkJackpotSounds(page, port)
        checkConfetti(page, port)
        checkFloaterColors(page, port)
        checkEditWhileFalling(page, port)
        checkFlood(page, port)
        takeShots(page, port, shots)
        browser.close()
    report("no page errors", not pageErrors, "; ".join(pageErrors))


def main():
    parser = argparse.ArgumentParser(description="Headless Chromium check of the overlay's per-slot effects.")
    parser.add_argument("--shots", help="folder for the screenshots (default: a new temporary folder)")
    args = parser.parse_args()
    shots = Path(args.shots) if args.shots else Path(tempfile.mkdtemp(prefix="plinkathon-slotShots-"))
    shots.mkdir(parents=True, exist_ok=True)
    port = freePort()
    with tempfile.TemporaryDirectory() as folder:
        dataDir = Path(folder) / "data"
        soundsDir = dataDir / "sounds"
        soundsDir.mkdir(parents=True)
        with open(Path(folder) / "server.log", "wb") as logFile:
            process = startServer(dataDir, port, logFile)
            try:
                runChecks(port, soundsDir, shots)
            except Exception as err:  # a script that cannot finish must say so, not pass quietly
                report("script finished", False, f"{type(err).__name__}: {err}")
            finally:
                stopServer(process)
        time.sleep(0.3)
        report("server stopped", portIsClosed(port), f"port {port} still listening")
    print(f"screenshots for the visual check: {shots}")
    finish()


if __name__ == "__main__":
    sys.exit(main())
