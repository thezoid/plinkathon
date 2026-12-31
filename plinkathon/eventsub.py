# SPDX-License-Identifier: AGPL-3.0-or-later
"""One Twitch EventSub WebSocket session: connect, subscribe right after the welcome, read until it ends.

The client never sends a frame. Twitch closes the socket with 4001 on any client traffic other
than a Pong, so the library's own pings are off and Twitch's keepalive messages are the heartbeat.
"""

from __future__ import annotations

import asyncio
import json
import random
from contextlib import AsyncExitStack
from dataclasses import dataclass
from typing import Awaitable, Callable
from urllib.parse import urlsplit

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


def payloadOf(frame: dict) -> dict:
    payload = frame.get("payload")
    return payload if isinstance(payload, dict) else {}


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

    def open(self, url: str):
        """Library defaults for TLS. No library ping: Twitch closes the socket on any frame but a Pong."""
        return websockets.connect(url, open_timeout=self.endpoints.timings.welcomeTimeoutS, ping_interval=None, max_size=2**20)

    async def run(self) -> SessionEnd:
        """One fresh connection to the base URL and everything that follows, including hand-offs. Never raises."""
        try:
            async with AsyncExitStack() as stack:
                ws = await stack.enter_async_context(self.open(self.endpoints.eventSubUrl))
                return await self.converse(ws, stack)
        except asyncio.CancelledError:
            raise
        except Exception:
            return SessionEnd("lost", self.lastMessageAt)

    async def converse(self, ws, stack: AsyncExitStack) -> SessionEnd:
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
        return await self.readLoop(ws, stack, watchdog)

    async def readLoop(self, ws, stack: AsyncExitStack, watchdog: float) -> SessionEnd:
        """Until the socket is lost: a silent socket, a close of any code, a revocation or a failed hand-off ends it."""
        while True:
            try:
                frame = await asyncio.wait_for(self.receive(ws), watchdog)
            except (asyncio.TimeoutError, websockets.exceptions.ConnectionClosed):
                return SessionEnd("lost", self.lastMessageAt)
            kind = frame["metadata"].get("message_type")
            if kind == "notification":
                self.deliver(frame)
            elif kind == "revocation" and (end := self.revocationEnd(frame)) is not None:
                return end
            elif kind == "session_reconnect":
                ws = await self.followReconnect(ws, frame, stack)
                if ws is None:
                    return SessionEnd("lost", self.lastMessageAt)

    def revocationEnd(self, frame: dict) -> SessionEnd | None:
        """authorization_revoked and user_removed kill the login; version_removed is Twitch's problem, not the login's."""
        subscription = payloadOf(frame).get("subscription")
        status = subscription.get("status") if isinstance(subscription, dict) else None
        if status in ("authorization_revoked", "user_removed"):
            return SessionEnd("revoked", self.lastMessageAt)
        return SessionEnd("versionRemoved", self.lastMessageAt) if status == "version_removed" else None

    async def followReconnect(self, oldSocket, frame: dict, stack: AsyncExitStack):
        """The new socket, or None when the URL is not one to follow (T-06-14: the scheme must match the base URL's)."""
        session = payloadOf(frame).get("session")
        url = session.get("reconnect_url") if isinstance(session, dict) else None
        if not isinstance(url, str) or urlsplit(url).scheme != urlsplit(self.endpoints.eventSubUrl).scheme:
            return None
        return await self.handOff(oldSocket, url, stack)

    async def handOff(self, oldSocket, url: str, stack: AsyncExitStack):
        """Open the new socket and keep the old one reading until the new welcome. No subscriptions: they carry over."""
        newSocket = await stack.enter_async_context(self.open(url))
        welcome = asyncio.ensure_future(self.receive(newSocket))
        try:
            await self.passOn(welcome, oldSocket)
            frame = welcome.result() if welcome.done() else None
        finally:
            welcome.cancel()
        if frame is None or frame["metadata"].get("message_type") != "session_welcome":
            return None
        await oldSocket.close()
        return newSocket

    async def passOn(self, welcome: asyncio.Future, oldSocket) -> None:
        """Deliver what the old socket still sends until the new socket's welcome is in or welcomeTimeoutS has passed."""
        loop = asyncio.get_running_loop()
        deadline = loop.time() + self.endpoints.timings.welcomeTimeoutS
        old, oldOpen = None, True
        try:
            while not welcome.done() and (left := deadline - loop.time()) > 0:
                if old is None and oldOpen:
                    old = asyncio.ensure_future(self.receive(oldSocket))
                await asyncio.wait({welcome, old} if old else {welcome}, timeout=left, return_when=asyncio.FIRST_COMPLETED)
                if old is not None and old.done():
                    oldOpen, old = self.deliverFromOld(old), None
        finally:
            if old is not None:
                old.cancel()

    def deliverFromOld(self, read: asyncio.Future) -> bool:
        """Hands on a notification the old socket sent during a hand-off. False once that socket is closed."""
        if read.exception() is not None:
            return False
        frame = read.result()
        if frame["metadata"].get("message_type") == "notification":
            self.deliver(frame)
        return True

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
        event = payloadOf(frame).get("event")
        subscriptionType, messageId = metadata.get("subscription_type"), metadata.get("message_id")
        if not (isinstance(event, dict) and isinstance(subscriptionType, str) and isinstance(messageId, str)):
            return
        try:
            self.onNotification(subscriptionType, event, messageId)
        except Exception:  # one bad notification must not end the session; log a fixed line, never the content
            print("[plinkathon] Twitch: a notification could not be handled")
