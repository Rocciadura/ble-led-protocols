# ELK-BLEDOM

The most common no-name controller on Amazon and AliExpress RGB strips. It is controlled from the **duoCo Strip**, **Lotus Lantern** or **Lotus Lamp X** app.

| | |
|---|---|
| Advertised name | `ELK-BLEDOM` followed by a suffix (e.g. `ELK-BLEDOM FA`). Related firmware: `MELK-…`, `ELK-BLE…`, `ELK-LAMPL…`, `ELK-BULB…` |
| Pairing | Not needed, plain connect |
| Connections | One at a time: close the phone app first |
| Status | ✅ verified (see [Tested hardware](#tested-hardware)) |

## GATT layout

```
service 0000fff0-0000-1000-8000-00805f9b34fb  (vendor specific)
  char  0000fff3-…  [write, write-without-response, read]   ← send commands here
  char  0000fff4-…  [read, notify]
```

Reading `fff3` returns an ASCII model/firmware string, padded with zeros, e.g.:

```
534c2d31305936384b3152323456313032  →  "SL-10Y68K1R24V102"
```

Include this string when you report a device: it tells firmware variants apart.

## Frame format

Every command is **9 bytes**, starting with `7E` and ending with `EF`:

```
 7E  00  CMD  A   B   C   D   00  EF
 │       │    └──── arguments ────┘   │
 start   command                     end
```

Write it to `fff3` with **write-without-response**. Leave about 50 ms between frames, or the controller may drop some.

## Commands

| Action | Frame | Notes |
|---|---|---|
| Power on | `7E 00 04 F0 00 01 FF 00 EF` | |
| Power off | `7E 00 04 00 00 00 FF 00 EF` | |
| Color | `7E 00 05 03 RR GG BB 00 EF` | Static color. Some strips swap channels, see [Channel order](#channel-order) |
| Brightness | `7E 00 01 LL 00 00 00 00 EF` | `LL` = 0x00–0x64 (0–100 %) |
| Effect | `7E 00 03 MM 03 00 00 00 EF` | `MM` from the table below |
| Effect speed | `7E 00 02 SS 00 00 00 00 EF` | `SS` = 0x00–0x64 (0–100) |

### Effects

| Code | Effect | Code | Effect |
|---|---|---|---|
| `87` | jump, 3 colors | `92` | crossfade red ↔ green |
| `88` | jump, 7 colors | `93` | crossfade red ↔ blue |
| `89` | crossfade, 3 colors | `94` | crossfade green ↔ blue |
| `8A` | crossfade, 7 colors | `95` | strobe, 7 colors |
| `8B` | fade red | `96` | strobe red |
| `8C` | fade green | `97` | strobe green |
| `8D` | fade blue | `98` | strobe blue |
| `8E` | fade yellow | `99` | strobe yellow |
| `8F` | fade cyan | `9A` | strobe cyan |
| `90` | fade purple | `9B` | strobe purple |
| `91` | fade white | `9C` | strobe white |

### Channel order

The controller drives three output channels in a fixed order, but strip makers don't all wire the LEDs the same way. If you send red (`FF 00 00`) and see green or blue, swap the three color bytes until it's right (common orders: `RGB`, `GRB`, `BRG`). The phone apps call this setting "RGB sequence".

## Not mapped yet (help wanted)

- Microphone / music mode commands
- Timer and schedule commands
- Meaning of the notifications on `fff4`
- Reading the current state back (power, color)
- Color temperature / white channel on RGBW and RGBCW variants

Capture these with the phone app and the method in [docs/REVERSE-ENGINEERING.md](../../docs/REVERSE-ENGINEERING.md), then add them here.

## Tested hardware

| Name suffix | Firmware string | Strip | Commands confirmed | Tested by |
|---|---|---|---|---|
| `FA` | `SL-10Y68K1R24V102` | Amazon RGB strip | power, color, brightness (effects and speed: accepted, visual check pending) | @maintainer |

Add a row when you test yours (see [CONTRIBUTING.md](../../CONTRIBUTING.md)).
