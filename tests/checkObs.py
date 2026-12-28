# SPDX-License-Identifier: AGPL-3.0-or-later
"""Plinkathon in a real OBS, on Windows. Run it by hand, it is not part of the tests:

    python tests/checkObs.py --obs local/obs30 [--part overlay moments actions upgrade idle] [--out FOLDER]

It needs a portable copy of OBS that nobody uses for anything else (unzip the release, add an empty portable_mode.txt),
and the project's packages in the Python that runs it. It replaces that copy's settings on every run. It never touches an
installed OBS, refuses to start while any OBS runs, never records or streams, and plays nothing through the speakers.

obs-websocket listens on every network address, and Windows asks about its firewall the first time a program from a new
folder does that. So the server stays off, and what needs it is listed as not checked, unless Windows already has a rule
that blocks this copy or --allow-websocket is given. Answering Cancel is fine: the checks use 127.0.0.1.
"""

import argparse
import http.server
import os
import re
import sys
import tempfile
import threading
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
os.environ.setdefault("PLINKATHON_PYTHON", sys.executable)  # the server runs under the same Python
os.environ["PYTHONUNBUFFERED"] = "1"  # its log is read while it runs, to count logins

import checkObsParts as parts
import checkObsSound as sounds
from checkHarness import auditScript, call, failures, freePort, repoRoot, report, startServer, stopServer
from obsHarness import PageSession, PortableObs, collection, fromDataUrl, waitUntil
from obsWindows import firewallRules

ownPorts = (4455, 7474, 8777)  # OBS, Streamer.bot and Plinkathon as a streamer runs them
partNames = ("overlay", "moments", "actions", "upgrade", "idle")
throwPage = b"<!doctype html><script>console.error('thrown on purpose')</script>"


class ThrowPage(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.send_header("Content-Type", "text/html")
        self.end_headers()
        self.wfile.write(throwPage)

    def log_message(self, *args):
        pass


def sparePort():
    return next(port for port in iter(freePort, None) if port not in ownPorts)


class Stage:
    """A scratch Plinkathon, a page that throws, and the portable OBS that shows both."""

    def __init__(self, obs, folder, shotsDir, logFile):
        self.obs, self.folder, self.shotsDir, self.logFile = obs, folder, shotsDir, logFile
        self.port, self.serverPort, self.debugPort, self.server = sparePort(), sparePort(), None, None
        self.skipped = []
        self.thrower = http.server.ThreadingHTTPServer(("127.0.0.1", 0), ThrowPage)
        threading.Thread(target=self.thrower.serve_forever, daemon=True).start()

    def runServer(self, codeRoot=repoRoot):
        self.stopServer()
        self.server = startServer(self.folder / "data", self.port, self.logFile, codeRoot)

    def stopServer(self):
        if self.server:
            stopServer(self.server)
            self.server = None

    def startObs(self, withOverlay=True, canDebug=False):
        self.debugPort, start = sparePort() if canDebug else None, time.time()
        self.obs.start(collection(self.port, self.thrower.server_port, withOverlay), self.serverPort, self.debugPort)
        isUp = waitUntil(lambda: self.obs.consoleLines("Thrower") and (not withOverlay or self.public()["status"]["overlays"] == 1), 120)
        print(f"     OBS was ready after {time.time() - start:.0f} s")
        if not isUp:
            raise RuntimeError(f"the pages did not load in OBS: {self.public()['status']}")

    def stopObs(self):
        """The log says what went wrong in a page, so it is read at the end of every start."""
        errors, control = self.obs.consoleLines("Overlay"), self.obs.consoleLines("Thrower")
        report("OBS logged no error from the overlay, and did log the page that throws on purpose", not errors and any("thrown on purpose" in line for line in control), f"{errors[:3]} {control[:1]}")
        report("OBS closed by itself when asked", self.obs.stop())

    def public(self):
        return call(self.port, "GET", "/api/public")

    def look(self, animation):
        call(self.port, "PUT", "/api/settings", {"animation": animation})

    def openPage(self):
        return PageSession(self.debugPort, "/overlay")

    def inPage(self, script):
        with self.openPage() as page:
            return page.evaluate(script)

    def picture(self, name):
        """What OBS renders for the source, or what its browser does when the script cannot ask OBS."""
        if self.obs.session:
            png = fromDataUrl(self.obs.session.ask("GetSourceScreenshot", sourceName="Overlay", imageFormat="png")["imageData"])
        else:
            with self.openPage() as page:
                png = fromDataUrl(page.call("Page.captureScreenshot", format="png")["data"])
        (self.shotsDir / f"{name}.png").write_bytes(png)
        return png

    def loudest(self, since):
        return self.obs.session.loudest(since, "Overlay") if self.obs.session else 0

    def serverLog(self):
        return Path(self.logFile.name).read_text(encoding="utf-8", errors="replace")

    def notChecked(self, what, why):
        self.skipped.append(what)
        print(f"not checked: {what} ({why})")


def printVersions(obs):
    """In OBS's own words, from its log."""
    wanted = (r"OBS \d[\d.]+ \(", r"CEF Version", r"you can haz websockets", r"CPU Name", r"Adapter \d", r"Windows Version")
    for line in obs.log():
        if any(re.search(pattern, line) for pattern in wanted):
            print("     " + line.split(": ", 1)[-1].strip())


def checkOverlay(stage):
    parts.checkOverlay(stage)
    sounds.checkSoundFile(stage)
    sounds.checkSleep(stage)


def firstStart(stage, chosen):
    """Everything that looks inside the page, in one start with the debugging port."""
    stage.startObs(canDebug=True)
    printVersions(stage.obs)
    stage.inPage(auditScript)
    for part, check in (("overlay", checkOverlay), ("moments", parts.checkMoments), ("actions", parts.checkActions), ("upgrade", parts.checkUpgrade)):
        if part in chosen:
            print(f"-- {part}")
            check(stage)
    stage.stopObs()


def secondStart(stage, chosen):
    stage.startObs()
    if "actions" in chosen:
        print("-- actions, after OBS restarted")
        parts.checkReconnect(stage)
        call(stage.port, "PUT", "/api/settings", {"obs": {"enabled": False}})
    if "idle" in chosen:
        print("-- idle")
        parts.checkIdle(stage)
    stage.stopObs()


def runAll(stage, chosen):
    call(stage.port, "PUT", "/api/settings", {"overlay": {"soundEnabled": True, "soundVolume": 60}, "board": {"dropSpacingMs": 100}})
    if set(chosen) - {"idle"}:
        firstStart(stage, chosen)
    if "idle" in chosen or ("actions" in chosen and stage.obs.hasServer):
        secondStart(stage, chosen)
    if "idle" in chosen:
        stage.startObs(withOverlay=False)
        time.sleep(10)
        parts.measure(stage, "no overlay in OBS at all")
        stage.obs.stop()


def main():
    parser = argparse.ArgumentParser(description="Checks Plinkathon in a portable OBS.")
    parser.add_argument("--obs", required=True, type=Path, help="the portable OBS folder")
    parser.add_argument("--part", nargs="+", choices=partNames, default=partNames)
    parser.add_argument("--allow-websocket", action="store_true", help="turn the OBS WebSocket server on even if Windows will ask about its firewall")
    parser.add_argument("--out", type=Path, help="where the pictures go")
    options = parser.parse_args()
    obs = PortableObs(options.obs.resolve(), options.allow_websocket)
    shotsDir = options.out or Path(tempfile.mkdtemp(prefix="plinkathonObs"))
    shotsDir.mkdir(parents=True, exist_ok=True)
    print(f"OBS version {'.'.join(map(str, obs.version))}, WebSocket server {'on' if obs.hasServer else 'off'}, {obs.rules} firewall rules block this copy")
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as temp:
        (Path(temp) / "data").mkdir()
        with open(Path(temp) / "server.log", "wb") as logFile:
            stage = Stage(obs, Path(temp), shotsDir, logFile)
            try:
                stage.runServer()
                runAll(stage, options.part)
            except Exception as err:  # the summary still has to say how far it got
                report("the run reached its end", False, f"{type(err).__name__}: {err}")
            finally:
                obs.stop()
                stage.stopServer()
    print(f"firewall rules that block this copy at the end: {firewallRules(obs.exe)}")
    print(f"pictures in {shotsDir}")
    print(f"finished: {len(failures)} failed, {len(stage.skipped)} not checked")
    sys.exit(1 if failures else 0)


if __name__ == "__main__":
    main()
