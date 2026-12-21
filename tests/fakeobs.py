# SPDX-License-Identifier: AGPL-3.0-or-later
"""A fake obs-websocket v5 server: the real handshake, and answers a test can change while it runs.

The codes and texts are the ones OBS 30.2.3 gave on 2026-12-21.
"""

import asyncio
import base64
import hashlib
import json
import threading

import websockets

salt, challenge = "saltySalt", "challengeMe"


def expectedAuth(password):
    secret = base64.b64encode(hashlib.sha256((password + salt).encode()).digest()).decode()
    return base64.b64encode(hashlib.sha256((secret + challenge).encode()).digest()).decode()


class FakeObs:
    def __init__(self, password="hunter2", inputs=("Last drop", "Clip")):
        self.password = password
        self.inputs = list(inputs)
        self.logins = 0  # every Identify, right or wrong
        self.received = []  # each request's d, in order
        self.failures = {}  # requestType -> (code, comment)
        self.silent = set()  # request types that never get an answer
        self.delayS = 0.0  # before each answer
        self.open = set()
        self.server = None
        self.port = 0

    async def start(self, port=0):
        self.server = await websockets.serve(self.handle, "127.0.0.1", port)
        self.port = self.server.sockets[0].getsockname()[1]
        return self

    async def stop(self):
        self.server.close()
        await self.server.wait_closed()

    async def closeConnections(self):
        """What OBS does when it is closed."""
        for ws in list(self.open):
            await ws.close(1001, "Server stopping.")

    async def handle(self, ws):
        await ws.send(json.dumps({"op": 0, "d": {"rpcVersion": 1, "authentication": {"salt": salt, "challenge": challenge}}}))
        try:
            identify = json.loads(await ws.recv())
        except websockets.ConnectionClosed:
            return  # a client that has no password leaves here
        self.logins += 1
        if identify["d"].get("authentication") != expectedAuth(self.password):
            await ws.close(4009, "Authentication failed.")
            return
        await ws.send(json.dumps({"op": 2, "d": {"negotiatedRpcVersion": 1}}))
        self.open.add(ws)
        try:
            async for raw in ws:
                await self.answer(ws, json.loads(raw)["d"])
        finally:
            self.open.discard(ws)

    async def answer(self, ws, request):
        self.received.append(request)
        if request["requestType"] in self.silent:
            return
        await asyncio.sleep(self.delayS)
        code, comment = self.outcome(request)
        status = {"result": code == 100, "code": code, **({"comment": comment} if comment else {})}
        data = self.data(request["requestType"]) if code == 100 else None
        await ws.send(json.dumps({"op": 7, "d": {"requestType": request["requestType"], "requestId": request["requestId"], "requestStatus": status, "responseData": data}}))

    def outcome(self, request):
        if request["requestType"] in self.failures:
            return self.failures[request["requestType"]]
        name = request.get("requestData", {}).get("inputName")
        if name is not None and name not in self.inputs:
            return 600, f"No source was found by the name of `{name}`."
        return 100, None

    def data(self, requestType):
        if requestType == "GetVersion":
            return {"obsVersion": "30.2.3"}
        if requestType == "GetInputList":
            return {"inputs": [{"inputName": name, "inputKind": "text_gdiplus_v3"} for name in self.inputs]}
        return None

    def of(self, requestType):
        return [r.get("requestData") for r in list(self.received) if r["requestType"] == requestType]


class ThreadedObs(FakeObs):
    """The same server on its own thread, for tests and scripts that are not async."""

    def __enter__(self):
        self.loop = asyncio.new_event_loop()
        self.thread = threading.Thread(target=self.loop.run_forever, daemon=True)
        self.thread.start()
        self.run(self.start())
        return self

    def __exit__(self, *exc):
        self.run(self.stop())
        self.loop.call_soon_threadsafe(self.loop.stop)
        self.thread.join(timeout=5)
        self.loop.close()

    def run(self, coroutine):
        return asyncio.run_coroutine_threadsafe(coroutine, self.loop).result(timeout=10)
