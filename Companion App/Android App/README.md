# Verdyra for Android

[Download the signed APK](https://github.com/Zer0-Dayy/Verdyra/releases/latest/download/Verdyra-android.apk) · [All releases](https://github.com/Zer0-Dayy/Verdyra/releases) · [Shared app guide](../README.md)

The APK targets Android 7.1 (API 25) and newer. You can use the simulator without a controller. A live connection requires Bluetooth Low Energy. Physical Bluetooth operation on the Android 7.1 test handset still needs verification.

## Install

1. Download the APK from the project release and [verify the file](../README.md#verify-a-download).
2. On **Android 7.1**, temporarily enable **Settings → Security → Unknown sources**. Open the APK from Downloads, install it and turn **Unknown sources** off again. On **Android 8 or newer**, grant the browser or file manager permission to install unknown apps when prompted, then revoke that permission after installation.
3. Launch **Verdyra**. Use the upper-left menu for navigation on a narrow screen. Choose **Connection → Try demo** to [test without a board](../README.md#try-the-demo).

## Bluetooth and recording

- **Android 7.1–11** — Turn on Bluetooth and system Location. Allow location access when scanning. These Android versions use that permission for BLE discovery. Verdyra does not request GPS coordinates.
- **Android 12 and later** — Grant **Nearby devices** for Bluetooth scanning and connection.
- **Live connection** — Disconnect any other client, exit the demo, scan and [connect to Hydro-ESP1](../README.md#connect-a-controller). Leave the app in the foreground while collecting data. When Android pauses the app it releases the board, then attempts to reconnect when you return. Samples missed while disconnected cannot be recovered from the board.
- **History** — Measurements and settings are in the app's private SQLite database. **Metrics** lets you filter, plot and export CSV or JSON through the Android file picker. Opening the picker can pause monitoring. Export important data before uninstalling or clearing app storage.

## Troubleshooting

| Symptom | What to check |
| --- | --- |
| No devices | Verify Bluetooth, scan permissions and system Location on Android 7.1. Disconnect the desktop app. Only full firmware advertises the expected service. |
| Permission denied | Open Android Settings → Apps → Verdyra → Permissions, allow the required permission and scan again. |
| Repeated disconnects | Bring the phone closer. Stop other BLE clients. The firmware disconnects a client that fails to subscribe to all three streams within 20 seconds. |
| Cannot send commands | Wait for fresh State data. After a lost connection check the displayed result before repeating a change. |
| APK update rejected | Verify the installed app and downloaded APK have the same signing certificate and that the version code increased. Export history before removing any differently signed development build. |

## Build the APK

Use Python 3.12 for the build tools, Flutter 3.44.8, a JDK and the Android SDK with command-line tools. The packaged app embeds Python 3.13. From the repository root on Linux run

```sh
cd "Companion App/Android App"
python3 -m venv .venv
. .venv/bin/activate
python -m pip install flet==1.0.1 flet-cli==1.0.1
python build_android.py
```

The script stages the shared sources and icon under `build/src` and runs `flet build apk`. The APK is under `build/apk`. The default local signing key is for development. For transport and export tests, use the [desktop development environment](../Desktop%20App/Readme.md#develop-and-test) and run `python -m pytest tests "../Android App/tests"` from **Desktop App**. To check the Dart service, run `flutter pub get` and `dart analyze lib` in [bridge/flutter/verdyra_ble](bridge/flutter/verdyra_ble).

[AndroidBle.py](AndroidBle.py) adapts the Flet service to the [shared Bluetooth client](../Desktop%20App/BleLink.py). The [Dart service](bridge/flutter/verdyra_ble/lib/verdyra_ble.dart) handles Android permissions, scanning, GATT and notifications through universal_ble. Protocol decoding, calibration, diagnostics, demo behavior and storage use the same Python code as the desktop app.

## Signing and updates

Keep the original PKCS#12 keystore and its password backed up privately. The release certificate SHA-256 fingerprint is

```text
73:AA:2B:6C:95:CD:F1:0A:0E:14:F2:E9:83:CB:6D:16:02:8B:64:53:01:E3:BF:28:EE:87:D3:0D:81:D0:CC:51
```

For manual signing, use Android SDK Build Tools on the generated APK. Substitute the actual paths. Enter the password at the prompt.

```sh
apksigner sign --ks /private/Verdyra.p12 --ks-key-alias verdyra --out Verdyra-android.apk /path/to/build.apk
apksigner verify --verbose --print-certs Verdyra-android.apk
```

Compare the signer fingerprint and verify the APK installs over the previous version without losing readings. Keep the application ID and signer unchanged.

## Android 7.1 hardware check

Install the release APK. Try the demo and both exports, deny and re-grant scan access, then connect to the full 0.12.0 firmware with the lamp disconnected. Check a ten-minute stream, toggle Bluetooth and reconnect three times. Check screen lock and resume, switch pages and verify that the desktop can reconnect after disconnection. Use disposable Wi-Fi credentials on a trusted test network. The firmware sends credentials unencrypted over BLE.

[Back to Verdyra](../../README.md)
