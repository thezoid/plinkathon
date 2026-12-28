# SPDX-License-Identifier: AGPL-3.0-or-later
"""Minimal obs-websocket v5 client (OBS 28+ has the server built in).

Protocol: server sends Hello (op 0), we send Identify (op 1) with the auth
string, server answers Identified (op 2). Requests are op 6, responses op 7.
"""

from __future__ import annotations

import asyncio
import base64
import hashlib
import json
import time
import uuid
from typing import Awaitable, Callable

import websockets

from .config import ObsSettings


def authString(password: str, salt: str, challenge: str) -> str:
    secret = base64.b64encode(hashlib.sha256((password + salt).encode()).digest()).decode()
    return base64.b64encode(hashlib.sha256((secret + challenge).encode()).digest()).decode()


retrySeconds = 5  # between attempts to reach OBS
answerSeconds = 3  # how long OBS has to answer one request
openSeconds = 5  # how long OBS has to open the connection
retryWaitSeconds = 8  # how long a button press waits for its attempt to settle
authFailed = 4009  # the close code for a wrong password
missingSourceCodes = (600, 602)  # no source with that name, or the name of something that is not an input


class ObsError(Exception):
    """Its text is ready to show to the streamer."""


class LoginRefused(ObsError):
    """OBS wants another password. Trying again with the same settings cannot work, so the client waits for a person."""


class ObsClient:
    """One connection at a time. Everything that belongs to a connection (the action queue, the texts it was sent, the
    source problems it reported) starts empty with it and goes away with it, so nothing is replayed late."""

    def __init__(self, getSettings: Callable[[], ObsSettings], onStatus: Callable[[str], None] | None = None, onDetails: Callable[[], None] | None = None):
        self.getSettings = getSettings
        self.onStatus = onStatus or (lambda status: None)
        self.onDetails = onDetails or (lambda: None)  # the version or the source problems changed
        self.status = "disabled"
        self.ws = None
        self.pending: dict[str, asyncio.Future] = {}
        self.actions: asyncio.Queue | None = None
        self.reconnectEvent = asyncio.Event()
        self.lastText: dict[str, str] = {}
        self.sourceProblems: dict[str, str] = {}  # source name -> what to tell the streamer. Never goes over /ws.
        self.obsVersion: str | None = None

    def setStatus(self, status: str) -> None:
        if status != self.status:
            self.status = status
            self.onStatus(status)

    @property
    def connected(self) -> bool:
        return self.status == "connected"

    def reconnect(self) -> None:
        """Call after OBS settings change."""
        self.reconnectEvent.set()

    async def retry(self) -> None:
        """Try OBS now, for a button press. Returns once the attempt has worked or failed, or after a few seconds."""
        if self.connected or not self.getSettings().enabled:
            return
        if self.status != "connecting":
            self.reconnectEvent.set()
        end = time.monotonic() + retryWaitSeconds
        while (self.reconnectEvent.is_set() or self.status == "connecting") and time.monotonic() < end:  # set: an attempt with newer settings is next
            await asyncio.sleep(0.05)

    async def runForever(self) -> None:
        while True:
            cfg = self.getSettings()
            self.reconnectEvent.clear()
            pauseSeconds: float | None = retrySeconds
            if not cfg.enabled:
                self.setStatus("disabled")
                await self.reconnectEvent.wait()
                continue
            try:
                await self.session(cfg)
            except asyncio.CancelledError:
                raise
            except LoginRefused as err:
                self.setStatus(f"error: {err}")
                pauseSeconds = None  # until settings are saved or someone presses Fetch OBS sources
            except Exception as err:
                self.setStatus(f"error: {describeError(err)}")
            try:
                await asyncio.wait_for(self.reconnectEvent.wait(), timeout=pauseSeconds)
            except asyncio.TimeoutError:
                pass

    async def session(self, cfg: ObsSettings) -> None:
        self.setStatus("connecting")
        async with websockets.connect(f"ws://{cfg.host}:{cfg.port}", open_timeout=openSeconds, max_size=2**22, proxy=None) as ws:  # OBS is on this PC or the home network, never behind the system proxy
            await self.login(ws, cfg.password)
            self.ws, self.actions = ws, asyncio.Queue()
            self.enqueue(self.readVersion)
            self.enqueue(self.checkSources)
            self.setStatus("connected")
            tasks = [asyncio.create_task(work) for work in (self.readLoop(ws), self.workLoop(self.actions), self.reconnectEvent.wait())]
            try:
                done, _ = await asyncio.wait(tasks, return_when=asyncio.FIRST_COMPLETED)
                for task in done:
                    task.result()  # raises what ended the connection
                self.setStatus("connecting")  # new settings: closing the old connection can take a while
            finally:
                for task in tasks:
                    task.cancel()
                self.forgetConnection()

    async def login(self, ws, password: str) -> None:
        hello = json.loads(await asyncio.wait_for(ws.recv(), timeout=5))
        if hello.get("op") != 0:
            raise ObsError("something other than OBS answered on this port")
        identify = {"rpcVersion": 1, "eventSubscriptions": 0}
        auth = hello["d"].get("authentication")
        if auth:
            if not password:
                raise LoginRefused("OBS wants a password. Copy it from WebSocket Server Settings in OBS, then save. If you turned the password off in OBS, press Fetch OBS sources.")
            identify["authentication"] = authString(password, auth["salt"], auth["challenge"])
        await ws.send(json.dumps({"op": 1, "d": identify}))
        try:
            identified = json.loads(await asyncio.wait_for(ws.recv(), timeout=5))
        except websockets.ConnectionClosed as err:
            if err.rcvd and err.rcvd.code == authFailed:
                raise LoginRefused("OBS refused the password. Copy it again from WebSocket Server Settings in OBS, then save. If it is already right, press Fetch OBS sources.") from err
            raise
        if identified.get("op") != 2:
            raise ObsError("OBS did not accept the login")

    def forgetConnection(self) -> None:
        self.ws = self.actions = self.obsVersion = None
        self.lastText.clear()
        self.sourceProblems.clear()
        for future in self.pending.values():
            if not future.done():
                future.set_exception(ObsError("OBS closed the connection"))
        self.pending.clear()

    async def readLoop(self, ws) -> None:
        async for raw in ws:
            msg = json.loads(raw)
            if msg.get("op") == 7:
                data = msg["d"]
                future = self.pending.pop(data.get("requestId"), None)
                if future and not future.done():
                    future.set_result(data)
        raise ObsError("OBS closed the connection")

    def enqueue(self, action: Callable[..., Awaitable[None]], *args) -> None:
        """Do this after everything already asked for. Without a connection it is dropped: late is worse than never on stream."""
        if self.actions is not None:
            self.actions.put_nowait((action, args))

    async def workLoop(self, actions: asyncio.Queue) -> None:
        while True:
            action, args = await actions.get()
            await action(*args)

    async def request(self, requestType: str, requestData: dict | None = None) -> dict | None:
        if not self.ws:
            return None
        requestId = uuid.uuid4().hex
        future = asyncio.get_running_loop().create_future()
        self.pending[requestId] = future
        payload = {"op": 6, "d": {"requestType": requestType, "requestId": requestId}}
        if requestData is not None:
            payload["d"]["requestData"] = requestData
        try:
            await self.ws.send(json.dumps(payload))
            data = await asyncio.wait_for(future, timeout=answerSeconds)
        except Exception:
            self.pending.pop(requestId, None)
            return None
        status = data.get("requestStatus", {})
        if not status.get("result"):
            return {"error": status.get("comment") or f"code {status.get('code')}", "code": status.get("code")}
        return data.get("responseData") or {}

    # actions: the engine passes these to enqueue

    async def readVersion(self) -> None:
        self.obsVersion = (await self.request("GetVersion") or {}).get("obsVersion")
        self.onDetails()

    async def setText(self, sourceName: str, text: str) -> None:
        if self.lastText.get(sourceName) == text:
            return
        self.lastText.pop(sourceName, None)  # without an answer we can't know which text OBS shows
        reply = await self.request("SetInputSettings", {"inputName": sourceName, "inputSettings": {"text": text}})
        if self.noteReply(sourceName, reply):
            self.lastText[sourceName] = text

    async def restartMedia(self, sourceName: str) -> None:
        action = {"inputName": sourceName, "mediaAction": "OBS_WEBSOCKET_MEDIA_INPUT_ACTION_RESTART"}
        self.noteReply(sourceName, await self.request("TriggerMediaInputAction", action))

    async def broadcastCustomEvent(self, eventData: dict) -> None:
        """Other obs-websocket clients (Streamer.bot, SAMMI, Advanced Scene Switcher) receive this as CustomEvent."""
        await self.request("BroadcastCustomEvent", {"eventData": eventData})

    # sources

    async def listInputs(self) -> list[dict] | None:
        """The inputs OBS has, or None when it did not say."""
        data = await self.request("GetInputList")
        if data is None or "error" in data:
            return None
        return [{"name": i.get("inputName"), "kind": i.get("inputKind")} for i in data.get("inputs", [])]

    async def checkSources(self) -> list[dict] | None:
        """Name a source that is not there now, and not only after the first landing. Returns what listInputs did."""
        inputs = await self.listInputs()
        if inputs is None:
            return None
        known, cfg = {i["name"] for i in inputs}, self.getSettings()
        for name in dict.fromkeys(filter(None, (cfg.lastDropTextSource, cfg.dropMediaSource, cfg.jackpotMediaSource))):
            if name not in known:
                self.setProblem(name, missingSource(name))
            elif self.sourceProblems.get(name) == missingSource(name):
                self.setProblem(name, None)
        return inputs

    def noteReply(self, sourceName: str, reply: dict | None) -> bool:
        """True when OBS did it. No answer says nothing about the source, so it changes no problem."""
        if reply is None:
            return False
        if "error" not in reply:
            self.setProblem(sourceName, None)
            return True
        isMissing = reply["code"] in missingSourceCodes
        self.setProblem(sourceName, missingSource(sourceName) if isMissing else f'OBS did not change "{sourceName}": {reply["error"]}')
        return False

    def setProblem(self, sourceName: str, problem: str | None) -> None:
        if self.sourceProblems.get(sourceName) == problem:
            return
        if problem is None:
            del self.sourceProblems[sourceName]
        else:
            self.sourceProblems[sourceName] = problem
        self.onDetails()


def missingSource(name: str) -> str:
    return f'OBS has no source named "{name}". Press Fetch OBS sources and pick it from the list.'


def describeError(err: Exception) -> str:
    """Our own sentences only: the status goes over the public /ws, and a library's text can quote the address."""
    if isinstance(err, ObsError):
        return str(err)
    if isinstance(err, websockets.ConnectionClosed):
        return "OBS closed the connection"
    if isinstance(err, (OSError, asyncio.TimeoutError)):
        return "can't reach OBS. Is it open with the WebSocket server on?"
    return f"can't talk to OBS ({type(err).__name__}). Check Host and Port."
