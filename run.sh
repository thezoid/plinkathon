#!/usr/bin/env bash
# SPDX-License-Identifier: AGPL-3.0-or-later
# Plinkathon for macOS and Linux. First run sets up a private Python environment.
set -euo pipefail
cd "$(dirname "$0")"
unset PYTHONHOME  # left over from another program, it gives this Python the wrong standard library
if ! .venv/bin/python packaging/checkPython.py env 2>/dev/null; then
  if ! python3 packaging/checkPython.py; then
    echo "Python 3.10 or newer is required, as the command python3." >&2
    exit 1
  fi
  echo "Setting up Plinkathon for the first time..."
  if [ -L .venv ]; then rm .venv; fi  # only the link, and never what it points to
  python3 -m venv --clear .venv
fi
.venv/bin/python -m pip install --disable-pip-version-check -q -r requirements.txt || echo "Starting with the packages that are here." >&2  # no network, or made with uv, which leaves pip out
exec .venv/bin/python -m plinkathon
