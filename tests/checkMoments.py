# SPDX-License-Identifier: AGPL-3.0-or-later
"""Scripted headless Chromium check of the overlay's big moments. Run it by hand:

    python tests/checkMoments.py [--shots FOLDER]

It is not a pytest file (the name keeps pytest from collecting it). It needs Playwright with
Chromium installed in the Python that runs it. Playwright is not a project dependency.
It starts its own server on a scratch data folder and a free port and always stops it.

Checks: a big gift bomb plays the big entrance (its length and first frame), then the incoming
banner during the pause, then the ball; a single sub plays the normal entrance and no banner; custom
entrance and exit keyframes play as written with app easing names mapped; keyframes that do not parse,
make animate throw or hold url( play a fade with one console warning, never leave the board hidden and
never make a request to another origin; Reduce motion ignores custom keyframes.
Screenshots for the end-of-phase visual check go to the folder given with --shots (a new temporary
folder by default); the script does not judge them.

The page is observed from inside: an init script records every animate call on the board block, and
once the page has loaded showIncoming and spawnBall (global functions of a classic script) are wrapped
to record when the banner shows and when a ball spawns.
"""

import argparse
import sys
import tempfile
import time
from pathlib import Path

from checkHarness import call, finish, freePort, launchBrowser, portIsClosed, report, startServer, stopServer
from checkSounds import waitFor

recorderScript = """
window.__animates = [];
const animate = Element.prototype.animate;
Element.prototype.animate = function (keyframes, options) {
  const record = { t: performance.now(), id: this.id, duration: options && options.duration, easing: options && options.easing, ok: true };
  try { record.frames = JSON.parse(JSON.stringify(keyframes)); } catch (err) { record.frames = null; }
  window.__animates.push(record);
  try { return animate.call(this, keyframes, options); } catch (err) { record.ok = false; throw err; }
};
"""
hookScript = """
(() => {
  window.__rec = { shows: [], spawns: [] };
  const showOriginal = window.showIncoming;
  window.showIncoming = (drop, ms) => {
    showOriginal(drop, ms);
    window.__rec.shows.push({ t: performance.now(), text: els.incoming.textContent, classes: els.incoming.className, ms: els.incoming.style.getPropertyValue('--incomingMs') });
  };
  const spawnOriginal = window.spawnBall;
  window.spawnBall = (drop) => { window.__rec.spawns.push({ t: performance.now() }); return spawnOriginal(drop); };
})()
"""
resetScript = "window.__animates.length = 0; window.__rec.shows.length = 0; window.__rec.spawns.length = 0; els.incoming.className = 'incoming'; els.incoming.textContent = ''"
counter = {"events": 0}


def configure(port, animation=None, text=None, overlay=None, board=None):
    """Save the settings; anything not given goes back to the quiet defaults this script tests against."""
    animationPatch = {
        "autoHide": True, "enterEffect": "fade", "enterDurationMs": 300, "enterEasing": "smooth", "beatMs": 100, "staggerMs": 0,
        "exitEffect": "fade", "exitDurationMs": 200, "holdAfterMs": 1500, "reduceMotion": False,
        "bigEventAt": 5, "bigEnterEffect": "zoom", "bigEnterDurationMs": 700, "bigEnterEasing": "smooth", "bigBeatMs": 900,
        "customEnterKeyframes": "", "customExitKeyframes": "", **(animation or {}),
    }
    boardPatch = {"dropDurationMs": 800, "maxQueuedBalls": 100, "jackpotAt": 0, **(board or {})}
    textPatch = {"incomingText": "Incoming: {user} gifted {count}", **(text or {})}
    call(port, "PUT", "/api/settings", {"overlay": {"soundEnabled": False, **(overlay or {})}, "board": boardPatch, "animation": animationPatch, "text": textPatch})
    time.sleep(0.3)


def sendEvent(port, kind="sub", user=None, count=1):
    counter["events"] += 1
    body = {"type": kind, "user": user or f"viewer{counter['events']}"}
    call(port, "POST", "/api/events", {**body, "count": count} if kind == "gift" else body)


def openPage(browser, port, query, errors):
    """A new overlay page with the recorders in place and its config loaded. page.seen collects console warnings and foreign requests."""
    page = browser.new_page()
    page.seen = {"warnings": [], "foreign": []}
    page.add_init_script(recorderScript)
    page.on("pageerror", lambda err: errors.append(str(err)))
    page.on("console", lambda msg: msg.type == "warning" and page.seen["warnings"].append(msg.text))
    page.on("request", lambda req: not req.url.startswith((f"http://127.0.0.1:{port}", "data:", "blob:")) and page.seen["foreign"].append(req.url))
    page.goto(f"http://127.0.0.1:{port}/overlay?{query}")
    waitFor(page, "state.config !== null")
    page.evaluate(hookScript)
    return page


def waitHidden(page):
    """The widget has left the screen, so the next event starts a fresh entrance."""
    waitFor(page, "els.boardBlock.classList.contains('offstage')")
    page.evaluate(resetScript)


def boardAnimates(page):
    return [a for a in page.evaluate("window.__animates") if a["id"] == "boardBlock"]


def checkBigEntrance(page, port):
    waitHidden(page)
    sendEvent(port, "gift", "bigviewer", 5)
    spawned = waitFor(page, "window.__rec.spawns.length > 0")
    time.sleep(0.2)
    entrance = (boardAnimates(page) or [{}])[0]
    shows, spawns = page.evaluate("window.__rec.shows"), page.evaluate("window.__rec.spawns")
    firstFrame = ((entrance.get("frames") or [{}])[0]).get("transform")
    report("a gift of 5 plays the big entrance at its length", spawned and entrance.get("duration") == 700, f"entrance: {entrance}")
    report("the big entrance starts from the zoom frame", firstFrame == "scale(1.4)", f"first frame transform: {firstFrame}")
    banner = shows[0] if shows else {}
    report("the banner names the viewer and the count", banner.get("text") == "Incoming: bigviewer gifted 5", f"shows: {shows}")
    report("the banner shows after the entrance and before the ball", bool(banner) and bool(spawns) and entrance["t"] + 650 <= banner["t"] < spawns[0]["t"],
           f"entrance {entrance.get('t')}, banner {banner.get('t')}, ball {spawns[0]['t'] if spawns else None}")


def checkNormalEntrance(page, port):
    waitHidden(page)
    sendEvent(port)
    spawned = waitFor(page, "window.__rec.spawns.length > 0")
    time.sleep(0.4)
    entrance = (boardAnimates(page) or [{}])[0]
    frames = entrance.get("frames") or [{}]
    shows = page.evaluate("window.__rec.shows")
    report("a single sub plays the 300 ms fade", spawned and entrance.get("duration") == 300 and list(frames[0]) == ["opacity"], f"entrance: {entrance}")
    report("a single sub shows no incoming banner", not shows, f"shows: {shows}")


def checkSavedCustom(page, port):
    enter = '[{"opacity": 0, "transform": "translateY(-40px)", "easing": "bounce"}, {"opacity": 1, "transform": "translateY(0px)"}]'
    leave = '[{"opacity": 1, "transform": "scale(1)"}, {"opacity": 0, "transform": "scale(0.4)"}]'
    configure(port, {"enterEffect": "custom", "customEnterKeyframes": enter, "exitEffect": "custom", "customExitKeyframes": leave})
    waitHidden(page)
    sendEvent(port)
    waitFor(page, "window.__animates.filter((a) => a.id === 'boardBlock').length >= 2")
    entrance, exit = (boardAnimates(page) + [{}, {}])[:2]
    frames = entrance.get("frames") or [{}, {}]
    report("a saved custom entrance plays as written with the easing mapped", entrance.get("duration") == 300 and frames[0].get("transform") == "translateY(-40px)"
           and frames[0].get("easing") == "cubic-bezier(.34, 1.56, .64, 1)" and frames[1].get("transform") == "translateY(0px)", f"entrance: {entrance}")
    frames = exit.get("frames") or [{}, {}]
    report("a saved custom exit plays as written", exit.get("duration") == 200 and [f.get("transform") for f in frames] == ["scale(1)", "scale(0.4)"], f"exit: {exit}")
    report("saved custom keyframes log no warning", not page.seen["warnings"], f"warnings: {page.seen['warnings']}")


def previewSettings(page, patch):
    """Send the preview a config with these animation fields changed, as the dashboard does for unsaved edits."""
    page.evaluate("(patch) => { const c = JSON.parse(JSON.stringify(state.config)); Object.assign(c.animation, patch); window.postMessage({ type: 'plinkathon:previewConfig', config: c }, location.origin); }", patch)


def replay(page, **fields):
    page.evaluate("(fields) => window.postMessage({ type: 'plinkathon:replayEntrance', ...fields }, location.origin)", fields)


def checkGuard(page):
    cases = (("keyframes that are not JSON", "not json"),
             ("offsets that go backwards, which make animate throw", '[{"opacity": 0, "offset": 0.8}, {"opacity": 1, "offset": 0.2}]'),
             ("a frame that holds url(", '[{"opacity": 0, "filter": "url(http://other-origin.invalid/x.svg#f)"}, {"opacity": 1}]'),
             ("a frame that spells url( with an escape", '[{"opacity": 0, "filter": "u\\\\72l(x)"}, {"opacity": 1}]'))
    for name, text in cases:
        before = len(page.seen["warnings"])
        previewSettings(page, {"enterEffect": "custom", "customEnterKeyframes": text})
        replay(page)
        time.sleep(0.9)
        state = page.evaluate("({ offstage: els.boardBlock.classList.contains('offstage'), running: els.boardBlock.getAnimations().length })")
        warned = len(page.seen["warnings"]) - before
        report(f"{name} play a fade and the board ends on screen", not state["offstage"] and state["running"] == 0 and warned == 1, f"state {state}, new warnings {warned}")
    report("bad keyframes make no request to another origin", not page.seen["foreign"], f"requests: {page.seen['foreign']}")
    before = len(page.seen["warnings"])
    previewSettings(page, {"enterEffect": "custom", "customEnterKeyframes": ""})
    replay(page)
    time.sleep(0.9)
    report("a custom effect with empty text plays a fade with no warning", not page.evaluate("els.boardBlock.classList.contains('offstage')") and len(page.seen["warnings"]) == before, "")


def checkRestartAndReduce(page):
    first = '[{"opacity": 0, "transform": "translateY(-40px)"}, {"opacity": 1, "transform": "translateY(0px)"}]'
    previewSettings(page, {"enterEffect": "custom", "customEnterKeyframes": first, "enterDurationMs": 500})
    page.evaluate(resetScript)
    replay(page)
    time.sleep(0.15)
    replay(page)
    time.sleep(0.2)
    runs = boardAnimates(page)
    frames = (runs[-1].get("frames") or [{}]) if runs else [{}]
    report("a second replay restarts a custom entrance from its first frame", len(runs) == 2 and frames[0].get("transform") == "translateY(-40px)" and frames[0].get("opacity") == 0, f"runs: {runs}")
    time.sleep(0.8)
    previewSettings(page, {"reduceMotion": True})
    page.evaluate(resetScript)
    replay(page)
    time.sleep(0.2)
    run = (boardAnimates(page) or [{}])[-1]
    frames = run.get("frames") or []
    report("Reduce motion plays a 300 ms fade instead of custom keyframes", run.get("duration") == 300 and [list(f) for f in frames] == [["opacity"], ["opacity"]], f"run: {run}")


def runChecks(port, shots):
    from playwright.sync_api import sync_playwright

    configure(port)
    pageErrors = []
    with sync_playwright() as playwright:
        browser = launchBrowser(playwright)
        page = openPage(browser, port, "bg", pageErrors)
        checkBigEntrance(page, port)
        checkNormalEntrance(page, port)
        checkSavedCustom(page, port)
        configure(port)
        preview = openPage(browser, port, "preview&bg", pageErrors)
        checkGuard(preview)
        checkRestartAndReduce(preview)
        browser.close()
    report("no page errors", not pageErrors, "; ".join(pageErrors))


def main():
    parser = argparse.ArgumentParser(description="Headless Chromium check of the overlay's big moments.")
    parser.add_argument("--shots", help="folder for the screenshots (default: a new temporary folder)")
    args = parser.parse_args()
    shots = Path(args.shots) if args.shots else Path(tempfile.mkdtemp(prefix="plinkathon-momentShots-"))
    shots.mkdir(parents=True, exist_ok=True)
    port = freePort()
    with tempfile.TemporaryDirectory() as folder:
        dataDir = Path(folder) / "data"
        dataDir.mkdir(parents=True)
        with open(Path(folder) / "server.log", "wb") as logFile:
            process = startServer(dataDir, port, logFile)
            try:
                runChecks(port, shots)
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
