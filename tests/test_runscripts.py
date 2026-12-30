# SPDX-License-Identifier: AGPL-3.0-or-later
"""The check that run.bat, run.ps1 and run.sh use to pick a Python. tests/checkRunRepair.py starts the scripts themselves."""

import ast
import runpy
import sys
from pathlib import Path

import pytest

checkPython = Path(__file__).resolve().parent.parent / "packaging" / "checkPython.py"


@pytest.mark.parametrize("version, arguments, code", [
    ((3, 9, 21), [], 1),
    ((3, 10, 0), [], 0),
    ((3, 9, 21), ["env"], 1),
    ((3, 10, 0), ["env"], 0),  # this environment has pip or the app's packages
])
def testAPythonThatIsTooOldIsRefused(monkeypatch, version, arguments, code):
    monkeypatch.setattr(sys, "argv", ["checkPython.py", *arguments])
    monkeypatch.setattr(sys, "version_info", version)
    with pytest.raises(SystemExit) as stopped:
        runpy.run_path(str(checkPython), run_name="__main__")
    assert stopped.value.code == code


def testAnOldPythonCanReadTheCheck():
    ast.parse(checkPython.read_text(encoding="utf-8"), feature_version=(3, 4))
