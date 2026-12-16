# ble-led-protocols

**An open map of the Bluetooth protocols used by cheap LED strips, plus the tools to map new ones.**

Those €10–20 RGB strips from Amazon, AliExpress and Temu almost always ship with a no-name Bluetooth controller and a phone app ("duoCo Strip", "Lotus Lamp X", "Happy Lighting", …). None of them publish their protocol. This repo documents them, so you can control your lights from a PC, a Raspberry Pi, Home Assistant or your own code, and gives you everything you need to map a controller that isn't listed yet.

> This is a **base for the community**: a protocol registry, a tiny Python library, command-line mapping tools and a step-by-step reverse-engineering guide. Build your own app on top of it.

---

## Supported controllers

| Protocol | Advertised name | Phone app | Status | Docs |
|---|---|---|---|---|
| `elk-bledom` | `ELK-BLEDOM…`, `MELK…`, `ELK-BLE…` | duoCo Strip, Lotus Lantern, Lotus Lamp X | ✅ verified | [devices/elk-bledom](devices/elk-bledom/README.md) |
| `triones` | `Triones…`, `LEDBlue…`, `LEDBLE…` | Happy Lighting, Triones | ⚠️ unverified, needs a tester | [protocols.py](bleled/protocols.py) |

Your strip isn't here? → [Map it](docs/REVERSE-ENGINEERING.md) and [send a PR](CONTRIBUTING.md). Got one marked unverified? Testing it is the easiest way to contribute.

## Quick start

Needs Python 3.9+ and a Bluetooth LE adapter (Windows 10+, Linux with BlueZ, or macOS).

```bash
git clone https://github.com/Rocciadura/ble-led-protocols
cd ble-led-protocols
pip install -e .
```

**Close the phone app first.** These controllers accept only one connection at a time.

```bash
python -m bleled scan                                  # find your strip
python -m bleled power      BE:68:31:XX:XX:XX on
python -m bleled color      BE:68:31:XX:XX:XX "#ff0080"
python -m bleled brightness BE:68:31:XX:XX:XX 60
python -m bleled effect     BE:68:31:XX:XX:XX crossfade_7
python -m bleled speed      BE:68:31:XX:XX:XX 80
```

On macOS, Bluetooth addresses are hidden: use the UUID that `scan` prints instead of a MAC address.

### From Python

```python
import asyncio
from bleled import LedStrip, discover

async def main():
    dev, adv, proto = (await discover())[0]       # strongest known controller nearby
    async with LedStrip(dev, proto) as led:
        await led.power(True)
        await led.color(255, 120, 40)
        await led.brightness(70)

asyncio.run(main())
```

## Mapping tools

Everything you need to figure out a controller you don't know yet:

| Command | What it does |
|---|---|
| `scan [--all]` | List nearby controllers and guess their protocol |
| `dump <addr>` | Print every GATT service and characteristic, with readable values (model/firmware strings often show up here) |
| `listen <addr> [char]` | Print notifications the controller sends back |
| `raw <addr> <hex> [char]` | Send one raw frame, e.g. `7e000503ff000000ef` |
| `probe <addr> [char]` | Interactive shell: type hex frames and watch the strip react |
| `protocols` | Show every known protocol with its UUIDs and effects |

The full method, from "I have no idea what this is" to a documented protocol, is in **[docs/REVERSE-ENGINEERING.md](docs/REVERSE-ENGINEERING.md)**.

## Repository layout

```
bleled/                 Python package
  protocols.py          protocol registry: one class per controller family
  device.py             async connect / send helper (uses bleak)
  __main__.py           command-line tools
devices/
  elk-bledom/           full protocol write-up + device.json
  _template/            copy this to document a new controller
docs/
  REVERSE-ENGINEERING.md  how to map an unknown controller
```

## Troubleshooting

- **Not found in scan:** close the phone app (and kill it from recents), power-cycle the strip, move closer. On Windows, don't pair the strip in Settings: these controllers don't need pairing.
- **Connects, but nothing happens:** run `dump` and check you're writing to the characteristic with the `write` / `write-without-response` property.
- **Wrong colors (you pick red, it shows green or blue):** your strip's LED channels are wired in a different order. Swap the bytes (RGB → GRB, BRG, …). Most phone apps have the same "RGB sequence" setting.
- **Some commands get dropped:** don't send frames faster than about one every 50 ms. `LedStrip` already waits between frames for you.

## Related projects

Other people have mapped some of these controllers too. If you're building on this, check them out and link back: improvements flow both ways.

## Disclaimer

Not affiliated with any manufacturer or app developer. Protocols here were worked out by observing devices we own, for interoperability. Trademarks belong to their owners.

## License

[MIT](LICENSE)
