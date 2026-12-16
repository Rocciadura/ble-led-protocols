"""Command-line tools for identifying, mapping and controlling BLE LED strips.

    python -m bleled scan                      find controllers nearby
    python -m bleled dump  <addr>              list GATT services / characteristics (+ readable values)
    python -m bleled listen <addr> [char]      print notifications (status replies, button presses)
    python -m bleled raw   <addr> <hex> [char] send raw bytes, e.g. 7e000503ff000000ef
    python -m bleled probe <addr> [char]       interactive: type hex frames, watch the strip
    python -m bleled power <addr> on|off
    python -m bleled color <addr> <#rrggbb | r g b>
    python -m bleled brightness <addr> <0-100>
    python -m bleled effect <addr> <name|0xNN>
    python -m bleled speed <addr> <0-100>
    python -m bleled protocols                 list known protocols

Add  --protocol <id>  to force a protocol instead of auto-detecting it.
"""
from __future__ import annotations

import argparse
import asyncio
import sys

from bleak import BleakClient

from . import LedStrip, PROTOCOLS, discover


def parse_hex(s: str) -> bytes:
    return bytes.fromhex(s.replace(" ", "").replace(":", "").replace("0x", ""))


async def cmd_scan(a):
    rows = await discover(a.timeout)
    if not rows:
        print("Nothing found. Is Bluetooth on? Is the phone app closed? (most controllers accept one connection)")
    for dev, adv, proto in rows:
        name = dev.name or adv.local_name or "-"
        if a.all or proto:
            tag = f"{proto.id} ({proto.status})" if proto else "unknown"
            print(f"{dev.address}  {adv.rssi:>4} dBm  {name:<22} {tag}")
    if not a.all:
        print("\n(only known controllers shown; use --all to list every BLE device)")


async def cmd_dump(a):
    async with BleakClient(a.address, timeout=20) as c:
        for s in c.services:
            print(f"service {s.uuid}  {s.description}")
            for ch in s.characteristics:
                line = f"  char {ch.uuid}  handle={ch.handle}  [{', '.join(ch.properties)}]"
                if "read" in ch.properties:
                    try:
                        v = await c.read_gatt_char(ch)
                        txt = v.rstrip(b"\0").decode("ascii", "replace")
                        line += f"\n      value hex={v.hex()}  ascii={txt!r}"
                    except Exception as e:
                        line += f"\n      (read failed: {type(e).__name__})"
                print(line)
                for d in ch.descriptors:
                    print(f"      descriptor {d.uuid}  handle={d.handle}")


def _default_char(c: BleakClient, kind: str) -> str:
    """First characteristic offering write (or notify) outside the generic GATT/GAP services."""
    want = ("write", "write-without-response") if kind == "write" else ("notify", "indicate")
    for s in c.services:
        if s.uuid.startswith(("00001800", "00001801", "0000180a")):
            continue
        for ch in s.characteristics:
            if any(p in ch.properties for p in want):
                return ch.uuid
    raise SystemExit(f"No {kind} characteristic found; pass one explicitly.")


async def cmd_listen(a):
    async with BleakClient(a.address, timeout=20) as c:
        char = a.char or _default_char(c, "notify")
        print(f"Listening on {char} — Ctrl+C to stop")
        await c.start_notify(char, lambda _h, d: print(f"<- {d.hex(' ')}"))
        while True:
            await asyncio.sleep(1)


async def cmd_raw(a):
    async with BleakClient(a.address, timeout=20) as c:
        char = a.char or _default_char(c, "write")
        data = parse_hex(a.hex)
        await c.write_gatt_char(char, data, response=False)
        print(f"-> {char}  {data.hex(' ')}")


async def cmd_probe(a):
    async with BleakClient(a.address, timeout=20) as c:
        char = a.char or _default_char(c, "write")
        try:
            await c.start_notify(a.notify or _default_char(c, "notify"), lambda _h, d: print(f"\n<- {d.hex(' ')}"))
        except BaseException:
            pass
        print(f"Writing to {char}. Type hex frames (empty line or 'q' to quit).")
        loop = asyncio.get_running_loop()
        while True:
            line = (await loop.run_in_executor(None, input, "hex> ")).strip()
            if line in ("", "q", "quit"):
                break
            try:
                data = parse_hex(line)
            except ValueError:
                print("not valid hex")
                continue
            await c.write_gatt_char(char, data, response=False)
            print(f"-> {data.hex(' ')}")


def _rgb(args: list[str]):
    if len(args) == 1:
        h = args[0].lstrip("#")
        return int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)
    return tuple(int(x) for x in args[:3])


async def cmd_control(a):
    async with LedStrip(a.address, a.protocol) as led:
        if a.cmd == "power":
            await led.power(a.value[0].lower() in ("on", "1", "true"))
        elif a.cmd == "color":
            await led.color(*_rgb(a.value))
        elif a.cmd == "brightness":
            await led.brightness(int(a.value[0]))
        elif a.cmd == "speed":
            await led.speed(int(a.value[0]))
        elif a.cmd == "effect":
            v = a.value[0]
            await led.effect(int(v, 0) if v[:1].isdigit() else v)
        print(f"ok ({led.protocol.id})")


def cmd_protocols(_a):
    for p in PROTOCOLS.values():
        print(f"{p.id:<12} {p.status:<11} {p.name}")
        print(f"   service {p.service_uuid}  write {p.write_uuid}")
        print(f"   names: {', '.join(p.name_prefixes)}   apps: {', '.join(p.apps)}")
        if p.effects:
            print(f"   effects: {', '.join(p.effects)}")


def main(argv=None):
    ap = argparse.ArgumentParser(prog="bleled", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)

    s = sub.add_parser("scan"); s.add_argument("--timeout", type=float, default=8); s.add_argument("--all", action="store_true")
    s = sub.add_parser("dump"); s.add_argument("address")
    s = sub.add_parser("listen"); s.add_argument("address"); s.add_argument("char", nargs="?")
    s = sub.add_parser("raw"); s.add_argument("address"); s.add_argument("hex"); s.add_argument("char", nargs="?")
    s = sub.add_parser("probe"); s.add_argument("address"); s.add_argument("char", nargs="?"); s.add_argument("--notify")
    for name in ("power", "color", "brightness", "effect", "speed"):
        s = sub.add_parser(name); s.add_argument("address"); s.add_argument("value", nargs="+")
        s.add_argument("--protocol", choices=list(PROTOCOLS))
    sub.add_parser("protocols")

    a = ap.parse_args(argv)
    if a.cmd == "protocols":
        return cmd_protocols(a)
    fn = {"scan": cmd_scan, "dump": cmd_dump, "listen": cmd_listen, "raw": cmd_raw, "probe": cmd_probe}.get(a.cmd, cmd_control)
    try:
        asyncio.run(fn(a))
    except KeyboardInterrupt:
        pass
    except Exception as e:
        sys.exit(f"error: {type(e).__name__}: {e}")


if __name__ == "__main__":
    main()
