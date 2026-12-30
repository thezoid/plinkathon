# SPDX-License-Identifier: AGPL-3.0-or-later
"""For run.bat, run.ps1 and run.sh: exit code 0 when the Python that runs this is new enough.

With the word `env` the environment around it has to be whole too. Old Pythons run this file, so keep its syntax plain.
"""

import sys


def isWhole():
    """A new environment gets pip last, so without pip its setup was cut off. One that uv made never has pip, and is whole once the app's packages are in."""
    import importlib.metadata
    import importlib.util

    hasPip = any(found.files for found in importlib.metadata.distributions(name="pip"))
    return hasPip or importlib.util.find_spec("fastapi") is not None


if __name__ == "__main__":
    isUsable = sys.version_info >= (3, 10) and ("env" not in sys.argv[1:] or isWhole())
    sys.exit(0 if isUsable else 1)
