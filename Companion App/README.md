# Verdyra companion app

[Windows and Linux](Desktop%20App/Readme.md) · [Android](Android%20App/README.md) · [Downloads](https://github.com/Zer0-Dayy/Verdyra/releases/latest)

Verdyra displays the controller's ten measurements and records them on the device running the app. Each computer or phone keeps its own history. The ESP32-S3 controls the lamp independently.

## Try the demo

Open **Connection → Try demo → Scan for controllers** and connect to **Hydro-ESP1 (demo)**. On a phone, open the menu in the upper left to change pages. Try switching off **External 5 V present** in the demo. Check how the pH reading changes on **Dashboard**, then open **Metrics** and export a CSV. The [walkthrough](Desktop%20App/Readme.md#walk-through-the-demo) explains what to expect.

To leave the simulator, open **Connection**, disconnect and select **Exit demo**. Simulated samples stay separate from hardware samples.

## Connect a controller

1. Power the ESP32-S3 running the [full firmware](../Firmware/README.md#bench-bring-up). Disconnect any computer or phone already using the board. It accepts one Bluetooth LE connection.
2. Open **Connection → Scan for controllers** and connect to **Hydro-ESP1**. The current firmware uses an open link without pairing. Use a trusted environment. Anyone nearby can connect to an available controller, and Wi-Fi credentials travel over BLE in clear text.
3. Check **Dashboard** for power, alarms, live measurements and hardware diagnostics. Open **Sensors** to choose which modules are enabled.

| Task | Instructions |
| --- | --- |
| Calibrate pH, TDS or light | [Capture reference readings and save calibration](Desktop%20App/Readme.md#calibrate-a-probe) |
| Plot history or save CSV and JSON | [Choose a controller, measurements and time range](Desktop%20App/Readme.md#review-and-export-history) |
| Configure the board's Wi-Fi or MQTT broker | [Publish readings from the controller](Desktop%20App/Readme.md#publish-readings-to-mqtt) |
| Resolve connection problems | [Desktop](Desktop%20App/Readme.md#troubleshooting) · [Android](Android%20App/README.md#troubleshooting) |

## Verify a download

Download [SHA256SUMS](https://github.com/Zer0-Dayy/Verdyra/releases/latest/download/SHA256SUMS) from the same release as your file. On Linux run `sha256sum --check --ignore-missing SHA256SUMS` in the download folder. In Windows PowerShell run `Get-FileHash .\Verdyra-windows-x64.exe -Algorithm SHA256` and compare the result with the matching entry. You can also verify the APK this way on a computer before transferring it to the phone.

## Build from source

```sh
git clone https://github.com/Zer0-Dayy/Verdyra.git
cd Verdyra
```

- [Desktop App](Desktop%20App/Readme.md#run-from-source) contains the shared Flet screens, simulator, [protocol](Desktop%20App/Protocol.py), history and exports, plus the Bleak desktop client and packaging scripts.
- [Android App](Android%20App/README.md#build-the-apk) stages the shared Python files with an Android Flet service for BLE. Change shared behavior in the original Python files. The generated build directory is disposable.
- [FirmwareContract.md](FirmwareContract.md) defines the BLE v2 wire format used by both clients. The application and firmware have independent version numbers.

## Release builds

The [companion workflow](../.github/workflows/companion.yml) runs tests and builds Windows, Linux and Android files. For a new release update the desktop product versions and Android project version, increase the Android build number in `build_android.py`, and tag the commit with the corresponding `v` version.

For automatic release drafts configure `VERDYRA_KEYSTORE_BASE64` with the base64-encoded release keystore and `VERDYRA_KEYSTORE_PASSWORD` with its password in GitHub Actions secrets. The signing job uses alias `verdyra` and checks the certificate before creating the draft. Without those secrets, download the workflow artifacts, [sign the APK offline](Android%20App/README.md#signing-and-updates) and generate SHA256SUMS from the final three files before publishing. Keep the filenames unchanged so the download links continue working.

[Back to the project](../README.md)
