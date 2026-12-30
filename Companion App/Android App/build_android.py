"""Stage shared Flet sources and the Android transport, then package a universal APK."""

import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SHARED = ROOT.parent / "Desktop App"
STAGE = ROOT / "build" / "src"


def stage():
    if STAGE.exists():
        shutil.rmtree(STAGE)
    STAGE.mkdir(parents=True)
    for source in SHARED.glob("*.py"):
        if source.name not in {"InstallDesktop.py", "OsBond.py"}:
            shutil.copy2(source, STAGE)
    shutil.copy2(ROOT / "AndroidBle.py", STAGE)
    assets = STAGE / "assets"
    assets.mkdir()
    for src, dst in [("AppIcon.png", "icon.png"), ("AppIcon-128.png", "AppIcon-128.png")]:
        shutil.copy2(SHARED / "assets" / src, assets / dst)


if __name__ == "__main__":
    stage()
    subprocess.run(["flet", "build", "apk", "--build-number", "1400", *sys.argv[1:]],
                   cwd=ROOT, check=True)
