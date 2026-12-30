# SPDX-License-Identifier: AGPL-3.0-or-later
"""Takes the README's overlay GIF and dashboard picture, from a scratch server with made-up viewers. Run it by hand:

    python tests/checkReadmeMedia.py [--out <folder>]

It is not a pytest file (the name keeps pytest from collecting it). It needs ffmpeg on PATH, and Playwright with Chromium
installed in the Python that runs it. Neither is a project dependency. The server runs under the Python named by
PLINKATHON_PYTHON when that is set, and otherwise under the checkout's .venv.

The GIF is the real overlay with the default look, plus the jackpot zoom and more time between balls, on the backdrop of
/overlay?bg: the entrance, three balls, a jackpot and the exit. The odds are changed before each event, so the server
rolls a 1.5x, a 2x and a 5x. With the default odds a 5x is about 1 ball in 128. The dashboard picture is masked and checked like the guide's pictures.

Checks: the three results are the ones the clip should show, every part of the clip was seen by the page, the GIF is
small enough for a README, and nothing private is on the dashboard page.
"""

import argparse
import base64
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

from checkGuideShots import Shooter, peek
from checkHarness import call, finish, freePort, launchBrowser, portIsClosed, repoRoot, report, startServer, stopServer

mediaDir = repoRoot / "docs" / "media"
overlaySize = {"width": 640, "height": 720}  # the 640 wide board and three rows of the list
dashboardSize = {"width": 1280, "height": 960}  # down to the buttons under the preview
gifWidth, gifFps, gifSeconds, maximumGifBytes = 480, 20, 30, 5 * 1024 * 1024
show = [
    (6, {"type": "sub", "user": "ada_pixel"}),
    (7, {"type": "gift", "user": "quill_fox", "count": 5}),
    (0, {"type": "resub", "user": "mossy_fern"}),
]
# Notes what the page showed, so the script knows the clip holds every part and not only that time passed.
watchScript = """() => {
  window.seenParts = new Set();
  setInterval(() => {
    window.seenParts.add(state.presence);
    if (state.balls.length) window.seenParts.add('ball');
    if (state.confetti.length) window.seenParts.add('confetti');
  }, 50);
}"""


class Recorder:
    """Keeps every frame Chromium draws, with its time, and turns them into a GIF."""

    def __init__(self, page, folder):
        self.session, self.folder, self.frames = page.context.new_cdp_session(page), folder, []
        self.session.on("Page.screencastFrame", self.keep)

    def keep(self, frame):
        path = self.folder / f"{len(self.frames):05}.png"
        path.write_bytes(base64.b64decode(frame["data"]))
        self.frames.append((path, frame["metadata"]["timestamp"]))
        self.session.send("Page.screencastFrameAck", {"sessionId": frame["sessionId"]})

    def start(self):
        self.session.send("Page.startScreencast", {"format": "png", "everyNthFrame": 1})

    def stop(self):
        self.session.send("Page.stopScreencast")

    def writeGif(self, target):
        lines = []
        for (path, at), (_, after) in zip(self.frames, self.frames[1:]):
            lines += [f"file '{path.as_posix()}'", f"duration {max(after - at, 0.001):.4f}"]
        listFile = self.folder / "frames.txt"
        listFile.write_text("\n".join(lines) + "\n", encoding="utf-8")
        filters = f"fps={gifFps},scale={gifWidth}:-1:flags=lanczos,split[a][b];[a]palettegen=max_colors=160:stats_mode=diff[p];[b][p]paletteuse=dither=bayer:bayer_scale=4:diff_mode=rectangle"
        command = ["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(listFile), "-vf", filters, "-loop", "0", str(target)]
        subprocess.run(command, check=True)


def sendShow(port):
    """Queue the three events with the odds set so that each can only land in its slot. The server still rolls them."""
    slots = call(port, "GET", "/api/settings")["board"]["slots"]
    for index, event in show:
        rigged = [{**slot, "weight": 1 if i == index else 0} for i, slot in enumerate(slots)]
        call(port, "PUT", "/api/settings", {"board": {"slots": rigged}})
        call(port, "POST", "/api/events", event)
    call(port, "PUT", "/api/settings", {"board": {"slots": slots}})


def recordOverlay(browser, port, folder, target):
    page = browser.new_page(viewport=overlaySize)
    page.goto(f"http://127.0.0.1:{port}/overlay?bg&mute")
    page.wait_for_function("state.presence === 'hidden'", timeout=15000)
    page.wait_for_timeout(1000)
    page.evaluate(watchScript)
    recorder = Recorder(page, folder)
    recorder.start()
    page.wait_for_timeout(300)
    sendShow(port)
    page.wait_for_function("window.seenParts.has('exiting')", timeout=gifSeconds * 1000)
    page.wait_for_timeout(1000)
    recorder.stop()
    seen = page.evaluate("[...window.seenParts]")
    page.close()
    recorder.writeGif(target)
    return set(seen)


def takeDashboard(browser, port, dataDir, outDir):
    token = call(port, "GET", "/api/settings")["access"]["apiToken"]
    page = browser.new_page(viewport=dashboardSize, locale="en-US")
    page.goto(f"http://127.0.0.1:{port}/dashboard")
    page.wait_for_selector("#activity li", timeout=15000)
    shooter = Shooter(page, port, dataDir, outDir, token)
    peek(page, port)
    shooter.shoot("dashboard", lambda path: page.screenshot(path=str(path)))
    page.close()


def runChecks(port, dataDir, outDir, folder):
    from playwright.sync_api import sync_playwright

    call(port, "PUT", "/api/settings", {"board": {"dropSpacingMs": 2200}, "animation": {"jackpotZoom": True, "holdAfterMs": 2500}})
    target = outDir / "overlay.gif"
    with sync_playwright() as playwright:
        browser = launchBrowser(playwright)
        seen = recordOverlay(browser, port, folder, target)
        labels = [entry["label"] for entry in reversed(call(port, "GET", "/api/results"))]
        report("the server rolled a 1.5x, a 2x and a 5x", labels == ["1.5x", "2x", "5x"], labels)
        wanted = {"hidden", "entering", "ball", "confetti", "exiting"}
        report("the clip holds the entrance, the balls, the jackpot and the exit", wanted <= seen, f"missing {wanted - seen}")
        size = target.stat().st_size
        report(f"overlay.gif is at most 5 MB ({size / 1024 / 1024:.1f} MB)", size <= maximumGifBytes, f"{size} bytes")
        takeDashboard(browser, port, dataDir, outDir)
        browser.close()


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--out", help="folder for the files (default: docs/media)")
    args = parser.parse_args()
    if not shutil.which("ffmpeg"):
        sys.exit("ffmpeg is not on PATH, and the GIF needs it")
    outDir = Path(args.out).resolve() if args.out else mediaDir
    outDir.mkdir(parents=True, exist_ok=True)
    port = freePort()
    with tempfile.TemporaryDirectory() as scratch:
        dataDir, frames = Path(scratch) / "data", Path(scratch) / "frames"
        dataDir.mkdir()
        frames.mkdir()
        with open(Path(scratch) / "server.log", "wb") as logFile:
            process = startServer(dataDir, port, logFile)
            try:
                runChecks(port, dataDir, outDir, frames)
            except Exception as err:  # a script that cannot finish must say so, not pass quietly
                report("script finished", False, f"{type(err).__name__}: {err}")
            finally:
                stopServer(process)
        time.sleep(0.3)
        report("server stopped", portIsClosed(port), f"port {port} still listening")
    print(f"files: {outDir}")
    finish()


if __name__ == "__main__":
    main()
