"""Protocol definitions for cheap Bluetooth LE LED controllers.

Each protocol is a small class that turns a high-level action (power, color,
brightness, effect, speed) into the raw bytes the controller expects. Adding a
new controller means adding one subclass and registering it in PROTOCOLS.

Every protocol carries a `status`:
  - "verified":   tested on real hardware by a contributor (see devices/)
  - "unverified": reported by the community, needs someone to confirm it
"""
from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class Protocol:
    id: str
    name: str
    status: str
    service_uuid: str
    write_uuid: str
    notify_uuid: str | None = None
    name_prefixes: tuple[str, ...] = ()
    apps: tuple[str, ...] = ()
    effects: dict[str, int] = field(default_factory=dict)

    # ---- override these in subclasses ----
    def power(self, on: bool) -> bytes:
        raise NotImplementedError

    def color(self, r: int, g: int, b: int) -> bytes:
        raise NotImplementedError

    def brightness(self, percent: int) -> bytes:
        raise NotImplementedError(f"{self.id} has no brightness command mapped yet")

    def effect(self, code: int) -> bytes:
        raise NotImplementedError(f"{self.id} has no effect command mapped yet")

    def speed(self, percent: int) -> bytes:
        raise NotImplementedError(f"{self.id} has no speed command mapped yet")

    # ---- helpers ----
    def matches_name(self, name: str | None) -> bool:
        return bool(name) and name.upper().startswith(tuple(p.upper() for p in self.name_prefixes))


def _clamp(v: int, lo: int = 0, hi: int = 255) -> int:
    return max(lo, min(hi, int(v)))


# --------------------------------------------------------------------------
# ELK-BLEDOM  (apps: duoCo Strip, Lotus Lantern, Lotus Lamp X)
# Full write-up: devices/elk-bledom/README.md
# --------------------------------------------------------------------------
class ElkBledom(Protocol):
    """9-byte frames: 7E 00 <cmd> <a> <b> <c> <d> 00 EF"""

    def __init__(self):
        super().__init__(
            id="elk-bledom",
            name="ELK-BLEDOM",
            status="verified",
            service_uuid="0000fff0-0000-1000-8000-00805f9b34fb",
            write_uuid="0000fff3-0000-1000-8000-00805f9b34fb",
            notify_uuid="0000fff4-0000-1000-8000-00805f9b34fb",
            name_prefixes=("ELK-BLEDOM", "ELK-BLE", "MELK", "ELK-LAMPL", "ELK-BULB"),
            apps=("duoCo Strip", "Lotus Lantern", "Lotus Lamp X"),
            effects={
                "jump_3": 0x87, "jump_7": 0x88,
                "crossfade_3": 0x89, "crossfade_7": 0x8A,
                "fade_red": 0x8B, "fade_green": 0x8C, "fade_blue": 0x8D,
                "fade_yellow": 0x8E, "fade_cyan": 0x8F, "fade_purple": 0x90, "fade_white": 0x91,
                "crossfade_red_green": 0x92, "crossfade_red_blue": 0x93, "crossfade_green_blue": 0x94,
                "strobe_7": 0x95, "strobe_red": 0x96, "strobe_green": 0x97, "strobe_blue": 0x98,
                "strobe_yellow": 0x99, "strobe_cyan": 0x9A, "strobe_purple": 0x9B, "strobe_white": 0x9C,
            },
        )

    @staticmethod
    def frame(cmd: int, a: int = 0, b: int = 0, c: int = 0, d: int = 0) -> bytes:
        return bytes([0x7E, 0x00, cmd, a, b, c, d, 0x00, 0xEF])

    def power(self, on):
        return self.frame(0x04, 0xF0, 0x00, 0x01, 0xFF) if on else self.frame(0x04, 0x00, 0x00, 0x00, 0xFF)

    def color(self, r, g, b):
        return self.frame(0x05, 0x03, _clamp(r), _clamp(g), _clamp(b))

    def brightness(self, percent):
        return self.frame(0x01, _clamp(percent, 0, 100))

    def effect(self, code):
        return self.frame(0x03, code, 0x03)

    def speed(self, percent):
        return self.frame(0x02, _clamp(percent, 0, 100))


# --------------------------------------------------------------------------
# Triones / HappyLighting  (apps: Happy Lighting, Triones, LEDnet)
# Community-reported, NOT yet verified by this project. If you own one,
# please test it and open a PR (see CONTRIBUTING.md).
# --------------------------------------------------------------------------
class Triones(Protocol):
    def __init__(self):
        super().__init__(
            id="triones",
            name="Triones / HappyLighting",
            status="unverified",
            service_uuid="0000ffd5-0000-1000-8000-00805f9b34fb",
            write_uuid="0000ffd9-0000-1000-8000-00805f9b34fb",
            notify_uuid="0000ffd4-0000-1000-8000-00805f9b34fb",
            name_prefixes=("Triones", "LEDBlue", "LEDBLE", "Dream"),
            apps=("Happy Lighting", "Triones", "LEDnet"),
            effects={f"builtin_{i}": 0x25 + i for i in range(20)},
        )

    def power(self, on):
        return bytes([0xCC, 0x23 if on else 0x24, 0x33])

    def color(self, r, g, b):
        return bytes([0x56, _clamp(r), _clamp(g), _clamp(b), 0x00, 0xF0, 0xAA])

    def effect(self, code):
        return bytes([0xBB, code, 0x0A, 0x44])  # speed fixed; byte 3 is speed (1 fast .. 31 slow)


PROTOCOLS: dict[str, Protocol] = {p.id: p for p in (ElkBledom(), Triones())}


def guess(name: str | None, service_uuids: list[str] | None = None) -> Protocol | None:
    """Pick a protocol from an advertised name and/or GATT service UUIDs."""
    service_uuids = [u.lower() for u in (service_uuids or [])]
    for p in PROTOCOLS.values():
        if p.service_uuid in service_uuids:
            return p
    for p in PROTOCOLS.values():
        if p.matches_name(name):
            return p
    return None
