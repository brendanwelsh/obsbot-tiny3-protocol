"""Dump every UVC property the OBSBOT Tiny 3 exposes, with ranges + defaults.

Finds the undocumented ones too (white-balance mode, anti-flicker).

    python tools/probe.py

Requires: pip install comtypes pygrabber
"""
from __future__ import annotations

import sys
from ctypes import POINTER, c_long

from comtypes import COMMETHOD, GUID, HRESULT, IUnknown, COMError
from pygrabber.dshow_graph import SystemDeviceEnum, DeviceCategories

PROC_NAMES = {0: "Brightness", 1: "Contrast", 2: "Hue", 3: "Saturation",
              4: "Sharpness", 5: "Gamma", 6: "ColorEnable", 7: "WhiteBalance",
              8: "BacklightCompensation", 9: "Gain",
              10: "Anti-flicker (undocumented)", 11: "DigitalMultiplier",
              12: "DigitalMultiplierLimit",
              13: "WhiteBalance MODE (undocumented)", 14: "?"}
CAM_NAMES = {0: "Pan", 1: "Tilt", 2: "Roll", 3: "Zoom", 4: "Exposure",
             5: "Iris", 6: "Focus", 7: "ScanMode", 8: "Privacy", 9: "PanTilt",
             10: "PanRelative", 11: "TiltRelative", 12: "RollRelative",
             13: "ZoomRelative", 14: "ExposureRelative", 15: "IrisRelative",
             16: "FocusRelative", 17: "PanTiltRelative", 18: "FocalLength",
             19: "AutoExposurePriority"}


def _iface(iid):
    class _I(IUnknown):
        _iid_ = GUID(iid)
        _methods_ = [
            COMMETHOD([], HRESULT, "GetRange",
                      (["in"], c_long, "prop"),
                      (["out"], POINTER(c_long), "min"),
                      (["out"], POINTER(c_long), "max"),
                      (["out"], POINTER(c_long), "step"),
                      (["out"], POINTER(c_long), "default"),
                      (["out"], POINTER(c_long), "caps")),
            COMMETHOD([], HRESULT, "Set", (["in"], c_long, "prop"),
                      (["in"], c_long, "value"), (["in"], c_long, "flags")),
            COMMETHOD([], HRESULT, "Get", (["in"], c_long, "prop"),
                      (["out"], POINTER(c_long), "value"),
                      (["out"], POINTER(c_long), "flags")),
        ]
    return _I


IAMVideoProcAmp = _iface("{C6E13360-30AC-11d0-A18C-00A0C9118956}")
IAMCameraControl = _iface("{C6E13370-30AC-11d0-A18C-00A0C9118956}")


def dump(iface, names, title):
    print(f"\n=== {title} ===")
    print(f"{'id':>3}  {'name':32s} {'range':>16s} {'step':>5s} "
          f"{'default':>8s} {'value':>7s}  auto")
    for pid in range(0, 20):
        try:
            lo, hi, step, default, caps = iface.GetRange(pid)
            val, flags = iface.Get(pid)
        except (COMError, Exception):
            continue
        rng = f"{lo}..{hi}"
        auto = "AUTO" if flags & 1 else ("(can auto)" if caps & 1 else "-")
        print(f"{pid:>3}  {names.get(pid, '?'):32s} {rng:>16s} {step:>5} "
              f"{default:>8} {val:>7}  {auto}")


def main():
    sde = SystemDeviceEnum()
    devs = sde.get_available_filters(DeviceCategories.VideoInputDevice)
    idx = next((i for i, n in enumerate(devs)
                if "obsbot" in n.lower() and "virtual" not in n.lower()), None)
    if idx is None:
        print("no OBSBOT camera found. devices:", devs)
        return 1
    print("device:", devs[idx])
    filt, _ = sde.get_filter_by_index(DeviceCategories.VideoInputDevice, idx)
    try:
        dump(filt.QueryInterface(IAMVideoProcAmp), PROC_NAMES,
             "IAMVideoProcAmp")
    except COMError:
        print("no VideoProcAmp")
    try:
        dump(filt.QueryInterface(IAMCameraControl), CAM_NAMES,
             "IAMCameraControl")
    except COMError:
        print("no CameraControl")
    print("\nnote: Gain's reported default (1) is near-black on this camera - "
          "do not restore it blindly.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
