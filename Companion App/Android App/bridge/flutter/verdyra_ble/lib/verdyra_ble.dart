import 'dart:async';
import 'dart:convert';

import 'package:flet/flet.dart';
import 'package:universal_ble/universal_ble.dart';

class Extension extends FletExtension {
  @override
  FletService? createService(Control control) =>
      control.type == 'VerdyraBle' ? _Radio(control: control) : null;
}

/// One physical link per controller. Python owns framing, retries and commands.
/// A generation accompanies every event so late packets cannot cross sessions.
class _Radio extends FletService {
  _Radio({required super.control});

  int? _generation;
  String? _id;
  bool _scanning = false;
  final _listeners = <StreamSubscription>[];

  @override
  void init() {
    super.init();
    control.addInvokeMethodListener(_invoke);
  }

  Future<List<Map<String, dynamic>>> _scan(String service, int ms) async {
    if (_scanning) throw StateError('A scan is already in progress.');
    _scanning = true;
    try {
      if (!await UniversalBle.hasPermissions()) {
        await UniversalBle.requestPermissions();
      }
      if (!await UniversalBle.hasPermissions()) {
        throw StateError('Allow Bluetooth scanning in Android settings.');
      }
      final state = await UniversalBle.getBluetoothAvailabilityState();
      if (state != AvailabilityState.poweredOn) {
        throw StateError('Bluetooth is ${state.name}. Check Android settings.');
      }
      final devices = <String, Map<String, dynamic>>{};
      final results = UniversalBle.scanStream.listen((device) {
        if (device.services.contains(service)) {
          devices[device.deviceId] = {
            'address': device.deviceId,
            'name': device.name,
            'rssi': device.rssi,
          };
        }
      });
      try {
        await UniversalBle.startScan(
          scanFilter: ScanFilter(withServices: [service]),
        );
        await Future<void>.delayed(Duration(milliseconds: ms));
      } finally {
        await results.cancel();
        await UniversalBle.stopScan();
      }
      return devices.values.toList();
    } finally {
      _scanning = false;
    }
  }

  Future<void> _close() async {
    final id = _id;
    _generation = null;
    _id = null;
    final listeners = _listeners.toList();
    _listeners.clear();
    for (final sub in listeners) {
      await sub.cancel();
    }
    if (id != null) {
      await UniversalBle.disconnect(id, timeout: const Duration(seconds: 5));
    }
  }

  Future<dynamic> _invoke(String method, dynamic args) async {
    final String service = args['service'];
    if (method == 'scan') return _scan(service, args['ms']);
    final int token = args['token'];
    final String id = args['address'];
    if (method == 'connect') {
      await _close();
      _generation = token;
      _id = id;
      await UniversalBle.connect(id, timeout: const Duration(seconds: 15));
      if (token != _generation) {
        await UniversalBle.disconnect(id);
        throw StateError('Connection cancelled.');
      }
      _listeners.add(
        UniversalBle.connectionStream(id).listen((connected) {
          if (!connected && token == _generation) {
            control.triggerEvent(
              'packet',
              jsonEncode({'token': token, 'lost': true}),
            );
          }
        }),
      );
      final services = await UniversalBle.discoverServices(id);
      return services
          .where((s) => s.uuid == service)
          .expand((s) => s.characteristics)
          .map((c) => c.uuid)
          .toList();
    }
    if (token != _generation || id != _id) {
      if (method == 'disconnect') return null;
      throw StateError('Bluetooth connection closed.');
    }
    if (method == 'disconnect') {
      await _close();
      return null;
    }
    final String uuid = args['uuid'];
    switch (method) {
      case 'subscribe':
        _listeners.add(
          UniversalBle.characteristicValueStream(
            id,
            uuid,
            serviceId: service,
          ).listen((bytes) {
            if (token == _generation) {
              control.triggerEvent(
                'packet',
                jsonEncode({
                  'token': token,
                  'uuid': uuid,
                  'value': base64Encode(bytes),
                }),
              );
            }
          }),
        );
        await UniversalBle.subscribeNotifications(id, service, uuid);
        return null;
      case 'read':
        return base64Encode(await UniversalBle.read(id, service, uuid));
      case 'write':
        await UniversalBle.write(
          id,
          service,
          uuid,
          base64Decode(args['value']),
          withoutResponse: false,
        );
        return null;
      default:
        throw ArgumentError(method);
    }
  }

  @override
  void dispose() {
    control.removeInvokeMethodListener(_invoke);
    unawaited(_close());
    super.dispose();
  }
}
