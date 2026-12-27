#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"

VENV=.venv-linux
if [ ! -x "$VENV/bin/python" ]; then
    python3 -m venv "$VENV" || python3 -m venv --without-pip "$VENV"
fi
if "$VENV/bin/python" -m pip --version >/dev/null 2>&1; then
    PIP=("$VENV/bin/python" -m pip)
else
    PIP=(python3 -m pip --python "$VENV/bin/python")
fi
"${PIP[@]}" install --quiet -r Requirements-build.txt

"$VENV/bin/flet" pack Main.py \
    --name Verdyra \
    --icon assets/AppIcon.png \
    --add-data "assets:assets" \
    --hidden-import BleLink DemoController OsBond dbus_fast.aio dbus_fast.service \
    --pyinstaller-build-args=--runtime-hook=tools/linux_runtime.py \
    --bundle-id com.appveyor.flet \
    --product-name "Verdyra" \
    --product-version 0.13.0 \
    --distpath dist -y
echo "Built dist/Verdyra"

if [ "${1:-}" = "--install" ]; then
    "$VENV/bin/python" InstallDesktop.py
fi
