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

from checkHarness import auditScript, call, finish, freePort, launchBrowser, portIsClosed, repoRoot, report, startServer, stopServer, writeWav

lookTab = "#tab-overlay"
tickField = "f-overlay-tickSound"
refreshWait = 2.1  # the listing is fetched at most every 2 s
stopAudit = """
const srcStop = AudioBufferSourceNode.prototype.stop;
AudioBufferSourceNode.prototype.stop = function (...args) {
  window.__audit.stops = (window.__audit.stops || 0) + 1;
  return srcStop.apply(this, args);
};
"""
statusCopy = {
    "found": "Found in data/sounds",
    "notFound": "Not found in data/sounds, the built-in sound plays",
    "tooBig": "Over 2 MB, so the built-in sound plays. Use a shorter clip or a smaller file.",
    "notAudio": "Not a WAV or Ogg Vorbis or Opus file, so the built-in sound plays. Export it again as .wav or .ogg.",
    "tooLong": "Longer than 15 seconds, so the built-in sound plays. Trim it and try again.",
    "badName": "Windows or Plinkathon can't use this file name, so the built-in sound plays. Rename the file, for example to tick.wav.",
    "rule": "Use a plain file name ending in .wav or .ogg, like tick.wav",
    "builtIn": "Built-in sound",
    "emptyFolder": "No files in data/sounds yet. Copy .wav or .ogg files there, then click this field again to see them.",
    "cutOff": "Only the first 60 files in data/sounds are listed. Remove some to see the rest.",
    "listFailed": "Couldn't list data/sounds, so file checks are paused. Click the field again to retry.",
}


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


def checkListAndStatus(page):
    offered = page.evaluate("[...document.querySelectorAll('#soundFiles option')].map((o) => o.value)")
    report("the Look tab offers exactly the usable files", offered == ["beep.ogg", "tick.wav"], f"datalist: {offered}")
    found = typeAndRead(page, tickField, "tick.wav", statusCopy["found"])
    missing = typeAndRead(page, tickField, "missing.wav", statusCopy["notFound"])
    report("a typed name says found, or not found", found == statusCopy["found"] and missing == statusCopy["notFound"], f"found={found!r} missing={missing!r}")


def checkSave(page, port):
    page.fill(f"#{tickField}", "tick.wav")
    page.click("#saveBtn")
    saved = waitFor(page, "document.getElementById('toast').textContent.includes('Settings saved')")
    stored = call(port, "GET", "/api/settings")["overlay"]["tickSound"]
    volume = page.evaluate("(() => { const r = document.getElementById('f-overlay-tickVolume'); return [r.type, r.min, r.max]; })()")
    report("saving stores the name, and the volume is a 0 to 100 slider", saved and stored == "tick.wav" and volume == ["range", "0", "100"], f"saved={saved} stored={stored!r} volume={volume}")


def isInvalid(page, fieldId):
    return page.get_attribute(f"#{fieldId}", "aria-invalid") == "true"


def checkProblemStatuses(page, hasDeviceFile):
    cases = [("big.wav", "tooBig", False), ("fake.wav", "notAudio", False), ("long.wav", "tooLong", False), ("../x.wav", "rule", True), ("", "builtIn", False)]
    if hasDeviceFile:
        cases.append(("NUL.wav", "badName", True))
    wrong = []
    for name, key, wantInvalid in cases:
        text = typeAndRead(page, tickField, name, statusCopy[key])
        if text != statusCopy[key] or isInvalid(page, tickField) != wantInvalid:
            wrong.append(f"{name!r}: {text!r} invalid={isInvalid(page, tickField)}")
    report("each problem file and bad name explains itself, and a rule break marks the input invalid", not wrong, "; ".join(wrong))


def refocus(page, fieldId):
    """Click back into a field after the listing's refresh interval, as a streamer does after copying files."""
    time.sleep(refreshWait)
    page.locator(f"#{fieldId}").blur()
    page.focus(f"#{fieldId}")


def moveAside(soundsDir, asideDir):
    asideDir.mkdir(exist_ok=True)
    for path in list(soundsDir.iterdir()):
        shutil.move(str(path), str(asideDir / path.name))


def checkEmptyAndCutOff(page, soundsDir, hasDeviceFile):
    if hasDeviceFile:
        removeDeviceFile(soundsDir)
    asideDir = soundsDir.parent / "soundsAside"
    moveAside(soundsDir, asideDir)
    page.fill(f"#{tickField}", "")
    refocus(page, tickField)
    isEmptyShown = waitFor(page, "(want) => document.querySelector('.soundStatusText').textContent.includes(want)", statusCopy["emptyFolder"])
    report("an empty data/sounds shows the empty state", isEmptyShown and statusOf(page, tickField).startswith(statusCopy["builtIn"]), f"status: {statusOf(page, tickField)!r}")
    for number in range(61):
        writeWav(soundsDir / f"many{number:02d}.wav", 0.01)
    refocus(page, tickField)
    isCutOffShown = waitFor(page, "(want) => document.querySelector('.soundStatusText').textContent.includes(want)", statusCopy["cutOff"])
    report("more than 60 files shows the cut-off note", isCutOffShown, f"status: {statusOf(page, tickField)!r}")
    for path in soundsDir.iterdir():
        path.unlink()
    for path in asideDir.iterdir():
        shutil.move(str(path), str(soundsDir / path.name))


def checkNewFileAppears(page, soundsDir):
    refocus(page, tickField)
    restored = waitFor(page, "[...document.querySelectorAll('#soundFiles option')].some((o) => o.value === 'tick.wav')")
    writeWav(soundsDir / "late.wav", 0.1)
    refocus(page, tickField)
    appeared = waitFor(page, "[...document.querySelectorAll('#soundFiles option')].some((o) => o.value === 'late.wav')")
    report("a file copied in while the page is open appears when the field is focused again", restored and appeared, f"restored={restored} appeared={appeared}")


def playButtonOf(page):
    return page.locator('button[aria-label="Play tick sound"]')


def setDraftValue(page, fieldId, value):
    page.evaluate("([id, v]) => { const e = document.getElementById(id); e.value = v; e.dispatchEvent(new Event('input')); }", [fieldId, str(value)])


def checkPlay(page):
    page.fill(f"#{tickField}", "")
    disabled = playButtonOf(page).is_disabled() and playButtonOf(page).get_attribute("title") == "Pick a file to play it"
    report("Play sound is disabled with a hint while the field is empty", disabled)
    page.fill(f"#{tickField}", "tick.wav")
    setDraftValue(page, "f-overlay-soundVolume", 40)
    setDraftValue(page, "f-overlay-tickVolume", 50)
    page.evaluate("document.getElementById('f-overlay-soundEnabled').checked && document.getElementById('f-overlay-soundEnabled').click()")
    page.evaluate("window.__audit.files = []; window.__audit.levels = []; window.__audit.stops = 0")
    playButtonOf(page).click()
    started = waitFor(page, "window.__audit.files.length >= 1")
    level = page.evaluate("window.__audit.levels[window.__audit.levels.length - 1]")
    playButtonOf(page).click()
    restarted = waitFor(page, "window.__audit.files.length >= 2 && window.__audit.stops >= 1")
    isOff = page.evaluate("!document.getElementById('f-overlay-soundEnabled').checked")
    report("Play sound plays at master times sound volume with sound effects off, and restarts on a second click", started and level is not None and abs(level - 0.2) < 0.001 and restarted and isOff, f"started={started} level={level} restarted={restarted} effectsOff={isOff}")


def checkPlayFailure(page):
    page.fill(f"#{tickField}", "missing.wav")
    playButtonOf(page).click()
    shown = waitFor(page, "(want) => document.getElementById('toast').textContent === want", "Couldn't play missing.wav. Check that it is still in data/sounds and Plinkathon is running, then try again.")
    report("Play sound explains a missing file in a toast", shown, f"toast: {page.text_content('#toast')!r}")


def checkRefusedSave(page):
    page.fill(f"#{tickField}", "NUL.wav")
    page.click("#saveBtn")
    want = ["Not saved.", "Windows reserves that name, so rename the file, like tick.wav"]
    shown = waitFor(page, "(parts) => parts.every((p) => document.getElementById('toast').textContent.includes(p))", want)
    report("saving a reserved name shows the server's sentence after Not saved", shown, f"toast: {page.text_content('#toast')!r}")


def checkListingFailure(page):
    page.fill(f"#{tickField}", "tick.wav")
    page.route("**/api/sounds", lambda route: route.abort())
    refocus(page, tickField)
    paused = waitFor(page, "(want) => document.querySelector('.soundStatusText').textContent === want", statusCopy["listFailed"])
    kept = page.input_value(f"#{tickField}") == "tick.wav"
    page.unroute("**/api/sounds")
    refocus(page, tickField)
    recovered = waitFor(page, "(want) => document.querySelector('.soundStatusText').textContent === want", statusCopy["found"])
    report("a failed listing pauses file checks, keeps the typed name, and recovers on the next focus", paused and kept and recovered, f"paused={paused} kept={kept} recovered={recovered}")


def takeShots(page, shotsDir):
    page.fill(f"#{tickField}", "a" * 60 + ".wav")
    saved = []
    for width in (1280, 560):
        page.set_viewport_size({"width": width, "height": 900})
        page.locator(f"#{tickField}").scroll_into_view_if_needed()
        path = shotsDir / f"lookTab{width}.png"
        page.screenshot(path=str(path), full_page=True)
        saved.append(path)
    report("screenshots of the Look tab at 1280 and 560 px saved for the owner", all(path.exists() and path.stat().st_size > 0 for path in saved), "; ".join(str(path) for path in saved))


def runChecks(port, soundsDir, shotsDir, hasDeviceFile):
    from playwright.sync_api import sync_playwright

    pageErrors = []
    with sync_playwright() as playwright:
        browser = launchBrowser(playwright)
        page = browser.new_page(viewport={"width": 1280, "height": 900})
        page.add_init_script(auditScript + stopAudit)
        page.on("pageerror", lambda err: pageErrors.append(str(err)))
        openLook(page, port)
        checkListAndStatus(page)
        checkSave(page, port)
        checkProblemStatuses(page, hasDeviceFile)
        checkPlay(page)
        checkPlayFailure(page)
        checkRefusedSave(page)
        checkListingFailure(page)
        checkEmptyAndCutOff(page, soundsDir, hasDeviceFile)
        checkNewFileAppears(page, soundsDir)
        takeShots(page, shotsDir)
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
        hasDeviceFile = writeFiles(soundsDir)
        with open(Path(folder) / "server.log", "wb") as logFile:
            process = startServer(dataDir, port, logFile)
            try:
                runChecks(port, soundsDir, shotsDir, hasDeviceFile)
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
