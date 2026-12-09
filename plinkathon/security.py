# SPDX-License-Identifier: AGPL-3.0-or-later
"""Request guard.

Binds to 127.0.0.1 by default. On top of that:
  * Cross-site browser requests are rejected (Origin must match Host), so a random
    website can't POST to your local timer.
  * Requests from this PC can skip the token (toggle in settings).
  * Everything else needs the API token: Authorization: Bearer <token>,
    X-Plinkathon-Token: <token>, or ?token=<token>.
  * GET hooks (for tools that can only do GETs) always need the token.
"""

from __future__ import annotations

import hmac
from urllib.parse import urlparse

from fastapi import HTTPException, Request

localHosts = {"127.0.0.1", "::1", "localhost"}


def isLocal(request: Request) -> bool:
    return bool(request.client) and request.client.host in localHosts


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
