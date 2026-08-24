# AI modes — the Tiny 3 renumbered everything

The single most dangerous difference between Tiny 2 and Tiny 3. A Tiny 2 command table does not
fail on a Tiny 3 — it selects **the wrong feature, silently**.

## The two enums

Source: OBSBOT's official OSC definition, `/OBSBOT/WebCam/Tiny/SetAiMode`.
Confirmed on hardware over USB via `AI_SET_AI_WORK_MODE` (`0x0284`).

| Value | Tiny 2 / 2 Lite / SE | **Tiny 3 / 3 Lite** |
|---:|---|---|
| 0 | No Tracking | **Human Tracking — Single** |
| 1 | Normal Tracking | **Human Tracking — Group** |
| 2 | Upper Body | **Voice Tracking** |
| 3 | Close-up | **Desk Mode** |
| 4 | Headless | **Hand** |
| 5 | Lower Body | **Whiteboard** |
| 6 | Desk Mode | — |
| 7 | Whiteboard | — |
| 8 | Hand | — |
| 9 | Group | — |

Send `2` expecting "Upper Body" and you get **Voice Tracking**. Send `3` for "Close-up" and you
get **Desk Mode**. Nothing reports an error.

Note also that on Tiny 3, **Group is mode 1** — not a separate group-mode command. The Tiny 2
`AI_SET_AUTO_GROUP` opcode is ignored.

## Setting it over USB

`AI_SET_AI_WORK_MODE`, wire cmd `0x0284`, receiver `0x04`, payload `u32` little-endian.

```python
frame = build_frame(seq, 0x0284, 0x04, struct.pack("<I", mode))
xu_set(selector=2, frame)
```

Verified: the value is echoed back in **byte 1** of the `AI_GET_QUICK_STATUS` payload, so you can
confirm it landed rather than assuming.

```
set mode 0 -> camera reports work_mode=0
set mode 1 -> camera reports work_mode=1
set mode 3 -> camera reports work_mode=3
```

## Reading AI state

`AI_GET_QUICK_STATUS`, wire cmd `0x0104`, receiver `0x04`, **header-only GET** — build the frame
with flags `0x01` instead of `0x25` and an empty payload, then read XU selector `2`.

The reply is a real V3 frame (`aa 29 …`). Payload layout as far as it is decoded:

| Byte | Meaning | Confirmed by |
|---:|---|---|
| 0 | tracking active (1/0) | toggling tracking on/off |
| 1 | AI work mode (0–5) | setting each mode and reading it back |
| 4 | `0xC8` (200) — constant here; suspected speed/timeout | not decoded |

## Where the framing modes went

The Tiny 3 does **not** expose Full Body / Upper Body / Close-up / Headless / Lower Body as AI
modes. Per the official Tiny 3 manual they are options of **Auto Zoom**:

> **Auto Zoom** — Human tracking supports: Off (default)/Full Body/Close-Up/Upper Body/Headless/Lower Body.

There is no OSC command for Auto Zoom on the Tiny path, and no vendor opcode that moves the
needle. As of this writing they are **OBSBOT Center only**.
