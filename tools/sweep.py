"""Fire vendor opcodes at the camera and report which ones it actually acts on.

This is how the "accepted but ignored" list in docs/verified-commands.md was
built: send a command, then diff AI_GET_QUICK_STATUS before/after. A camera
that ACKs everything cannot be trusted; its own reported state can.

    python tools/sweep.py                 # sweep the built-in candidate list
    python tools/sweep.py --opcodes.ts <path to obsbot-mcp opcodes.ts>

Hazardous families (boot pose, presets, firmware, media) are skipped — the
Tiny 2 spec warns they can drop the device off the USB bus.

Requires: pip install comtypes pygrabber
"""
from __future__ import annotations

import argparse
import re
import sys
import time

from ai_status import build_frame, open_xu, read_state, xu, SELECTOR

RECEIVER_AI = 0x04

SKIP = re.compile(r"BOOT|PRESET|FIRMWARE|UPGRADE|MEDIA|RECORD|SN|SERIAL|"
                  r"FACTORY|CALIB|GIM_|SLEEP|DEV_STATUS|WAKE|POWER|USB",
                  re.I)

# (name, wireCmd) — the ones worth knowing about on a Tiny 3
BUILTIN = [
    ("AI_SET_AI_ENABLE", 0x0244),
    ("AI_SET_AI_WORK_MODE", 0x0284),
    ("AI_SET_AI_TRACK_MODE", 0x0584),
    ("AI_SET_CANCEL_TARGET", 0x0504),
    ("AI_SET_AUTO_GROUP", 0x0604),
    ("AI_CANCEL_AUTO_GROUP", 0x0644),
    ("AI_SET_ZONE_TRACK_ENABLE", 0x08C4),
    ("AI_SET_AI_AUTO_ZOOM_ENABLE", 0x0A44),
    ("AI_SET_TRACK_MODE", 0x0CC4),
    ("AI_SET_HAND_TRACK", 0x2244),
    ("AI_SET_CAMERA_ZOOM_RATIO", 0x6884),
]


def load_opcodes(path):
    out = []
    for line in open(path, encoding="utf-8"):
        m = re.search(r'name: "(AI_SET_[A-Z0-9_]+)".*?wireCmd: (0x[0-9A-Fa-f]+)',
                      line)
        if m and not SKIP.search(m.group(1)):
            out.append((m.group(1), int(m.group(2), 16)))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--opcodes-ts", help="obsbot-mcp src/codec/opcodes.ts")
    ap.add_argument("--settle", type=float, default=0.6)
    args = ap.parse_args()

    cases = load_opcodes(args.opcodes_ts) if args.opcodes_ts else BUILTIN
    name, ks, node = open_xu()
    print(f"device: {name}\n{len(cases)} opcodes to try "
          f"(hazardous families skipped)\n")

    base = read_state(ks, node)
    if base is None:
        print("cannot read AI status - is the camera awake?")
        return 1
    print("baseline:", base["raw"], "\n")

    seq = [1000]
    hits, misses = [], []
    for cname, cmd in cases:
        for label, payload in (("u32=1", (1).to_bytes(4, "little")),
                               ("u32=0", (0).to_bytes(4, "little")),
                               ("empty", b"")):
            before = read_state(ks, node)
            if before is None:
                time.sleep(0.4)
                continue
            seq[0] += 1
            xu(ks, node, SELECTOR,
               build_frame(seq[0], cmd, RECEIVER_AI, payload))
            time.sleep(args.settle)
            after = read_state(ks, node)
            if after and after["raw"] != before["raw"]:
                hits.append((cname, cmd, label))
                print(f"  ACTS   {cname:34s} {cmd:#06x} [{label}]")
                break
        else:
            misses.append((cname, cmd))
            print(f"  ignored {cname:33s} {cmd:#06x}")

    print(f"\n{len(hits)} act on this camera, {len(misses)} are ignored.")
    if misses:
        print("\nIgnored (do not build UI on these):")
        for n, c in misses:
            print(f"  {n} {c:#06x}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
