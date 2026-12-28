# SPDX-License-Identifier: AGPL-3.0-or-later
"""Scripted headless Chromium check of the overlay's sound files. Run it by hand:

    python tests/checkSounds.py

It is not a pytest file (the name keeps pytest from collecting it). It needs Playwright with
Chromium installed in the Python that runs it. Playwright is not a project dependency.
It starts its own server on a scratch data folder and a free port and always stops it.

Checks: a chosen WAV plays for a tick, a landing and a jackpot; each sound's volume reaches what
plays; a volume of 0 is silent and balls still land; a missing, refused, undecodable, empty or too
long file plays the built-in sound with one console warning and nothing on screen; a flood of
instant results starts only a few sounds; a replaced file is picked up after a save with no reload;
the page only talks to its own origin; the audio device is opened before the first ball, sleeps while
nothing plays and is never opened when the page is muted; in a browser that blocks audio until a click
nothing piles up, and the sounds come back after the click.

Every event waits for the one before it to land, so each sound is separated by more than the
minimum gap for its kind (tick 28 ms, landing 70 ms, jackpot 400 ms).
"""

import os
import struct
import sys
import tempfile
import time
from pathlib import Path

from checkHarness import auditScript, call, finish, freePort, launchBrowser, portIsClosed, report, startServer, stopServer, writeWav

waitMs = 15000
quietLook = {
    "soundEnabled": True, "soundVolume": 40, "tickSound": "", "tickVolume": 100,
    "landSound": "", "landVolume": 100, "jackpotSound": "", "jackpotVolume": 100,
}
counter = {"events": 0}
normalSlots = []  # the slots the server started with, put back by configure


def waitFor(page, expression, arg=None, timeout=waitMs):
    """True when the expression became truthy in the page, False when it did not in time."""
    try:
        page.wait_for_function(expression, arg=arg, timeout=timeout)
        return True
    except Exception:
        return False


def audit(page):
    return page.evaluate("window.__audit")


def resetAudit(page):
    page.evaluate("Object.assign(window.__audit, { files: [], synth: 0, levels: [] }); window.__since = performance.now()")


def settle(page):
    """Wait for every ball to finish, then for more than the longest minimum gap."""
    waitFor(page, "state.balls.length === 0")
    time.sleep(0.5)


def configure(port, look=None, board=None, slots=None):
    """Save the sound settings (anything not given goes back to quiet defaults) and the board slots."""
    boardPatch = {"dropDurationMs": 800, "jackpotAt": 0, "maxQueuedBalls": 100, "slots": slots or normalSlots[0], **(board or {})}
    call(port, "PUT", "/api/settings", {"overlay": {**quietLook, **(look or {})}, "board": boardPatch})
    time.sleep(0.3)


def sendSub(port):
    counter["events"] += 1
    user = f"viewer{counter['events']}"
    call(port, "POST", "/api/events", {"type": "sub", "user": user})
    return user


def waitForFiles(page, count=1):
    waitFor(page, "(n) => window.__audit.files.length >= n", count)


def hasDuration(files, seconds):
    return any(abs(length - seconds) < 0.05 for length in files)


def jackpotSlots():
    """Every drop lands in one multiply-by-5 slot, so every drop is a jackpot at jackpotAt 2."""
    slots = normalSlots[0]
    first = {**slots[0], "mode": "multiply", "value": 5, "weight": 1}
    return [first] + [{**slot, "weight": 0} for slot in slots[1:]]


def checkDevice(page, port, muted):
    """Opening the device stops the whole page for a moment, so it must not wait for a ball, and an open one costs CPU.

    The ball falls at the default speed. Waking takes up to 150 ms, and at the fastest speed the first peg comes after
    about 80 ms: the first tick is then late by the difference, which nobody hears."""
    configure(port, board={"dropDurationMs": 3500})
    report("the audio device is there before the first ball, asleep", waitFor(page, "soundFiles.ctx && soundFiles.ctx.state === 'suspended'"), f"{page.evaluate('soundFiles.ctx && soundFiles.ctx.state')}")
    page.evaluate("() => { soundFiles.restAfterMs = 1500; window.__states = []; soundFiles.ctx.onstatechange = () => __states.push([soundFiles.ctx.state, window.__audit.synth]); }")
    sendSub(port)
    waitFor(page, "window.__states.length > 0")
    first = page.evaluate("window.__states[0]")
    report("a ball wakes it before the first peg is hit", first == ["running", 0], f"{page.evaluate('window.__states')}")
    waitFor(page, "window.__audit.synth > 4")
    settle(page)
    report("it sleeps again after the last sound", waitFor(page, "soundFiles.ctx.state === 'suspended'"), page.evaluate("soundFiles.ctx.state"))
    page.evaluate("soundFiles.restAfterMs = 20000")
    report("a muted page never opens it", muted.evaluate("Boolean(state.config) && soundFiles.ctx === null"))


def checkLandingAndTick(page, port):
    configure(port, {"landSound": "land.wav"})
    resetAudit(page)
    sendSub(port)
    waitForFiles(page)
    report("landing file plays when a ball lands", hasDuration(audit(page)["files"], 0.3), f"buffers started: {audit(page)['files']}")
    settle(page)
    configure(port, {"tickSound": "tick.wav"})
    waitFor(page, "soundFiles.isReady('tick.wav')")
    resetAudit(page)
    sendSub(port)
    waitForFiles(page)
    report("tick file plays during an animated drop", hasDuration(audit(page)["files"], 0.05), f"buffers started: {audit(page)['files']}")
    settle(page)


def checkJackpot(page, port):
    configure(port, {"landSound": "land.wav", "jackpotSound": "jackpot.wav"}, {"jackpotAt": 2}, jackpotSlots())
    waitFor(page, "soundFiles.isReady('jackpot.wav')")
    resetAudit(page)
    sendSub(port)
    waitForFiles(page)
    time.sleep(1)
    files = audit(page)["files"]
    report("jackpot file plays and the landing file does not", hasDuration(files, 0.7) and not hasDuration(files, 0.3), f"buffers started: {files}")
    settle(page)


def checkVolumes(page, port):
    for landVolume, expected in ((100, 0.4), (50, 0.2)):
        configure(port, {"landSound": "land.wav", "landVolume": landVolume})
        waitFor(page, "(v) => state.config.overlay.landVolume === v", landVolume)
        resetAudit(page)
        sendSub(port)
        waitForFiles(page)
        levels = audit(page)["levels"]
        report(f"soundVolume 40 and landVolume {landVolume} play the file at {expected}", bool(levels) and abs(levels[-1] - expected) < 0.001, f"levels: {levels}")
        settle(page)


def checkZeroVolumes(page, port):
    zero = {"tickSound": "tick.wav", "tickVolume": 0, "landSound": "land.wav", "landVolume": 0, "jackpotSound": "jackpot.wav", "jackpotVolume": 0}
    cases = [("a normal drop", {}, None), ("a jackpot", {"jackpotAt": 2}, jackpotSlots())]
    for label, board, caseSlots in cases:
        configure(port, zero, board, caseSlots)
        waitFor(page, "state.config.overlay.jackpotVolume === 0")
        resetAudit(page)
        user = sendSub(port)
        fed = waitFor(page, "(u) => state.feed[0] && state.feed[0].user === u", user)
        landed = waitFor(page, "() => [...state.buckets.values()].some((t) => t > window.__since)")
        time.sleep(0.5)
        counts = audit(page)
        silent = not counts["files"] and counts["synth"] == 0
        report(f"volumes at 0: {label} lands and nothing plays", fed and landed and silent, f"fed={fed} landed={landed} audit={counts}")
        settle(page)


def writeCases(soundsDir):
    """Files a streamer could drop into data/sounds that the overlay must survive."""
    def header(formatTag, blockAlign, bits, dataSize, extra=b"", byteRate=4055, fill=0):
        fmt = struct.pack("<HHIIHH", formatTag, 1, 8000, byteRate, blockAlign, bits) + extra
        body = b"WAVE" + b"fmt " + struct.pack("<I", len(fmt)) + fmt + b"data" + struct.pack("<I", dataSize) + bytes(fill)
        return b"RIFF" + struct.pack("<I", len(body)) + body

    writeWav(soundsDir / "long.wav", 20)
    small = header(1, 2, 16, 1000, byteRate=16000)
    (soundsDir / "big.wav").write_bytes(small + bytes(2 * 1024 * 1024 + 1 - len(small)))
    (soundsDir / "fake.wav").write_bytes(b"this is not a sound file, only text pretending to be one\n" * 20)
    (soundsDir / "adpcm.wav").write_bytes(header(17, 256, 4, 512, extra=struct.pack("<HH", 2, 505), fill=512))
    (soundsDir / "empty.wav").write_bytes(header(1, 2, 16, 0, byteRate=16000))
    # The header claims 320000 bytes a second, so the server reads 1 s; the decoder finds 20 s.
    (soundsDir / "liar.wav").write_bytes(header(1, 2, 16, 320000, byteRate=320000, fill=320000))
    return ["missing.wav", "big.wav", "fake.wav", "long.wav", "adpcm.wav", "empty.wav", "liar.wav"]


def checkBadFiles(page, port, soundsDir, warnings):
    names = writeCases(soundsDir)
    configure(port, board={"maxQueuedBalls": 0})
    for name in names:
        configure(port, {"landSound": name}, {"maxQueuedBalls": 0})
        failed = waitFor(page, "(n) => soundFiles.entries.get(n)?.status === 'failed'", name)
        resetAudit(page)
        sendSub(port)
        played = waitFor(page, "window.__audit.synth >= 2")
        time.sleep(0.3)
        counts = audit(page)
        named = [text for text in warnings if f"sound {name} could not be loaded" in text and "playing the built-in sound" in text]
        report(f"{name} plays the built-in sound with one console warning", failed and played and not counts["files"] and len(named) == 1, f"failed={failed} audit={counts} warnings={named}")
        settle(page)


def checkDeviceName(page, soundsDir, warnings):
    """Windows reserves NUL.wav, so the settings refuse it on save. The overlay is driven directly."""
    reserved = "\\\\?\\" + str(soundsDir / "NUL.wav")
    try:
        with open(reserved, "wb") as out:
            out.write(b"x")
    except OSError as err:
        print(f"skip  NUL.wav could not be created here ({err}); the overlay is still driven against the server's 404")
    page.evaluate("soundFiles.load('NUL.wav')")
    time.sleep(0.3)
    failed = page.evaluate("soundFiles.entries.get('NUL.wav').status") == "failed"
    named = [text for text in warnings if "sound NUL.wav could not be loaded" in text]
    if os.path.exists(reserved):
        os.remove(reserved)  # the temporary folder could not delete a device name by itself
    report("NUL.wav is refused with one console warning", failed and len(named) == 1, f"failed={failed} warnings={named}")


def checkFlood(page, port):
    for label, landSound in (("files", "land.wav"), ("built-in sounds", "")):
        configure(port, {"landSound": landSound}, {"maxQueuedBalls": 0})
        waitFor(page, "soundFiles.isReady('land.wav')")
        resetAudit(page)
        call(port, "POST", "/api/events", [{"type": "sub", "user": f"raider{i}"} for i in range(200)])
        time.sleep(2)
        counts = audit(page)
        ok = 1 <= len(counts["files"]) <= 3 and counts["synth"] == 0 if landSound else counts["files"] == [] and 2 <= counts["synth"] <= 6
        report(f"a flood of 200 instant results starts only a few {label}", ok, f"audit={counts}")
        settle(page)


def checkReplacedFile(page, port, soundsDir):
    configure(port, {"landSound": "land.wav"}, {"maxQueuedBalls": 0})
    waitFor(page, "soundFiles.isReady('land.wav')")
    writeWav(soundsDir / "land.wav", 0.5)
    configure(port, {"landSound": "land.wav", "landVolume": 90}, {"maxQueuedBalls": 0})
    waitFor(page, "Math.abs(soundFiles.entries.get('land.wav').buffer.duration - 0.5) < 0.05")
    resetAudit(page)
    sendSub(port)
    waitForFiles(page)
    kept = page.evaluate("window.__marker") == "same page"
    report("a replaced file plays after the next save with no reload", hasDuration(audit(page)["files"], 0.5) and kept, f"buffers started: {audit(page)['files']} kept={kept}")


def checkBlockedAudio(playwright, port):
    """A normal browser keeps the device asleep until the first click. What was started before then would play all at once.

    Playwright's own evaluate counts as a click, so this page is read through the DevTools protocol."""
    configure(port)
    browser = playwright.chromium.launch(args=["--autoplay-policy=document-user-activation-required"])
    page = browser.new_page()
    page.add_init_script(auditScript)
    page.goto(f"http://127.0.0.1:{port}/overlay?bg")
    session = page.context.new_cdp_session(page)
    read = lambda script: session.send("Runtime.evaluate", {"expression": script, "returnByValue": True})["result"].get("value")
    time.sleep(2)
    read("soundFiles.restAfterMs = 1000")  # so the device goes back to sleep between two balls

    def soundsOfOneBall():
        before = read("window.__audit.synth")
        sendSub(port)
        time.sleep(3)  # the fall takes 0.8 s
        return read("window.__audit.synth") - before

    first, later, state = soundsOfOneBall(), [soundsOfOneBall(), soundsOfOneBall()], read("soundFiles.ctx.state")
    report("while the browser blocks audio, nothing piles up", first < 15 and later == [0, 0] and state == "suspended", f"{first}, then {later} sounds started, {state}")
    read("soundFiles.restAfterMs = 20000")
    page.mouse.click(5, 5)
    soundsOfOneBall()  # wakes it
    count, state = soundsOfOneBall(), read("soundFiles.ctx.state")
    report("after a click the sounds are back", count > 0 and state == "running", f"{count} sounds started, {state}")
    browser.close()


def runChecks(port, soundsDir):
    from playwright.sync_api import sync_playwright

    for name, seconds in (("land.wav", 0.3), ("tick.wav", 0.05), ("jackpot.wav", 0.7)):
        writeWav(soundsDir / name, seconds)
    normalSlots.append(call(port, "GET", "/api/settings")["board"]["slots"])
    configure(port)
    call(port, "POST", "/api/widget/peek?seconds=600")
    pageErrors, warnings, urls = [], [], []
    with sync_playwright() as playwright:
        browser = launchBrowser(playwright)
        page = browser.new_page()
        page.add_init_script(auditScript)
        page.on("pageerror", lambda err: pageErrors.append(str(err)))
        page.on("console", lambda msg: warnings.append(msg.text) if msg.type == "warning" else None)
        page.on("request", lambda request: urls.append(request.url))
        page.goto(f"http://127.0.0.1:{port}/overlay?bg")
        page.evaluate("window.__marker = 'same page'")
        muted = browser.new_page()
        muted.goto(f"http://127.0.0.1:{port}/overlay?bg&mute")
        waitFor(muted, "state.config")
        checkDevice(page, port, muted)
        muted.close()
        configure(port, {"landSound": "land.wav", "tickSound": "tick.wav", "jackpotSound": "jackpot.wav"})
        for name in ("land.wav", "tick.wav", "jackpot.wav"):
            waitFor(page, "(n) => soundFiles.isReady(n)", name)
        checkLandingAndTick(page, port)
        checkJackpot(page, port)
        checkVolumes(page, port)
        checkZeroVolumes(page, port)
        checkBadFiles(page, port, soundsDir, warnings)
        checkDeviceName(page, soundsDir, warnings)
        checkFlood(page, port)
        checkReplacedFile(page, port, soundsDir)
        origin = f"http://127.0.0.1:{port}"
        report("every request goes to the overlay's own origin", all(url.startswith(origin) for url in urls), "; ".join(u for u in urls if not u.startswith(origin)))
        report("nothing on screen says a sound could not be loaded", "could not be loaded" not in page.evaluate("document.body.innerText"))
        browser.close()
        checkBlockedAudio(playwright, port)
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
