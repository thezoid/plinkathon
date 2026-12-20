# SPDX-License-Identifier: AGPL-3.0-or-later
"""The Twitch login on disk: tokens.json in the data folder.

Tokens never enter Settings, exports, API answers, /ws or logs. The file is plain JSON with
the same protection as settings.json. It is read only for the Client ID that issued it.
"""

from __future__ import annotations

import json
import os
from dataclasses import dataclass, field
from pathlib import Path


@dataclass
class TokenSet:
    clientId: str
    userId: str
    login: str
    accessToken: str = field(repr=False)
    refreshToken: str = field(repr=False)
    scopes: list[str]
    obtainedAt: int
    expiresAt: int
    version: int = 1

    def toJson(self) -> dict:
        return {
            "version": self.version,
            "clientId": self.clientId,
            "userId": self.userId,
            "login": self.login,
            "accessToken": self.accessToken,
            "refreshToken": self.refreshToken,
            "scopes": list(self.scopes),
            "obtainedAt": self.obtainedAt,
            "expiresAt": self.expiresAt,
        }

    @staticmethod
    def fromJson(data: dict) -> "TokenSet":
        return TokenSet(
            clientId=data["clientId"],
            userId=data["userId"],
            login=data["login"],
            accessToken=data["accessToken"],
            refreshToken=data["refreshToken"],
            scopes=list(data["scopes"]),
            obtainedAt=data["obtainedAt"],
            expiresAt=data["expiresAt"],
            version=data.get("version", 1),
        )


class TokenStore:
    def __init__(self, path: Path):
        self.path = path
        self.discarded = False  # true when load() deleted a file it could not use

    def load(self, clientId: str) -> TokenSet | None:
        """The saved login, or None. A file made by another Client ID is deleted, never used."""
        self.discarded = False
        if not self.path.exists():
            return None
        try:
            text = self.path.read_text(encoding="utf-8")
        except OSError:
            # A locked or briefly unreadable file is not a bad file: keep it and let the run loop retry.
            print("[plinkathon] tokens.json could not be read. Trying again shortly.")
            raise
        try:
            tokens = TokenSet.fromJson(json.loads(text))
        except (ValueError, KeyError, TypeError):
            print("[plinkathon] tokens.json was unreadable and was removed. Connect Twitch again.")
            return self.discard()
        if tokens.clientId != clientId:
            return self.discard()
        return tokens

    def discard(self) -> None:
        """Delete a file that cannot be used. No backup: a backup would be a second copy of a secret."""
        self.discarded = True
        self.clear()
        return None

    def save(self, tokens: TokenSet) -> None:
        """Atomic and durable: a crash between a refresh rotation and this write would lock the streamer out."""
        self.path.parent.mkdir(parents=True, exist_ok=True)
        tmp = self.path.with_suffix(self.path.suffix + ".tmp")
        with open(tmp, "w", encoding="utf-8") as handle:
            json.dump(tokens.toJson(), handle, indent=2)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(tmp, self.path)

    def clear(self) -> None:
        self.path.unlink(missing_ok=True)
