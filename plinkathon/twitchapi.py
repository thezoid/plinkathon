# SPDX-License-Identifier: AGPL-3.0-or-later
"""The Twitch routes the dashboard card calls, all behind requireAuth (invariant 5).

POST /api/sources/twitch/connect    start a device login, answer the user code, link and lifetime
POST /api/sources/twitch/disconnect stop a waiting login or sign out (also what Cancel login calls)
GET  /api/sources/twitch/status     the public status word and whether a Client ID is saved

A Twitch failure is never our 401 (the dashboard would open its API token dialog) and no
text from Twitch reaches a body: failures carry a fixed code only.
"""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Request

from .security import requireAuth
from .twitch import TwitchLoginError, TwitchSource

router = APIRouter(prefix="/api/sources/twitch", tags=["twitch"], dependencies=[Depends(requireAuth)])

statusFor = {"notConfigured": 409, "clientRejected": 400, "unreachable": 502}


def twitchOf(request: Request) -> TwitchSource:
    return request.app.state.engine.twitch


@router.post("/connect")
async def connectTwitch(request: Request):
    """Start a device login with the saved Client ID. The user approves on twitch.tv, then the source goes live."""
    try:
        return await twitchOf(request).startLogin()
    except TwitchLoginError as err:
        raise HTTPException(statusFor.get(err.code, 502), detail={"code": err.code})


@router.post("/disconnect")
async def disconnectTwitch(request: Request):
    """Stop a waiting login or sign out: tokens deleted, socket closed, status off. Safe to call twice."""
    twitch = twitchOf(request)
    try:
        await twitch.disconnect()
    except OSError:  # the saved login could not be deleted; the card tells the user what to do
        raise HTTPException(500, detail={"code": "deleteFailed"})
    return twitch.statusView()


@router.get("/status")
async def twitchStatus(request: Request):
    return twitchOf(request).statusView()
