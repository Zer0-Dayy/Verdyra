import 'package:permission_handler/permission_handler.dart';
import 'package:universal_ble/universal_ble.dart';

/// An ESP can put its service and its name in separate advertising packets.
/// Do not rely on Android's hardware filter or require a connectable flag
/// (it is unknown on API 25). Only matching candidates leave this process.
class ControllerScan {
  ControllerScan(this.service);

  final String service;
  final _devices = <String, Map<String, dynamic>>{};
  static final _firmwareName =
      RegExp(r'^Hydro-ESP[0-9]+$', caseSensitive: false);
  bool _heardAny = false;

  void _receive(BleDevice device) {
    _heardAny = true;
    final id = device.deviceId.toLowerCase();
    final previous = _devices[id];
    final name = device.name?.trim() ?? '';
    final matched = device.services.contains(service) ||
        device.serviceData.containsKey(service);
    if (previous == null && !matched && !_firmwareName.hasMatch(name)) return;
    _devices[id] = {
      'address': id,
      'name': name.isNotEmpty ? name : previous?['name'],
      'rssi': device.rssi ?? previous?['rssi'],
      'advertised': matched || previous?['advertised'] == true,
    };
  }

  static Future<bool> _locationEnabled() async =>
      (await Permission.location.serviceStatus).isEnabled;

  Future<Map<String, dynamic>> run(
    int sdk,
    Duration duration, {
    Future<bool> Function() locationEnabled = _locationEnabled,
  }) async {
    final legacy = sdk < 31;
    final permission = legacy ? 'Location' : 'Nearby devices';
    if (!await UniversalBle.hasPermissions()) {
      try {
        await UniversalBle.requestPermissions();
      } catch (_) {
        // Android can reject a request without opening the prompt again.
        if (await UniversalBle.hasPermissions()) rethrow;
      }
      if (!await UniversalBle.hasPermissions()) {
        return {
          'error':
              'Allow $permission in Settings → Apps → Verdyra → Permissions, then scan again.'
        };
      }
    }
    final state = await UniversalBle.getBluetoothAvailabilityState();
    if (state != AvailabilityState.poweredOn) {
      return {
        'error': state == AvailabilityState.poweredOff
            ? 'Turn on Bluetooth, then scan again.'
            : 'Bluetooth LE is unavailable (${state.name}). Check Bluetooth in Android settings.'
      };
    }
    if (legacy && !await locationEnabled()) {
      return {
        'error':
            'Turn on Location in Android settings, then scan again. Android 7–11 needs it for Bluetooth discovery.'
      };
    }

    final results = UniversalBle.scanStream.listen(_receive);
    try {
      await UniversalBle.startScan(
        platformConfig: PlatformConfig(
          android: AndroidOptions(
            legacy: true,
            scanMode: AndroidScanMode.lowLatency,
            reportDelayMillis: 0,
          ),
        ),
      );
      try {
        if (!await UniversalBle.isScanning()) {
          return {
            'error':
                'Android could not start the Bluetooth scan. Wait 30 seconds and retry.'
          };
        }
        await Future<void>.delayed(duration);
      } finally {
        await UniversalBle.stopScan();
      }
    } finally {
      await results.cancel();
    }
    return {'devices': _devices.values.toList(), 'heardAny': _heardAny};
  }
}
