# SPDX-License-Identifier: AGPL-3.0-or-later
"""Scripted headless Chromium check of the overlay's jackpot zoom. Run it by hand:

    python tests/checkZoom.py [--shots FOLDER]

It is not a pytest file (the name keeps pytest from collecting it). It needs Playwright with
Chromium installed in the Python that runs it. Playwright is not a project dependency.
It starts its own server on a scratch data folder and a free port and always stops it.

Checks: with the zoom on, a jackpot scales the canvas toward the winning slot and back over 1200 ms
(four keyframes, the origin on that slot), the shake still runs on the board block, the board is back at
scale 1 with no animation left, the banners sit beside the clip box and not inside it, and the clip box
keeps its size while the canvas grows inside it. With the toggle off, or Reduce motion on, there is no zoom
(and Reduce motion keeps no shake). Instant results zoom too, a flood of jackpots zooms once per jackpot
gap, a second jackpot inside a running zoom leaves it alone, a presence exit and entrance after a zoom still
play on the board block, and a jackpot in the first and the last slot zoom toward that slot (screenshots mid-zoom).

Every drop lands in one slot (the others have weight 0) and that slot is a jackpot. An init script records
every animate call with the target's id, keyframes, options and transform origin at that moment. Screenshots
for the end-of-phase visual check go to the folder given with --shots (a new temporary folder by default);
the script does not judge them.
"""

import argparse
import sys
import tempfile
import time
from pathlib import Path

from checkHarness import call, finish, freePort, launchBrowser, portIsClosed, report, startServer, stopServer
from checkSounds import waitFor

zoomSlot = 3
counter = {"events": 0}
normalSlots = []  # the slots the server started with
recorderScript = """
window.__animates = [];
const animate = Element.prototype.animate;
Element.prototype.animate = function (keyframes, options) {
  const record = { t: performance.now(), id: this.id, origin: this.style.transformOrigin, duration: options && options.duration, easing: options && options.easing, fill: options && options.fill };
  try { record.frames = JSON.parse(JSON.stringify(keyframes)); } catch (err) { record.frames = null; }
  window.__animates.push(record);
  return animate.call(this, keyframes, options);
};
"""
zoomFrames = ["scale(1)", "scale(1.25)", "scale(1.25)", "scale(1)"]


def jackpotSlots(index):
    """Every other slot has weight 0, so every drop lands in slot index, a multiply-by-5 slot (a jackpot at jackpotAt 2)."""
    cleared = {"landSound": "", "confetti": "auto", "floaterColor": "", "weight": 0}
    slots = [{**slot, **cleared} for slot in normalSlots[0]]
    slots[index] = {**slots[index], "mode": "multiply", "value": 5, "weight": 1}
    return slots


def configure(port, slot=zoomSlot, animation=None, board=None):
    """Save the settings; anything not given goes back to quiet defaults with the zoom on and the widget always shown."""
    animationPatch = {
        "autoHide": False, "enterEffect": "fade", "enterDurationMs": 300, "exitEffect": "fade", "exitDurationMs": 200, "holdAfterMs": 500,
        "jackpotFlash": True, "jackpotShake": True, "jackpotZoom": True, "reduceMotion": False, "confetti": False, "ghostBalls": False,
        **(animation or {}),
    }
    boardPatch = {"dropDurationMs": 800, "jackpotAt": 2, "maxQueuedBalls": 100, "slots": jackpotSlots(slot), **(board or {})}
    call(port, "PUT", "/api/settings", {"overlay": {"soundEnabled": False}, "board": boardPatch, "animation": animationPatch})
    time.sleep(0.3)


def sendSub(port, count=1):
    events = []
    for _ in range(count):
        counter["events"] += 1
        events.append({"type": "sub", "user": f"viewer{counter['events']}"})
    call(port, "POST", "/api/events", events if count > 1 else events[0])


def quiet(page):
    """The widget is on screen, nothing is falling and no zoom is running, past the jackpot gap."""
    waitFor(page, "!els.boardBlock.classList.contains('offstage') && state.balls.length === 0 && els.canvas.getAnimations().length === 0")
    time.sleep(0.6)
    page.evaluate("window.__animates.length = 0")


def animatesOn(page, elementId):
    return [a for a in page.evaluate("window.__animates") if a["id"] == elementId]


def zoomsOf(page):
    return [a for a in animatesOn(page, "board") if len(a["frames"] or []) == 4]


def dropAndZoom(page, port, count=1):
    """Send jackpots and wait for the first zoom to start; returns the zoom records."""
    quiet(page)
    sendSub(port, count)
    waitFor(page, "window.__animates.some((a) => a.id === 'board')", timeout=4000)
    return zoomsOf(page)


def originOf(record):
    x, y = (float(part.replace("px", "")) for part in record["origin"].split())
    return x, y


def expectedOrigin(page, index):
    return page.evaluate("(i) => [slotX(state.geometry, i), state.geometry.bucketTop + state.geometry.bucketH / 2]", index)


def pauseMidZoom(page):
    """Hold the running zoom at 500 ms, inside its hold, so a rect or a screenshot sees the zoomed board."""
    page.evaluate("() => { const a = els.canvas.getAnimations()[0]; a.pause(); a.currentTime = 500; }")


def checkZoomRuns(page, port):
    zooms = dropAndZoom(page, port)
    zoom = zooms[0] if zooms else {}
    frames = zoom.get("frames") or []
    transforms = [frame.get("transform") for frame in frames]
    offsets = [frame.get("offset") for frame in frames]
    report("a jackpot with the zoom on makes one zoom", len(zooms) == 1, f"zooms: {len(zooms)}")
    report("the zoom has four frames, scale 1.25 held from 0.25 to 0.65", transforms == zoomFrames and offsets[1:3] == [0.25, 0.65], f"frames: {frames}")
    report("the zoom lasts 1200 ms with ease-in-out and no fill", zoom.get("duration") == 1200 and zoom.get("easing") == "ease-in-out" and zoom.get("fill") is None, f"options: {zoom}")
    wantX, wantY = expectedOrigin(page, zoomSlot)
    gotX, gotY = originOf(zoom) if zoom else (None, None)
    report("the zoom origin is the winning slot and the bucket row center", zoom != {} and abs(gotX - wantX) < 0.6 and abs(gotY - wantY) < 0.6, f"origin {gotX},{gotY} want {wantX},{wantY}")
    report("the shake still runs on the board block", any(len(a["frames"] or []) > 2 for a in animatesOn(page, "boardBlock")), f"animates: {[a['id'] for a in page.evaluate('window.__animates')]}")
    report("the zoom is not on the board block", not any(len(a["frames"] or []) == 4 for a in animatesOn(page, "boardBlock")), "")


BOX_SCRIPT = """() => {
  const view = document.getElementById('boardView').getBoundingClientRect();
  const block = els.boardBlock.getBoundingClientRect();
  const canvas = els.canvas.getBoundingClientRect();
  return { x: view.x - block.x, y: view.y - block.y, width: view.width, height: view.height, canvasWidth: canvas.width, overflow: getComputedStyle(document.getElementById('boardView')).overflow };
}"""


def checkClipsInsideTheBox(page, port, shots=None, name="zoomMid"):
    """Mid-zoom the canvas is bigger than the box and the box has not changed size or place inside the board block (the shake moves the block, not the box)."""
    quiet(page)
    box = page.evaluate(BOX_SCRIPT)
    sendSub(port)
    waitFor(page, "els.canvas.getAnimations().length > 0", timeout=4000)
    pauseMidZoom(page)
    after = page.evaluate(BOX_SCRIPT)
    report(f"{name}: mid-zoom the canvas is larger than its box", after["canvasWidth"] > box["width"] * 1.2, f"canvas width {after['canvasWidth']}, box width {box['width']}")
    report(f"{name}: mid-zoom the clip box keeps its size and place", all(abs(after[k] - box[k]) < 0.5 for k in ("x", "y", "width", "height")), f"before {box}, during {after}")
    report(f"{name}: the clip box hides what overflows it", after["overflow"] == "hidden", f"overflow: {after['overflow']}")
    if shots:
        path = shots / f"{name}.png"
        page.screenshot(path=str(path))
        report(f"screenshot {name}.png saved", path.exists() and path.stat().st_size > 0, str(path))
    page.evaluate("els.canvas.getAnimations().forEach((a) => a.finish())")


def checkBoardRestored(page, port):
    quiet(page)
    sendSub(port)
    waitFor(page, "els.canvas.getAnimations().length > 0", timeout=4000)
    time.sleep(1.5)
    state = page.evaluate("({ running: els.canvas.getAnimations().length, transform: getComputedStyle(els.canvas).transform, block: els.boardBlock.getAnimations().length })")
    report("1.5 s after the jackpot the board has no animation and scale 1", state["running"] == 0 and state["transform"] == "none", f"after: {state}")


def checkStructure(page):
    layout = page.evaluate(
        "({ canvasIn: els.canvas.parentElement.id, bannerIn: els.banner.parentElement.id, incomingIn: els.incoming.parentElement.id, viewIn: document.getElementById('boardView').parentElement.id,"
        " display: getComputedStyle(els.canvas).display })"
    )
    report("the canvas sits in the clip box and the banners sit in the board block beside it",
           layout["canvasIn"] == "boardView" and layout["bannerIn"] == "boardBlock" and layout["incomingIn"] == "boardBlock" and layout["viewIn"] == "boardBlock", f"layout: {layout}")
    report("the canvas is still display block", layout["display"] == "block", f"display: {layout['display']}")


def checkToggleOff(page, port):
    configure(port, animation={"jackpotZoom": False})
    dropAndZoom(page, port)
    time.sleep(1.0)
    report("with the zoom off a jackpot makes no animation on the canvas", not animatesOn(page, "board"), f"animates: {animatesOn(page, 'board')}")
    report("with the zoom off the shake still runs", any(len(a["frames"] or []) > 2 for a in animatesOn(page, "boardBlock")), "")


def checkReduceMotion(page, port):
    configure(port, animation={"reduceMotion": True})
    dropAndZoom(page, port)
    time.sleep(1.0)
    block = animatesOn(page, "boardBlock")
    report("with Reduce motion on (and the zoom on) there is no zoom", not animatesOn(page, "board"), f"animates: {animatesOn(page, 'board')}")
    report("with Reduce motion on there is no shake either", not any(len(a["frames"] or []) > 2 for a in block), f"frames: {[len(a['frames'] or []) for a in block]}")


def checkInstant(page, port):
    configure(port, board={"maxQueuedBalls": 0})
    zooms = dropAndZoom(page, port)
    report("an instant jackpot zooms too", len(zooms) == 1, f"zooms: {len(zooms)}")


def checkFlood(page, port):
    configure(port, board={"maxQueuedBalls": 0})
    zooms = dropAndZoom(page, port, 6)
    time.sleep(0.3)
    report("a flood of 6 instant jackpots inside one gap zooms once", len(zoomsOf(page)) == 1, f"zooms: {len(zoomsOf(page))}")
    waitFor(page, "els.canvas.getAnimations().length === 0", timeout=4000)
    time.sleep(page.evaluate("tuning.jackpotGapMs") / 1000 + 0.2)
    sendSub(port)
    waitFor(page, "window.__animates.filter((a) => a.id === 'board').length >= 2", timeout=4000)
    report("one more jackpot after the gap and the zoom zooms again", len(zoomsOf(page)) == 2, f"zooms: {len(zoomsOf(page))}")


def checkOverlap(page, port):
    """A jackpot past the gap but inside the 1200 ms zoom leaves the running zoom alone; one after it zooms again."""
    configure(port, board={"maxQueuedBalls": 0})
    zooms = dropAndZoom(page, port)
    time.sleep(page.evaluate("tuning.jackpotGapMs") / 1000 + 0.2)
    running = page.evaluate("els.canvas.getAnimations().length")
    sendSub(port)
    time.sleep(0.4)
    report("the first zoom is still running when the second jackpot lands", len(zooms) == 1 and running == 1, f"zooms: {len(zooms)}, running: {running}")
    report("a jackpot inside a running zoom does not start a second zoom", len(zoomsOf(page)) == 1, f"zooms: {len(zoomsOf(page))}")
    waitFor(page, "els.canvas.getAnimations().length === 0", timeout=4000)
    sendSub(port)
    waitFor(page, "window.__animates.filter((a) => a.id === 'board').length >= 2", timeout=4000)
    report("one more jackpot after the zoom ended zooms again", len(zoomsOf(page)) == 2, f"zooms: {len(zoomsOf(page))}")


def checkEdgeSlots(page, port, shots):
    last = len(normalSlots[0]) - 1
    for name, index in (("zoomMidFirstSlot", 0), ("zoomMidLastSlot", last)):
        configure(port, slot=index)
        zooms = dropAndZoom(page, port)
        wantX, wantY = expectedOrigin(page, index)
        gotX, gotY = originOf(zooms[0]) if zooms else (None, None)
        report(f"{name}: the origin is slot {index}", len(zooms) == 1 and abs(gotX - wantX) < 0.6 and abs(gotY - wantY) < 0.6, f"origin {gotX},{gotY} want {wantX},{wantY}")
        page.evaluate("els.canvas.getAnimations().forEach((a) => a.finish())")
        checkClipsInsideTheBox(page, port, shots, name)


def checkPresenceAfterZoom(page, port):
    """A zoom, the exit, then a new entrance: the board block still animates and ends visible, the canvas ends at scale 1."""
    configure(port, animation={"autoHide": True})
    waitFor(page, "els.boardBlock.classList.contains('offstage')")
    page.evaluate("window.__animates.length = 0")
    sendSub(port)
    waitFor(page, "window.__animates.some((a) => a.id === 'board')", timeout=4000)
    waitFor(page, "els.boardBlock.classList.contains('offstage') && els.canvas.getAnimations().length === 0")
    time.sleep(0.3)
    page.evaluate("window.__animates.length = 0")
    sendSub(port)
    waitFor(page, "window.__animates.some((a) => a.id === 'boardBlock' && a.frames.length === 2)", timeout=4000)
    entrance = [a for a in animatesOn(page, "boardBlock") if len(a["frames"] or []) == 2]
    waitFor(page, "state.balls.length === 0")
    time.sleep(0.3)
    shown = page.evaluate("({ offstage: els.boardBlock.classList.contains('offstage'), opacity: getComputedStyle(els.boardBlock).opacity, canvas: getComputedStyle(els.canvas).transform })")
    report("after a zoom and an exit a new entrance still animates the board block", len(entrance) >= 1, f"board block animates: {[a['frames'] for a in animatesOn(page, 'boardBlock')]}")
    report("and the board ends visible at scale 1", not shown["offstage"] and shown["opacity"] == "1", f"state: {shown}")
    waitFor(page, "els.boardBlock.classList.contains('offstage') && els.canvas.getAnimations().length === 0")
    report("the canvas has no animation left once the zoom and the exit are done", page.evaluate("els.canvas.getAnimations().length === 0 && getComputedStyle(els.canvas).transform === 'none'"), "")


def runChecks(port, shots):
    from playwright.sync_api import sync_playwright

    normalSlots.append(call(port, "GET", "/api/settings")["board"]["slots"])
    configure(port)
    pageErrors = []
    with sync_playwright() as playwright:
        browser = launchBrowser(playwright)
        page = browser.new_page(viewport={"width": 900, "height": 900})
        page.add_init_script(recorderScript)
        page.on("pageerror", lambda err: pageErrors.append(str(err)))
        page.goto(f"http://127.0.0.1:{port}/overlay?bg")
        waitFor(page, "state.config !== null")
        checkStructure(page)
        checkZoomRuns(page, port)
        checkBoardRestored(page, port)
        checkClipsInsideTheBox(page, port, shots, "zoomMidSlot3")
        checkToggleOff(page, port)
        checkReduceMotion(page, port)
        checkInstant(page, port)
        checkFlood(page, port)
        checkOverlap(page, port)
        checkEdgeSlots(page, port, shots)
        checkPresenceAfterZoom(page, port)
        browser.close()
    report("no page errors", not pageErrors, "; ".join(pageErrors))


def main():
    parser = argparse.ArgumentParser(description="Headless Chromium check of the overlay's jackpot zoom.")
    parser.add_argument("--shots", help="folder for the screenshots (default: a new temporary folder)")
    args = parser.parse_args()
    shots = Path(args.shots) if args.shots else Path(tempfile.mkdtemp(prefix="plinkathon-zoomShots-"))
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
