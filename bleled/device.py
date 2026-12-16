"""Async controller: connect to a strip and send protocol commands."""
from __future__ import annotations

import asyncio

from bleak import BleakClient, BleakScanner
from bleak.backends.device import BLEDevice

from .protocols import PROTOCOLS, Protocol, guess

# Many controllers silently drop frames that arrive too close together.
MIN_GAP_S = 0.05


async def discover(timeout: float = 8.0):
    """Return [(device, advertisement, guessed_protocol_or_None)], strongest signal first."""
    found = await BleakScanner.discover(timeout=timeout, return_adv=True)
    rows = []
    for dev, adv in found.values():
        name = dev.name or adv.local_name
        rows.append((dev, adv, guess(name, adv.service_uuids)))
    rows.sort(key=lambda r: r[1].rssi, reverse=True)
    return rows


class LedStrip:
    """Usage:

        async with LedStrip("AA:BB:CC:DD:EE:FF") as led:
            await led.power(True)
            await led.color(255, 0, 0)
    """

    def __init__(self, address: str | BLEDevice, protocol: str | Protocol | None = None):
        self.address = address
        self.protocol = PROTOCOLS[protocol] if isinstance(protocol, str) else protocol
        self.client = BleakClient(address, timeout=20)
        self._last = 0.0

    async def __aenter__(self):
        await self.client.connect()
        if self.protocol is None:
            uuids = [s.uuid for s in self.client.services]
            self.protocol = guess(getattr(self.address, "name", None), uuids)
            if self.protocol is None:
                await self.client.disconnect()
                raise RuntimeError(
                    "Unknown controller: no known protocol matches its GATT services. "
                    "Run `python -m bleled dump <address>` and see docs/REVERSE-ENGINEERING.md")
        return self

    async def __aexit__(self, *exc):
        await self.client.disconnect()

    async def write(self, data: bytes, char: str | None = None):
        loop = asyncio.get_running_loop()
        wait = MIN_GAP_S - (loop.time() - self._last)
        if wait > 0:
            await asyncio.sleep(wait)
        await self.client.write_gatt_char(char or self.protocol.write_uuid, data, response=False)
        self._last = loop.time()

    async def power(self, on: bool):
        await self.write(self.protocol.power(on))

    async def color(self, r: int, g: int, b: int):
        await self.write(self.protocol.color(r, g, b))

    async def brightness(self, percent: int):
        await self.write(self.protocol.brightness(percent))

    async def effect(self, name_or_code: str | int):
        code = self.protocol.effects[name_or_code] if isinstance(name_or_code, str) else name_or_code
        await self.write(self.protocol.effect(code))

    async def speed(self, percent: int):
        await self.write(self.protocol.speed(percent))
