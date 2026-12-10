# SPDX-License-Identifier: AGPL-3.0-or-later
"""The one seam for every Twitch HTTP call: endpoints, timings and the shared client.

Production uses the defaults. Tests swap the URLs, hand in an httpx.MockTransport and
set millisecond timings, so nothing in the suite reaches Twitch or sleeps for seconds.

The device login lives here too: start it, poll one request at a time, check the answer
with Twitch's validate call, and revoke on Disconnect. It is a Public client: no secret
is ever sent. Nothing here logs a code, a token, a link or an answer body.
"""

from __future__ import annotations

import asyncio
import time
from dataclasses import dataclass, field, replace
from typing import Callable

import httpx

from .tokens import TokenSet

# The only scope Plinkathon asks for: it reads who subscribed, nothing else.
scopes = "channel:read:subscriptions"
deviceGrant = "urn:ietf:params:oauth:grant-type:device_code"


@dataclass
class TwitchTimings:
    keepaliveGraceS: float = 5.0
    backoffBaseS: float = 1.0
    backoffCapS: float = 60.0
    welcomeTimeoutS: float = 10.0
    requestTimeoutS: float = 4.0
    validateIntervalS: float = 3600.0
    pollIntervalS: float | None = None
    slowDownStepS: float = 5.0
    watchdogS: float | None = None  # when set it replaces keepalive plus grace (tests only)


@dataclass
class TwitchEndpoints:
    deviceUrl: str = "https://id.twitch.tv/oauth2/device"
    tokenUrl: str = "https://id.twitch.tv/oauth2/token"
    validateUrl: str = "https://id.twitch.tv/oauth2/validate"
    revokeUrl: str = "https://id.twitch.tv/oauth2/revoke"
    subscriptionsUrl: str = "https://api.twitch.tv/helix/eventsub/subscriptions"
    eventSubUrl: str = "wss://eventsub.wss.twitch.tv/ws"
    transport: httpx.AsyncBaseTransport | None = None
    timings: TwitchTimings = field(default_factory=TwitchTimings)


def makeClient(endpoints: TwitchEndpoints) -> httpx.AsyncClient:
    """TLS verification stays at the library default."""
    return httpx.AsyncClient(transport=endpoints.transport, timeout=endpoints.timings.requestTimeoutS)


@dataclass
class DeviceStart:
    """What Twitch gave for a device login. The user code is part of the link, so neither is shown in repr."""

    deviceCode: str = field(repr=False)
    userCode: str = field(repr=False)
    verificationUri: str = field(repr=False)
    expiresIn: int
    interval: int


def epochMs() -> int:
    return int(time.time() * 1000)


async def postForm(http: httpx.AsyncClient, url: str, form: dict) -> httpx.Response | None:
    """A form POST that reports any transport failure or timeout as None."""
    try:
        return await http.post(url, data=form)
    except httpx.HTTPError:
        return None


def answerOf(response: httpx.Response) -> dict:
    """The JSON object in an answer, or an empty one when the body is anything else."""
    try:
        body = response.json()
    except ValueError:
        return {}
    return body if isinstance(body, dict) else {}


def readDevice(body: dict) -> DeviceStart | None:
    texts = [body.get("device_code"), body.get("user_code"), body.get("verification_uri")]
    expiresIn, interval = body.get("expires_in"), body.get("interval", 5)
    if not all(isinstance(text, str) and text for text in texts):
        return None
    if not isinstance(expiresIn, int) or not isinstance(interval, int) or isinstance(expiresIn, bool):
        return None
    return DeviceStart(texts[0], texts[1], texts[2], expiresIn, interval)


async def startDevice(http: httpx.AsyncClient, endpoints: TwitchEndpoints, clientId: str) -> tuple[str, DeviceStart | None]:
    """("ok", device), ("clientRejected", None) when Twitch refuses the Client ID, or ("unreachable", None)."""
    response = await postForm(http, endpoints.deviceUrl, {"client_id": clientId, "scopes": scopes})
    if response is None or response.status_code >= 500:
        return "unreachable", None
    if 400 <= response.status_code < 500:
        return "clientRejected", None
    device = readDevice(answerOf(response)) if response.status_code == 200 else None
    return ("ok", device) if device else ("unreachable", None)


def pollState(response: httpx.Response) -> str:
    """Twitch documents authorization_pending only. slow_down is the standard word (RFC 8628), assumed here (A3)."""
    code = response.status_code
    if code == 200:
        return "approved"
    if code >= 500:
        return "retry"
    if code != 400:
        return "ended"
    body = answerOf(response)
    word = body.get("message") or body.get("error")
    if word == "authorization_pending":
        return "pending"
    return "slowDown" if word == "slow_down" else "ended"


async def pollOnce(http: httpx.AsyncClient, endpoints: TwitchEndpoints, clientId: str, device: DeviceStart) -> tuple[str, dict | None]:
    """One poll of the token endpoint: approved, pending, slowDown, ended (give up) or retry (try again)."""
    form = {"client_id": clientId, "scopes": scopes, "device_code": device.deviceCode, "grant_type": deviceGrant}
    response = await postForm(http, endpoints.tokenUrl, form)
    if response is None:
        return "retry", None
    state = pollState(response)
    if state != "approved":
        return state, None
    body = answerOf(response)
    usable = isinstance(body.get("access_token"), str) and isinstance(body.get("refresh_token"), str)
    return ("approved", body) if usable else ("ended", None)


async def validateToken(http: httpx.AsyncClient, endpoints: TwitchEndpoints, accessToken: str) -> tuple[str, dict | None]:
    """Twitch's own check of a token: ("ok", answer), ("invalid", None) on a 401, else ("unreachable", None)."""
    try:
        response = await http.get(endpoints.validateUrl, headers={"Authorization": f"OAuth {accessToken}"})
    except httpx.HTTPError:
        return "unreachable", None
    if response.status_code == 401:
        return "invalid", None
    if response.status_code != 200:
        return "unreachable", None
    return "ok", answerOf(response)


def readRefresh(old: TokenSet, body: dict, now: int) -> TokenSet | None:
    """The tokens in a good refresh answer, keeping who they belong to. None when the answer lacks either token."""
    access, refresh = body.get("access_token"), body.get("refresh_token")
    if not (isinstance(access, str) and access and isinstance(refresh, str) and refresh):
        return None
    granted, lifetime = body.get("scope"), body.get("expires_in")
    seconds = lifetime if isinstance(lifetime, int) and not isinstance(lifetime, bool) else 0
    scopeList = [str(item) for item in granted] if isinstance(granted, list) else old.scopes
    return replace(old, accessToken=access, refreshToken=refresh, scopes=scopeList, obtainedAt=now, expiresAt=now + seconds * 1000)


async def refreshTokens(http: httpx.AsyncClient, endpoints: TwitchEndpoints, tokens: TokenSet, now: int | None = None) -> tuple[str, TokenSet | None]:
    """Trades the refresh token for a new pair. No secret: this is a Public client.

    ("ok", new tokens), ("rejected", None) on a 400 or 401 (the login is dead) or ("unreachable", None)
    for anything else, so a network blip never throws a login away.
    """
    form = {"client_id": tokens.clientId, "grant_type": "refresh_token", "refresh_token": tokens.refreshToken}
    response = await postForm(http, endpoints.tokenUrl, form)
    if response is None or response.status_code not in (200, 400, 401):
        return "unreachable", None
    if response.status_code != 200:
        return "rejected", None
    fresh = readRefresh(tokens, answerOf(response), epochMs() if now is None else now)
    return ("ok", fresh) if fresh is not None else ("unreachable", None)


async def revokeToken(http: httpx.AsyncClient, endpoints: TwitchEndpoints, clientId: str, accessToken: str) -> None:
    """Tells Twitch the token is no longer wanted. Best effort: every failure and every status is ignored."""
    try:
        await http.post(endpoints.revokeUrl, data={"client_id": clientId, "token": accessToken})
    except Exception:  # noqa: BLE001  Disconnect must never fail because of this call
        return


def belongsToLogin(info: dict, clientId: str) -> bool:
    """The answer names the saved Client ID, a real user and the one scope, or the login is not kept."""
    granted = info.get("scopes")
    return (
        info.get("client_id") == clientId
        and isinstance(info.get("user_id"), str)
        and bool(info["user_id"])
        and isinstance(granted, list)
        and scopes in granted
    )


async def keepLogin(http: httpx.AsyncClient, endpoints: TwitchEndpoints, clientId: str, body: dict, now: int) -> TokenSet | str:
    state, info = await validateToken(http, endpoints, body["access_token"])
    if state != "ok" or info is None or not belongsToLogin(info, clientId):
        return "rejected"
    lifetimeMs = int(body.get("expires_in") or 0) * 1000
    granted = body.get("scope")
    return TokenSet(
        clientId=clientId,
        userId=info["user_id"],
        login=str(info.get("login") or ""),
        accessToken=body["access_token"],
        refreshToken=body["refresh_token"],
        scopes=[str(item) for item in granted] if isinstance(granted, list) else [],
        obtainedAt=now,
        expiresAt=now + lifetimeMs,
    )


async def finishLogin(
    http: httpx.AsyncClient,
    endpoints: TwitchEndpoints,
    clientId: str,
    device: DeviceStart,
    sleep: Callable = asyncio.sleep,
    monotonic: Callable[[], float] = time.monotonic,
    clock: Callable[[], int] = epochMs,
) -> TokenSet | str:
    """Poll until the user approves. A TokenSet, or "ended", "expired" or "rejected" (nothing kept).

    One poll at a time: the device code is single use, so two polls at once could burn it.
    """
    timings = endpoints.timings
    interval = timings.pollIntervalS if timings.pollIntervalS is not None else device.interval
    deadline = monotonic() + device.expiresIn
    while True:
        await sleep(interval)
        if monotonic() >= deadline:
            return "expired"
        state, body = await pollOnce(http, endpoints, clientId, device)
        if state == "approved":
            return await keepLogin(http, endpoints, clientId, body, clock())
        if state == "ended":
            return "ended"
        if state == "slowDown":
            interval += timings.slowDownStepS
