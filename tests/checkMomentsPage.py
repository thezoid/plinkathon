# SPDX-License-Identifier: AGPL-3.0-or-later
"""Page helpers for checkMoments.py: the recorders, the quiet settings it tests against, and the preview messages.

Not a pytest file (the name keeps pytest from collecting it). Playwright comes from the Python that runs the checks.
The page is observed from inside: an init script records every animate call, and once the page has loaded
showIncoming and spawnBall (global functions of a classic script) are wrapped to record when the banner shows
and when a ball spawns.
"""

import time

from checkHarness import call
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


def previewSettings(page, patch, section="animation"):
    """Send the preview a config with these fields of one section changed, as the dashboard does for unsaved edits."""
    page.evaluate("([patch, section]) => { const c = JSON.parse(JSON.stringify(state.config)); Object.assign(c[section], patch); window.postMessage({ type: 'plinkathon:previewConfig', config: c }, location.origin); }", [patch, section])


def replay(page, **fields):
    page.evaluate("(fields) => window.postMessage({ type: 'plinkathon:replayEntrance', ...fields }, location.origin)", fields)
