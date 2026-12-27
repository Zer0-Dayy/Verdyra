#!/usr/bin/env bash
# Run from an API 25 emulator with a clean data directory and no attached board.
set -euo pipefail
apk=${1:?pass the APK to test}
app=io.github.zer0dayy.verdyra
mkdir -p evidence
trap 'adb logcat -d > evidence/logcat.txt' EXIT
adb shell getprop ro.build.version.sdk | grep -q '^25'
adb install -r "$apk"
adb logcat -c
adb shell am start -W -n "$app/.MainActivity"
sleep 22
adb exec-out screencap -p > evidence/startup.png
adb shell pidof "$app" | grep -E '[0-9]+'
adb shell uiautomator dump /sdcard/window.xml
adb pull /sdcard/window.xml evidence/window.xml
if adb logcat -d | grep -E 'Traceback \(most recent call last\)|Fatal signal|FATAL EXCEPTION|Unhandled Exception|ModuleNotFoundError'; then
  exit 1
fi
