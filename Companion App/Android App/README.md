# Verdyra for Android

[Download the signed APK](https://github.com/Zer0-Dayy/Verdyra/releases/latest/download/Verdyra-android.apk) · [All releases](https://github.com/Zer0-Dayy/Verdyra/releases) · [Shared app guide](../README.md)

The APK targets Android 7.1 (API 25) and newer. A live connection requires Bluetooth Low Energy. Physical Bluetooth operation on the Android 7.1 test handset still needs verification.

## Install

> **Android users upgrading from v0.13.x or earlier**
>
> Verdyra changed its signing key in v0.14.0. Before uninstalling the old app, export your readings from **Metrics** to CSV or JSON and verify the files outside the app. Uninstalling removes local readings and settings. The exports are for reference and cannot be imported back into the app. Uninstall the old version, then install the new APK.

1. Download the APK from the project release and [verify the file](../README.md#verify-a-download).
2. On **Android 7.1**, temporarily enable **Settings → Security → Unknown sources**. Open the APK from Downloads, install it and turn **Unknown sources** off again. On **Android 8 or newer**, grant the browser or file manager permission to install unknown apps when prompted, then revoke that permission after installation.
3. Launch **Verdyra**. Use the upper-left menu for navigation on a narrow screen. Open **Connection** to [scan for your controller](../README.md#connect-a-controller).

## Bluetooth and recording

- **Android 7.1–11** — Turn on Bluetooth and system Location. Allow location access when scanning. These Android versions use that permission for BLE discovery. Verdyra does not request GPS coordinates.
- **Android 12 and later** — Grant **Nearby devices** for Bluetooth scanning and connection.
- **Live connection** — Disconnect any other client, scan and [connect to Hydro-ESP1](../README.md#connect-a-controller). Leave the app in the foreground while collecting data. When Android pauses the app it releases the board, then attempts to reconnect when you return. Samples missed while disconnected cannot be recovered from the board.
- **History** — Measurements and settings are in the app's private SQLite database. **Metrics** lets you filter, plot and export CSV or JSON through the Android file picker. Opening the picker can pause monitoring. Export important data before uninstalling or clearing app storage.

### Scanning on Android 7.1 and LineageOS 14.1

1. Follow the [installation steps](#install), then open **Connection**.
2. Turn on Bluetooth and the system Location switch. In **Settings → Apps → Verdyra → Permissions**, allow **Location**. If LineageOS Privacy Guard is enabled for Verdyra, check that it permits location access.
3. Disconnect the desktop app or any other client. Tap **Scan for controllers** once and keep the screen on for nine seconds. Look for **Hydro-ESP1**.

The app matches the Verdyra service UUID even if Android hides the name. When only a name like **Hydro-ESP1** is available, the result is marked **Name match only**. Verdyra checks the service and all four characteristics on connection before sending commands. The firmware uses an open connection, so confirm the board address before sending settings.

## Troubleshooting

| Symptom | What to check |
| --- | --- |
| Android received no BLE advertisements | Check the Location switch and permission on Android 7.1–11, keep the screen on and wait 30 seconds before retrying. Android limits frequent scans. |
| Other BLE devices were detected | Check that the board runs the full firmware. Look for `ble: advertising as Hydro-ESP1` on the serial console. The board stops advertising while another device is connected. |
| Device does not expose the Verdyra service | The name alone matched. Check the board address and firmware. Generic ESP32 sketches and individual sensor examples do not provide this service. |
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

The script stages the shared sources and icon under `build/src` and runs `flet build apk`. The APK is under `build/apk`. The default local signing key is for development. For transport and export tests, use the [desktop development environment](../Desktop%20App/Readme.md#develop-and-test) and run `python -m pytest tests "../Android App/tests"` from **Desktop App**. To check the Dart service, run `flutter pub get`, `dart analyze lib test` and `flutter test` in [bridge/flutter/verdyra_ble](bridge/flutter/verdyra_ble).

[AndroidBle.py](AndroidBle.py) adapts the Flet service to the [shared Bluetooth client](../Desktop%20App/BleLink.py). The [Dart service](bridge/flutter/verdyra_ble/lib/verdyra_ble.dart) handles Android permissions, scanning, GATT and notifications through universal_ble. [Discovery](bridge/flutter/verdyra_ble/lib/discovery.dart) uses a bounded foreground scan for legacy BLE advertisements and merges matching packets by address. Keep universal_ble at 3.4.0 or newer for the [Android 7 scan callback fix](https://github.com/Navideck/universal_ble/issues/383). The D-Bus override resolves a Linux dependency conflict in the Android Flutter build. It has no effect on the desktop Bleak client.

Protocol decoding, calibration, diagnostics and storage use the same Python code as the desktop app.

## Signing and updates

Keep the v0.14.0 PKCS#12 keystore and its password backed up privately. The release certificate SHA-256 fingerprint is

```text
7B:6A:23:91:01:08:63:0B:41:93:85:78:08:58:AD:71:F2:76:66:9C:5A:C0:7B:01:48:DD:8F:8D:74:FB:77:B7
```

For manual signing, use Android SDK Build Tools on the generated APK. Substitute the actual paths. Enter the password at the prompt.

```sh
apksigner sign --ks /private/Verdyra.p12 --ks-key-alias verdyra --out Verdyra-android.apk /path/to/build.apk
apksigner verify --verbose --print-certs Verdyra-android.apk
```

Compare the signer fingerprint and verify that updates signed with the v0.14.0 key install over v0.14.0 or later without losing readings. Keep the application ID and signer unchanged.

## Android 7.1 hardware check

Install the release APK. Deny and re-grant scan access, then connect to the full 0.12.0 firmware with the lamp disconnected. Check a ten-minute stream, export CSV and JSON from **Metrics**, toggle Bluetooth and reconnect three times. Check screen lock and resume, switch pages and verify that the desktop can reconnect after disconnection. Use disposable Wi-Fi credentials on a trusted test network. The firmware sends credentials unencrypted over BLE.

[Back to Verdyra](../../README.md)
