# UVC controls on the Tiny 3

Everything here is plain UVC — no vendor protocol, works from any language that can reach
DirectShow `IAMVideoProcAmp` / `IAMCameraControl` (or V4L2 on Linux).

Values measured on a real Tiny 3 (firmware as of 2026-08). `DEFAULT` is what the **firmware
itself** reports via `GetRange`, which is the closest thing to an official answer that exists.

## VideoProcAmp

| id | Name | Range | Step | Default | Auto? |
|---:|---|---|---:|---:|---|
| 0 | Brightness | 0–100 | 1 | **50** | no |
| 1 | Contrast | 0–100 | 1 | **50** | no |
| 2 | Hue | 0–100 | 1 | **50** | no |
| 3 | Saturation | 0–100 | 1 | **50** | no |
| 4 | Sharpness | 0–100 | 1 | **50** | no |
| 7 | White Balance (Kelvin) | 2000–10000 | 100 | **5000** | yes |
| 8 | Backlight Compensation | 0–18 | 1 | **9** | no |
| 9 | Gain | 1–128 | 1 | **1** ⚠️ | no |
| **10** | **Anti-flicker** ⭐ | 0–100 | 1 | 0 | no |
| 11 | Digital Multiplier | 0–100 | 1 | 0 | no |
| **13** | **White-balance mode** ⭐ | 0–3 | 1 | **3** | no |
| 5 | Gamma | *unsupported* | | | |
| 6 | Color Enable | *unsupported* | | | |

⭐ = not in the usual UVC control list; most tools never show these.
⚠️ = writing this "default" blacks out the image — see [gotchas](gotchas.md#3).

All five colour sliders centre at **50**, so a neutral reset is 50/50/50/50/50, white balance
auto at 5000 K, backlight 9 — and leave gain alone.

### Property 13 — white-balance mode

Range 0–3, default 3, **settable** (verified: 3 → 2 → 3 all take). This behaves like a WB
*mode* selector rather than a value. If your image has a colour cast that no Kelvin value fixes,
check this first.

### Property 10 — anti-flicker

Reads 0 and would not accept 1 in testing, so it may be gated on something else (manual exposure,
or a vendor-side setting). Range is reported as 0–100, which is unusual for an anti-flicker
control — treat with suspicion.

### Gain is auto-managed

With auto exposure enabled the camera drives gain itself and **ignores writes** (asked 40, got
128). Turn auto exposure off first if you need manual gain.

## CameraControl

| id | Name | Range | Step | Default | Auto? |
|---:|---|---|---:|---:|---|
| 0 | Pan (degrees) | −130 – 130 | 1 | 0 | no |
| 1 | Tilt (degrees) | −90 – 90 | 1 | 0 | no |
| 2 | Roll | −180 – 180 | 90 | 0 | no |
| 3 | Zoom | 0–100 | 1 | 0 | no |
| 4 | Exposure (log₂ s) | −13 – −2 | 1 | **−5** (1/32 s) | yes |
| 6 | Focus | 0–100 | 1 | 0 | yes |
| 10 | Pan Relative | 1–80 | 1 | 10 | no |
| 11 | Tilt Relative | 1–120 | 1 | 20 | no |
| 13 | Zoom Relative | 0–100 | 1 | 100 | no |
| 14 | Exposure Relative | 0–0 | | 0 | yes |
| 5 | Iris | *unsupported* | | | |

Pan/tilt read back **live** during a slew (not a setpoint echo), so they make a good oracle for
verifying gimbal commands.

Zoom 0–100 maps to roughly 1.0×–2.0×.

## Traps

1. **Zoom does not stick** — it reverts to 1× a couple of seconds after the last write. Re-assert
   continuously. See [gotchas](gotchas.md#2).
2. **Gain default is 1** = near-black. Never restore driver defaults blindly.
3. **Manual gain is ignored while auto exposure is on.**

## Reproduce

```
python tools/probe.py
```
