"""Exercise the Flet service boundary without a phone or a controller."""

import asyncio
import base64
import json
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT.parent / "Desktop App")]

from AndroidBle import AndroidRadio
from BleLink import BleLink
from MetricsPage import _export_bytes
from Protocol import COMMAND_UUID, RESULT_UUID, SERVICE_UUID, STATE_UUID, TELEMETRY_UUID, Decoder, encode
from Store import Store, default_directory


def test_android_radio_framing_commands_and_reconnect(monkeypatch):
    async def scenario():
        radio = AndroidRadio()
        messages, drops, writes, subscribed = [], [], [], []
        link = BleLink(lambda _, msg: messages.append(msg), lambda _, reason: drops.append(reason), radio)
        decoder = Decoder()

        async def packet(token, uuid, chunk):
            data = {"token": token, "uuid": uuid, "value": base64.b64encode(chunk).decode()}
            await radio.on_packet(SimpleNamespace(data=json.dumps(data)))

        async def invoke(method, args, timeout):
            assert args["service"] == SERVICE_UUID
            if method == "scan":
                return {"heardAny": True, "devices": [
                    {"address": "aa:bb", "name": "Hydro-ESP1", "rssi": -42, "advertised": True}]}
            assert args["address"] == "aa:bb"
            if method == "connect":
                return [COMMAND_UUID, STATE_UUID, TELEMETRY_UUID, RESULT_UUID]
            if method == "subscribe":
                subscribed.append(args["uuid"])
            elif method == "read":
                return base64.b64encode(encode({"v": 2, "type": "state"})).decode()
            elif method == "write":
                assert args["uuid"] == COMMAND_UUID
                chunk = base64.b64decode(args["value"])
                assert 0 < len(chunk) <= 20
                writes.append(chunk)
                for request in decoder.feed(chunk):
                    assert request["op"] == "get_sensors"
                    response = encode({"v": 2, "type": "result", "id": request["id"],
                                       "status": "ok", "data": {"sensors": []}})
                    await packet(args["token"], RESULT_UUID, response[:1])
                    await packet(args["token"], RESULT_UUID, response[1:])
            else:
                assert method == "disconnect"

        monkeypatch.setattr(radio, "_invoke_method", invoke)
        target, = await radio.scan()
        await link.connect(target)
        assert subscribed == [STATE_UUID, TELEMETRY_UUID, RESULT_UUID]
        assert messages == [{"v": 2, "type": "state"}]
        msg = {"v": 2, "type": "telemetry", "unit": "°C"}
        payload = encode(msg)
        await packet(1, TELEMETRY_UUID, payload[:4])
        assert await link.send("get_sensors", {}) == {"sensors": []}
        assert len(writes) > 1
        await packet(1, TELEMETRY_UUID, payload[4:] + payload)
        assert messages[1:] == [msg, msg]
        await radio.on_packet(SimpleNamespace(data='{"token":1,"lost":true}'))
        await asyncio.sleep(0)
        assert not link.connected and len(drops) == 1
        await link.connect(target)
        await packet(1, TELEMETRY_UUID, payload)
        assert len(messages) == 4
        await link.disconnect()
        assert radio.current is None
    asyncio.run(scenario())


def test_failed_discovery_releases_controller(monkeypatch):
    async def scenario():
        radio = AndroidRadio()
        closed = []

        async def invoke(method, args, timeout):
            if method == "connect":
                return [STATE_UUID]
            closed.append(method)

        monkeypatch.setattr(radio, "_invoke_method", invoke)
        link = BleLink(lambda *_: None, lambda *_: None, radio)
        with pytest.raises(RuntimeError, match="missing GATT"):
            await link.connect(SimpleNamespace(address="a"))
        assert not link.connected and radio.current is None and closed == ["disconnect"]
    asyncio.run(scenario())


@pytest.mark.parametrize("kind", ["csv", "json"])
def test_android_document_export_and_storage(monkeypatch, tmp_path, kind):
    monkeypatch.setattr(sys, "platform", "android")
    monkeypatch.setenv("FLET_APP_STORAGE_DATA", str(tmp_path))
    assert default_directory() == tmp_path
    store = Store()
    store.record_samples("ESP", 2, 3, [dict(metric="ph", seq=1, value=None, unit="pH",
                         health="UNPOWERED", quality=0, cal_rev=0, age_ms=12)], "ble")
    count, content = _export_bytes(tmp_path, kind, ("ESP", ["ph"], None, None, False, "0.12.0"))
    assert count == 1 and b"UNPOWERED" in content
    if kind == "json":
        assert json.loads(content)["meta"]["app"] == "Verdyra"
    assert not list(tmp_path.glob("*/metrics.*"))
    store.close()


def test_scan_reports_permission_and_radio_errors_and_marks_name_matches(monkeypatch):
    async def scenario():
        radio = AndroidRadio()
        replies = iter([
            {"error": "Turn on Location"},
            {"devices": [], "heardAny": False},
            {"devices": [], "heardAny": True},
            {"devices": [{"name": "Hydro-ESP1", "address": "aa", "advertised": False},
                         {"name": None, "address": "bb", "advertised": True}], "heardAny": True},
        ])

        async def invoke(method, args, timeout):
            assert method == "scan" and args == {"service": SERVICE_UUID, "ms": 9000}
            return next(replies)

        monkeypatch.setattr(radio, "_invoke_method", invoke)
        with pytest.raises(RuntimeError, match="Location"):
            await radio.scan()
        with pytest.raises(RuntimeError, match="no BLE advertisements"):
            await radio.scan()
        assert await radio.scan() == []
        verified, possible = await radio.scan()
        assert verified.address == "bb" and not verified.name_only
        assert possible.address == "aa" and possible.name_only
    asyncio.run(scenario())


def test_name_only_cannot_bypass_gatt_checks(monkeypatch):
    async def scenario():
        radio = AndroidRadio()
        calls = []

        async def invoke(method, args, timeout):
            calls.append(method)
            return []

        monkeypatch.setattr(radio, "_invoke_method", invoke)
        link = BleLink(lambda *_: None, lambda *_: None, radio)
        with pytest.raises(ConnectionError, match="Verdyra Bluetooth service"):
            await link.connect(SimpleNamespace(address="aa", name_only=True))
        assert calls == ["connect", "disconnect"]
        assert radio.current is None and not link.connected
    asyncio.run(scenario())
