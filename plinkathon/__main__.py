# SPDX-License-Identifier: AGPL-3.0-or-later
"""python -m plinkathon

Env vars:
  PLINKATHON_HOST  default 127.0.0.1 (use 0.0.0.0 only if another PC needs it, and keep the token on)
  PLINKATHON_PORT  default 8777
  PLINKATHON_DATA  data folder. Not set: the exe uses a data folder next to it if one exists,
                   else Plinkathon under LOCALAPPDATA; the Python install uses ./data
"""

import os
import socket
import sys
import threading
import traceback
import webbrowser

import uvicorn

from . import paths


def portProblem(host: str, port: int) -> str | None:
    """None when this process could listen on the port. Checked before the app starts, so a
    second copy never loads or rewrites the first copy's queue on its way out."""
    family = socket.AF_INET6 if ":" in host else socket.AF_INET
    try:
        socket.create_server((host, port), family=family).close()
    except OSError:
        return (
            f"Port {port} is already in use or not allowed. "
            f"If Plinkathon is already running, use http://127.0.0.1:{port}/dashboard. "
            "Otherwise set PLINKATHON_PORT to another port."
        )
    return None


def serve() -> None:
    host = os.environ.get("PLINKATHON_HOST", "127.0.0.1")
    port = int(os.environ.get("PLINKATHON_PORT", "8777"))
    print(f"[plinkathon] dashboard: http://127.0.0.1:{port}/dashboard   overlay: http://127.0.0.1:{port}/overlay")
    folder, reason = paths.dataDirWithReason()
    print(f"[plinkathon] data folder: {folder} (from {reason})")
    problem = paths.folderProblem(folder) or portProblem(host, port)
    if problem:
        print(f"[plinkathon] {problem}")
        raise SystemExit(1)
    from .app import app  # the object, not a "module:app" string, so a frozen build finds it

    if os.environ.get("PLINKATHON_OPEN_BROWSER", "1") == "1" and host in ("127.0.0.1", "localhost"):
        threading.Timer(1.5, webbrowser.open, args=[f"http://127.0.0.1:{port}/dashboard"]).start()
    # Proxy header handling stays off: request.client is always the TCP peer, whatever X-Forwarded-For or FORWARDED_ALLOW_IPS say.
    uvicorn.run(app, host=host, port=port, log_level="warning", proxy_headers=False)


def pauseBeforeClosing() -> None:
    """Keeps a double-clicked exe's window open so the message can be read. Never waits when no one is typing."""
    if sys.stdin is None or not sys.stdin.isatty():
        return
    try:
        input("[plinkathon] Press Enter to close this window.")
    except EOFError:
        pass


def main() -> None:
    try:
        serve()
        return
    except SystemExit as stopped:
        if stopped.code in (0, None) or not paths.isFrozen():
            raise
    except Exception:
        if not paths.isFrozen():
            raise
        traceback.print_exc()
    pauseBeforeClosing()
    raise SystemExit(1)


if __name__ == "__main__":
    main()
