# SPDX-License-Identifier: AGPL-3.0-or-later
"""The one seam for every Twitch HTTP call: endpoints, timings and the shared client.

Production uses the defaults. Tests swap the URLs, hand in an httpx.MockTransport and
set millisecond timings, so nothing in the suite reaches Twitch or sleeps for seconds.
"""

from __future__ import annotations

from dataclasses import dataclass, field

import httpx

# The only scope Plinkathon asks for: it reads who subscribed, nothing else.
scopes = "channel:read:subscriptions"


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
