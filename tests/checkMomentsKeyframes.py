# SPDX-License-Identifier: AGPL-3.0-or-later
"""Page helpers and the keyframe checks for checkMomentsDashboard.py.

Not a pytest file (the name keeps pytest from collecting it). Playwright comes from the Python that runs the checks.
The checks cover the check line under the entrance and exit keyframe fields (the server's message, the "used by"
line, the empty, stale and failed cases) and the gate that lets only checked text reach the preview.
"""

import json
import time

from checkHarness import report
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
    "saveRefused": "Not saved.",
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


def setEffects(page, enter, big, exit_):
    for fieldId, value in (("enterEffect", enter), ("bigEnterEffect", big), ("exitEffect", exit_)):
        page.select_option(f"#f-animation-{fieldId}", value)


def waitRequests(page, requests, count, timeout=2000):
    """Poll (letting route handlers run) until this many check requests were seen."""
    deadline = time.time() + timeout / 1000
    while len(requests) < count and time.time() < deadline:
        page.wait_for_timeout(100)
    return len(requests) >= count


def checkUsedBy(page, requests):
    page.fill(f"#{enterField}", enterExample)
    waitLine(page, enterField, copy["enterUnused"])
    before = len(requests)
    setEffects(page, "custom", "fade", "fade")
    isEnter = waitLine(page, enterField, copy["enterUsed"], 500)
    setEffects(page, "fade", "custom", "fade")
    isBig = waitLine(page, enterField, copy["bigUsed"], 500)
    report("changing the effect selects names the right button with no request", isEnter and isBig and len(requests) == before, f"enter={isEnter} big={isBig} requests={len(requests) - before}")
    setEffects(page, "fade", "fade", "custom")
    page.fill(f"#{exitField}", exitExample)
    isExit = waitLine(page, exitField, copy["exitUsed"])
    report("a checked exit text with Exit on Custom keyframes says Press Play exit", isExit, f"line={lineOf(page, exitField)}")


def checkEmpty(page, requests):
    setEffects(page, "custom", "fade", "fade")
    before = len(requests)
    page.fill(f"#{enterField}", "")
    isEmpty = waitLine(page, enterField, copy["enterEmpty"], 500)
    line = lineOf(page, enterField)
    page.wait_for_timeout(700)
    report("an empty field with Entrance on Custom keyframes shows the empty copy and sends no request", isEmpty and "problem" in line["dot"] and len(requests) == before, f"line={line} requests={len(requests) - before}")
    setEffects(page, "fade", "fade", "fade")
    isHidden = not lineOf(page, enterField)["isShown"] and lineOf(page, enterField)["invalid"] is None
    report("an empty field no effect reads shows no line", isHidden, f"line={lineOf(page, enterField)}")


def checkBlank(page, requests):
    """Text that is only whitespace is empty to the server, so the line says what an empty box says and no check is sent."""
    setEffects(page, "custom", "fade", "fade")
    results = []
    for label, text in (("a space and a line break", " \n"), ("a control character Python strips", "\x1c")):
        before = len(requests)
        sentBefore = len(previewTexts(page))
        page.fill(f"#{enterField}", text)
        isEmpty = waitLine(page, enterField, copy["enterEmpty"], 500)
        page.wait_for_timeout(700)
        line = lineOf(page, enterField)
        sent = previewTexts(page)[sentBefore:]
        isClean = "problem" in line["dot"] and line["invalid"] == "true" and len(requests) == before and all(pair[0] == "" for pair in sent)
        results.append((label, isEmpty and isClean, f"line={line} requests={len(requests) - before} sent={sent}"))
    report("blank text with Entrance on Custom keyframes shows the empty copy, sends no check and gives the preview no text", all(ok for _, ok, _ in results), "; ".join(f"{label}: {detail}" for label, ok, detail in results if not ok))
    page.fill(f"#{enterField}", "")
    setEffects(page, "fade", "fade", "fade")


def checkStale(page, requests):
    held = []

    def hold(route):
        if held:
            route.continue_()
        else:
            held.append(route)

    firstText = '[{"opacity": 0}, {"opacity": 1}]'
    secondText = '[{"opacity": 0, "transform": "scale(0.5)"}, {"opacity": 1}]'
    page.route("**/api/keyframes/check", hold)
    page.fill(f"#{enterField}", firstText)
    isHeld = waitRequests(page, requests, len(requests) + 1) and bool(held)
    page.fill(f"#{enterField}", secondText)
    isAnswered = waitLine(page, enterField, copy["enterUnused"])
    # The held answer says the first text passed. It is for text that has changed, so it is dropped:
    # typing the first text again must ask the server again instead of trusting that answer.
    held[0].fulfill(status=200, content_type="application/json", body=json.dumps({"ok": True, "message": ""}))
    page.wait_for_timeout(300)
    before = len(requests)
    page.fill(f"#{enterField}", firstText)
    isAsked = waitRequests(page, requests, before + 1)
    line = lineOf(page, enterField)
    page.unroute("**/api/keyframes/check")
    report("an answer for text that has changed is dropped, so that text is checked again when typed again", isHeld and isAnswered and isAsked and line["invalid"] is None, f"held={isHeld} answered={isAnswered} asked={isAsked} line={line}")


def checkFailure(page):
    page.route("**/api/keyframes/check", lambda route: route.abort())
    page.fill(f"#{enterField}", '[{"opacity": 0}, {"opacity": 0.5}, {"opacity": 1}]')
    isFailed = waitLine(page, enterField, copy["failed"])
    line = lineOf(page, enterField)
    page.unroute("**/api/keyframes/check")
    page.fill(f"#{enterField}", '[{"opacity": 0}, {"opacity": 0.4}, {"opacity": 1}]')
    isRetried = waitLine(page, enterField, copy["enterUnused"])
    report("a failed check shows the check-failed copy with a neutral dot, and the next keystroke checks again", isFailed and "neutral" in line["dot"] and line["invalid"] is None and isRetried, f"line={line} retried={isRetried}")


def checkUnauthorised(page):
    answered = []

    def once(route):
        if answered:
            route.continue_()
        else:
            answered.append(True)
            route.fulfill(status=401, content_type="application/json", body='{"detail": "token needed"}')

    page.route("**/api/keyframes/check", once)
    page.fill(f"#{enterField}", '[{"opacity": 0}, {"opacity": 0.3}, {"opacity": 1}]')
    isOpen = waitFor(page, "document.getElementById('tokenDialog').open", None, 3000)
    page.fill("#tokenInput", "half typed")
    page.evaluate("() => { askForToken(); }")  # what every status message does while the token is missing
    typed = page.input_value("#tokenInput")
    report("a second request that needs the token leaves what was typed", typed == "half typed", repr(typed))
    page.fill("#tokenInput", "")
    page.click("#tokenDialog button.primary")
    isAnswered = waitLine(page, enterField, copy["enterUnused"])
    page.unroute("**/api/keyframes/check")
    report("a 401 on the check opens the token dialog and the check goes on after it closes", isOpen and isAnswered, f"open={isOpen} answered={isAnswered}")


def checkSaveAndReload(page, port, requests):
    page.fill(f"#{enterField}", separateScale)
    waitLine(page, enterField, copy["scale"])
    page.click("#saveBtn")
    isRefused = waitFor(page, "(want) => document.getElementById('toast').textContent.includes(want)", "scale is not supported in OBS 30", 3000)
    toast = page.text_content("#toast")
    report("saving refused keyframes shows Not saved with the validator message", isRefused and toast.startswith(copy["saveRefused"]), f"toast={toast!r}")
    setEffects(page, "custom", "fade", "fade")
    page.fill(f"#{enterField}", enterExample)
    waitLine(page, enterField, copy["enterUsed"])
    page.click("#saveBtn")
    isSaved = waitFor(page, "document.getElementById('toast').textContent === 'Settings saved'", None, 3000)
    requests.clear()
    openAnimation(page, port)
    inPreview = previewFrameHas(page, enterExample, 5000)
    page.wait_for_timeout(800)
    report("saved keyframes play in the preview after a reload with no check request", isSaved and inPreview and not requests, f"saved={isSaved} inPreview={inPreview} requests={len(requests)}")


def checkDiscard(page):
    """Discard returns to the saved keyframes, which the server already accepted, so the preview plays them with no new check."""
    otherText = '[{"opacity": 0, "transform": "scale(0.7)"}, {"opacity": 1}]'
    page.fill(f"#{enterField}", otherText)
    isOther = waitLine(page, enterField, copy["enterUsed"]) and previewFrameHas(page, otherText)
    page.route("**/api/keyframes/check", lambda route: route.abort())  # no new answer may heal the preview
    page.click("#discardBtn")
    inPreview = previewFrameHas(page, enterExample, 1000)
    page.wait_for_timeout(600)
    line = lineOf(page, enterField)
    page.unroute("**/api/keyframes/check")
    report("Discard puts the saved keyframes back in the preview and on the line with no new check", isOther and inPreview and line["text"] == copy["enterUsed"], f"other={isOther} inPreview={inPreview} line={line}")


def runKeyframeChecks(page, port):
    """Run every keyframe check on a page whose init script is recorderScript."""
    requests = []
    page.on("request", lambda request: requests.append(request.url) if "/api/keyframes/check" in request.url else None)
    openAnimation(page, port)
    checkPlaceholderAndRefusal(page)
    checkUrlNeverReachesPreview(page)
    checkPassedExample(page)
    checkUsedBy(page, requests)
    checkEmpty(page, requests)
    checkBlank(page, requests)
    checkStale(page, requests)
    checkFailure(page)
    checkUnauthorised(page)
    checkSaveAndReload(page, port, requests)
    checkDiscard(page)
