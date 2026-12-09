# SPDX-License-Identifier: AGPL-3.0-or-later
"""Output presets: ready-filled OutputTarget values plus display-only check info.

config.py hands outputPresets to the dashboard through the `targets` schema hint, so the
Add output list always comes from the server. A preset is data, never code: there is no
vendor-specific logic anywhere else (docs/decisions.md 6).

Adding a preset means three things: an entry here, a recorded request in
tests/fixtures/presets/ and a contract test in tests/test_presets.py.

This module must not import config.py, which imports it.
"""

from __future__ import annotations

streamerBotBody = (
    '{\n  "action": { "name": "Plinko Result" },\n  "args": {\n    "user": "{user}",\n'
    '    "resultSeconds": {resultSeconds},\n    "bonusSeconds": {bonusSeconds},\n'
    '    "multiplier": {multiplier},\n    "label": "{label}",\n    "count": {count}\n  }\n}'
)

# Seconds and points are unquoted so they render as JSON numbers. Subathon Manager ignores a
# quoted seconds value. The id is a GUID derived from the result, so a resend carries the same one.
subathonManagerBody = '{"type":"ExternalSub","amount":1,"seconds":{resultSeconds},"points":{count},"user":"{user}","id":"{dropGuid}"}'

outputPresets = [
    {
        "key": "streamerbot",
        "label": "Streamer.bot action",
        "target": {
            "name": "Streamer.bot", "method": "POST", "url": "http://127.0.0.1:7474/DoAction",
            "sign": False, "fireOn": "land", "bodyTemplate": streamerBotBody,
        },
    },
    {
        "key": "subathonManager",
        "label": "Subathon Manager",
        # No Content-Type line: buildRequest adds application/json for a JSON body, and an export
        # strips header values, which would leave an empty one that stops it being added.
        "target": {
            "name": "Subathon Manager", "method": "POST", "url": "http://127.0.0.1:14040/api/data/control",
            "headers": "", "sign": False, "fireOn": "land", "bodyTemplate": subathonManagerBody,
        },
        "check": {
            "product": "Subathon Manager", "version": "v2.0.5", "how": "documentation and source",
            "checkedOn": "2026-12-09", "sourceUrl": "https://subathonmanager-docs.pages.dev/latest/Development/",
        },
        "help": [
            "Sends each result's seconds to Subathon Manager on this PC (port 14040) as one external sub. Multipliers you turned on in Subathon Manager still apply on top.",
            "Results of 0 seconds are skipped. Subathon Manager adds its default time to an external sub with 0 seconds and 0 points, so this keeps a 0x slot from ever adding a minute.",
        ],
    },
    {
        "key": "webhook",
        "label": "Webhook (full JSON)",
        "target": {"name": "Webhook", "method": "POST", "url": "http://127.0.0.1:9000/plinkathon", "bodyTemplate": "{json}", "sign": True},
    },
    {
        "key": "getUrl",
        "label": "Simple GET link",
        "target": {"name": "GET link", "method": "GET", "url": "http://127.0.0.1:8080/add?seconds={resultSeconds}&user={user}", "sign": False},
    },
    {"key": "blank", "label": "Blank", "target": {}},
]
