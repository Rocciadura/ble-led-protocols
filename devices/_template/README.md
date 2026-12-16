# <Controller name>

One or two sentences: where it's sold, what it looks like, which phone app it uses.

| | |
|---|---|
| Advertised name | `…` |
| Phone app | … |
| Pairing | needed / not needed |
| Status | ⚠️ unverified |

## GATT layout

Paste the relevant part of `python -m bleled dump <address>` here. **Remove the device's MAC address.**

```
service 0000xxxx-…
  char  0000xxxx-…  [write-without-response]   ← commands
  char  0000xxxx-…  [notify]
```

Model / firmware string (if any readable characteristic returns one): `…`

## Frame format

Describe the structure: start byte, command byte, arguments, checksum, end byte.

## Commands

| Action | Frame | Notes |
|---|---|---|
| Power on | `…` | |
| Power off | `…` | |
| Color | `…` | |
| Brightness | `…` | range? |
| Effect | `…` | |
| Effect speed | `…` | range? fast = low or high? |

### Effects

| Code | Effect |
|---|---|
| `…` | … |

## Not mapped yet

- …

## Tested hardware

| Name suffix | Firmware string | Strip | Commands confirmed | Tested by |
|---|---|---|---|---|
| | | | | @you |
