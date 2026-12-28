#!/usr/bin/env bash
# SPDX-License-Identifier: AGPL-3.0-or-later
# Plinkathon for macOS and Linux. First run sets up a private Python environment.
set -euo pipefail
cd "$(dirname "$0")"
# pip is the last thing a new environment gets, so without it the setup was cut off. This also fails when the Python it was made with is gone.
if ! .venv/bin/python -c "import importlib.metadata as m; raise SystemExit(not any(d.files for d in m.distributions(name='pip')))" 2>/dev/null; then
  echo "Setting up Plinkathon for the first time..."
  python3 -m venv --clear .venv
fi
.venv/bin/python -m pip install --disable-pip-version-check -q -r requirements.txt
exec .venv/bin/python -m plinkathon
