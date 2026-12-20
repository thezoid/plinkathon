# SPDX-License-Identifier: AGPL-3.0-or-later
"""Keeping the Twitch login alive: validate before a connect, refresh behind one lock, save before use.

A mixin for TwitchSource, which owns the state it reads (tokens, store, status, endpoints, clock)
and decides what a dead login means (endLogin). Nothing here logs a token or an answer body.
"""

from __future__ import annotations

import asyncio

from .tokens import TokenSet
from .twitchauth import refreshTokens, validateToken


class TokenUpkeep:
    async def checkedTokens(self) -> TokenSet | None:
        """The login after Twitch's own check, made before every connect. A 401 refreshes; an unreachable Twitch goes ahead."""
        tokens = self.tokens
        state, _ = await validateToken(self.http(), self.endpoints, tokens.accessToken)
        return await self.freshTokens(tokens.accessToken) if state == "invalid" else self.tokens

    async def freshTokens(self, staleAccessToken: str) -> TokenSet | None:
        """The login after a 401 on `staleAccessToken`. Shielded: a cancel must not lose a rotation Twitch already made."""
        return await asyncio.shield(self.rotate(staleAccessToken))

    async def rotate(self, staleAccessToken: str) -> TokenSet | None:
        async with self.refreshLock:
            current = self.tokens
            if current is None or current.accessToken != staleAccessToken:
                return current  # nothing to refresh, or another caller already did
            state, fresh = await refreshTokens(self.http(), self.endpoints, current, self.clock())
            if self.tokens is not current:  # a Disconnect, Client ID change or new login landed meanwhile: the answer is stale
                return None
            if state == "ok":
                self.keep(fresh)
                return fresh
            if state == "rejected":
                self.endLogin()
            elif state == "unreachable" and self.status != "connected":
                self.setStatus("error")
            return None

    def keep(self, fresh: TokenSet) -> None:
        """Save first, use second: a crash in between must not lose the rotated refresh token."""
        try:
            self.store.save(fresh)
        except OSError:
            print("[plinkathon] Twitch: the refreshed login could not be saved")
        self.tokens = fresh
