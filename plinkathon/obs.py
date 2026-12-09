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
import uuid
from typing import Callable

import websockets

from .config import ObsSettings


def authString(password: str, salt: str, challenge: str) -> str:
    secret = base64.b64encode(hashlib.sha256((password + salt).encode()).digest()).decode()
    return base64.b64encode(hashlib.sha256((secret + challenge).encode()).digest()).decode()


class ObsClient:
    def __init__(self, getSettings: Callable[[], ObsSettings], onStatus: Callable[[str], None] | None = None):
        self.getSettings = getSettings
        self.onStatus = onStatus or (lambda status: None)
        self.status = "disabled"
        self.ws = None
        self.pending: dict[str, asyncio.Future] = {}
        self.reconnectEvent = asyncio.Event()
        self.lastText: dict[str, str] = {}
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
        self.lastText.clear()
        self.reconnectEvent.set()

    async def runForever(self) -> None:
        while True:
            cfg = self.getSettings()
            self.reconnectEvent.clear()
            if not cfg.enabled:
                self.setStatus("disabled")
                await self.reconnectEvent.wait()
                continue
            try:
                await self.session(cfg)
            except asyncio.CancelledError:
                raise
            except Exception as err:
                self.setStatus(f"error: {describeError(err)}")
            finally:
                self.ws = None
                for future in self.pending.values():
                    if not future.done():
                        future.set_exception(ConnectionError("OBS disconnected"))
                self.pending.clear()
            try:
                await asyncio.wait_for(self.reconnectEvent.wait(), timeout=5)
            except asyncio.TimeoutError:
                pass

    async def session(self, cfg: ObsSettings) -> None:
        self.setStatus("connecting")
        uri = f"ws://{cfg.host}:{cfg.port}"
        async with websockets.connect(uri, open_timeout=5, max_size=2**22) as ws:
            hello = json.loads(await asyncio.wait_for(ws.recv(), timeout=5))
            if hello.get("op") != 0:
                raise ConnectionError("unexpected first message from OBS")
            identify = {"rpcVersion": 1, "eventSubscriptions": 0}
            auth = hello["d"].get("authentication")
            if auth:
                if not cfg.password:
                    raise PermissionError("OBS wants a password")
                identify["authentication"] = authString(cfg.password, auth["salt"], auth["challenge"])
            await ws.send(json.dumps({"op": 1, "d": identify}))
            identified = json.loads(await asyncio.wait_for(ws.recv(), timeout=5))
            if identified.get("op") != 2:
                raise PermissionError("OBS rejected the login")
            self.ws = ws
            self.setStatus("connected")
            reader = asyncio.create_task(self.readLoop(ws))
            try:
                version = await self.request("GetVersion")
                self.obsVersion = (version or {}).get("obsVersion")
                reconnectWait = asyncio.create_task(self.reconnectEvent.wait())
                await asyncio.wait({reader, reconnectWait}, return_when=asyncio.FIRST_COMPLETED)
                reconnectWait.cancel()
                if reader.done() and reader.exception():
                    raise reader.exception()
            finally:
                reader.cancel()

    async def readLoop(self, ws) -> None:
        async for raw in ws:
            msg = json.loads(raw)
            if msg.get("op") == 7:
                data = msg["d"]
                future = self.pending.pop(data.get("requestId"), None)
                if future and not future.done():
                    future.set_result(data)
        raise ConnectionError("OBS closed the connection")

    async def request(self, requestType: str, requestData: dict | None = None, timeout: float = 3) -> dict | None:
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
            data = await asyncio.wait_for(future, timeout=timeout)
        except Exception:
            self.pending.pop(requestId, None)
            return None
        status = data.get("requestStatus", {})
        if not status.get("result"):
            return {"error": status.get("comment") or f"code {status.get('code')}"}
        return data.get("responseData") or {}

    # helpers used by the engine

    async def setText(self, sourceName: str, text: str) -> None:
        if not sourceName or not self.connected or self.lastText.get(sourceName) == text:
            return
        self.lastText[sourceName] = text
        await self.request("SetInputSettings", {"inputName": sourceName, "inputSettings": {"text": text}})

    async def restartMedia(self, sourceName: str) -> None:
        if sourceName and self.connected:
            await self.request(
                "TriggerMediaInputAction",
                {"inputName": sourceName, "mediaAction": "OBS_WEBSOCKET_MEDIA_INPUT_ACTION_RESTART"},
            )

    async def broadcastCustomEvent(self, eventData: dict) -> None:
        """Other obs-websocket clients (Streamer.bot, SAMMI, Advanced Scene Switcher) receive this as CustomEvent."""
        if self.connected:
            await self.request("BroadcastCustomEvent", {"eventData": eventData})

    async def listInputs(self) -> list[dict]:
        data = await self.request("GetInputList")
        if not data or "error" in data:
            return []
        return [{"name": i.get("inputName"), "kind": i.get("inputKind")} for i in data.get("inputs", [])]


def describeError(err: Exception) -> str:
    if isinstance(err, (ConnectionRefusedError, OSError)) and not isinstance(err, PermissionError):
        return "can't reach OBS. Is it open with the WebSocket server on?"
    if isinstance(err, asyncio.TimeoutError):
        return "OBS didn't answer in time"
    return str(err) or err.__class__.__name__
