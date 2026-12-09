#!/usr/bin/env bash
# SPDX-License-Identifier: AGPL-3.0-or-later
# Plinkathon for macOS and Linux. First run sets up a private Python environment.
set -euo pipefail
cd "$(dirname "$0")"
if [ ! -d .venv ]; then
  echo "Setting up Plinkathon for the first time..."
  python3 -m venv .venv
fi
. .venv/bin/activate
python -m pip install --disable-pip-version-check -q -r requirements.txt
exec python -m plinkathon
