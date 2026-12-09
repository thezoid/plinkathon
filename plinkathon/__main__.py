# SPDX-License-Identifier: AGPL-3.0-or-later
"""python -m plinkathon

Env vars:
  PLINKATHON_HOST  default 127.0.0.1 (use 0.0.0.0 only if another PC needs it, and keep the token on)
  PLINKATHON_PORT  default 8777
  PLINKATHON_DATA  data folder. Not set: the exe uses a data folder next to it if one exists,
                   else Plinkathon under LOCALAPPDATA; the Python install uses ./data
"""

import os
import threading
import webbrowser

import uvicorn

from . import paths


def main() -> None:
    from .app import app  # the object, not a "module:app" string, so a frozen build finds it

    host = os.environ.get("PLINKATHON_HOST", "127.0.0.1")
    port = int(os.environ.get("PLINKATHON_PORT", "8777"))
    print(f"[plinkathon] dashboard: http://127.0.0.1:{port}/dashboard   overlay: http://127.0.0.1:{port}/overlay")
    folder, reason = paths.dataDirWithReason()
    print(f"[plinkathon] data folder: {folder} (from {reason})")
    if os.environ.get("PLINKATHON_OPEN_BROWSER", "1") == "1" and host in ("127.0.0.1", "localhost"):
        threading.Timer(1.5, webbrowser.open, args=[f"http://127.0.0.1:{port}/dashboard"]).start()
    # Proxy header handling stays off: request.client is always the TCP peer, whatever X-Forwarded-For or FORWARDED_ALLOW_IPS say.
    uvicorn.run(app, host=host, port=port, log_level="warning", proxy_headers=False)


if __name__ == "__main__":
    main()
