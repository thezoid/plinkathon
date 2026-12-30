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
never make a request to another origin; Reduce motion ignores custom keyframes; the preview's
Play entrance and Play big entrance wait as long as the server does and show a sample banner.
Screenshots for the end-of-phase visual check go to the folder given with --shots (a new temporary
folder by default); the script does not judge them.

The page recorders and the preview messages live in checkMomentsPage.py.
"""

import argparse
import sys
import tempfile
import time
from pathlib import Path

from checkHarness import finish, freePort, launchBrowser, portIsClosed, report, startServer, stopServer
from checkMomentsPage import boardAnimates, configure, openPage, previewSettings, replay, resetScript, sendEvent, waitHidden
from checkSounds import waitFor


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
    padded = '[{"opacity": 0, "easing": " bounce "}, {"opacity": 1}]'  # the server accepts this, so the overlay must play it
    previewSettings(page, {"enterEffect": "custom", "customEnterKeyframes": padded})
    page.evaluate(resetScript)
    replay(page)
    time.sleep(0.4)
    run = (boardAnimates(page) or [{}])[-1]
    easing = ((run.get("frames") or [{}])[0]).get("easing")
    report("an easing name with spaces around it plays as the named easing with no warning", easing == "cubic-bezier(.34, 1.56, .64, 1)" and len(page.seen["warnings"]) == before, f"easing {easing}, run {run}")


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


def timeToShown(page, **fields):
    """Post a replay and return {elapsed, t0}: ms until the preview counts as shown (-1 if it never does), and when the message was sent."""
    return page.evaluate("""(fields) => new Promise((resolve) => {
      const t0 = performance.now();
      let seenEntering = false;
      window.postMessage({ type: 'plinkathon:replayEntrance', ...fields }, location.origin);
      const poll = () => {
        seenEntering = seenEntering || state.presence === 'entering';
        const elapsed = performance.now() - t0;
        if ((seenEntering && state.presence === 'shown') || elapsed > 4000) resolve({ elapsed: state.presence === 'shown' ? elapsed : -1, t0 });
        else requestAnimationFrame(poll);
      };
      requestAnimationFrame(poll);
    })""", fields)


def checkReplayTiming(page):
    previewSettings(page, {"enterEffect": "fade", "enterDurationMs": 400, "staggerMs": 100, "beatMs": 200, "bigEventAt": 0, "bigEnterDurationMs": 600, "bigBeatMs": 800})
    normal = timeToShown(page)["elapsed"]
    report("Play entrance waits the entrance, stagger and pause (700 ms)", 680 <= normal <= 850, f"shown after {normal} ms")
    page.evaluate(resetScript)
    big = timeToShown(page, sequence="big")
    runs, shows = boardAnimates(page), page.evaluate("window.__rec.shows")
    report("Play big entrance waits the big entrance, stagger and pause (1500 ms)", 1480 <= big["elapsed"] <= 1650, f"shown after {big['elapsed']} ms")
    report("Play big entrance plays the big effect and length", bool(runs) and runs[0]["duration"] == 600 and runs[0]["frames"][0].get("transform") == "scale(1.4)", f"runs: {runs}")
    report("the sample banner is test_viewer with a count of 10 when big moments are off", bool(shows) and shows[0]["text"] == "Incoming: test_viewer gifted 10", f"shows: {shows}")
    report("the sample banner starts when the pause starts", bool(shows) and 680 <= shows[0]["t"] - big["t0"] <= 850, f"shows: {shows}, sent at {big['t0']}")
    previewSettings(page, {"bigEventAt": 25})
    page.evaluate(resetScript)
    timeToShown(page, sequence="big")
    shows = page.evaluate("window.__rec.shows")
    report("the sample banner counts the threshold when it is set", bool(shows) and shows[0]["text"] == "Incoming: test_viewer gifted 25", f"shows: {shows}")
    page.evaluate(resetScript)
    replay(page, sequence="big")
    time.sleep(0.3)
    page.evaluate("window.postMessage({ type: 'plinkathon:replayExit' }, location.origin)")
    time.sleep(1.6)  # past the moment the banner would have started
    shows = page.evaluate("window.__rec.shows")
    report("Play exit during a big entrance replay cancels the sample banner", not shows, f"shows: {shows}")


def checkBannerStates(page, feedPage):
    previewSettings(page, {"incomingText": ""}, "text")
    page.evaluate(resetScript)
    timeToShown(page, sequence="big")
    shows = page.evaluate("window.__rec.shows")
    report("an empty incomingText shows no banner", bool(shows) and "show" not in shows[0]["classes"].split(), f"shows: {shows}")
    previewSettings(page, {"incomingText": "Incoming: {user} gifted {count}"}, "text")
    previewSettings(page, {"reduceMotion": True})
    page.evaluate(resetScript)
    timeToShown(page, sequence="big")
    shows = page.evaluate("window.__rec.shows")
    report("with Reduce motion the banner fades instead of bouncing", bool(shows) and {"show", "reduced"} <= set(shows[0]["classes"].split()), f"shows: {shows}")
    previewSettings(page, {"reduceMotion": False})
    moment = "([user, count]) => handle({ type: 'moment', kind: 'incoming', durationMs: 3000, drop: { user, type: 'gift', tier: '1', count } })"
    page.evaluate(moment, ["first", 7])
    time.sleep(0.3)
    page.evaluate(moment, ["a&b <i>", 8])
    time.sleep(0.05)
    state = page.evaluate("({ text: els.incoming.textContent, age: els.incoming.getAnimations()[0]?.currentTime, html: els.incoming.innerHTML })")
    report("a second moment restarts the banner with its new text as plain text", state["text"] == "Incoming: a&b <i> gifted 8" and state["age"] < 250 and "<i>" not in state["html"], f"state: {state}")
    feedPage.evaluate(moment, ["feedonly", 3])
    state = feedPage.evaluate("({ text: els.incoming.textContent, shown: els.incoming.classList.contains('show') })")
    report("the feed-only overlay never shows the banner", state == {"text": "", "shown": False}, f"state: {state}")


def takeShots(page, shots):
    """The banner with a sample name, then a 25 character name with a count of 1000 at the default board width and at 360."""
    previewSettings(page, {"enterDurationMs": 300, "staggerMs": 0, "beatMs": 100})
    timeToShown(page)
    moment = "(drop) => handle({ type: 'moment', kind: 'incoming', durationMs: 4000, drop: { ...drop, type: 'gift', tier: '1' } })"
    for name, drop, width in (("incomingSample", {"user": "test_viewer", "count": 10}, 560), ("incomingLong560", {"user": "abcdefghijklmnopqrstuvwxy", "count": 1000}, 560),
                              ("incomingLong360", {"user": "abcdefghijklmnopqrstuvwxy", "count": 1000}, 360)):
        previewSettings(page, {"boardWidth": width}, "overlay")
        page.evaluate(moment, drop)
        time.sleep(0.5)
        inside = page.evaluate("(() => { const b = els.incoming.getBoundingClientRect(), c = els.canvas.getBoundingClientRect(); return b.left >= c.left && b.right <= c.right && b.bottom < c.top + c.height / 2; })()")
        path = shots / f"{name}.png"
        page.screenshot(path=str(path))
        report(f"screenshot {name}.png saved with the banner inside the board", path.exists() and path.stat().st_size > 0 and inside, f"{path}, inside: {inside}")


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
        previewSettings(preview, {"enterEffect": "fade", "reduceMotion": False, "customEnterKeyframes": ""})
        feedPage = openPage(browser, port, "only=feed&bg", pageErrors)
        checkReplayTiming(preview)
        checkBannerStates(preview, feedPage)
        takeShots(preview, shots)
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
