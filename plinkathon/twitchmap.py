# SPDX-License-Identifier: AGPL-3.0-or-later
"""Twitch notifications to InboundEvents. Pure: no clock, no network, never raises.

A changed or malformed payload maps to None, so a hostile or surprising frame can never
reach the engine as an exception (invariant 6, applied to sources). A gift's count is
its `total`; the gifter's months or running gift total is never read.
"""

from __future__ import annotations

from typing import Callable

from .config import Settings
from .events import InboundEvent

maxGiftCount = 10000  # the InboundEvent limit


def mapSub(event: dict, messageId: str) -> InboundEvent | None:
    if event["is_gift"]:
        return None  # the recipient of a gift: the gift event carried the count
    return InboundEvent(type="sub", user=event["user_name"], tier=event["tier"], source="twitch", id=f"twitch:{messageId}")


def mapGift(event: dict, messageId: str) -> InboundEvent:
    total = min(int(event["total"]), maxGiftCount)
    anonymous = bool(event["is_anonymous"]) or not event.get("user_name")
    return InboundEvent(
        type="gift",
        user="anonymous" if anonymous else event["user_name"],
        tier=event["tier"],
        count=total,
        fromBomb=total > 1,
        source="twitch",
        id=f"twitch:{messageId}",
    )


def mapResub(event: dict, messageId: str) -> InboundEvent:
    text = event["message"]["text"] or None
    return InboundEvent(type="resub", user=event["user_name"], tier=event["tier"], message=text, source="twitch", id=f"twitch:{messageId}")


mappers = {
    "channel.subscribe": mapSub,
    "channel.subscription.gift": mapGift,
    "channel.subscription.message": mapResub,
}


def mapNotification(subscriptionType: str, event: dict, messageId: str) -> InboundEvent | None:
    mapper = mappers.get(subscriptionType)
    if mapper is None:
        return None
    try:
        return mapper(event, messageId)
    except (KeyError, TypeError, ValueError, AttributeError):
        return None


class TwitchMapper:
    """Turns a notification into at most one event. Later plans keep the same-viewer memory here."""

    def __init__(self, getSettings: Callable[[], Settings]):
        self.getSettings = getSettings

    def interpret(self, subscriptionType: str, event: dict, messageId: str, now: int) -> InboundEvent | None:
        return mapNotification(subscriptionType, event, messageId)
