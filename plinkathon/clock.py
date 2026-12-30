# SPDX-License-Identifier: AGPL-3.0-or-later
"""The two clocks: one for times people see or that outlive this run, one for waits."""

from __future__ import annotations

import time


def nowMs() -> int:
    """The time of day. Windows can set it back or forward at any moment, so never measure a wait with it."""
    return int(time.time() * 1000)


steadyOffsetMs = nowMs() - time.monotonic() * 1000


def steadyMs() -> int:
    """For waits and "how long ago": starts at the time of day, and a corrected clock never moves it."""
    return int(steadyOffsetMs + time.monotonic() * 1000)
