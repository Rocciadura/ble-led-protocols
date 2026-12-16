# Contributing

Thanks for helping map these controllers! There are three ways to help, from easiest to hardest.

## 1. Test a protocol (5 minutes)

Got a strip whose protocol is marked **unverified**, or a variant of a verified one that isn't in its *Tested hardware* table?

1. `python -m bleled scan`, then try `power`, `color`, `brightness`, `effect`, `speed`.
2. `python -m bleled dump <address>` and note the model/firmware string.
3. Open a **Device report** issue, or a PR that adds a row to the device's *Tested hardware* table.

## 2. Map a missing command

Lots of protocols are only partly mapped (music mode, timers, white channel, reading state…). Capture the phone app doing just that one thing ([guide](docs/REVERSE-ENGINEERING.md)), confirm it with `python -m bleled raw`, and add it to the device's README, its `device.json` and `bleled/protocols.py`.

## 3. Add a new controller

1. Follow [docs/REVERSE-ENGINEERING.md](docs/REVERSE-ENGINEERING.md).
2. Copy `devices/_template/` to `devices/<protocol-id>/`. Use a short lowercase id, named after the advertised name or the controller family, not the strip's brand.
3. Add a `Protocol` subclass in `bleled/protocols.py` and register it in `PROTOCOLS`.
4. Add a row to the *Supported controllers* table in `README.md`.
5. Open a PR.

## Rules

- **Only document devices you own and tested.** Write down exactly what you confirmed, and what you only saw being sent.
- `status: "verified"` means every listed command was seen working on real hardware. Anything less is `unverified`.
- **No personal data**: remove MAC addresses, raw HCI logs and phone identifiers from everything you commit.
- **Describe protocols in your own words.** Don't paste code from decompiled apps.
- Keep the library dependency-light: `bleak` only.
- English for code, docs and issues.

## Dev setup

```bash
pip install -e .
python -m bleled protocols    # quick sanity check
```
