# Draft email to OBSBOT support / developer relations

Send to: `support@obsbot.com` (also worth CC'ing the SDK request form at
<https://www.obsbot.com/sdk>, since question 5 is an SDK access request).

The questions below are the exact gaps left after testing a real Tiny 3 — each one states what
was already tried, so it can't be answered with "use OBSBOT Center".

---

**Subject:** Tiny 3 — developer questions on AI mode enum, Auto Zoom control, and USB/SDK access

Hello,

I'm developing a third-party controller application for the OBSBOT Tiny 3 (a gamepad/PTZ
controller running on Windows, talking to the camera over standard UVC plus the vendor
extension unit). I've documented my findings publicly for other developers, and I'd like to
confirm a few things with you rather than keep guessing from black-box testing.

I've already worked through the published OSC definition
(`obsbot_center_osc_definition20250314.xlsx`), the Tiny 3 user manual, and the SDK page, so
these questions are specifically about what those don't cover.

**1. Can you confirm the Tiny 3 AI mode enum?**

The OSC definition lists, for `/OBSBOT/WebCam/Tiny/SetAiMode` on Tiny 3 / Tiny 3 Lite:
0 → Human Tracking-Single, 1 → Human Tracking-Group, 2 → Voice Tracking, 3 → Desk Mode,
4 → Hand, 5 → Whiteboard.

Is that the same value space used by the camera's internal AI-mode setting over USB? I'd like to
label these correctly in my UI rather than infer the mapping.

**2. Is there any way to control Auto Zoom (framing) without OBSBOT Center?**

The Tiny 3 manual documents Auto Zoom with Off / Full Body / Close-Up / Upper Body / Headless /
Lower Body. I can't find a command for it anywhere: there's no Auto Zoom entry in the OSC
definition for the Tiny path (`SetAutoFraming` is listed for the Meet series only), and no
documented USB command. Zone Tracking appears to be in the same position — the manual says it's
enabled "through the app".

Is Auto Zoom / Zone Tracking controllable by any documented interface, or is it genuinely
OBSBOT Center UI only? If it is Center-only today, is exposing it on the roadmap?

**3. Tracking Speed, Tracking Mode and Field of View without Center.**

The OSC definition documents `SetTrackingSpeed` (marked "Only for Tiny 3, Tiny 3 Lite"),
`SetTrackingMode` (Headroom / Standard / Motion) and `SetView` (86° / 78° / 65°). Since OSC for
the Tiny series is served by OBSBOT Center rather than the camera itself, these appear to require
Center to be running.

Is there a way to set these directly on the camera over USB, so an application can work without
OBSBOT Center installed?

**4. Is the vendor USB protocol documented anywhere for Tiny 3?**

Existing community reverse-engineering targets the Tiny 2, and a significant part of it does not
apply to the Tiny 3 — the camera acknowledges several Tiny 2 vendor commands but does not act on
them, which makes third-party development slow and error-prone. Is there official documentation
of the Tiny 3's UVC extension-unit command set, even under NDA?

**5. SDK access.**

I'd like access to the SDK listed at <https://www.obsbot.com/sdk> (the Tiny 3 is named in the
compatible products list). I own a Tiny 3 and can provide the serial number. Could you tell me
which SDK variant covers Tiny 3 USB control, and whether it exposes the AI mode, Auto Zoom and
tracking-speed settings above?

**Two smaller things that may be firmware bugs**, in case they're useful to your team:

- The UVC `Gain` property reports a default of **1** on a range of 1–128, while the camera's
  working value is around 19. Any tool that resets UVC properties to their reported defaults will
  make the image nearly black. Is the reported default intentional?
- While the camera is asleep, reads of the UVC image properties return out-of-range values
  (Brightness reads 18208 on a 0–100 range; White Balance reads 0 on a 2000–10000 range). They
  read correctly once the camera is awake.

Happy to share my test methodology and results — everything is measured against the camera's own
reported state rather than assumed.

Thank you,

Brendan Welsh
[contact details]
Camera: OBSBOT Tiny 3, firmware [fill in from OBSBOT Center → device info]
Host: Windows 11

---

## Before sending

- Fill in the firmware version (OBSBOT Center → device info) and your contact details.
- Have the serial number ready for question 5.
- Do **not** claim the Tiny 3 is missing from their support pages — it is listed on the SDK,
  OSC, download and FAQ pages. The real gap is the *depth* of documentation, which is what the
  questions above target.
