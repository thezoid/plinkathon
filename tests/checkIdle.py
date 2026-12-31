# SPDX-License-Identifier: AGPL-3.0-or-later
"""Idle cost of the overlay, with ghost balls off and on. Run it by hand:

    python tests/checkIdle.py [--seconds N] [--shots FOLDER]

The first line it prints says where it measured: headless Chromium (with its version), not OBS.
Numbers from here are a stand-in. Phase 2 owns the OBS measurement and can point measureWindow at
OBS's browser (its CEF debug port, if one is on) with the same two CDP sessions.

It is not a pytest file (the name keeps pytest from collecting it). It needs Playwright with
Chromium installed in the Python that runs it. Playwright is not a project dependency.
It starts its own server on a scratch data folder and a free port and always stops it.

It opens /overlay?bg with sound off, auto-hide off and the default fall time, lets the board draw,
then measures two windows of --seconds (default 20): ghost balls off, then ghost balls on with a
ghost every 2 s of waiting. For each window it prints renderer CPU and page task time (ms per
second), GPU process CPU for reference, and how many frame callbacks the overlay ran.

Checks: with ghost balls off no frame callback runs and renderer CPU is under 5 ms/s; with ghost
balls on a ghost is drawn (frames above 0); no page errors. With --shots, a screenshot of a ghost
in the air is saved for the end-of-phase visual check; the script does not judge it.
"""

import argparse
import sys
import tempfile
import time
from pathlib import Path

from checkHarness import call, finish, frameCounterScript, freePort, launchBrowser, portIsClosed, report, startServer, stopServer
from checkSounds import waitFor

maxIdleRendererMsPerS = 5
settleSeconds = 3


def configure(port, ghostBalls):
    call(port, "PUT", "/api/settings", {
        "overlay": {"soundEnabled": False},
        "animation": {"autoHide": False, "ghostBalls": ghostBalls, "ghostEveryMs": 2000, "reduceMotion": False},
    })


def cpuSeconds(browserCdp):
    """CPU seconds used so far by all renderer processes and by the GPU process."""
    info = browserCdp.send("SystemInfo.getProcessInfo")["processInfo"]
    return {kind: sum(p["cpuTime"] for p in info if p["type"] == kind) for kind in ("renderer", "gpu")}


def taskSeconds(pageCdp):
    """Seconds the page's main thread has spent on tasks so far."""
    return {m["name"]: m["value"] for m in pageCdp.send("Performance.getMetrics")["metrics"]}["TaskDuration"]


def measureWindow(browserCdp, pageCdp, page, seconds):
    """Leave the page alone for a while and return its cost per second and the frame callbacks it ran."""
    page.evaluate("window.__frames = 0")
    cpuBefore, taskBefore = cpuSeconds(browserCdp), taskSeconds(pageCdp)
    started = time.perf_counter()
    time.sleep(seconds)
    elapsed = time.perf_counter() - started
    cpuAfter, taskAfter = cpuSeconds(browserCdp), taskSeconds(pageCdp)
    return {
        "rendererMsPerS": (cpuAfter["renderer"] - cpuBefore["renderer"]) * 1000 / elapsed,
        "gpuMsPerS": (cpuAfter["gpu"] - cpuBefore["gpu"]) * 1000 / elapsed,
        "taskMsPerS": (taskAfter - taskBefore) * 1000 / elapsed,
        "frames": page.evaluate("window.__frames"),
        "seconds": elapsed,
    }


def describe(label, window):
    return (f"{label}: renderer {window['rendererMsPerS']:.2f} ms/s, page tasks {window['taskMsPerS']:.2f} ms/s, "
            f"gpu {window['gpuMsPerS']:.2f} ms/s, {window['frames']} frames in {window['seconds']:.0f} s")


def runChecks(port, seconds, shots):
    from playwright.sync_api import sync_playwright

    configure(port, False)
    pageErrors = []
    with sync_playwright() as playwright:
        browser = launchBrowser(playwright)
        print(f"measured in headless Chromium {browser.version}, not OBS")
        page = browser.new_page()
        page.on("pageerror", lambda err: pageErrors.append(str(err)))
        page.add_init_script(frameCounterScript)
        page.goto(f"http://127.0.0.1:{port}/overlay?bg")
        waitFor(page, "state.config !== null && state.geometry !== null")
        browserCdp = browser.new_browser_cdp_session()
        pageCdp = page.context.new_cdp_session(page)
        pageCdp.send("Performance.enable")
        time.sleep(settleSeconds)  # fonts and the first draw
        off = measureWindow(browserCdp, pageCdp, page, seconds)
        print(describe("ghost balls off", off))
        configure(port, True)
        time.sleep(settleSeconds)
        if shots:
            waitFor(page, "state.balls.some((b) => b.drop.ghost)", timeout=8000)
            page.screenshot(path=str(shots / "idleGhostOn.png"))
        on = measureWindow(browserCdp, pageCdp, page, seconds)
        print(describe("ghost balls on, one every 2 s of waiting", on))
        browser.close()
    report("with ghost balls off no frame callback ran", off["frames"] == 0, f"{off['frames']} frames ran")
    report(f"with ghost balls off renderer CPU is under {maxIdleRendererMsPerS} ms/s", off["rendererMsPerS"] < maxIdleRendererMsPerS, f"{off['rendererMsPerS']:.2f} ms/s")
    report("with ghost balls on a ghost was drawn", on["frames"] > 0, f"{on['frames']} frames ran")
    report("no page errors", not pageErrors, "; ".join(pageErrors))


def main():
    parser = argparse.ArgumentParser(description="Idle cost of the overlay in headless Chromium, with ghost balls off and on.")
    parser.add_argument("--seconds", type=int, default=20, help="length of each measured window (default 20)")
    parser.add_argument("--shots", help="folder for a screenshot of a ghost ball (default: none)")
    args = parser.parse_args()
    shots = Path(args.shots) if args.shots else None
    if shots:
        shots.mkdir(parents=True, exist_ok=True)
    port = freePort()
    with tempfile.TemporaryDirectory() as folder:
        dataDir = Path(folder) / "data"
        dataDir.mkdir(parents=True)
        with open(Path(folder) / "server.log", "wb") as logFile:
            process = startServer(dataDir, port, logFile)
            try:
                runChecks(port, args.seconds, shots)
            except Exception as err:  # a script that cannot finish must say so, not pass quietly
                report("script finished", False, f"{type(err).__name__}: {err}")
            finally:
                stopServer(process)
        time.sleep(0.3)
        report("server stopped", portIsClosed(port), f"port {port} still listening")
    finish()


if __name__ == "__main__":
    sys.exit(main())
