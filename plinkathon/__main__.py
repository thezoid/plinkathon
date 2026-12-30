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

startupFailureCode = 3  # uvicorn.run's exit code for a start that never finished


def claimPort(host: str, port: int) -> tuple[socket.socket | None, str | None]:
    """(socket, None) when this process now holds the port, else (None, message). The caller keeps
    the socket open and hands it to uvicorn, so two copies started at the same moment cannot both
    get past this check, and a second copy never loads or rewrites the first copy's queue."""
    family = socket.AF_INET6 if ":" in host else socket.AF_INET
    try:
        # Match the OS default uvicorn's own bind kept: "::" takes IPv4 clients too off Windows, and stays IPv6 only on Windows.
        dualStack = host == "::" and sys.platform != "win32" and socket.has_dualstack_ipv6()
        return socket.create_server((host, port), family=family, dualstack_ipv6=dualStack), None
    except OSError:
        return None, (
            f"Port {port} is already in use or not allowed. "
            f"If Plinkathon is already running, use http://127.0.0.1:{port}/dashboard. "
            "Otherwise set PLINKATHON_PORT to another port."
        )


def portFromEnvironment() -> int | None:
    """The PLINKATHON_PORT value as a usable port, or None when it is not a number from 1 to 65535."""
    try:
        port = int(os.environ.get("PLINKATHON_PORT", "8777"))
    except ValueError:
        return None
    return port if 1 <= port <= 65535 else None


def serve() -> None:
    host = os.environ.get("PLINKATHON_HOST", "").strip() or "127.0.0.1"  # an empty host would bind every interface
    port = portFromEnvironment()
    if port is None:
        print("[plinkathon] PLINKATHON_PORT must be a number from 1 to 65535.")
        raise SystemExit(1)
    print(f"[plinkathon] dashboard: http://127.0.0.1:{port}/dashboard   overlay: http://127.0.0.1:{port}/overlay")
    folder, reason = paths.dataDirWithReason()
    print(f"[plinkathon] data folder: {folder} (from {reason})")
    listener = None
    problem = paths.folderProblem(folder)
    if problem is None:
        listener, problem = claimPort(host, port)
    if problem:
        print(f"[plinkathon] {problem}")
        raise SystemExit(1)
    try:
        from .app import app  # the object, not a "module:app" string, so a frozen build finds it
        from .config import settingsProblem

        problem = settingsProblem(folder / "settings.json")
        if problem:
            print(f"[plinkathon] {problem}")
            raise SystemExit(1)
        if os.environ.get("PLINKATHON_OPEN_BROWSER", "1") == "1" and host in ("127.0.0.1", "localhost"):
            threading.Timer(1.5, webbrowser.open, args=[f"http://127.0.0.1:{port}/dashboard"]).start()
        # Proxy header handling stays off: request.client is always the TCP peer, whatever X-Forwarded-For or FORWARDED_ALLOW_IPS say.
        config = uvicorn.Config(app, host=host, port=port, log_level="warning", proxy_headers=False)
        server = uvicorn.Server(config)
        server.run(sockets=[listener])  # a Ctrl+C here or earlier ends in main()
        if not server.started:
            raise SystemExit(startupFailureCode)  # never exit 0 after a start that failed, whatever uvicorn version
    finally:
        listener.close()  # a crashed copy must not keep the port while its window waits for Enter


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
    except KeyboardInterrupt:
        return  # Ctrl+C at any point closes quietly, as uvicorn.run did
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
