# Verified commands — what the Tiny 3 actually does

> **Confidence note.** Two different things live in this repo and they should not be trusted
> equally:
>
> - **Measured** — command sent to a real Tiny 3, camera's own reported state read back before
>   and after. Reproducible with [tools/sweep.py](../tools/sweep.py).
> - **Inferred** — taken from OBSBOT's published OSC definition and matched to measured
>   behaviour, but not independently confirmed.
>
> The **AI mode *names*** (single/group/voice/desk/hand/whiteboard) are **inferred**: the numbers
> 0–5 are measured, the labels come from OBSBOT's OSC table for Tiny 3. Nobody has visually
> confirmed that mode 3 produces a desk view. Likewise "Auto Zoom is unreachable" is absence of
> evidence across the opcodes swept, not proof. See
> [vendor-questions.md](vendor-questions.md) for the open questions sent to OBSBOT.

Every row below was tested against a real Tiny 3. **"Accepted" is not evidence.** This camera
returns success for vendor frames it then throws away, so each command is judged by an
independent oracle:

| Oracle | Used for |
|---|---|
| `IAMCameraControl::Get` (pan/tilt/zoom readback) | gimbal + zoom |
| `AI_GET_QUICK_STATUS` reply frame | AI tracking + AI mode |
| `IAMVideoProcAmp::Get` | image settings |
| Physical behaviour (gimbal parks / follows a person) | sleep, tracking |

## Firmware retest (2026-08-07)

Everything below was re-measured after a firmware update. **Nothing changed.**

| Area | Before | After |
|---|---|---|
| UVC properties (ranges, defaults, gain default 1) | — | identical |
| Opcode sweep | 2 act / 9 ignored | **2 act / 9 ignored** |
| AI mode 0–5 round-trip | works | works (all six) |
| Tiny 2 framing / group / speed / auto-zoom / zone | ignored | **still ignored** |
| Presets, PTZ, recenter, image controls | work | work |
| Zoom | inconsistent | still inconsistent |
| Sleep / wake | unreliable | still unreliable |

So the update did **not** unlock Auto Zoom framing, group mode, or tracking speed over USB, and
did not fix the zoom or sleep/wake flakiness. Re-run `tools/verify_claims.py` after any future
firmware to check this again.

## ✅ Works

| Command | Opcode / API | Evidence |
|---|---|---|
| Pan / tilt (velocity) | `AI_SET_GIM_SPEED` `0x6484` | 30 °/s for 1 s moved pan ~20° |
| Pan / tilt (absolute) | `AI_SET_GIM_MOTOR_DEG` `0x6444` | lands within 1° |
| Recenter | `GIM_SET_MOTOR` `0x00C3` | returns to 0,0 |
| Zoom | UVC `CT_ZOOM_ABSOLUTE` | 0–100 honoured — **but see gotchas, it reverts** |
| Sleep / wake | `CAM_SET_DEV_STATUS` `0xA0C2` | gimbal parks to tilt −84°, returns on wake |
| AI tracking on | `AI_SET_AI_ENABLE` `0x0244` + `AI_SET_AI_TRACK_MODE` `0x0584` | status byte 0 → 1; camera panned 27° following a person |
| AI tracking off | `AI_SET_CANCEL_TARGET` `0x0504` | status byte 0 → 0 |
| **AI mode (0–5)** | **`AI_SET_AI_WORK_MODE` `0x0284`, u32** | **status byte 1 echoes the value exactly** |
| AI state readback | `AI_GET_QUICK_STATUS` `0x0104`, flags `0x01` | returns a real `aa 29 …` V3 frame |
| Image settings | UVC VideoProcAmp / CameraControl | all read back correctly |
| Presets (recall of Center-made slots) | `AI_SET_GIMBAL_PRESET_TRIG` `0x39C4` | camera moves |

## ❌ Accepted but ignored (the trap)

These are all valid Tiny **2** commands. The Tiny 3 ACKs each one and its AI status never
changes. Verified by sweeping 48 `AI_SET_*` opcodes and diffing `AI_GET_QUICK_STATUS` after each.

| Command | Opcode | Note |
|---|---|---|
| Framing: close-up / full body / upper body / headless / lower body | `AI_SET_AI_TRACK_MODE` `0x0584` *view field* | the **enable** works; the *view* value is discarded |
| Group mode | `AI_SET_AUTO_GROUP` `0x0604` / `AI_CANCEL_AUTO_GROUP` `0x0644` | use AI mode **1** instead |
| Tracking speed | `AI_SET_TRACK_MODE` `0x0CC4` | exists via OSC, not via this opcode |
| Auto zoom | `AI_SET_AI_AUTO_ZOOM_ENABLE` `0x0A44` | no effect |
| Zone tracking | `AI_SET_ZONE_TRACK_ENABLE` `0x08C4` | no effect |
| Hand tracking toggle | `AI_SET_HAND_TRACK` `0x2244` | use AI mode **4** instead |
| Zoom by ratio | `AI_SET_CAMERA_ZOOM_RATIO` `0x6884` | no effect — use UVC zoom |
| Preset **write** | `AI_SET_GIMBAL_PRESET_ADD` `0x3944` / `UPDATE` `0x3E04` | silently discarded; store presets yourself |

## ⛔ Not reachable by any documented path

| Feature | Why |
|---|---|
| **Auto Zoom framing** (Full Body / Upper Body / Close-up / Headless / Lower Body) | On Tiny 3 these are sub-settings of *Auto Zoom*, not AI modes. There is **no OSC command** for Auto Zoom on the Tiny path (`SetAutoFraming` is Meet-only), and no working vendor opcode. OBSBOT Center only. |
| Zone Tracking | Manual says "through the app"; no OSC command. |
| FOV 86°/78°/65° | OSC `SetView` exists (Center-mediated). No confirmed vendor opcode; `CAM_GET_FIELD_VIEW` `0xAB02` reads it but the setter was not identified. |

## Only via OSC (i.e. Center must be running)

- **Tracking Speed** — `/OBSBOT/WebCam/Tiny/SetTrackingSpeed` 0/1/2, *"Only for Tiny 3, Tiny 3 Lite"*
- **Tracking Mode** — `/OBSBOT/WebCam/Tiny/SetTrackingMode` 0 Headroom / 1 Standard / 2 Motion
- **White balance shift + R/B gain** — *"Only for Tiny 3, Tiny 3 Lite, Meet Flip"*
- **High-fps recording** — *"Only for Tail 2s/Tiny 3/Tiny 3 Lite"*

## Reproducing

```
python tools/ai_status.py     # read live AI state
python tools/sweep.py         # fire opcodes, report which change state
python tools/probe.py         # dump UVC properties + defaults
```
