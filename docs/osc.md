# OSC — the official path (and its catch)

OBSBOT publishes a full OSC command table:
<https://www.obsbot.com/explore/obsbot-center/osc>

Spreadsheet (no login):
`https://resource-cdn.obsbothk.com/download/obsbot-tail-2/osc/obsbot_center_osc_definition20250314.xlsx`
(the `obsbot-tail-2` path is misleading — this is the OBSBOT Center file covering Tiny/Meet/Tail)

## The catch

For the **Tiny** series, OSC is served by **OBSBOT Center on your PC**, not by the camera. Per
OBSBOT: *"when using the OSC protocol with OBSBOT Center, the software must be running."* Only
Tail 2 / Tail Air / Talent are OSC devices in their own right — a Tiny 3 has no network stack.

So OSC gets you more features, at the cost of a Center dependency. Direct USB (this repo) gets you
fewer features with no dependency. Pick per feature.

## Tiny 3 rows worth knowing

| Command | Address | Values |
|---|---|---|
| **AI mode** | `/OBSBOT/WebCam/Tiny/SetAiMode` | **Tiny 3:** 0 Single · 1 Group · 2 Voice · 3 Desk · 4 Hand · 5 Whiteboard |
| **Tracking speed** | `/OBSBOT/WebCam/Tiny/SetTrackingSpeed` | 0 Slow · 1 Standard · 2 Fast — *"Only for Tiny 3, Tiny 3 Lite"* |
| **Tracking mode** | `/OBSBOT/WebCam/Tiny/SetTrackingMode` | 0 Headroom · 1 Standard · 2 Motion |
| AI lock | `/OBSBOT/WebCam/Tiny/ToggleAILock` | 1 lock · 0 unlock |
| Trigger preset | `/OBSBOT/WebCam/Tiny/TriggerPreset` | 0/1/2 = preset 1/2/3 |
| **FOV** | `/OBSBOT/WebCam/General/SetView` | 0 → 86° · 1 → 78° · 2 → 65° |
| Zoom | `/OBSBOT/WebCam/General/SetZoom` | 0–100 |
| Zoom w/ speed | `/OBSBOT/WebCam/General/SetZoomSpeed` | target 0–100, speed 0–11 |
| Gimbal jog | `/OBSBOT/WebCam/General/SetGimbal{Up,Down,Left,Right}` | 0 stop · 1–100 speed |
| Gimbal absolute | `/OBSBOT/WebCam/General/SetGimMotorDegree` | speed 0–90, pan ±129°, pitch ±59° |
| Reset gimbal | `/OBSBOT/WebCam/General/ResetGimbal` | — |
| Sleep / wake | `/OBSBOT/WebCam/General/WakeSleep` | 0 sleep · 1 wake |
| Mirror | `/OBSBOT/WebCam/General/SetMirror` | 0/1 |
| **High-fps recording** | `/OBSBOT/WebCam/General/SetHighfpsRecording` | *"Only for Tail 2s/Tiny 3/Tiny 3 Lite"* |
| **WB shift** | `/OBSBOT/WebCam/General/SetWhiteBalanceShift` | B–A and G–M, −7.0…7.0 step 0.25 — *Tiny 3 only* |
| **R/B gain** | `/OBSBOT/WebCam/General/SetRBGain` | 0–255 each — *Tiny 3 only* |
| Exposure comp | `/OBSBOT/WebCam/General/SetExposureCompensate` | −30…30 (= −3.0…3.0 EV) |
| Shutter | `/OBSBOT/WebCam/General/SetShutterSpeed` | 6400 … 2.5 (= 1/6400 s …) |
| ISO | `/OBSBOT/WebCam/General/SetISO` | 100–6400 |
| Colour temp | `/OBSBOT/WebCam/General/SetColorTemperature` | 2000–10000 |

Telemetry: `GetZoomInfo` → `ZoomInfo (zoom 0-100, fov 0/1/2)`,
`GetGimbalPosInfo` → `(roll, pitch, yaw)`, `Tiny/GetAiTrackingInfo` → lock state,
`Tiny/GetPresetPositionInfo` → which preset slots exist and their names.

Variable 1 selects the device (0/1/2/3…) and is optional — omit it to target the selected device.

## Still missing, even here

**Auto Zoom** (Full Body / Upper Body / Close-up / Headless / Lower Body) has **no OSC command**
on the Tiny path — `SetAutoFraming` is Meet-only. Zone Tracking likewise. Those remain
OBSBOT Center UI only, on any control path.

## USB vs OSC at a glance

| Feature | Direct USB | OSC (needs Center) |
|---|---|---|
| Pan / tilt / zoom / recenter | ✅ | ✅ |
| Sleep / wake | ✅ | ✅ |
| AI tracking on/off | ✅ | ✅ |
| AI mode (single/group/voice/desk/hand/whiteboard) | ✅ | ✅ |
| Tracking speed | ❌ | ✅ |
| Tracking mode (headroom/standard/motion) | ❌ | ✅ |
| FOV 86/78/65 | ❌ (getter only) | ✅ |
| WB shift / RB gain | ❌ | ✅ |
| Preset **recall** | ✅ | ✅ |
| Preset **write** | ❌ | ❌ |
| Auto Zoom framing | ❌ | ❌ |
| Zone tracking | ❌ | ❌ |
