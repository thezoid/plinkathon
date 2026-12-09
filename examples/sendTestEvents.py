# SPDX-License-Identifier: AGPL-3.0-or-later
"""Fire a burst of fake events at a running Plinkathon, like a busy stream would.

python examples/sendTestEvents.py                 (local, no token needed)
python examples/sendTestEvents.py --token XYZ --url http://192.168.1.20:8777
"""

import argparse
import random
import time

import httpx

viewerNames = ["mossyfrog", "PixelPanda", "big_tuna", "quietkid", "Velvet", "orbitron", "lemonade42"]


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--url", default="http://127.0.0.1:8777")
    parser.add_argument("--token", default="")
    args = parser.parse_args()
    headers = {"Authorization": f"Bearer {args.token}"} if args.token else {}

    def send(payload: dict) -> None:
        resp = httpx.post(f"{args.url}/api/events", json=payload, headers=headers, timeout=5)
        resp.raise_for_status()
        print(payload["type"], payload.get("count", 1), payload["user"], "->", resp.json()["results"])

    send({"type": "sub", "user": random.choice(viewerNames), "tier": "1000"})
    time.sleep(0.5)
    send({"type": "resub", "user": random.choice(viewerNames), "tier": "Tier 2"})
    time.sleep(0.5)

    # A Twitch gift bomb: one bomb event, then one event per recipient. Only the bomb counts.
    gifter = random.choice(viewerNames)
    send({"type": "gift", "user": gifter, "count": 10})
    for _ in range(10):
        send({"type": "gift", "user": gifter, "fromBomb": True})

    # Five single gifts in a row from one person merge into one batch.
    for _ in range(5):
        send({"type": "gift", "user": "generous_gary"})
        time.sleep(0.2)

    send({"type": "custom", "user": "tipjar", "seconds": 120, "message": "$5 tip"})


if __name__ == "__main__":
    main()
