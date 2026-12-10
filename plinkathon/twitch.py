# SPDX-License-Identifier: AGPL-3.0-or-later
"""The Twitch source: keeps one EventSub session alive and hands mapped events to the engine.

Shaped like ObsClient: a status word, a wake event and a run loop that never raises into the
engine. It builds InboundEvents only; it holds no timer state. Every status is one of a few
fixed words, never an error text, because the word goes out on the public /ws.
"""

from __future__ import annotations

import asyncio
import time
from pathlib import Path
from typing import Callable

import httpx

from .config import Settings
from .events import InboundEvent
from .eventsub import EventSubSession, createSubscription, subscriptionTypes
from .tokens import TokenSet, TokenStore
from .twitchauth import TwitchEndpoints, makeClient
from .twitchmap import TwitchMapper

statusWords = ("off", "connecting", "connected", "needsLogin", "error")


def nowMs() -> int:
    return int(time.time() * 1000)


class TwitchSource:
    def __init__(
        self,
        root: Path,
        getSettings: Callable[[], Settings],
        handleEvent: Callable[[InboundEvent], str],
        onStatus: Callable[[str], None],
        endpoints: TwitchEndpoints | None = None,
        clock: Callable[[], int] = nowMs,
    ):
        self.getSettings = getSettings
        self.handleEvent = handleEvent
        self.onStatus = onStatus
        self.endpoints = endpoints or TwitchEndpoints()
        self.clock = clock
        self.status = "off"
        self.store = TokenStore(root / "tokens.json")
        self.tokens: TokenSet | None = None
        self.loginLost = False  # a login existed and is gone, so the status asks for a new one
        self.mapper = TwitchMapper(getSettings)
        self.wake = asyncio.Event()
        self.httpClient: httpx.AsyncClient | None = None

    @property
    def configured(self) -> bool:
        return bool(self.getSettings().twitch.clientId)

    def statusView(self) -> dict:
        return {"status": self.status, "configured": self.configured}

    def setStatus(self, word: str) -> None:
        if word != self.status:
            self.status = word
            self.onStatus(word)

    def http(self) -> httpx.AsyncClient:
        if self.httpClient is None:
            self.httpClient = makeClient(self.endpoints)
        return self.httpClient

    async def close(self) -> None:
        if self.httpClient is not None:
            await self.httpClient.aclose()
            self.httpClient = None

    def clientIdChanged(self, newId: str) -> None:
        """Tokens belong to the Client ID that issued them: a different one signs Twitch out."""
        hadLogin = self.tokens is not None or self.store.path.exists()
        self.store.clear()
        self.tokens = None
        self.loginLost = hadLogin
        self.setStatus("needsLogin" if hadLogin and newId else "off")
        self.wake.set()

    async def runForever(self) -> None:
        while True:
            self.wake.clear()
            try:
                await self.cycle()
            except asyncio.CancelledError:
                raise
            except Exception:
                self.setStatus("error")
                await self.pause(self.endpoints.timings.backoffBaseS)

    async def cycle(self) -> None:
        clientId = self.getSettings().twitch.clientId
        if self.tokens is None:
            self.tokens = self.store.load(clientId)
            self.loginLost = self.loginLost or self.store.discarded
        if self.tokens is None:
            self.setStatus("needsLogin" if self.loginLost and clientId else "off")
            await self.wake.wait()
            return
        if self.status != "error":
            self.setStatus("connecting")
        end = await self.runSession(self.tokens)
        if end is not None and self.tokens is not None:
            self.setStatus("error")
        await self.pause(self.endpoints.timings.backoffBaseS)

    async def pause(self, seconds: float) -> None:
        try:
            await asyncio.wait_for(self.wake.wait(), timeout=seconds)
        except asyncio.TimeoutError:
            pass

    async def runSession(self, tokens: TokenSet):
        """One EventSub session raced against wake, so a Client ID change ends the socket at once."""

        async def subscribe(sessionId: str) -> str:
            for kind in subscriptionTypes:
                code = await createSubscription(
                    self.http(), self.endpoints, tokens.clientId, tokens.accessToken, kind, tokens.userId, sessionId
                )
                if code != "ok":
                    return code
            return "ok"

        session = EventSubSession(
            self.endpoints, subscribe, lambda: self.setStatus("connected"), self.onNotification, self.clock
        )
        sessionTask = asyncio.create_task(session.run())
        wakeTask = asyncio.create_task(self.wake.wait())
        try:
            await asyncio.wait({sessionTask, wakeTask}, return_when=asyncio.FIRST_COMPLETED)
        finally:
            sessionTask.cancel()
            wakeTask.cancel()
            await asyncio.gather(sessionTask, wakeTask, return_exceptions=True)
        return sessionTask.result() if sessionTask.done() and not sessionTask.cancelled() else None

    def onNotification(self, subscriptionType: str, event: dict, messageId: str) -> None:
        mapped = self.mapper.interpret(subscriptionType, event, messageId, self.clock())
        if mapped is not None:
            self.handleEvent(mapped)
