# SPDX-License-Identifier: AGPL-3.0-or-later
"""One Twitch EventSub WebSocket session: connect, subscribe right after the welcome, read until it ends.

The client never sends a frame. Twitch closes the socket with 4001 on any client traffic other
than a Pong, so the library's own pings are off and Twitch's keepalive messages are the heartbeat.
"""

from __future__ import annotations

import asyncio
import json
import random
from dataclasses import dataclass
from typing import Awaitable, Callable

import httpx
import websockets

from .twitchauth import TwitchEndpoints, TwitchTimings

subscriptionTypes = ("channel.subscribe", "channel.subscription.gift", "channel.subscription.message")

statusCodes = {202: "ok", 409: "ok", 401: "unauthorized", 403: "forbidden", 400: "sessionGone", 429: "limited"}


async def createSubscription(
    http: httpx.AsyncClient,
    endpoints: TwitchEndpoints,
    clientId: str,
    accessToken: str,
    subscriptionType: str,
    broadcasterId: str,
    sessionId: str,
) -> str:
    """One create call. Returns ok, unauthorized, forbidden, sessionGone, limited or unreachable."""
    body = {
        "type": subscriptionType,
        "version": "1",
        "condition": {"broadcaster_user_id": broadcasterId},
        "transport": {"method": "websocket", "session_id": sessionId},
    }
    headers = {"Authorization": f"Bearer {accessToken}", "Client-Id": clientId}
    try:
        response = await http.post(endpoints.subscriptionsUrl, json=body, headers=headers)
    except (httpx.HTTPError, asyncio.TimeoutError):
        return "unreachable"
    return statusCodes.get(response.status_code, "unreachable")


def backoffDelay(attempt: int, timings: TwitchTimings, rand: Callable[[], float] = random.random) -> float:
    """Seconds to wait before retry number `attempt`: doubling from the base to the cap, scaled by 0.5 to 1.0 jitter."""
    ceiling = min(timings.backoffCapS, timings.backoffBaseS * 2 ** min(attempt, 30))
    return ceiling * (0.5 + 0.5 * rand())


@dataclass
class SessionEnd:
    reason: str
    lastMessageAt: int | None


class EventSubSession:
    def __init__(
        self,
        endpoints: TwitchEndpoints,
        subscribe: Callable[[str], Awaitable[str]],
        onLive: Callable[[], None],
        onNotification: Callable[[str, dict, str], None],
        clock: Callable[[], int],
    ):
        self.endpoints = endpoints
        self.subscribe = subscribe
        self.onLive = onLive
        self.onNotification = onNotification
        self.clock = clock
        self.lastMessageAt: int | None = None

    async def run(self) -> SessionEnd:
        timings = self.endpoints.timings
        try:
            async with websockets.connect(
                self.endpoints.eventSubUrl, open_timeout=timings.welcomeTimeoutS, ping_interval=None, max_size=2**20
            ) as ws:
                return await self.converse(ws)
        except asyncio.CancelledError:
            raise
        except Exception:
            return SessionEnd("lost", self.lastMessageAt)

    async def converse(self, ws) -> SessionEnd:
        timings = self.endpoints.timings
        welcome = await asyncio.wait_for(self.receive(ws), timings.welcomeTimeoutS)
        if welcome["metadata"].get("message_type") != "session_welcome":
            return SessionEnd("lost", self.lastMessageAt)
        session = welcome["payload"]["session"]
        code = await self.subscribe(session["id"])
        if code != "ok":
            return SessionEnd(code, self.lastMessageAt)
        self.onLive()
        watchdog = timings.watchdogS or (session.get("keepalive_timeout_seconds") or 10) + timings.keepaliveGraceS
        while True:
            try:
                frame = await asyncio.wait_for(self.receive(ws), watchdog)
            except (asyncio.TimeoutError, websockets.exceptions.ConnectionClosed):
                return SessionEnd("lost", self.lastMessageAt)
            if frame["metadata"].get("message_type") == "notification":
                self.deliver(frame)

    async def receive(self, ws) -> dict:
        """The next frame that is JSON with a metadata object, stamped with the time it arrived."""
        while True:
            raw = await ws.recv()
            self.lastMessageAt = self.clock()
            try:
                frame = json.loads(raw)
            except ValueError:
                continue
            if isinstance(frame, dict) and isinstance(frame.get("metadata"), dict):
                return frame

    def deliver(self, frame: dict) -> None:
        metadata = frame["metadata"]
        payload = frame.get("payload")
        event = payload.get("event") if isinstance(payload, dict) else None
        subscriptionType, messageId = metadata.get("subscription_type"), metadata.get("message_id")
        if not (isinstance(event, dict) and isinstance(subscriptionType, str) and isinstance(messageId, str)):
            return
        try:
            self.onNotification(subscriptionType, event, messageId)
        except Exception:  # one bad notification must not end the session; log a fixed line, never the content
            print("[plinkathon] Twitch: a notification could not be handled")
