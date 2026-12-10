# SPDX-License-Identifier: AGPL-3.0-or-later
"""One real sub or gift reported by Twitch and by a bot counts once. Pure: explicit `now` values, no engine."""

from plinkathon.config import EventSettings
from plinkathon.events import EventIntake, InboundEvent

cfg = EventSettings()


def send(intake: EventIntake, now: int, source: str, user: str = "Cool_User", **fields) -> str:
    return intake.receive(InboundEvent(source=source, user=user, **fields), cfg, now)[0]


def testBotThenNativeSubIsOne():
    intake = EventIntake()
    assert send(intake, 0, "api") == "accepted"
    assert send(intake, 2000, "twitch", user="cool_user") == "duplicate"


def testNativeThenBotResubIsOne():
    intake = EventIntake()
    assert send(intake, 0, "twitch", type="sub") == "accepted"
    assert send(intake, 1500, "api", type="resub") == "duplicate"
