#!/usr/bin/env bash
# Run from an API 25 emulator with a clean data directory and no attached board.
set -euo pipefail
apk=${1:?pass the APK to test}
app=io.github.zer0dayy.verdyra
mkdir -p evidence
trap 'adb logcat -d > evidence/logcat.txt' EXIT
adb shell getprop ro.build.version.sdk | grep -q '^25'
adb shell wm size 360x720
adb shell wm density 160
adb install -r "$apk"
adb logcat -c
adb shell am start -W -n "$app/.MainActivity"
sleep 22
adb exec-out screencap -p > evidence/startup.png
adb shell pidof "$app" | grep -E '[0-9]+'
adb shell uiautomator dump /sdcard/window.xml
adb pull /sdcard/window.xml evidence/window.xml
# Exercise the real Flet service and Android's location permission path.
# The API 25 emulator lacks a BLE adapter. Do not fake a successful scan.
tap_label() {
  local xy
  xy=$(python3 - "$1" "$2" <<'PY'
import re
import sys
import xml.etree.ElementTree as ET

for node in ET.parse(sys.argv[1]).iter("node"):
    if sys.argv[2] in (node.get("content-desc"), node.get("text"), node.get("resource-id")):
        x1, y1, x2, y2 = map(int, re.findall(r"\d+", node.get("bounds")))
        print((x1 + x2) // 2, (y1 + y2) // 2)
        break
else:
    sys.exit("Missing control " + sys.argv[2])
PY
  )
  adb shell input tap $xy
  sleep 3
}
capture() {
  adb exec-out screencap -p > "evidence/$1.png"
  adb shell uiautomator dump /sdcard/window.xml
  adb pull /sdcard/window.xml "evidence/$1.xml"
}
tap_label evidence/window.xml 'Scan for controllers'
capture prompt
tap_label evidence/prompt.xml 'com.android.packageinstaller:id/permission_deny_button'
capture denied
grep -q 'Allow Location' evidence/denied.xml
adb shell pm grant "$app" android.permission.ACCESS_FINE_LOCATION
tap_label evidence/denied.xml 'Scan for controllers'
sleep 9
capture retry
grep -Eq 'Bluetooth LE is unavailable|Turn on Bluetooth|Turn on Location|no BLE advertisements|Other BLE devices' evidence/retry.xml
adb shell pidof "$app" | grep -E '[0-9]+'
if adb logcat -d | grep -E 'Traceback \(most recent call last\)|Fatal signal|FATAL EXCEPTION|Unhandled Exception|ModuleNotFoundError'; then
  exit 1
fi
