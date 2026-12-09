# SPDX-License-Identifier: AGPL-3.0-or-later
"""Request guard.

Binds to 127.0.0.1 by default. On top of that:
  * Cross-site browser requests are rejected (Origin must match Host), so a random
    website can't POST to your local timer.
  * Requests from this PC can skip the token (toggle in settings). "From this PC" needs all four:
    a loopback client address, a Host of 127.0.0.1, localhost or [::1], no forwarded or proxy
    headers, and no "Origin: null".
  * Everything else needs the API token: Authorization: Bearer <token>,
    X-Plinkathon-Token: <token>, or ?token=<token>.
  * GET hooks (for tools that can only do GETs) always need the token.
"""

from __future__ import annotations

import hmac
import ipaddress
import re
from urllib.parse import urlparse

from fastapi import HTTPException, Request

# Host header values that mean "this PC": exactly these names, with an optional port.
localHostHeader = re.compile(r"(?:127\.0\.0\.1|localhost|\[::1\])(?::\d{1,5})?", re.IGNORECASE)

# Headers a proxy or tunnel adds. Any of them means the request did not start on this PC.
forwardedHeaders = frozenset({
    "forwarded", "via", "x-real-ip", "x-client-ip", "true-client-ip", "cf-connecting-ip",
    "cf-connecting-ipv6", "fastly-client-ip", "x-cluster-client-ip", "x-original-forwarded-for",
})


def isLoopbackAddress(host: str) -> bool:
    try:
        address = ipaddress.ip_address(host)
    except ValueError:  # "testclient", hostnames, unix sockets
        return False
    return (getattr(address, "ipv4_mapped", None) or address).is_loopback


def hasForwardedHeader(request: Request) -> bool:
    return any(name in forwardedHeaders or name.startswith("x-forwarded-") for name in request.headers.keys())


def isLocal(request: Request) -> bool:
    """Judged on this request alone: nothing is remembered between requests."""
    if not request.client or not isLoopbackAddress(request.client.host):
        return False
    hosts = request.headers.getlist("host")
    if len(hosts) != 1 or not localHostHeader.fullmatch(hosts[0]):
        return False
    if request.headers.get("origin") == "null":
        return False
    return not hasForwardedHeader(request)


def presentedToken(request: Request) -> str:
    auth = request.headers.get("authorization", "")
    if auth.lower().startswith("bearer "):
        return auth[7:].strip()
    return request.headers.get("x-plinkathon-token") or request.query_params.get("token") or ""


def checkOrigin(request: Request) -> None:
    origin = request.headers.get("origin")
    if origin and origin != "null" and urlparse(origin).netloc != request.headers.get("host"):
        raise HTTPException(403, "Cross-site requests are blocked. Call the API from a tool, not a web page.")


def tokenMatches(request: Request) -> bool:
    token = request.app.state.engine.settings.access.apiToken
    given = presentedToken(request)
    return bool(given) and hmac.compare_digest(given.encode(), token.encode())


async def requireAuth(request: Request) -> None:
    checkOrigin(request)
    cfg = request.app.state.engine.settings.access
    if cfg.allowLocalWithoutToken and isLocal(request):
        return
    if not tokenMatches(request):
        raise HTTPException(401, "Missing or wrong API token. Find it in the dashboard under API access.")


async def requireToken(request: Request) -> None:
    checkOrigin(request)
    if not tokenMatches(request):
        raise HTTPException(401, "GET hooks always need ?token=. Find it in the dashboard under API access.")
