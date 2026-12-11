"""Route the application's branding images to its own named image resource."""

import json
import struct

from patch_app import architecture_offsets
from sidebar_patch import branch_arm


IMAGE_CALLS = {
    "x86_64": [0xA404A, 0xAC939, 0x43DA34, 0x4BD48B, 0x51F927],
    "arm64": [0x93B94, 0x9BE1C, 0x3DC8C4, 0x452BD8, 0x4AF410],
}


def patches():
    # SwiftUI.Image(_:bundle:) has the same Image result as systemName:.
    # Keep every caller's existing view layout and ownership instructions.
    intel = bytes.fromhex("48bf584e4272616e640048be00000000000000e731d2")
    intel += b"\xe9" + struct.pack("<i", 0x68EC82 - (0xCB1D0 + len(intel) + 5))
    value = int.from_bytes(b"XNBrand\0", "little")
    arm = bytearray()
    for index in range(4):
        arm += struct.pack("<I", (0xD2800000 if index == 0 else 0xF2800000)
                           | (index << 21) | (((value >> (16 * index)) & 0xFFFF) << 5))
    arm += struct.pack("<II", 0xD2FCE001, 0xD2800002)  # x1 = E700..., bundle = nil
    arm += branch_arm(0xB86F0 + len(arm), 0x608D60)
    result = [("x86_64", "named branding image initializer", 0xCB1D0, intel),
              ("arm64", "named branding image initializer", 0xB86F0, bytes(arm))]
    for architecture, locations in IMAGE_CALLS.items():
        for location in locations:
            replacement = (b"\xe8" + struct.pack("<i", 0xCB1D0 - location - 5)
                           if architecture == "x86_64" else branch_arm(location, 0xB86F0, link=True))
            result.append((architecture, "xnIsland icon in application views", location, replacement))
    return result


def apply(binary, report):
    data = bytearray(binary.read_bytes())
    offsets = architecture_offsets(data)
    details = json.loads(report.read_text())
    for architecture, locations in IMAGE_CALLS.items():
        for location in locations:
            p = offsets[architecture] + location
            expected = (b"\xe8" + struct.pack("<i", 0x68EC52 - location - 5)
                        if architecture == "x86_64" else branch_arm(location, 0x608D00, link=True))
            if data[p:p + len(expected)] != expected:
                raise ValueError(f"Unexpected image initializer: {architecture}, {location:x}.")
    for architecture, label, location, replacement in patches():
        p = offsets[architecture] + location
        before = data[p:p + len(replacement)]
        data[p:p + len(replacement)] = replacement
        details["changes"].append({"architecture": architecture, "change": label,
                                   "address": hex(0x100000000 + location),
                                   "before": before.hex(), "after": replacement.hex()})
    binary.write_bytes(data)
    report.write_text(json.dumps(details, indent=2) + "\n")


def verify(binary):
    data = binary.read_bytes()
    offsets = architecture_offsets(data)
    for architecture, label, location, expected in patches():
        p = offsets[architecture] + location
        if data[p:p + len(expected)] != expected:
            raise ValueError(f"Interface verification failed: {architecture}, {label}.")
    print("Verified xnIsland's icon in all five SwiftUI branding views.")
