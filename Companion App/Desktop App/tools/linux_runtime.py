"""Prepare the environment inherited by the standalone Flet viewer."""

import os
import sys
from pathlib import Path

# The viewer loads the host's Mesa drivers, which need the host libstdc++.
# PyInstaller prepends its own libraries for the embedded Python process.
if "LD_LIBRARY_PATH_ORIG" in os.environ:
    os.environ["LD_LIBRARY_PATH"] = os.environ["LD_LIBRARY_PATH_ORIG"]
else:
    os.environ.pop("LD_LIBRARY_PATH", None)

# Keep using the bundled viewer if the user's glibc is newer than the builder's.
artifacts = Path(sys._MEIPASS) / "flet_desktop" / "app"
for archive in artifacts.glob("flet-linux-*.tar.gz"):
    os.environ["FLET_LINUX_DISTRO"] = archive.name.split("-")[2]
    os.environ["FLET_DESKTOP_FLAVOR"] = "light" if "-light-" in archive.name else "full"
    break
