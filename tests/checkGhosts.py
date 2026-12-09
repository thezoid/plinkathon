# SPDX-License-Identifier: AGPL-3.0-or-later
"""Scripted headless Chromium check of ghost balls. Run it by hand:

    python tests/checkGhosts.py [--shots FOLDER]

It is not a pytest file (the name keeps pytest from collecting it). It needs Playwright with
Chromium installed in the Python that runs it. Playwright is not a project dependency.
It starts its own server on a scratch data folder and a free port and always stops it.

Checks: with ghost balls on and nothing queued, the server sends an attract message with exactly the
public keys and the overlay draws a ghost ball; the ghost makes no peg tick, landing effect, feed
entry, slot pulse or floater (sound is on, so a skipped tick is a real skip); the results list and
the stats stay empty; a real sub still ticks, lands and reaches the feed (proof the counters work);
an attract message is ignored while the widget is leaving or the page is hidden, and a ghost in the
air when the exit starts is removed; and once a ghost has landed and faded, no frame callback runs.
The screenshot of a ghost in the air goes to the folder given with --shots (a new temporary folder
by default); the script does not judge it.
"""

import argparse
import sys
import tempfile
import time
from pathlib import Path

from checkHarness import call, finish, frameCounterScript, freePort, launchBrowser, portIsClosed, report, startServer, stopServer
from checkSounds import waitFor

attractKeys = {"type", "path", "slotIndex", "slotCount", "durationMs"}
fallMs = 1500
wsScript = """
window.__attracts = [];
class RecordingSocket extends WebSocket {
  constructor(...args) {
    super(...args);
    this.addEventListener('message', (event) => {
      try { const msg = JSON.parse(event.data); if (msg.type === 'attract') window.__attracts.push(msg); } catch (err) { /* not JSON */ }
    });
  }
}
window.WebSocket = RecordingSocket;
"""
hookScript = """
(() => {
  window.__calls = { tick: 0, landing: 0, feed: 0 };
  const tick = sound.tick.bind(sound);
  sound.tick = (row) => { window.__calls.tick += 1; return tick(row); };
  const landing = window.landingEffects;
  window.landingEffects = (...args) => { window.__calls.landing += 1; return landing(...args); };
  const feed = window.addToFeed;
  window.addToFeed = (...args) => { window.__calls.feed += 1; return feed(...args); };
})()
"""
hasGhost = "state.balls.some((b) => b.drop.ghost)"
ghostMessage = "({ type: 'attract', path: Array(state.geometry.rows).fill(0), slotIndex: 0, slotCount: state.geometry.n, durationMs: 1500 })"


def configure(port, ghostBalls, everyMs=2000):
    call(port, "PUT", "/api/settings", {
        "overlay": {"soundEnabled": True, "soundVolume": 40, "tickSound": "", "tickVolume": 100},
        "board": {"dropDurationMs": fallMs, "jackpotAt": 0},
        "animation": {"autoHide": False, "ghostBalls": ghostBalls, "ghostEveryMs": everyMs, "reduceMotion": False},
    })
    time.sleep(0.3)


def counts(page):
    return page.evaluate("({ ...window.__calls, buckets: state.buckets.size, floaters: state.floaters.length })")


def checkGhostRolls(page, port, shots):
    report("sound is on with a volume, so a skipped tick is a real skip", page.evaluate("sound.on()"), "sound.on() was false")
    configure(port, True)
    seen = waitFor(page, hasGhost, timeout=6000)
    report("a ghost ball appears within 6 s with nothing queued", seen, "no ghost in state.balls")
    drop = page.evaluate("(state.balls.find((b) => b.drop.ghost) || { drop: {} }).drop")
    report("a ghost has no name and no batch count, so no tag or badge draws", drop.get("ghost") is True and "user" not in drop and "count" not in drop, f"drop: {drop}")
    time.sleep(0.5)
    path = shots / "ghostInAir.png"
    page.screenshot(path=str(path))
    report("screenshot ghostInAir.png saved with the ghost still falling", path.exists() and path.stat().st_size > 0 and page.evaluate(hasGhost), str(path))
    configure(port, True, everyMs=20000)  # one ghost only: the frame check below needs a quiet board
    messages = page.evaluate("window.__attracts")
    report("the attract message carries only the public keys", bool(messages) and set(messages[0]) == attractKeys, f"messages: {messages[:1]}")
    waitFor(page, "state.balls.length === 0", timeout=6000)
    time.sleep(0.2)
    got = counts(page)
    report("the ghost made no tick, landing effect, feed entry, pulse or floater", got == {"tick": 0, "landing": 0, "feed": 0, "buckets": 0, "floaters": 0}, f"counts: {got}")


def checkNothingCounted(port):
    results = call(port, "GET", "/api/results")
    stats = call(port, "GET", "/api/stats")
    report("the results list and stats stay empty after a ghost", results == [] and stats["drops"] == 0, f"results {results}, stats {stats}")


def checkIdleFrames(page):
    page.evaluate("window.__frames = 0")
    time.sleep(2)
    frames = page.evaluate("window.__frames")
    report("no frame callback runs for 2 s after a ghost has landed and faded", frames == 0, f"{frames} frames ran")


def checkRealBallControl(page, port):
    configure(port, False)
    call(port, "POST", "/api/events", {"type": "sub", "user": "controlviewer"})
    waitFor(page, "window.__calls.feed > 0", timeout=8000)
    got = counts(page)
    report("a real sub still ticks, lands and reaches the feed", got["tick"] > 0 and got["landing"] > 0 and got["feed"] > 0 and got["buckets"] > 0, f"counts: {got}")


def checkIgnoredWhenNotShown(page):
    page.evaluate("handle({ type: 'widget', state: 'shown' })")
    page.evaluate(f"handle({ghostMessage})")
    report("an attract message while the widget is shown draws a ghost", page.evaluate(hasGhost), "no ghost")
    page.evaluate("handle({ type: 'widget', state: 'exit' })")
    report("a ghost in the air when the exit starts is removed", not page.evaluate(hasGhost), "ghost still in state.balls")
    page.evaluate(f"handle({ghostMessage})")
    report("an attract message while the widget is leaving is ignored", not page.evaluate(hasGhost), "ghost drawn during the exit")
    page.evaluate("handle({ type: 'widget', state: 'enter', sequence: 'normal' })")
    page.evaluate(f"handle({ghostMessage})")
    report("an attract message while the widget is entering draws a ghost", page.evaluate(hasGhost), "no ghost")
    page.evaluate("state.balls = []; handle({ type: 'widget', state: 'shown' }); Object.defineProperty(document, 'hidden', { configurable: true, get: () => true })")
    page.evaluate(f"handle({ghostMessage})")
    report("an attract message while the page is hidden is ignored", not page.evaluate(hasGhost), "ghost drawn on a hidden page")
    page.evaluate("delete document.hidden")


def runChecks(port, shots):
    from playwright.sync_api import sync_playwright

    configure(port, False)
    pageErrors = []
    with sync_playwright() as playwright:
        browser = launchBrowser(playwright)
        page = browser.new_page()
        page.on("pageerror", lambda err: pageErrors.append(str(err)))
        page.add_init_script(wsScript + frameCounterScript)
        page.goto(f"http://127.0.0.1:{port}/overlay?bg")
        waitFor(page, "state.config !== null && state.geometry !== null")
        page.evaluate(hookScript)
        checkGhostRolls(page, port, shots)
        checkNothingCounted(port)
        checkIdleFrames(page)
        checkRealBallControl(page, port)
        checkIgnoredWhenNotShown(page)
        browser.close()
    report("no page errors", not pageErrors, "; ".join(pageErrors))


def main():
    parser = argparse.ArgumentParser(description="Headless Chromium check of ghost balls.")
    parser.add_argument("--shots", help="folder for the screenshots (default: a new temporary folder)")
    args = parser.parse_args()
    shots = Path(args.shots) if args.shots else Path(tempfile.mkdtemp(prefix="plinkathon-ghostShots-"))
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
