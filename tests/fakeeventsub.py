# SPDX-License-Identifier: AGPL-3.0-or-later
"""A fake Twitch EventSub WebSocket server for tests. Not collected by pytest (no test_ prefix).

It sends a session_welcome to each new connection, sends notifications when the test asks, and
closes with 4001 if the client ever sends a frame (Twitch does the same), which proves the client is silent.
"""

import asyncio
import json
import threading
import uuid
from datetime import datetime, timezone

import websockets


def now() -> str:
    return datetime.now(timezone.utc).isoformat()


class FakeEventSub:
    """`keepaliveS` makes it send a session_keepalive on every connection at that interval (None: never).

    A connection to a path starting with /reconnect is a hand-off target: it gets a welcome after
    `reconnectWelcomeDelayS`, or none at all when `welcomeOnReconnect` is False.
    """

    def __init__(
        self,
        keepaliveSeconds: int = 10,
        keepaliveS: float | None = None,
        welcomeOnReconnect: bool = True,
        reconnectWelcomeDelayS: float = 0.0,
        refuse: bool = False,
    ):
        self.keepaliveSeconds = keepaliveSeconds
        self.keepaliveS = keepaliveS
        self.welcomeOnReconnect = welcomeOnReconnect
        self.reconnectWelcomeDelayS = reconnectWelcomeDelayS
        self.refuse = refuse  # close every connection at once, like a Twitch that cannot be used (a refused port is slow on Windows)
        self.keepalivesSent = 0
        self.paths: list[str] = []  # the path each connection asked for, in order
        self.sessionIds: list[str] = []
        self.sockets: list = []  # every connection so far, newest last
        self.connections = 0  # how many connections were ever opened
        self.silenced: set = set()  # sockets that stay open but send no more keepalives
        self.received: list = []
        self.closedCount = 0  # connections that have ended
        self.server = None
        self.url = ""

    async def start(self) -> None:
        self.server = await websockets.serve(self.handle, "127.0.0.1", 0)
        self.url = f"ws://127.0.0.1:{self.server.sockets[0].getsockname()[1]}"

    async def handle(self, ws) -> None:
        sessionId = uuid.uuid4().hex
        self.sessionIds.append(sessionId)
        self.sockets.append(ws)
        self.connections += 1
        self.paths.append(ws.request.path)
        isReconnect = ws.request.path.startswith("/reconnect")
        keepalives = asyncio.create_task(self.keepAlive(ws)) if self.keepaliveS else None
        try:
            if self.refuse:
                await ws.close(1013, "try again later")
                return
            if not isReconnect or self.welcomeOnReconnect:
                await asyncio.sleep(self.reconnectWelcomeDelayS if isReconnect else 0)
                await ws.send(json.dumps(self.welcome(sessionId)))
            async for raw in ws:
                self.received.append(raw)
                await ws.close(4001, "Client sent inbound traffic")
                return
        except websockets.ConnectionClosed:
            pass  # the client went away, with or without a close frame
        finally:
            self.closedCount += 1
            if keepalives is not None:
                keepalives.cancel()

    async def keepAlive(self, ws) -> None:
        try:
            while True:
                await asyncio.sleep(self.keepaliveS)
                if ws not in self.silenced:
                    self.keepalivesSent += 1
                    await ws.send(json.dumps(self.frame("session_keepalive", {})))
        except websockets.ConnectionClosed:
            return

    def frame(self, messageType: str, payload: dict) -> dict:
        metadata = {"message_id": uuid.uuid4().hex, "message_type": messageType, "message_timestamp": now()}
        return {"metadata": metadata, "payload": payload}

    async def sendReconnect(self, url: str | None = None) -> None:
        """Tells the newest connection to move. The default target is this server with a /reconnect path."""
        url = url or f"{self.url}/reconnect?n={self.connections}"
        session = {"id": self.sessionIds[-1], "status": "reconnecting", "keepalive_timeout_seconds": None, "reconnect_url": url, "connected_at": now()}
        await self.sockets[-1].send(json.dumps(self.frame("session_reconnect", {"session": session})))

    async def closeWith(self, code: int) -> None:
        await self.sockets[-1].close(code, "fake close")

    async def sendRevocation(self, status: str) -> None:
        subscription = {"id": uuid.uuid4().hex, "status": status, "type": "channel.subscribe", "version": "1", "cost": 0}
        await self.sockets[-1].send(json.dumps(self.frame("revocation", {"subscription": subscription})))

    def silence(self) -> None:
        """The newest connection stays open but stops its keepalives: the silent drop Twitch warns about."""
        self.silenced.add(self.sockets[-1])

    def welcome(self, sessionId: str) -> dict:
        metadata = {"message_id": uuid.uuid4().hex, "message_type": "session_welcome", "message_timestamp": now()}
        session = {"id": sessionId, "status": "connected", "connected_at": now(), "keepalive_timeout_seconds": self.keepaliveSeconds, "reconnect_url": None}
        return {"metadata": metadata, "payload": {"session": session}}

    async def notify(self, subscriptionType: str, event: dict, messageId: str | None = None, socket: int = -1) -> str:
        """Sends a notification to the newest connection (or the one at index `socket`) and returns its message id."""
        messageId = messageId or uuid.uuid4().hex
        await self.sockets[socket].send(json.dumps(self.envelope(subscriptionType, event, messageId)))
        return messageId

    def envelope(self, subscriptionType: str, event: dict, messageId: str) -> dict:
        metadata = {
            "message_id": messageId,
            "message_type": "notification",
            "message_timestamp": now(),
            "subscription_type": subscriptionType,
            "subscription_version": "1",
        }
        subscription = {
            "id": uuid.uuid4().hex,
            "status": "enabled",
            "type": subscriptionType,
            "version": "1",
            "cost": 0,
            "condition": {"broadcaster_user_id": event.get("broadcaster_user_id", "1337")},
            "transport": {"method": "websocket", "session_id": self.sessionIds[-1]},
            "created_at": now(),
        }
        return {"metadata": metadata, "payload": {"subscription": subscription, "event": event}}

    async def stop(self) -> None:
        self.server.close()
        await self.server.wait_closed()


class ThreadedEventSub:
    """A FakeEventSub on its own event loop in a daemon thread.

    TestClient runs the app on a loop in another thread, so a server started on the test's loop
    could not be reached from it. This one can. Read its lists freely; call notify and stop from the test.
    """

    def __init__(self, keepaliveS: float | None = None):
        self.fake = FakeEventSub(keepaliveS=keepaliveS)
        self.loop = asyncio.new_event_loop()
        self.thread = threading.Thread(target=self.loop.run_forever, daemon=True)

    @property
    def url(self) -> str:
        return self.fake.url

    def call(self, coroutine, seconds: float = 5.0):
        return asyncio.run_coroutine_threadsafe(coroutine, self.loop).result(seconds)

    def notify(self, subscriptionType: str, event: dict, messageId: str | None = None) -> str:
        return self.call(self.fake.notify(subscriptionType, event, messageId))

    def silence(self) -> None:
        self.loop.call_soon_threadsafe(self.fake.silence)

    def stop(self) -> None:
        self.call(self.fake.stop())
        self.loop.call_soon_threadsafe(self.loop.stop)
        self.thread.join(5.0)
        self.loop.close()


def runInThread(keepaliveS: float | None = None) -> ThreadedEventSub:
    threaded = ThreadedEventSub(keepaliveS)
    threaded.thread.start()
    threaded.call(threaded.fake.start())
    return threaded
