# Mapping an unknown BLE LED controller

This guide takes you from "a strip I can't control from my PC" to a documented protocol you can add to this repo. You don't need to be a security researcher: most of these controllers use simple, unencrypted, fixed-format frames.

Work only on devices you own.

---

## 0. Before you start

- `pip install -e .` from the repo root (installs `bleak`)
- Phone app for the strip installed and working
- **Close the phone app before using the PC tools**: the controller accepts only one connection

## 1. Is it already known?

```bash
python -m bleled scan
```

If the last column shows a protocol id, you're done: try `color`, `power`, etc. If it says `verified`, it should just work; if it says `unverified`, please test it and report back.

If your strip isn't listed, run `scan --all` and find it by name (often `ELK-…`, `LED…`, `Triones…`, `QHM-…`, `BJ_LED…`, `SP110E`, `Dream…`) or by signal strength: walk up to it and see which entry gets stronger.

## 2. Dump the GATT table

```bash
python -m bleled dump <address>
```

You're looking for:

- A **vendor-specific service** (anything other than `1800`, `1801`, `180a`). Common ones: `fff0`, `ffd5`, `ffe0`, `ffb0`.
- Inside it, a characteristic with **`write-without-response`** (or `write`). This is where commands go.
- Often a characteristic with **`notify`**: the controller's replies.
- **Readable values**: model or firmware strings often show up here in ASCII. Write them down.

Compare the service UUID against [bleled/protocols.py](../bleled/protocols.py): many brands reuse the same controller under different names.

## 3. Capture what the phone app sends

This is the most reliable method. The phone's Bluetooth stack can log every packet it sends.

### Android (recommended)

1. Turn on **Developer options** (Settings → About → tap *Build number* 7 times).
2. In Developer options, turn on **Enable Bluetooth HCI snoop log**. Toggle Bluetooth off and on.
3. Open the LED app and do **one action at a time, slowly, writing down what you did and when**:
   - power off, wait 3 s, power on
   - pure red, wait, pure green, wait, pure blue
   - brightness 100 %, then 0 %, then 50 %
   - each effect, then speed min/max
4. Get the log:
   - `adb bugreport bug.zip`, then open the zip and find `FS/data/misc/bluetooth/logs/btsnoop_hci.log` (the exact path varies by phone), **or**
   - on some phones, directly at `/sdcard/btsnoop_hci.log`
5. Open it in **Wireshark** and filter:
   ```
   btatt.opcode == 0x52 || btatt.opcode == 0x12
   ```
   (0x52 = Write Command / write-without-response, 0x12 = Write Request). Each row's *Value* is one frame the app sent.

### iOS

iOS has no on-device snoop log. Options: a Mac with Xcode's **PacketLogger** plus Apple's Bluetooth logging profile, or a cheap **nRF52840 dongle** running nRF Sniffer for Wireshark (works for any phone).

## 4. Find the pattern

Line up your notes with the captured frames. For example, a capture of red → green → blue:

```
7e 00 05 03 ff 00 00 00 ef
7e 00 05 03 00 ff 00 00 ef
7e 00 05 03 00 00 ff 00 ef
```

The bytes that change are the arguments (`ff 00 00` = R G B). The bytes that stay the same are the frame: start byte, command id, end byte. Things to look for:

- **Fixed start/end bytes** (`7E … EF`, `56 … AA`, `CC … 33`)
- **A command byte** that's the same for every color frame and different for brightness or power
- **Checksums**: if the last byte changes every time and doesn't look like an argument, try sum-of-bytes & 0xFF, or XOR of all bytes
- **Ranges**: brightness is often 0–100 (`0x00`–`0x64`) or 0–255
- **Effects**: usually one byte id, often consecutive (`0x25…`, `0x87…`)

## 5. Replay and confirm

Send what you found back from the PC:

```bash
python -m bleled raw <address> 7e000503ff000000ef
```

Or explore interactively. Notifications from the controller are printed as they arrive:

```bash
python -m bleled probe <address>
hex> 7e000503ff000000ef
hex> 7e00016400000000ef
```

Change one byte at a time to learn what each one does. Try values the app never sent, as long as it's safe: this is how hidden effects get found.

## 6. No phone capture? Read the app (optional)

You can also learn the protocol from the Android app itself. Decompile the APK with [jadx](https://github.com/skylot/jadx), then search for the service UUID you found in step 2 (`fff0`, `ffd5`…) or for `writeCharacteristic`. The command-building code is usually right next to it. Check the app's license and your local law before you publish anything copied from decompiled code: describe the protocol in your own words, don't paste the source.

## 7. Add it to the repo

1. Copy `devices/_template/` to `devices/<your-protocol-id>/` and fill in `README.md` and `device.json`.
2. Add a `Protocol` subclass to `bleled/protocols.py` and register it in `PROTOCOLS`. Mark it `status="unverified"` until a second person confirms it, or until you've tested every command yourself.
3. Add a row to the table in the main README.
4. Open a PR. See [CONTRIBUTING.md](../CONTRIBUTING.md).

**Never publish your capture files as they are**: they can contain your phone's Bluetooth address and traffic from other devices. Share only the LED frames.
