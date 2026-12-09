# SPDX-License-Identifier: AGPL-3.0-or-later
"""A stand-in for "your subathon timer": receives Plinkathon results and checks the signature.

    PLINKATHON_WEBHOOK_SECRET=<signing secret> uvicorn examples.webhookReceiver:app --port 9000

Then add an output in the dashboard: URL http://127.0.0.1:9000/plinkathon, body {json}, Sign with HMAC on.
The signing secret is under Send results in the dashboard.
"""

import hashlib
import hmac
import os

from fastapi import FastAPI, HTTPException, Request

app = FastAPI()
webhookSecret = os.environ.get("PLINKATHON_WEBHOOK_SECRET", "")
totalSeconds = 0.0


@app.post("/plinkathon")
async def receive(request: Request):
    global totalSeconds
    body = await request.body()
    expected = "sha256=" + hmac.new(webhookSecret.encode(), body, hashlib.sha256).hexdigest()
    if not hmac.compare_digest(expected, request.headers.get("x-plinkathon-signature", "")):
        raise HTTPException(401, "bad signature")
    result = await request.json()
    totalSeconds += result["resultSeconds"]
    print(f"{result['user']} landed {result['slot']['label']}: +{result['resultSeconds']}s (timer total +{totalSeconds:.0f}s)")
    return {"ok": True}
