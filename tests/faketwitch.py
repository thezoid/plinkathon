# SPDX-License-Identifier: AGPL-3.0-or-later
"""A fake Twitch HTTP API for httpx.MockTransport, plus small helpers shared by the Twitch tests.

Not collected by pytest (no test_ prefix). Nothing here reaches the network.
"""

import asyncio
import json
import time
from pathlib import Path
from urllib.parse import parse_qs

import httpx

from plinkathon.tokens import TokenSet
from plinkathon.twitchauth import TwitchEndpoints, TwitchTimings

idHost = "https://id.twitch.test"
apiHost = "https://api.twitch.test"


# Poll answers for the device login. Twitch documents authorization_pending and "invalid device code"
# only. The others (slow_down, access_denied, expired_token) are the standard OAuth words and are
# ASSUMED (research A3): the login must also survive a word it has never seen.
approved = {
    "status": 200,
    "json": {
        "access_token": "fake-access-sentinel",
        "refresh_token": "fake-refresh-sentinel",
        "expires_in": 14400,
        "scope": ["channel:read:subscriptions"],
        "token_type": "bearer",
    },
}
pending = {"status": 400, "json": {"status": 400, "message": "authorization_pending"}}
slowDown = {"status": 400, "json": {"status": 400, "message": "slow_down"}}
denied = {"status": 400, "json": {"status": 400, "message": "access_denied"}}
expired = {"status": 400, "json": {"status": 400, "message": "expired_token"}}
invalidDevice = {"status": 400, "json": {"status": 400, "message": "invalid device code"}}
unknownRefusal = {"status": 403, "json": {"status": 403, "message": "fake-unknown-refusal"}}
invalidRefresh = {"status": 400, "json": {"status": 400, "message": "Invalid refresh token"}}  # the live shape (research Pattern 5)


def serverError(code: int = 503) -> dict:
    return {"status": code, "json": {"status": code, "message": "fake server trouble"}}


def formOf(request: httpx.Request) -> dict:
    """The form fields of a recorded request, one value per key."""
    return {key: values[0] for key, values in parse_qs(request.content.decode()).items()}


class FakeTwitchApi:
    """Records every request. Answers the device, token, validate, revoke and create-subscription calls.

    `routeStatus` forces a status for a route (device, token, validate, revoke) and `raises` makes a
    route fail at the transport like Receiver does. `pollAnswers` is the token route's script: each
    poll takes the next one and the last repeats; empty means approved.

    Refresh requests (grant_type=refresh_token on the token route) are answered with a new numbered
    access and refresh token each time, and an old refresh token is refused like Twitch refuses it. Scripts:
    `refreshAnswers` (dicts like pollAnswers, None means a good answer), `validateAnswers` and
    `subscriptionAnswers` (status codes). Each is consumed per call and the last entry repeats.
    When `tokenFile` is set, every request after the first refresh checks that the file already
    holds the newest refresh token, and records the result in `savedBeforeUse`.
    """

    def __init__(self):
        self.requests: list[httpx.Request] = []
        self.subscriptions: list[dict] = []
        self.subscriptionStatus: dict[str, int] = {}
        self.routeStatus: dict[str, int] = {}
        self.raises: dict[str, type[Exception]] = {}
        self.pollAnswers: list[dict] = []
        self.polls = 0
        self.inFlight = 0  # token requests being answered right now
        self.maxInFlight = 0
        self.refreshAnswers: list[dict | None] = []
        self.validateAnswers: list[int] = []
        self.subscriptionAnswers: list[int] = []
        self.refreshCount = 0  # refresh requests received
        self.issued = 0  # refresh requests that were answered with new tokens
        self.currentRefresh = "fake-refresh-token"  # the one refresh token Twitch would still accept
        self.validations = 0
        self.creates = 0
        self.tokenFile: Path | None = None
        self.savedBeforeUse: list[bool] = []
        self.clientId = "fixtureclientid"  # the Client ID validate says a token belongs to
        self.userId = "1337"
        self.issuedSecrets: list[str] = []  # every device code, access token and refresh token handed out, in order
        self.issuedUserCodes: list[str] = []  # the codes meant for the streamer's eyes (the connect answer shows them)
        self.validateScopes = ["channel:read:subscriptions"]
        self.routes = {
            f"{idHost}/oauth2/device": "device",
            f"{idHost}/oauth2/token": "token",
            f"{idHost}/oauth2/validate": "validate",
            f"{idHost}/oauth2/revoke": "revoke",
            f"{apiHost}/helix/eventsub/subscriptions": "subscriptions",
        }

    async def handler(self, request: httpx.Request) -> httpx.Response:
        self.requests.append(request)
        route = self.routes.get(str(request.url), "")
        self.checkSaved()
        if route in self.raises:
            raise self.raises[route]("down", request=request)
        if route in self.routeStatus and route != "token":
            status = self.routeStatus[route]
            return httpx.Response(status, json={"status": status, "message": "fake twitch refusal text"})
        if route == "subscriptions":
            return self.createSubscription(json.loads(request.content))
        if route == "device":
            return self.deviceAnswer()
        if route == "token":
            return await self.tokenAnswer(request)
        if route == "validate":
            return self.validateAnswer()
        if route == "revoke":
            return httpx.Response(200)
        return httpx.Response(404, json={"status": 404, "message": "not found"})

    def remember(self, body: dict) -> None:
        """Keeps every secret value an answer carries, so a test can look for the exact values."""
        for key in ("device_code", "access_token", "refresh_token"):
            if body.get(key) and body[key] not in self.issuedSecrets:
                self.issuedSecrets.append(body[key])
        if body.get("user_code") and body["user_code"] not in self.issuedUserCodes:
            self.issuedUserCodes.append(body["user_code"])

    def deviceAnswer(self) -> httpx.Response:
        body = {
            "device_code": "fake-device-sentinel",
            "user_code": "FAKECODE",
            "verification_uri": "https://www.twitch.test/activate?public=true&device-code=FAKECODE",
            "expires_in": 1800,
            "interval": 5,
        }
        self.remember(body)
        return httpx.Response(200, json=body)

    def checkSaved(self) -> None:
        """Records whether the token file already holds the newest refresh token when a request arrives."""
        if self.tokenFile is None or self.issued == 0:
            return
        try:
            saved = json.loads(self.tokenFile.read_text(encoding="utf-8")).get("refreshToken")
        except (OSError, ValueError):
            saved = None
        self.savedBeforeUse.append(saved == self.currentRefresh)

    def refreshAnswer(self, form: dict) -> httpx.Response:
        scripted = self.refreshAnswers[min(self.refreshCount, len(self.refreshAnswers) - 1)] if self.refreshAnswers else None
        self.refreshCount += 1
        if scripted is not None:
            self.remember(scripted["json"])
            return httpx.Response(scripted["status"], json=scripted["json"])
        if form.get("refresh_token") != self.currentRefresh:
            return httpx.Response(invalidRefresh["status"], json=invalidRefresh["json"])
        self.issued += 1
        self.currentRefresh = f"fake-refresh-{self.issued}"
        body = {"access_token": f"fake-access-{self.issued}", "refresh_token": self.currentRefresh, "expires_in": 14400, "scope": ["channel:read:subscriptions"], "token_type": "bearer"}
        self.remember(body)
        return httpx.Response(200, json=body)

    async def tokenAnswer(self, request: httpx.Request) -> httpx.Response:
        form = formOf(request)
        if form.get("grant_type") == "refresh_token":
            await asyncio.sleep(0.005)  # a real answer takes time, so a second caller can arrive while this one waits
            return self.refreshAnswer(form)
        self.inFlight += 1
        self.maxInFlight = max(self.maxInFlight, self.inFlight)
        try:
            await asyncio.sleep(0)  # lets a second overlapping poll show up in maxInFlight
            return self.nextPollAnswer()
        finally:
            self.inFlight -= 1

    def nextPollAnswer(self) -> httpx.Response:
        answer = self.pollAnswers[min(self.polls, len(self.pollAnswers) - 1)] if self.pollAnswers else None
        self.polls += 1
        if answer is None and "token" in self.routeStatus:
            answer = {"status": self.routeStatus["token"], "json": {"status": self.routeStatus["token"], "message": "fake twitch refusal text"}}
        answer = answer or approved
        if "raises" in answer:
            raise answer["raises"]("down")
        self.remember(answer["json"])
        if answer["status"] == 200 and "refresh_token" in answer["json"]:
            self.currentRefresh = answer["json"]["refresh_token"]  # a login's refresh token is the one Twitch accepts next
        return httpx.Response(answer["status"], json=answer["json"])

    def validateAnswer(self) -> httpx.Response:
        scripted = self.validateAnswers[min(self.validations, len(self.validateAnswers) - 1)] if self.validateAnswers else 200
        self.validations += 1
        if scripted != 200:
            return httpx.Response(scripted, json={"status": scripted, "message": "invalid access token"})
        body = {"client_id": self.clientId, "login": "fixture_channel", "scopes": self.validateScopes, "user_id": self.userId, "expires_in": 14000}
        return httpx.Response(200, json=body)

    def requestsTo(self, route: str) -> list[httpx.Request]:
        return [r for r in self.requests if self.routes.get(str(r.url)) == route]

    def createSubscription(self, body: dict) -> httpx.Response:
        status = self.subscriptionStatus.get(body["type"], 202)
        if self.subscriptionAnswers:
            status = self.subscriptionAnswers[min(self.creates, len(self.subscriptionAnswers) - 1)]
        self.creates += 1
        if status not in (202, 409):
            return httpx.Response(status, json={"status": status, "message": "refused"})
        self.subscriptions.append({"type": body["type"], "sessionId": body["transport"]["session_id"]})
        entry = {"id": f"sub-{len(self.subscriptions)}", "status": "enabled", "type": body["type"], "version": "1", "cost": 0}
        return httpx.Response(status, json={"data": [entry], "total": len(self.subscriptions), "total_cost": 0, "max_total_cost": 10})

    def endpoints(self, eventSubUrl: str, **timings) -> TwitchEndpoints:
        return TwitchEndpoints(
            deviceUrl=f"{idHost}/oauth2/device",
            tokenUrl=f"{idHost}/oauth2/token",
            validateUrl=f"{idHost}/oauth2/validate",
            revokeUrl=f"{idHost}/oauth2/revoke",
            subscriptionsUrl=f"{apiHost}/helix/eventsub/subscriptions",
            eventSubUrl=eventSubUrl,
            transport=httpx.MockTransport(self.handler),
            timings=TwitchTimings(**timings),
        )


def sampleTokens(clientId: str = "fixtureclientid", userId: str = "1337") -> TokenSet:
    return TokenSet(
        clientId=clientId,
        userId=userId,
        login="fixture_streamer",
        accessToken="fake-access-token",
        refreshToken="fake-refresh-token",
        scopes=["channel:read:subscriptions"],
        obtainedAt=1_000_000,
        expiresAt=1_000_000 + 14_400_000,
    )


connectPath = "/api/sources/twitch/connect"
disconnectPath = "/api/sources/twitch/disconnect"
statusPath = "/api/sources/twitch/status"


def waitUntil(condition, seconds: float = 2.0) -> bool:
    """The blocking twin of waitFor, for tests that drive the app through a TestClient."""
    end = time.monotonic() + seconds
    while time.monotonic() < end:
        if condition():
            return True
        time.sleep(0.01)
    return bool(condition())


def saveClientId(client, clientId: str = "fixtureclientid") -> None:
    resp = client.put("/api/settings", headers=client.authHeaders, json={"twitch": {"clientId": clientId}})
    assert resp.status_code == 200


def statusOf(client) -> dict:
    return client.get(statusPath, headers=client.authHeaders).json()


def connected(client) -> None:
    """Saves the Client ID, connects and waits until the fake user's approval has gone live."""
    saveClientId(client)
    assert client.post(connectPath, headers=client.authHeaders).status_code == 200
    assert waitUntil(lambda: statusOf(client)["status"] == "connected")


async def waitFor(condition, seconds: float = 2.0) -> bool:
    """Polls a plain function until it is true. Never waits longer than `seconds`."""
    for _ in range(int(seconds / 0.01)):
        if condition():
            return True
        await asyncio.sleep(0.01)
    return bool(condition())
