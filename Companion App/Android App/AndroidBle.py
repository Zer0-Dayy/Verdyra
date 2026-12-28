"""Flet transport for Android. All protocol logic stays in the shared client."""

import base64
import json
from typing import Optional

import flet as ft

from Links import Target
from Protocol import SERVICE_UUID


@ft.control("VerdyraBle")
class AndroidRadio(ft.Service):
    on_packet: Optional[ft.ControlEventHandler["AndroidRadio"]] = None

    def init(self):
        self.current = None
        self.generation = 0
        self.on_packet = self._packet

    async def _packet(self, event):
        packet = json.loads(event.data)
        client = self.current
        if client is None or client.token != packet["token"]:
            return
        if packet.get("lost"):
            client.lost = True
            client.disconnected(client)
            return
        uuid = packet["uuid"]
        if uuid in client.callbacks and not client.lost:
            client.callbacks[uuid](uuid, base64.b64decode(packet["value"]))

    async def scan(self, timeout=9.0):
        result = await self._invoke_method(
            "scan", {"service": SERVICE_UUID, "ms": int(timeout * 1000)}, timeout=90)
        if result.get("error"):
            raise RuntimeError(result["error"])
        if not result["heardAny"]:
            raise RuntimeError(
                "Android received no BLE advertisements. Keep the screen on, check Bluetooth "
                "and scan permissions, then try again in 30 seconds.")
        targets = [Target("ble", d.get("name") or "Verdyra controller", d["address"],
                          d.get("rssi"), name_only=not d["advertised"]) for d in result["devices"]]
        return sorted(targets, key=lambda t: (t.name_only, t.label.lower()))

    def client(self, address, disconnected):
        self.generation += 1
        self.current = AndroidClient(self, address, self.generation, disconnected)
        return self.current


class AndroidClient:
    # Stay within the ATT default even on older adapters. Never assume a larger MTU.
    mtu_size = 23

    def __init__(self, radio, address, token, disconnected):
        self.radio = radio
        self.address = address
        self.token = token
        self.disconnected = disconnected
        self.lost = False
        self.callbacks = {}
        self.characteristics = set()
        self.services = self

    async def _call(self, method, **values):
        result = await self.radio._invoke_method(method, {
            "service": SERVICE_UUID, "token": self.token, "address": self.address, **values
        }, timeout=35 if method == "connect" else 12)
        if method != "disconnect" and (self.lost or self.radio.current is not self):
            raise ConnectionError("Bluetooth connection closed")
        return result

    async def connect(self):
        self.characteristics = set(await self._call("connect"))
        if not self.characteristics:
            raise ConnectionError("This device does not expose the Verdyra Bluetooth service. "
                                  "Check the controller firmware and scan again.")

    def get_characteristic(self, uuid):
        return uuid if uuid in self.characteristics else None

    async def start_notify(self, uuid, callback):
        self.callbacks[uuid] = callback
        await self._call("subscribe", uuid=uuid)

    async def read_gatt_char(self, uuid):
        return base64.b64decode(await self._call("read", uuid=uuid))

    async def write_gatt_char(self, uuid, chunk, *, response):
        if not response:
            raise ValueError("Verdyra requires writes with response")
        await self._call("write", uuid=uuid, value=base64.b64encode(chunk).decode("ascii"))

    async def disconnect(self):
        if self.radio.current is self:
            self.radio.current = None
            self.callbacks.clear()
            await self._call("disconnect")
