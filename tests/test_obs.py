# SPDX-License-Identifier: AGPL-3.0-or-later
"""Talks to a fake obs-websocket v5 server to prove the handshake and requests work."""

import asyncio
import base64
import hashlib
import json

import websockets

from plinkathon.config import ObsSettings
from plinkathon.obs import ObsClient


def expectedAuth(password, salt, challenge):
    secret = base64.b64encode(hashlib.sha256((password + salt).encode()).digest()).decode()
    return base64.b64encode(hashlib.sha256((secret + challenge).encode()).digest()).decode()


async def fakeObs(received, password="hunter2"):
    salt, challenge = "saltySalt", "challengeMe"

    async def handler(ws):
        await ws.send(json.dumps({"op": 0, "d": {"rpcVersion": 1, "authentication": {"salt": salt, "challenge": challenge}}}))
        identify = json.loads(await ws.recv())
        if identify["d"].get("authentication") != expectedAuth(password, salt, challenge):
            await ws.close(4009, "Authentication failed")
            return
        await ws.send(json.dumps({"op": 2, "d": {"negotiatedRpcVersion": 1}}))
        async for raw in ws:
            msg = json.loads(raw)
            received.append(msg["d"])
            data = {"obsVersion": "31.0.0"} if msg["d"]["requestType"] == "GetVersion" else {}
            await ws.send(json.dumps({"op": 7, "d": {
                "requestType": msg["d"]["requestType"], "requestId": msg["d"]["requestId"],
                "requestStatus": {"result": True, "code": 100}, "responseData": data}}))

    return await websockets.serve(handler, "127.0.0.1", 0)


def testObsHandshakeAndSetText():
    async def scenario():
        received = []
        server = await fakeObs(received)
        port = server.sockets[0].getsockname()[1]
        cfg = ObsSettings(enabled=True, port=port, password="hunter2")
        client = ObsClient(lambda: cfg)
        runner = asyncio.create_task(client.runForever())
        for _ in range(50):
            if client.connected and client.obsVersion:
                break
            await asyncio.sleep(0.05)
        assert client.connected and client.obsVersion == "31.0.0"
        await client.setText("Timer", "1:00:00")
        await client.setText("Timer", "1:00:00")  # deduped, not resent
        sets = [r for r in received if r["requestType"] == "SetInputSettings"]
        assert len(sets) == 1 and sets[0]["requestData"]["inputSettings"]["text"] == "1:00:00"
        runner.cancel()
        server.close()

    asyncio.run(scenario())


def testObsWrongPasswordReportsError():
    async def scenario():
        server = await fakeObs([])
        port = server.sockets[0].getsockname()[1]
        cfg = ObsSettings(enabled=True, port=port, password="nope")
        client = ObsClient(lambda: cfg)
        runner = asyncio.create_task(client.runForever())
        for _ in range(50):
            if client.status.startswith("error"):
                break
            await asyncio.sleep(0.05)
        assert client.status.startswith("error")
        runner.cancel()
        server.close()

    asyncio.run(scenario())
