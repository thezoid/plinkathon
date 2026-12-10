# SPDX-License-Identifier: AGPL-3.0-or-later
"""Twitch notifications to InboundEvents. Pure: no clock, no network, never raises.

A changed or malformed payload maps to None, so a hostile or surprising frame can never
reach the engine as an exception (invariant 6, applied to sources).
"""

from __future__ import annotations

from typing import Callable

from .config import Settings
from .events import InboundEvent


def mapNotification(subscriptionType: str, event: dict, messageId: str) -> InboundEvent | None:
    try:
        if subscriptionType == "channel.subscribe" and not event["is_gift"]:
            return InboundEvent(type="sub", user=event["user_name"], tier=event["tier"], source="twitch", id=f"twitch:{messageId}")
    except (KeyError, TypeError, ValueError):
        return None
    return None


class TwitchMapper:
    """Turns a notification into at most one event. Later plans keep the same-viewer memory here."""

    def __init__(self, getSettings: Callable[[], Settings]):
        self.getSettings = getSettings

    def interpret(self, subscriptionType: str, event: dict, messageId: str, now: int) -> InboundEvent | None:
        return mapNotification(subscriptionType, event, messageId)
