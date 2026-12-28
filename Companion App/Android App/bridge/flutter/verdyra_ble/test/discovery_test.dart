import 'package:flutter_test/flutter_test.dart';
import 'package:universal_ble/universal_ble.dart';
import 'package:verdyra_ble/discovery.dart';

const service = '98a90f00-346e-4e65-9cbd-7687685bdc01';

class Radio extends UniversalBlePlatform {
  bool granted = true;
  bool requested = false;
  bool scanning = false;
  bool scannerAvailable = true;
  int stops = 0;
  AvailabilityState state = AvailabilityState.poweredOn;
  final advertisements = <BleDevice>[];

  @override
  Future<bool> hasPermissions({bool withAndroidFineLocation = false}) async =>
      granted;
  @override
  Future<void> requestPermissions(
      {bool withAndroidFineLocation = false}) async {
    requested = true;
    throw StateError('permission denied');
  }

  @override
  Future<AvailabilityState> getBluetoothAvailabilityState() async => state;
  @override
  Future<void> startScan(
      {ScanFilter? scanFilter, PlatformConfig? platformConfig}) async {
    expect(scanFilter, isNull);
    expect(platformConfig!.android!.legacy, isTrue);
    expect(platformConfig.android!.scanMode, AndroidScanMode.lowLatency);
    scanning = scannerAvailable;
    for (final packet in advertisements) {
      updateScanResult(packet);
    }
  }

  @override
  Future<bool> isScanning() async => scanning;
  @override
  Future<void> stopScan() async {
    scanning = false;
    stops++;
  }

  @override
  dynamic noSuchMethod(Invocation invocation) => super.noSuchMethod(invocation);
}

void main() {
  late Radio radio;
  setUp(() {
    radio = Radio();
    UniversalBle.setInstance(radio);
  });

  Future<Map<String, dynamic>> scan({int sdk = 25, bool location = true}) =>
      ControllerScan(service).run(sdk, Duration.zero,
          locationEnabled: () async {
        expect(sdk, lessThan(31));
        return location;
      });

  test(
      'API 25 accepts unknown connectability, merges packets and excludes unrelated devices',
      () async {
    radio.advertisements.addAll([
      BleDevice(deviceId: 'AA', name: null, services: [service.toUpperCase()]),
      BleDevice(deviceId: 'aa', name: 'Hydro-ESP1', rssi: -55),
      BleDevice(deviceId: 'AA', name: null),
      BleDevice(deviceId: 'bb', name: 'Hydro-ESP2'),
      BleDevice(deviceId: 'cc', name: 'ESP32'),
      BleDevice(deviceId: 'dd', name: 'Hydro-ESP3 speaker'),
      BleDevice(deviceId: 'ee', name: null, services: [service]),
    ]);
    final result = await scan();
    expect(result['heardAny'], true);
    expect(result['devices'], [
      {'address': 'aa', 'name': 'Hydro-ESP1', 'rssi': -55, 'advertised': true},
      {
        'address': 'bb',
        'name': 'Hydro-ESP2',
        'rssi': null,
        'advertised': false
      },
      {'address': 'ee', 'name': null, 'rssi': null, 'advertised': true},
    ]);
    expect(radio.stops, 1);
    expect(radio.scanning, false);
  });

  test('denied permissions name the Android setting', () async {
    radio.granted = false;
    expect((await scan())['error'], contains('Allow Location'));
    expect(radio.requested, true);
    expect((await scan(sdk: 31))['error'], contains('Nearby devices'));
    expect(radio.stops, 0);
  });

  test('location switch is required only through API 30', () async {
    expect((await scan(sdk: 30, location: false))['error'],
        contains('Turn on Location'));
    expect((await scan(sdk: 31, location: false))['heardAny'], false);
    expect(radio.stops, 1);
  });

  test('distinguish Bluetooth off, scan start failure and unrelated devices',
      () async {
    radio.state = AvailabilityState.poweredOff;
    expect((await scan())['error'], contains('Turn on Bluetooth'));
    radio.state = AvailabilityState.poweredOn;
    radio.scannerAvailable = false;
    expect((await scan())['error'], contains('could not start'));
    expect(radio.stops, 1);
    radio.scannerAvailable = true;
    radio.advertisements.add(BleDevice(deviceId: 'ee', name: 'speaker'));
    expect(await scan(), {'devices': [], 'heardAny': true});
  });
}
