# SPDX-License-Identifier: AGPL-3.0-or-later
"""A fake Twitch HTTP API for httpx.MockTransport, plus small helpers shared by the Twitch tests.

Not collected by pytest (no test_ prefix). Nothing here reaches the network.
"""

import asyncio
import json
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
        self.clientId = "fixtureclientid"  # the Client ID validate says a token belongs to
        self.userId = "1337"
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
            return await self.tokenAnswer()
        if route == "validate":
            return self.validateAnswer()
        if route == "revoke":
            return httpx.Response(200)
        return httpx.Response(404, json={"status": 404, "message": "not found"})

    def deviceAnswer(self) -> httpx.Response:
        return httpx.Response(
            200,
            json={
                "device_code": "fake-device-sentinel",
                "user_code": "FAKECODE",
                "verification_uri": "https://www.twitch.test/activate?public=true&device-code=FAKECODE",
                "expires_in": 1800,
                "interval": 5,
            },
        )

    async def tokenAnswer(self) -> httpx.Response:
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
        return httpx.Response(answer["status"], json=answer["json"])

    def validateAnswer(self) -> httpx.Response:
        body = {"client_id": self.clientId, "login": "fixture_channel", "scopes": self.validateScopes, "user_id": self.userId, "expires_in": 14000}
        return httpx.Response(200, json=body)

    def requestsTo(self, route: str) -> list[httpx.Request]:
        return [r for r in self.requests if self.routes.get(str(r.url)) == route]

    def createSubscription(self, body: dict) -> httpx.Response:
        status = self.subscriptionStatus.get(body["type"], 202)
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


async def waitFor(condition, seconds: float = 2.0) -> bool:
    """Polls a plain function until it is true. Never waits longer than `seconds`."""
    for _ in range(int(seconds / 0.01)):
        if condition():
            return True
        await asyncio.sleep(0.01)
    return bool(condition())
