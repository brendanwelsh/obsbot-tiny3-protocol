"""Read the OBSBOT Tiny 3's live AI state.

This is the oracle that makes everything else in this repo verifiable: the
camera ACKs vendor commands it ignores, so the only trustworthy signal is what
it reports back about itself.

    python tools/ai_status.py            # print once
    python tools/ai_status.py --watch    # poll until Ctrl+C

Requires: pip install comtypes pygrabber
"""
from __future__ import annotations

import argparse
import ctypes
import struct
import sys
import time
from ctypes import POINTER, byref, c_ulong, c_void_p

from comtypes import COMMETHOD, GUID, HRESULT, IUnknown, COMError
from pygrabber.dshow_graph import SystemDeviceEnum, DeviceCategories

XU_GUID = GUID("{9A1E7291-6843-4683-6D92-39BC7906EE49}")
KSNODETYPE_DEV_SPECIFIC = GUID("{941C7AC0-C559-11D0-8A2B-00A0C9255AC1}")
KSPROPERTY_TYPE_GET, KSPROPERTY_TYPE_SET = 0x1, 0x2
KSPROPERTY_TYPE_TOPOLOGY = 0x10000000
SELECTOR = 2
AI_GET_QUICK_STATUS = 0x0104
RECEIVER_AI = 0x04
WORK_MODES = {0: "human tracking - single", 1: "human tracking - group",
              2: "voice tracking", 3: "desk mode", 4: "hand", 5: "whiteboard"}


class IKsControl(IUnknown):
    _iid_ = GUID("{28F54685-06FD-11D2-B27A-00A0C9223196}")
    _methods_ = [
        COMMETHOD([], HRESULT, "KsProperty",
                  (["in"], c_void_p, "Property"), (["in"], c_ulong, "Len"),
                  (["in"], c_void_p, "Data"), (["in"], c_ulong, "DataLen"),
                  (["out"], POINTER(c_ulong), "Returned")),
        COMMETHOD([], HRESULT, "KsMethod",
                  (["in"], c_void_p, "M"), (["in"], c_ulong, "ML"),
                  (["in"], c_void_p, "D"), (["in"], c_ulong, "DL"),
                  (["out"], POINTER(c_ulong), "R")),
        COMMETHOD([], HRESULT, "KsEvent",
                  (["in"], c_void_p, "E"), (["in"], c_ulong, "EL"),
                  (["in"], c_void_p, "D"), (["in"], c_ulong, "DL"),
                  (["out"], POINTER(c_ulong), "R")),
    ]


class IKsTopologyInfo(IUnknown):
    _iid_ = GUID("{720D4AC0-7533-11D0-A5D6-28DB04C10000}")
    _methods_ = [
        COMMETHOD([], HRESULT, "get_NumCategories", (["out"], POINTER(c_ulong), "n")),
        COMMETHOD([], HRESULT, "get_Category", (["in"], c_ulong, "i"),
                  (["out"], POINTER(GUID), "g")),
        COMMETHOD([], HRESULT, "get_NumConnections", (["out"], POINTER(c_ulong), "n")),
        COMMETHOD([], HRESULT, "get_ConnectionInfo", (["in"], c_ulong, "i"),
                  (["out"], POINTER(c_ulong), "x")),
        COMMETHOD([], HRESULT, "get_NodeName", (["in"], c_ulong, "i"),
                  (["in"], c_void_p, "n"), (["in"], c_ulong, "s"),
                  (["out"], POINTER(c_ulong), "l")),
        COMMETHOD([], HRESULT, "get_NumNodes", (["out"], POINTER(c_ulong), "n")),
        COMMETHOD([], HRESULT, "get_NodeType", (["in"], c_ulong, "i"),
                  (["out"], POINTER(GUID), "t")),
        COMMETHOD([], HRESULT, "CreateNodeInstance", (["in"], c_ulong, "i"),
                  (["in"], POINTER(GUID), "riid"),
                  (["out"], POINTER(c_void_p), "o")),
    ]


class KSPROPERTY(ctypes.Structure):
    _fields_ = [("Set", GUID), ("Id", c_ulong), ("Flags", c_ulong)]


class KSP_NODE(ctypes.Structure):
    _fields_ = [("Property", KSPROPERTY), ("NodeId", c_ulong),
                ("Reserved", c_ulong)]


def crc16_usb(data: bytes) -> int:
    crc = 0xFFFF
    for b in data:
        crc ^= b
        for _ in range(8):
            crc = (crc >> 1) ^ 0xA001 if crc & 1 else crc >> 1
    return crc ^ 0xFFFF


def build_frame(seq, cmd, receiver, payload=b"", flags=0x25) -> bytes:
    f = bytearray(60)
    f[0] = 0xAA
    f[1] = flags
    f[2:4] = struct.pack("<H", seq & 0xFFFF)
    f[4:6] = struct.pack("<H", 12)
    f[8] = 0x0A
    f[9] = receiver
    f[10:12] = struct.pack("<H", cmd)
    f[6:8] = struct.pack("<H", crc16_usb(bytes(f[:12])))
    if payload:
        n = len(payload)
        f[12:14] = struct.pack("<H", n)
        f[16:16 + n] = payload
        f[14:16] = struct.pack("<H", crc16_usb(bytes(f[12:16 + n])))
    return bytes(f)


def open_xu(name_match="OBSBOT"):
    sde = SystemDeviceEnum()
    names = sde.get_available_filters(DeviceCategories.VideoInputDevice)
    idx = next(i for i, n in enumerate(names)
               if name_match.lower() in n.lower() and "virtual" not in n.lower())
    filt, _ = sde.get_filter_by_index(DeviceCategories.VideoInputDevice, idx)
    topo = filt.QueryInterface(IKsTopologyInfo)
    for i in range(topo.get_NumNodes()):
        try:
            if topo.get_NodeType(i) != KSNODETYPE_DEV_SPECIFIC:
                continue
        except COMError:
            continue
        iid = GUID(str(IKsControl._iid_))
        try:
            ks = ctypes.cast(topo.CreateNodeInstance(i, byref(iid)),
                             POINTER(IKsControl))
        except COMError:
            continue
        return names[idx], ks, i
    raise RuntimeError("no extension unit found")


def xu(ks, node, selector, data=None, length=60):
    ksp = KSP_NODE()
    ksp.Property.Set = XU_GUID
    ksp.Property.Id = selector
    ksp.Property.Flags = (KSPROPERTY_TYPE_SET if data
                          else KSPROPERTY_TYPE_GET) | KSPROPERTY_TYPE_TOPOLOGY
    ksp.NodeId = node
    if data:
        buf = (ctypes.c_char * len(data)).from_buffer_copy(data)
        ks.KsProperty(byref(ksp), ctypes.sizeof(ksp), buf, len(data))
        return None
    buf = (ctypes.c_char * length)()
    ks.KsProperty(byref(ksp), ctypes.sizeof(ksp), buf, length)
    return bytes(buf)


def read_state(ks, node, seq=[1]):
    seq[0] += 1
    # header-only GET: flags 0x01, empty payload. 0x25 GETs are never answered.
    xu(ks, node, SELECTOR,
       build_frame(seq[0], AI_GET_QUICK_STATUS, RECEIVER_AI, b"", flags=0x01))
    time.sleep(0.1)
    reply = xu(ks, node, SELECTOR)
    if not reply or reply[0] != 0xAA:
        return None
    n = int.from_bytes(reply[12:14], "little")
    if not 0 < n <= 44:
        return None
    p = reply[16:16 + n]
    return {"tracking": bool(p[0]),
            "work_mode": p[1] if len(p) > 1 else None,
            "raw": p.hex(" ")}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--watch", action="store_true")
    args = ap.parse_args()
    name, ks, node = open_xu()
    print(f"device: {name} (XU node {node})")
    while True:
        s = read_state(ks, node)
        if s is None:
            print("no reply")
        else:
            print(f"tracking={s['tracking']}  "
                  f"mode={s['work_mode']} "
                  f"({WORK_MODES.get(s['work_mode'], '?')})  "
                  f"raw={s['raw']}")
        if not args.watch:
            return 0
        time.sleep(1)


if __name__ == "__main__":
    sys.exit(main())
