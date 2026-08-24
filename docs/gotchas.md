# Gotchas

Every one of these cost real debugging time. In rough order of how badly they'll mislead you.

## 1. The camera ACKs commands it ignores

There is no error, no NAK, nothing. `KsProperty` returns success for a vendor frame the firmware
drops on the floor. If you validate your integration by "the write succeeded", you will ship a
UI full of dead buttons and not know it.

**Do this instead:** use `AI_GET_QUICK_STATUS` (`0x0104`, header-only GET with `frame[1] = 0x01`)
as an oracle and diff its payload before/after. See [tools/ai_status.py](../tools/ai_status.py).

## 2. Zoom is inconsistent — do not trust a single write

This one resisted a clean answer across many trials, and the honest summary is that **UVC zoom on
this camera is not reliably deterministic**. All of the following were observed on the same
camera, same code path, with OBSBOT Center closed:

| Trial | Result |
|---|---|
| write 50, poll 30 s | held at 50 the whole time |
| write 60 | reached 61 in 2 s, then **drifted to 0 within 15 s** untouched |
| write 30 | never took at all — stayed 0 |
| write 50 while **asleep** | completely unresponsive (see below) |
| write 50 while **tracking on** | overridden by the camera's own auto-zoom |

Two of those are explainable — asleep and tracking-on are covered in their own sections. The rest
is genuine variability I could not pin down.

> **Corrections.** An earlier version of this document asserted the firmware reverts zoom after
> ~2 s. A later version asserted the opposite, that zoom is stable and only OBSBOT Center
> disturbs it. **Both were overconfident generalisations from single trials.** Repeated testing
> shows all three behaviours.

**Practical advice:** re-assert the zoom value at a low rate (~1 Hz) while your app owns the
framing, and stop while AI tracking is on. Always read zoom back rather than assuming your write
landed.

Note the vendor zoom-ratio command (`AI_SET_CAMERA_ZOOM_RATIO` `0x6884`) is ignored on this
firmware — use standard UVC `CT_ZOOM_ABSOLUTE`.

## 2b. Sleep swallows zoom, and wake is not reliable

While the camera is asleep (tilt parked at about −84°):

- **zoom writes do nothing at all** — asked 30/60/90, read 0 every time
- image property reads return garbage (see §5)
- **pan still works** via the vendor speed command, which makes "asleep" easy to miss
- `recenter` does not bring it back

Worse, a single wake command does not always take. Wake, then **confirm** by reading tilt and
brightness, and retry if needed:

```python
for _ in range(5):
    send_wake()
    time.sleep(6)
    if cam.Get(TILT)[0] > -40 and 0 <= proc.Get(BRIGHTNESS)[0] <= 100:
        break   # genuinely awake
```

A great many confusing "the camera ignored my command" results trace back to it quietly being
asleep.

## 3. `gain`'s firmware "default" is near-black

`IAMVideoProcAmp::GetRange(Gain)` reports **default = 1** against a working value of ~19 on a
range of 1–128. Any "reset to defaults" routine that enumerates properties and writes
`GetRange().default` back will visibly darken the image.

**Fix:** snapshot the camera's values at startup and restore *those*, or skip gain and let auto
exposure manage it.

## 4. The Tiny 2 AI-mode numbers mean different things

Not a subset — a renumbering. Feeding Tiny 2 values to a Tiny 3 selects the wrong feature
without any error. See [ai-modes.md](ai-modes.md).

## 5. Two undocumented UVC properties matter

Beyond the usual set, the Tiny 3 exposes:

- **property 13 — a white-balance *mode* selector**, range 0–3, default 3. A wrong value here is a
  persistent colour cast that **no Kelvin value will fix**.
- **property 10 — anti-flicker**, range 0–100, default 0.

Neither appears in typical UVC control lists. See [uvc-controls.md](uvc-controls.md).

## 6. Don't open the camera twice

Two processes issuing `KsProperty` against the same device concurrently will hard-crash one of
them — no Python traceback, just a dead process. One owner per camera; put a small local API in
front of it if other things need access.

## 7. Preset writes are discarded

`AI_SET_GIMBAL_PRESET_ADD` / `UPDATE` are ACKed and ignored, so you cannot write into the slots
OBSBOT Center shows. **Reading** presets works (flat XU selectors 12 and 13), and **recalling** a
Center-created preset works.

**Fix:** store presets yourself (pan/tilt/zoom) and recall them with absolute moves. Re-assert
the target until the gimbal arrives — a single absolute write during motion often lands short.

## 8. Don't fight the camera's own AI

If tracking is on, the camera is driving the gimbal *and* auto-zoom. If your app is also
asserting zoom or position, the picture visibly judders and pumps.

Likewise, do **not** re-send "disable AI" on a timer. Send it once when the user asks for manual
control; a periodic re-assert fights every tracking correction the camera makes.

## 9. Status reads are cheap and honest — use them

`AI_GET_QUICK_STATUS` answers reliably and moves nothing, so there is no reason for your UI to
display optimistic state. Show what the camera reports, not what you sent.
