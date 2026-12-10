# SPDX-License-Identifier: AGPL-3.0-or-later
"""A fake Twitch HTTP API for httpx.MockTransport, plus small helpers shared by the Twitch tests.

Not collected by pytest (no test_ prefix). Nothing here reaches the network.
"""

import asyncio
import json

import httpx

from plinkathon.tokens import TokenSet
from plinkathon.twitchauth import TwitchEndpoints, TwitchTimings

idHost = "https://id.twitch.test"
apiHost = "https://api.twitch.test"


class FakeTwitchApi:
    """Records every request. Answers the create-subscription call; per-type status codes can be overridden."""

    def __init__(self):
        self.requests: list[httpx.Request] = []
        self.subscriptions: list[dict] = []
        self.subscriptionStatus: dict[str, int] = {}

    def handler(self, request: httpx.Request) -> httpx.Response:
        self.requests.append(request)
        if request.method == "POST" and str(request.url) == f"{apiHost}/helix/eventsub/subscriptions":
            return self.createSubscription(json.loads(request.content))
        return httpx.Response(404, json={"status": 404, "message": "not found"})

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
