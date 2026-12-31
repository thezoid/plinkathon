# SPDX-License-Identifier: AGPL-3.0-or-later
"""Entry point for the frozen exe. PyInstaller needs a plain script that imports the app by name."""

from plinkathon.__main__ import main

if __name__ == "__main__":
    main()
