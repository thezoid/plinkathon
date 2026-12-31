# SPDX-License-Identifier: AGPL-3.0-or-later
"""A portable OBS that a script can start, look into and close again. Used by tests/checkObs.py.

OBS reads everything it needs from files written before the start, so no window has to be clicked. It runs from its own
folder with --portable, never records or streams, and is closed through the handle of the process that was started.
"""

import base64
import json
import shutil
import struct
import subprocess
import threading
import time
import urllib.request
import uuid
import zlib
from collections import Counter

from websockets.exceptions import ConnectionClosed
from websockets.sync.client import connect

from obsWindows import askToClose, fileVersion, firewallRules, killWithMe, processes, windowsOf
from plinkathon.obs import authString

name = "plinkathonCheck"  # the profile and the scene collection
sceneName = "Board"
overlaySize = (640, 900)
startLimitS = 120
sessionEvents = 1 << 0 | 1 << 3 | 1 << 8 | 1 << 16  # general, inputs, media, sound levels


def waitUntil(check, seconds, step=0.25):
    end = time.time() + seconds
    while time.time() < end:
        if check():
            return True
        time.sleep(step)
    return False


class ObsSession:
    """One obs-websocket session of the script's own, next to the one Plinkathon opens."""

    def __init__(self, port, password):
        self.ws = connect(f"ws://127.0.0.1:{port}", max_size=2**26, open_timeout=10)
        auth = json.loads(self.ws.recv(timeout=10))["d"]["authentication"]
        login = {"rpcVersion": 1, "eventSubscriptions": sessionEvents, "authentication": authString(password, auth["salt"], auth["challenge"])}
        self.ws.send(json.dumps({"op": 1, "d": login}))
        self.ws.recv(timeout=10)
        self.events, self.answers, self.isOpen = [], {}, True
        threading.Thread(target=self.read, daemon=True).start()

    def read(self):
        try:
            for raw in self.ws:
                message = json.loads(raw)
                if message["op"] == 5:
                    self.events.append((time.time(), message["d"]["eventType"], message["d"].get("eventData")))
                elif message["op"] == 7:
                    self.answers[message["d"]["requestId"]] = message["d"]
        except ConnectionClosed:
            pass  # OBS went away, which the script does on purpose
        self.isOpen = False

    def ask(self, kind, **data):
        requestId = uuid.uuid4().hex
        self.ws.send(json.dumps({"op": 6, "d": {"requestType": kind, "requestId": requestId, "requestData": data}}))
        if not waitUntil(lambda: requestId in self.answers or not self.isOpen, 20, 0.01) or requestId not in self.answers:
            raise RuntimeError(f"OBS did not answer {kind}")
        answer = self.answers.pop(requestId)
        if not answer["requestStatus"]["result"]:
            raise RuntimeError(f"{kind}: {answer['requestStatus']}")
        return answer.get("responseData") or {}

    def since(self, start, kind):
        return [data for at, eventType, data in list(self.events) if at >= start and eventType == kind]

    def loudest(self, start, source):
        """The highest level OBS metered for a source since then, 0 to 1."""
        levels = (item["inputLevelsMul"] for data in self.since(start, "InputVolumeMeters") for item in data["inputs"] if item["inputName"] == source)
        return max((channel[1] for channels in levels for channel in channels), default=0)

    def text(self, source):
        return self.ask("GetInputSettings", inputName=source)["inputSettings"].get("text")


class PageSession:
    """The overlay page inside OBS, through its browser's debugging port (127.0.0.1 only)."""

    def __init__(self, port, path):
        with urllib.request.urlopen(f"http://127.0.0.1:{port}/json/list", timeout=10) as answer:
            target = next(t for t in json.loads(answer.read()) if path in t["url"])
        self.ws, self.lastId, self.events = connect(target["webSocketDebuggerUrl"], max_size=2**26), 0, []

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.ws.close()

    def call(self, method, **params):
        self.lastId += 1
        self.ws.send(json.dumps({"id": self.lastId, "method": method, "params": params}))
        while True:
            message = json.loads(self.ws.recv(timeout=20))
            if message.get("id") == self.lastId:
                return message.get("result", {})
            self.events.append(message)

    def evaluate(self, script):
        answer = self.call("Runtime.evaluate", expression=script, returnByValue=True)
        if "exceptionDetails" in answer:
            raise RuntimeError(f"in the page: {answer['exceptionDetails']}")
        return answer["result"].get("value")

    def complaints(self):
        """Console warnings and errors, and errors nothing caught, since Runtime.enable. OBS's log leaves the warnings out."""
        self.evaluate("0")  # reads what is waiting
        calls = [m["params"] for m in self.events if m.get("method") == "Runtime.consoleAPICalled"]
        lines = [str([a.get("value") or a.get("description") for a in c["args"]]) for c in calls if c["type"] in ("warning", "error", "assert")]
        return lines + [str(m["params"]["exceptionDetails"]) for m in self.events if m.get("method") == "Runtime.exceptionThrown"]


def collection(overlayPort, throwPort, withOverlay):
    """The scene: the overlay as the guide sets it up, and a page that throws, to prove the log is being read."""
    page = lambda port, path, size: {"url": f"http://127.0.0.1:{port}{path}", "width": size[0], "height": size[1], "reroute_audio": True}
    sources = [("Thrower", page(throwPort, "/throw", (200, 100)))]
    if withOverlay:
        sources.append(("Overlay", page(overlayPort, "/overlay", overlaySize)))
    items = [{"name": n, "visible": True, "id": i + 1, "pos": {"x": 0.0, "y": 0.0}, "scale": {"x": 1.0, "y": 1.0}, "align": 5} for i, (n, _) in enumerate(sources)]
    scene = {"id": "scene", "name": sceneName, "settings": {"id_counter": len(items), "items": items}}
    return {"name": name, "current_scene": sceneName, "current_program_scene": sceneName, "scene_order": [{"name": sceneName}],
            "sources": [scene] + [{"id": "browser_source", "name": n, "settings": s} for n, s in sources]}


class PortableObs:
    def __init__(self, folder, allowWebsocket=False):
        self.folder, self.exe = folder, folder / "bin" / "64bit" / "obs64.exe"
        if not (folder / "portable_mode.txt").is_file() or not self.exe.is_file():
            raise SystemExit(f"{folder} is not a portable OBS: it needs portable_mode.txt and bin/64bit/obs64.exe")
        self.config = folder / "config" / "obs-studio"
        if self.config.exists() and not (self.config / "basic" / "profiles" / name).is_dir():
            raise SystemExit(f"{self.config} holds someone's OBS settings, and this script replaces them. Use a fresh copy of OBS.")
        self.version = fileVersion(self.exe)
        self.rules = firewallRules(self.exe)
        self.hasServer = allowWebsocket or self.rules > 0
        self.password = "madeUp-" + uuid.uuid4().hex[:12]
        self.process = self.job = self.session = None

    def writeFiles(self, scenes, serverPort):
        """On every start, because OBS rewrites its own on exit. The high numbers keep its first-run and news windows away."""
        number = self.version[0] << 24 | self.version[1] << 16 | self.version[2]
        ini = f"""[General]\nFirstRun=true\nLastVersion={number}\nEnableAutoUpdates=false\nInfoLastVersion={number << 16}\nInfoIncrement=9999\nConfirmOnExit=false\n
[Basic]\nProfile={name}\nProfileDir={name}\nSceneCollection={name}\nSceneCollectionFile={name}\n
[BasicWindow]\nSysTrayEnabled=true\nSysTrayWhenStarted=true\nSysTrayMinimizeToTray=true\n"""
        video = "[Video]\nBaseCX=1280\nBaseCY=1000\nOutputCX=1280\nOutputCY=1000\nFPSType=0\nFPSCommon=60\n"
        server = {"first_load": False, "server_enabled": self.hasServer, "server_port": serverPort, "alerts_enabled": False, "auth_required": True, "server_password": self.password}
        files = {
            "global.ini": ini, "user.ini": ini, "plugin_config/obs-websocket/config.json": json.dumps(server),
            f"basic/profiles/{name}/basic.ini": f"[General]\nName={name}\n\n{video}\n[Audio]\nSampleRate=48000\nChannelSetup=Stereo\n",
            f"basic/scenes/{name}.json": json.dumps(scenes),
        }
        shutil.rmtree(self.folder / "config", ignore_errors=True)
        for relative, text in files.items():
            path = self.config / relative
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text, encoding="utf-8")

    def setCaptureAside(self):
        """win-capture copies its hook files to a folder all programs share, and nothing here captures a window."""
        aside = self.folder / "notLoaded"
        for path in (self.folder / "obs-plugins/64bit/win-capture.dll", self.folder / "core/win-capture"):
            if path.exists():
                aside.mkdir(exist_ok=True)
                path.rename(aside / path.name)

    def start(self, scenes, serverPort, debugPort=None):
        running = [p for p in processes() if p[2].lower() in ("obs64.exe", "obs-browser-page.exe")]
        if running:
            raise SystemExit(f"An OBS is running. Close it first, this script never does that: {running}")
        self.setCaptureAside()
        self.writeFiles(scenes, serverPort)
        flags = ["--portable", "--minimize-to-tray", "--disable-updater", "--disable-missing-files-check", "--only-bundled-plugins"]
        flags += [f"--remote-debugging-port={debugPort}"] if debugPort else []
        quiet = {stream: subprocess.DEVNULL for stream in ("stdin", "stdout", "stderr")}
        self.process = subprocess.Popen([str(self.exe), *flags], cwd=str(self.exe.parent), **quiet)
        self.job = killWithMe(self.process)
        if self.hasServer:
            self.session = self.connect(serverPort)

    def connect(self, port):
        """The port answers before OBS is ready, so this waits until a request works."""
        last, end = None, time.time() + startLimitS
        while time.time() < end and self.process.poll() is None:
            try:
                session = ObsSession(port, self.password)
                session.ask("GetSceneList")
                return session
            except Exception as err:
                last = err
                time.sleep(1)
        raise RuntimeError(f"OBS was not ready ({last}). Its windows: {[x[1:] for x in windowsOf(self.process.pid) if x[3]]}")

    def stop(self):
        """Close it like a person would. True when it ended by itself."""
        if self.process is None:
            return True
        for handle, className, title, _, hasOwner in windowsOf(self.process.pid):
            if title.startswith("OBS ") and className.startswith("Qt") and not hasOwner:
                askToClose(handle)
        isClean = waitUntil(lambda: self.process.poll() is not None, 60)
        if not isClean:
            self.process.kill()
            self.process.wait()
        waitUntil(lambda: not self.browserPids(), 30)
        self.process = self.session = None
        return isClean

    def browserPids(self):
        """Matched by name and parent: Windows reuses process ids, so the parent alone finds strangers."""
        return [pid for pid, parent, exe in processes() if parent == self.process.pid and exe.lower() == "obs-browser-page.exe"]

    def log(self):
        logs = sorted((self.config / "logs").glob("*.txt"), key=lambda p: p.stat().st_mtime)
        return logs[-1].read_text(encoding="utf-8", errors="replace").splitlines() if logs else []

    def consoleLines(self, source):
        return [line for line in self.log() if f"[obs-browser: '{source}']" in line]


def pngPixels(data):
    """Width, height and RGBA bytes of an 8-bit RGBA PNG."""
    position, packed = 8, b""
    while position < len(data):
        size, kind = struct.unpack(">I4s", data[position:position + 8])
        body = data[position + 8:position + 8 + size]
        if kind == b"IHDR":
            width, height, depth, color = struct.unpack(">IIBB", body[:10])
        packed += body if kind == b"IDAT" else b""
        position += size + 12
    if (depth, color) != (8, 6):
        raise RuntimeError(f"the picture has no alpha channel (depth {depth}, type {color})")
    raw, stride = zlib.decompress(packed), width * 4
    rows, previous = [], bytearray(stride)
    for y in range(height):
        start = y * (stride + 1)
        previous = unfilter(raw[start], bytearray(raw[start + 1:start + 1 + stride]), previous)
        rows.append(previous)
    return width, height, b"".join(rows)


def unfilter(kind, line, above):
    for x in range(len(line) if kind else 0):
        left, up, corner = (line[x - 4] if x >= 4 else 0), above[x], (above[x - 4] if x >= 4 else 0)
        if kind == 4:
            guess = left + up - corner
            add = min((abs(guess - left), 0, left), (abs(guess - up), 1, up), (abs(guess - corner), 2, corner))[2]
        else:
            add = {1: left, 2: up, 3: (left + up) >> 1}[kind]
        line[x] = (line[x] + add) & 255
    return line


def clearShare(png):
    """The share of fully transparent pixels, 0 to 1."""
    width, height, pixels = pngPixels(png)
    return Counter(pixels[3::4])[0] / (width * height)


def fromDataUrl(text):
    return base64.b64decode(text.split(",", 1)[-1])
