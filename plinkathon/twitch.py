# SPDX-License-Identifier: AGPL-3.0-or-later
"""The Twitch source: keeps one EventSub session alive and hands mapped events to the engine.

Shaped like ObsClient: a status word, a wake event and a run loop that never raises into the
engine. It builds InboundEvents only; it holds no timer state. Every status is one of a few
fixed words, never an error text, because the word goes out on the public /ws.
"""

from __future__ import annotations

import asyncio
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Callable

import httpx

from .config import Settings
from .events import InboundEvent
from .eventsub import EventSubSession, backoffDelay, createSubscription, subscriptionTypes
from .tokens import TokenSet, TokenStore
from .twitchauth import TwitchEndpoints, finishLogin, makeClient, revokeToken, startDevice, validateToken
from .twitchmap import TwitchMapper
from .twitchtokens import TokenUpkeep

statusWords = ("off", "connecting", "connected", "needsLogin", "error")
deadLogin = ("revoked", "forbidden")  # session ends that mean the saved login is no longer good


def nowMs() -> int:
    return int(time.time() * 1000)


def isoOf(ms: int) -> str:
    return datetime.fromtimestamp(ms / 1000, tz=timezone.utc).isoformat()


class TwitchLoginError(Exception):
    """A Connect that could not start. `code` is one of notConfigured, clientRejected, unreachable."""

    def __init__(self, code: str):
        super().__init__(code)
        self.code = code


class TwitchSource(TokenUpkeep):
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
        self.fileStuck = False  # tokens.json could not be deleted, so the run loop must not reload it
        self.mapper = TwitchMapper(getSettings)
        self.wake = asyncio.Event()
        self.httpClient: httpx.AsyncClient | None = None
        self.loginTask: asyncio.Task | None = None  # the device login that is waiting for the user
        self.refreshLock = asyncio.Lock()  # one refresh at a time: refresh tokens are single use
        self.attempt = 0  # failed attempts in a row; the backoff grows with it and a live session resets it
        self.live = False  # the current session got as far as its three subscriptions
        self.gapStart: int | None = None  # last frame time of a lost socket, until the next session is live
        self.gap: dict | None = None  # the last completed gap, in memory only

    @property
    def configured(self) -> bool:
        return bool(self.getSettings().twitch.clientId)

    def statusView(self) -> dict:
        view = {"status": self.status, "configured": self.configured}
        if self.gap is not None:
            view["gap"] = self.gap
        return view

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
        self.stopLogin()
        self.clearStore()  # a file that stays is discarded by the next load: it holds the old Client ID
        self.tokens = None
        self.loginLost = hadLogin
        self.gap = self.gapStart = None
        self.setStatus("needsLogin" if hadLogin and newId else "off")
        self.wake.set()

    def clearStore(self) -> bool:
        """Deletes tokens.json. A locked file is logged with a fixed line, never raised; True when it is gone."""
        try:
            self.store.clear()
        except OSError:
            print("[plinkathon] Twitch: tokens.json could not be deleted. Close any program using it, or delete it by hand.")
            self.fileStuck = True
            return False
        self.fileStuck = False
        return True

    def stopLogin(self) -> asyncio.Task | None:
        """Cancels a waiting login and returns its task so a caller can wait for it to end."""
        task, self.loginTask = self.loginTask, None
        if task is None or task.done():
            return None
        task.cancel()
        return task

    async def startLogin(self) -> dict:
        """Starts a device login. Only the user code, link and lifetime leave; the device code stays here."""
        clientId = self.getSettings().twitch.clientId
        if not clientId:
            raise TwitchLoginError("notConfigured")
        code, device = await startDevice(self.http(), self.endpoints, clientId)
        if device is None:
            raise TwitchLoginError(code)
        self.stopLogin()  # a new Connect replaces a login that is still waiting
        if self.tokens is None:
            self.setStatus("connecting")
        self.loginTask = asyncio.create_task(self.completeLogin(device, clientId))
        return {"userCode": device.userCode, "verificationUri": device.verificationUri, "expiresIn": device.expiresIn}

    async def completeLogin(self, device, clientId: str) -> None:
        """Waits for the approval, then saves the login and wakes the run loop. Never raises into the loop."""
        try:
            result = await finishLogin(self.http(), self.endpoints, clientId, device, clock=self.clock)
        except asyncio.CancelledError:
            raise
        except Exception:
            result = "ended"
        if isinstance(result, TokenSet):
            try:
                self.store.save(result)
            except OSError:
                print("[plinkathon] Twitch: the login could not be saved. Check the data folder is writable, then connect again.")
                self.setStatus("error")
                return
            self.tokens = result
            self.fileStuck = False  # the save replaced whatever was left
            self.loginLost = False
            self.wake.set()
        elif self.tokens is None:
            self.setStatus("needsLogin" if self.loginLost and clientId else "off")  # off: the card says "Login not finished"

    async def disconnect(self) -> None:
        """Cancel login or sign out. Safe to repeat. The file goes first, so a failed revoke leaves nothing behind."""
        task = self.stopLogin()
        if task is not None:
            await asyncio.gather(task, return_exceptions=True)
        if not self.clearStore() and self.tokens is not None:  # still signed in: nothing changed, so Disconnect can be pressed again
            raise OSError("tokens.json could not be deleted")  # with no tokens the stale file is covered by fileStuck, so finish in memory
        dropped, self.tokens = self.tokens, None
        self.loginLost = False
        self.gap = self.gapStart = None
        self.setStatus("off")
        self.wake.set()  # the run loop ends its session at once
        if dropped is not None:
            await self.revokeQuietly(dropped)

    async def revokeQuietly(self, dropped: TokenSet) -> None:
        try:
            await revokeToken(self.http(), self.endpoints, dropped.clientId, dropped.accessToken)
        except Exception:
            return

    async def runForever(self) -> None:
        while True:
            self.wake.clear()
            try:
                await self.cycle()
            except asyncio.CancelledError:
                raise
            except Exception:
                self.setStatus("error")
                await self.backoff()

    async def cycle(self) -> None:
        clientId = self.getSettings().twitch.clientId
        if self.tokens is None and not self.fileStuck:
            self.tokens = self.store.load(clientId)
            self.loginLost = self.loginLost or self.store.discarded
        if self.tokens is None:
            self.setStatus("needsLogin" if self.loginLost and clientId else "off")
            await self.wake.wait()
            return
        if self.status != "error":
            self.setStatus("connecting")
        if await self.checkedTokens() is not None:
            self.afterSession(await self.runSession())
        await self.backoff()

    async def validateLoop(self) -> None:
        """Twitch wants the token validated every hour. A 401 refreshes and the live socket stays up."""
        while True:
            await asyncio.sleep(self.endpoints.timings.validateIntervalS)
            tokens = self.tokens
            if tokens is None:
                return
            state, _ = await validateToken(self.http(), self.endpoints, tokens.accessToken)
            if state == "invalid":
                await self.freshTokens(tokens.accessToken)

    def afterSession(self, end) -> None:
        """A session that ended after being live is a drop (connecting, gap starts); one that never got live is an error."""
        wasLive, self.live = self.live, False
        if end is None or self.tokens is None:
            return
        if wasLive and self.gapStart is None:
            self.gapStart = end.lastMessageAt
        if end.reason in deadLogin:
            self.endLogin()
        elif end.reason != "refreshFailed":  # a failed refresh already chose its status
            self.setStatus("connecting" if wasLive and end.reason == "lost" else "error")

    def endLogin(self) -> None:
        """The login is dead: delete it and ask for a new one. The run loop then waits for a login, not a retry."""
        self.clearStore()  # a file that stays is not reloaded (fileStuck) and is replaced by the next login
        self.tokens = None
        self.loginLost = True
        self.setStatus("needsLogin")
        self.wake.set()

    async def backoff(self) -> None:
        delay = backoffDelay(self.attempt, self.endpoints.timings)
        self.attempt += 1
        await self.pause(delay)

    async def pause(self, seconds: float) -> None:
        try:
            await asyncio.wait_for(self.wake.wait(), timeout=seconds)
        except asyncio.TimeoutError:
            pass

    async def runSession(self):
        """One EventSub session raced against wake, so a Client ID change ends the socket at once.

        The hourly validate runs beside it and ends with it.
        """
        session = EventSubSession(self.endpoints, self.subscribeAll, self.markConnected, self.onNotification, self.clock)
        tasks = [asyncio.create_task(session.run()), asyncio.create_task(self.wake.wait()), asyncio.create_task(self.validateLoop())]
        try:
            await asyncio.wait(tasks[:2], return_when=asyncio.FIRST_COMPLETED)
        finally:
            for task in tasks:
                task.cancel()
            await asyncio.gather(*tasks, return_exceptions=True)
        return tasks[0].result() if tasks[0].done() and not tasks[0].cancelled() else None

    async def subscribeAll(self, sessionId: str) -> str:
        """The three subscriptions. A 401 refreshes once and retries that one; a second 401 means the login is dead."""
        for kind in subscriptionTypes:
            tokens = self.tokens
            if tokens is None:
                return "refreshFailed"
            code = await self.createOne(tokens, kind, sessionId)
            if code == "unauthorized":
                tokens = await self.freshTokens(tokens.accessToken)
                if tokens is None:
                    return "refreshFailed"
                code = await self.createOne(tokens, kind, sessionId)
                code = "forbidden" if code == "unauthorized" else code
            if code != "ok":
                return code
        return "ok"

    async def createOne(self, tokens: TokenSet, kind: str, sessionId: str) -> str:
        return await createSubscription(self.http(), self.endpoints, tokens.clientId, tokens.accessToken, kind, tokens.userId, sessionId)

    def markConnected(self) -> None:
        if self.tokens is None:  # a Disconnect that landed during the handshake must stay off
            return
        self.live, self.attempt = True, 0
        if self.gapStart is not None:
            self.gap = {"start": isoOf(self.gapStart), "end": isoOf(self.clock())}
            self.gapStart = None
        self.setStatus("connected")

    def onNotification(self, subscriptionType: str, event: dict, messageId: str) -> None:
        mapped = self.mapper.interpret(subscriptionType, event, messageId, self.clock())
        if mapped is not None:
            self.handleEvent(mapped)
