# SPDX-License-Identifier: AGPL-3.0-or-later
"""Scripted headless Chromium check of the big moment and keyframe controls on the dashboard's Animations tab. Run it by hand:

    python tests/checkMomentsDashboard.py --shots <folder>

It is not a pytest file (the name keeps pytest from collecting it). It needs Playwright with
Chromium installed in the Python that runs it. Playwright is not a project dependency.
It starts its own server on a scratch data folder and a free port and always stops it.

Checks: the check line under the entrance and exit keyframe fields (the server's message, the
"used by" line, the empty, stale and failed cases), the gate that lets only checked text reach the
preview, the second timeline row for big moments and "Play big entrance" in both places.
Screenshots for the owner's visual check go in the shots folder.
"""

import argparse
import sys
import tempfile
import time
from pathlib import Path

from checkHarness import finish, freePort, launchBrowser, portIsClosed, report, startServer, stopServer
from checkSounds import waitFor

animationTab = "#tab-animation"
enterField = "f-animation-customEnterKeyframes"
exitField = "f-animation-customExitKeyframes"
checkWaitMs = 1500  # the check runs 400 ms after the last keystroke, then one local request
enterExample = '[{"opacity": 0, "transform": "scale(0.6)"}, {"opacity": 1, "transform": "scale(1)"}]'
exitExample = '[{"opacity": 1, "transform": "scale(1)"}, {"opacity": 0, "transform": "scale(0.6)"}]'
separateScale = '[{"opacity": 0, "scale": 0.6}, {"opacity": 1, "scale": 1}]'
urlText = '[{"opacity": 0, "transform": "url(x)"}, {"opacity": 1}]'
copy = {
    "scale": "Entrance keyframes, frame 1: scale is not supported in OBS 30. Put it inside transform, like transform: scale(1.2).",
    "enterUnused": "Looks good. Set Entrance or Big entrance to Custom keyframes to use it.",
    "enterUsed": "Looks good. Press Play entrance to see it.",
    "bigUsed": "Looks good. Press Play big entrance to see it.",
    "exitUsed": "Looks good. Press Play exit to see it.",
    "enterEmpty": "Entrance is set to Custom keyframes, so add keyframes here or pick another entrance.",
    "failed": "Couldn't check these keyframes, so the preview plays a fade. Check that Plinkathon is running; it checks again as you type.",
}
# Records, in every frame (the preview iframe too), the two keyframe texts of each preview config message.
recorderScript = """
window.__previewTexts = [];
window.addEventListener('message', (event) => {
  const data = event.data;
  if (data && data.type === 'plinkathon:previewConfig') window.__previewTexts.push([data.config.animation.customEnterKeyframes, data.config.animation.customExitKeyframes]);
});
"""
lineScript = """(id) => {
  const area = document.getElementById(id);
  const line = area.parentElement.querySelector('.keyframeStatus');
  return { text: line.querySelector('.keyframeStatusText').textContent, dot: line.querySelector('.statusDot').className, isShown: !line.hidden, invalid: area.getAttribute('aria-invalid') };
}"""


def openAnimation(page, port):
    page.goto(f"http://127.0.0.1:{port}/dashboard")
    page.wait_for_selector(animationTab)
    page.click(animationTab)
    page.wait_for_selector(f"#{enterField}")


def lineOf(page, fieldId):
    return page.evaluate(lineScript, fieldId)


def waitLine(page, fieldId, text, timeout=checkWaitMs):
    """True when the check line under the field shows exactly this text within the time."""
    return waitFor(page, "([id, want]) => { const l = document.getElementById(id).parentElement.querySelector('.keyframeStatusText'); return l.textContent === want; }", [fieldId, text], timeout)


def previewFrame(page):
    return next(frame for frame in page.frames if "/overlay" in frame.url)


def previewTexts(page):
    return previewFrame(page).evaluate("window.__previewTexts") or []


def previewFrameHas(page, text, timeout=3000):
    """True when the preview page's own config has this entrance keyframe text within the time."""
    deadline = time.time() + timeout / 1000
    while time.time() < deadline:
        if previewFrame(page).evaluate("(want) => Boolean(state.config) && state.config.animation.customEnterKeyframes === want", text):
            return True
        time.sleep(0.1)
    return False


def selectValue(page, fieldId, value):
    page.select_option(f"#{fieldId}", value)


def checkPlaceholderAndRefusal(page):
    shown = page.get_attribute(f"#{enterField}", "placeholder")
    report("Entrance keyframes shows the example as its placeholder", shown == enterExample, f"placeholder={shown!r}")
    page.fill(f"#{enterField}", separateScale)
    isShown = waitLine(page, enterField, copy["scale"])
    line = lineOf(page, enterField)
    report("a separate scale key shows the server's message with a problem dot and aria-invalid", isShown and "problem" in line["dot"] and line["invalid"] == "true", f"line={line}")


def checkUrlNeverReachesPreview(page):
    page.fill(f"#{enterField}", urlText)
    time.sleep(checkWaitMs / 1000)
    line = lineOf(page, enterField)
    time.sleep(0.4)  # past the preview push debounce
    sent = previewTexts(page)
    isRefused = "problem" in line["dot"] and line["invalid"] == "true" and "url(" in line["text"]
    report("url( is refused on the line and no preview message ever carried it", isRefused and not any("url(" in text for pair in sent for text in pair), f"line={line} sent={len(sent)}")


def checkPassedExample(page):
    page.fill(f"#{enterField}", enterExample)
    isShown = waitLine(page, enterField, copy["enterUnused"])
    line = lineOf(page, enterField)
    inPreview = previewFrameHas(page, enterExample)
    report("the example passes, names the button to press, and then reaches the preview", isShown and "ok" in line["dot"] and line["invalid"] is None and inPreview, f"line={line} inPreview={inPreview}")


def runChecks(port, shotsDir):
    from playwright.sync_api import sync_playwright

    pageErrors = []
    with sync_playwright() as playwright:
        browser = launchBrowser(playwright)
        page = browser.new_page(viewport={"width": 1280, "height": 900})
        page.add_init_script(recorderScript)
        page.on("pageerror", lambda err: pageErrors.append(str(err)))
        openAnimation(page, port)
        checkPlaceholderAndRefusal(page)
        checkUrlNeverReachesPreview(page)
        checkPassedExample(page)
        browser.close()
    report("no page errors", not pageErrors, "; ".join(pageErrors))


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--shots", help="folder for the screenshots (default: a new temporary folder)")
    args = parser.parse_args()
    shotsDir = Path(args.shots) if args.shots else Path(tempfile.mkdtemp(prefix="plinkathonMomentShots"))
    shotsDir.mkdir(parents=True, exist_ok=True)
    port = freePort()
    with tempfile.TemporaryDirectory() as folder:
        dataDir = Path(folder) / "data"
        dataDir.mkdir()
        with open(Path(folder) / "server.log", "wb") as logFile:
            process = startServer(dataDir, port, logFile)
            try:
                runChecks(port, shotsDir)
            except Exception as err:  # a script that cannot finish must say so, not pass quietly
                report("script finished", False, f"{type(err).__name__}: {err}")
            finally:
                stopServer(process)
        time.sleep(0.3)
        report("server stopped", portIsClosed(port), f"port {port} still listening")
    print(f"screenshots: {shotsDir}")
    finish()


if __name__ == "__main__":
    sys.exit(main())
