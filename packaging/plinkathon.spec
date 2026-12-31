# SPDX-License-Identifier: AGPL-3.0-or-later
# PyInstaller spec: one folder, console window, no UPX. Built by packaging/build.ps1.
from pathlib import Path

repo = Path(SPECPATH).parent  # SPECPATH is the folder of this file, set by PyInstaller

# The app uses neither setuptools nor pkg_resources. Leaving them out keeps the packages
# that setuptools bundles out of the bundle, and so out of the notices.
unused = ["setuptools", "pkg_resources", "_distutils_hack"]

a = Analysis(
    [str(repo / "packaging" / "entry.py")],
    pathex=[str(repo)],
    datas=[
        (str(repo / "plinkathon" / "static"), "plinkathon/static"),
        (str(repo / "plinkathon" / "themes"), "plinkathon/themes"),
    ],
    excludes=unused,
)
pyz = PYZ(a.pure)
exe = EXE(pyz, a.scripts, [], exclude_binaries=True, name="plinkathon", console=True, upx=False)
coll = COLLECT(exe, a.binaries, a.datas, strip=False, upx=False, name="plinkathon")
