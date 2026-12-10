# SPDX-License-Identifier: AGPL-3.0-or-later
"""A fake Twitch EventSub WebSocket server for tests. Not collected by pytest (no test_ prefix).

It sends a session_welcome to each new connection, sends notifications when the test asks, and
closes with 4001 if the client ever sends a frame (Twitch does the same), which proves the client is silent.
"""

import json
import uuid
from datetime import datetime, timezone

import websockets


def now() -> str:
    return datetime.now(timezone.utc).isoformat()


class FakeEventSub:
    def __init__(self, keepaliveSeconds: int = 10):
        self.keepaliveSeconds = keepaliveSeconds
        self.sessionIds: list[str] = []
        self.connections: list = []
        self.received: list = []
        self.server = None
        self.url = ""

    async def start(self) -> None:
        self.server = await websockets.serve(self.handle, "127.0.0.1", 0)
        self.url = f"ws://127.0.0.1:{self.server.sockets[0].getsockname()[1]}"

    async def handle(self, ws) -> None:
        sessionId = uuid.uuid4().hex
        self.sessionIds.append(sessionId)
        self.connections.append(ws)
        await ws.send(json.dumps(self.welcome(sessionId)))
        async for raw in ws:
            self.received.append(raw)
            await ws.close(4001, "Client sent inbound traffic")
            return

    def welcome(self, sessionId: str) -> dict:
        metadata = {"message_id": uuid.uuid4().hex, "message_type": "session_welcome", "message_timestamp": now()}
        session = {"id": sessionId, "status": "connected", "connected_at": now(), "keepalive_timeout_seconds": self.keepaliveSeconds, "reconnect_url": None}
        return {"metadata": metadata, "payload": {"session": session}}

    async def notify(self, subscriptionType: str, event: dict, messageId: str | None = None) -> str:
        """Sends a notification to the newest connection and returns its message id."""
        messageId = messageId or uuid.uuid4().hex
        await self.connections[-1].send(json.dumps(self.envelope(subscriptionType, event, messageId)))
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
