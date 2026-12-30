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
from checkMomentsKeyframes import animationTab, enterField, previewFrame, recorderScript, runKeyframeChecks
from checkMomentsPage import recorderScript as animateScript
from checkSounds import waitFor

sampleBanner = "Incoming: test_viewer gifted 10"
alreadyNote = "Already on screen: the big ball waits 1.50 s with the banner, and balls behind it wait too."
bigNames = ["Big entrance", "Pause and banner", "Ball falls", "Stays", "Exit"]
functionNotAllowed = '[{"opacity": 0, "transform": "matrix(1, 0, 0, 1, 0, 0)"}, {"opacity": 1}]'

def setField(page, fieldId, value):
    page.fill(f"#{fieldId}", str(value))


def setIncomingText(page, value):
    """The banner text lives on the Text tab; go there and come back to Animations."""
    page.click("#tab-text")
    setField(page, "f-text-incomingText", value)
    page.click(animationTab)


def timelineState(page):
    return page.evaluate("""() => ({
      bars: document.querySelectorAll('#panel-animation .timeline').length,
      labels: Array.from(document.querySelectorAll('#panel-animation .timelineRowLabel')).map((n) => n.textContent),
      legends: Array.from(document.querySelectorAll('#panel-animation .timelineLegend')).map((l) => Array.from(l.children).map((c) => c.textContent)),
      barHidden: Array.from(document.querySelectorAll('#panel-animation .timeline')).every((b) => b.getAttribute('aria-hidden') === 'true'),
    })""")


def checkOneRowWhenOff(page):
    setField(page, "f-animation-bigEventAt", 0)
    state = timelineState(page)
    report("with big moments off there is one bar and no row label", state["bars"] == 1 and state["labels"] == [] and state["barHidden"], f"state={state}")


def checkTwoRows(page):
    setField(page, "f-animation-bigEventAt", 10)
    state = timelineState(page)
    big = state["legends"][1] if len(state["legends"]) == 2 else []
    namesMatch = [item.rsplit(" ", 2)[0] for item in big[:-1]] == bigNames
    isRight = state["bars"] == 2 and state["labels"] == ["Normal event", "Big moment (10 or more subs)"] and namesMatch and big[-1:] == [alreadyNote]
    report("with a threshold there are two labelled rows and the big legend ends with the already-shown note", isRight and state["barHidden"], f"state={state}")
    setIncomingText(page, "")
    big = timelineState(page)["legends"][1]
    isQuiet = big[1].startswith("Longer pause") and big[-1] == "Already on screen: the big ball waits 1.50 s, and balls behind it wait too."
    report("with the banner text empty the big row says Longer pause and the note drops the banner", isQuiet, f"legend={big}")
    setIncomingText(page, "Incoming: {user} gifted {count}")


def playedBig(page, button):
    """Click a Play big entrance button; True when the preview ran the big entrance on the board and showed the sample banner."""
    frame = previewFrame(page)
    frame.evaluate("window.__animates.length = 0; els.incoming.className = 'incoming'; els.incoming.textContent = ''")
    length = int(page.input_value("#f-animation-bigEnterDurationMs"))
    page.click(button)
    isBanner = waitFor(frame, "(want) => els.incoming.textContent === want", sampleBanner, 8000)
    ran = frame.evaluate("(ms) => window.__animates.some((a) => a.id === 'boardBlock' && a.duration === ms)", length)
    return ran and isBanner


def checkPlayBig(page):
    inBox = playedBig(page, "#panel-animation button:has-text('Play big entrance')")
    inPanel = playedBig(page, "#replayBig")
    report("Play big entrance in the box and in the preview panel each play the big entrance with the sample banner", inBox and inPanel, f"box={inBox} panel={inPanel}")
    setField(page, "f-animation-bigEventAt", 0)
    stillWorks = playedBig(page, "#replayBig")
    report("Play big entrance still plays with big moments off", stillWorks)


def shoot(page, locator, path):
    locator.scroll_into_view_if_needed()
    locator.screenshot(path=str(path))
    return path


def checkLabelsFit(page, width):
    """Every timeline label that is still visible fits its segment; a segment too short for its word hides it."""
    probe = """() => Array.from(document.querySelectorAll('#panel-animation .timeline span'))
      .filter((s) => !s.classList.contains('tight') && s.scrollWidth > s.clientWidth).map((s) => s.textContent)"""
    try:
        page.wait_for_function(f"() => ({probe})().length === 0", timeout=3000)
    except Exception:
        pass
    clipped = page.evaluate(probe)
    tight = page.evaluate("() => document.querySelectorAll('#panel-animation .timeline span.tight').length")
    report(f"at {width} px no timeline label is clipped (labels that cannot fit are hidden: {tight})", clipped == [], f"clipped={clipped}")


def checkSaveBarClearance(page, width):
    """A field scrolled into view with unsaved changes pending stops above the fixed save bar, not under it."""
    gap = page.evaluate("""(id) => {
      const field = document.getElementById(id);
      field.scrollIntoView({ block: 'end' });
      const bar = document.getElementById('saveBar');
      return bar.hidden ? null : bar.getBoundingClientRect().top - field.getBoundingClientRect().bottom;
    }""", enterField)
    report(f"at {width} px a field scrolled into view stays clear of the save bar", gap is not None and gap >= 0, f"gap={gap}")


def takeShots(page, shotsDir):
    saved = []
    setField(page, "f-animation-bigEventAt", 10)
    setField(page, enterField, functionNotAllowed)
    page.wait_for_function("(id) => document.getElementById(id).getAttribute('aria-invalid') === 'true' && document.getElementById(id).parentElement.querySelector('.keyframeStatusText').textContent.includes(\"isn't allowed in transform\")", arg=enterField, timeout=3000)
    for width in (1280, 560):
        page.set_viewport_size({"width": width, "height": 900})
        checkLabelsFit(page, width)
        checkSaveBarClearance(page, width)
        box = page.locator("#timelineRows").locator("xpath=ancestor::div[contains(@class, 'extraBox')]")
        saved.append(shoot(page, box, shotsDir / f"timelineTwoRows{width}.png"))
        saved.append(shoot(page, page.locator(f"#{enterField}").locator("xpath=ancestor::div[contains(@class, 'field')][1]"), shotsDir / f"keyframeMessage{width}.png"))
    report("screenshots of the two timeline rows and the longest keyframe message at 1280 and 560 px saved for the owner", all(path.exists() and path.stat().st_size > 0 for path in saved), "; ".join(path.name for path in saved))


def runChecks(port, shotsDir):
    from playwright.sync_api import sync_playwright

    pageErrors = []
    with sync_playwright() as playwright:
        browser = launchBrowser(playwright)
        page = browser.new_page(viewport={"width": 1280, "height": 900})
        page.add_init_script(recorderScript)
        page.add_init_script(animateScript)
        page.on("pageerror", lambda err: pageErrors.append(str(err)))
        runKeyframeChecks(page, port)
        checkOneRowWhenOff(page)
        checkTwoRows(page)
        checkPlayBig(page)
        takeShots(page, shotsDir)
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
