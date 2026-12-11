"""Remove the explicit Portal sidebar row and rebrand its section heading."""

import json
from pathlib import Path
import re
import struct

from patch_app import architecture_offsets

ROW_PATTERN = re.compile(rb"(?P<row>A\d+_)Sg(?P<header>A\d+_)(?P=row)(?P=row)(?P=row)(?P<spacer>A\d+_)t")
NEW_ROW_PATTERN = re.compile(rb"(?P<row>A\d+_)Sg(?P<header>A\d+_)(?P<optional>A\d+_)(?P=row)(?P=row)(?P<spacer>A\d+_)t")


def branch_arm(source, target, link=False):
    return struct.pack("<I", (0x94000000 if link else 0x14000000) | (((target - source) // 4) & 0x3FFFFFF))


def instructions():
    # Initialize Optional<Row>.none with the row type's native value witness.
    # The unused row temporary is still destroyed by the existing function.
    intel = bytes.fromhex("534889f34889d74889ce")
    intel += b"\xe8" + struct.pack("<i", 0x7940 - (0xCB180 + len(intel) + 5))
    intel += bytes.fromhex("4c8b40f84889c14889dfbe01000000ba0100000041ff50384889d85bc3")
    arm = bytes.fromhex("f37bbfa9f30301aae00302aae10303aa")
    arm += branch_arm(0xB85A0 + len(arm), 0x75F4, link=True)
    arm += bytes.fromhex("08805ff8e30300aae00313aa2100805222008052081d40f900013fd6e00313aaf37bc1a8c0035fd6")
    page_delta = (0xB86E0 >> 12) - (0x3D3230 >> 12)
    adrp = 0x90000000 | ((page_delta & 3) << 29) | (((page_delta >> 2) & 0x7FFFF) << 5)
    load = 0xF9400000 | (((0xB86E0 & 0xFFF) // 8) << 10)
    return [
        ("x86_64", "Portal sidebar row omitted", 0x434346,
         b"\xe8" + struct.pack("<i", 0xCB180 - 0x434346 - 5)),
        ("x86_64", "empty sidebar row initializer", 0xCB180, intel),
        ("arm64", "Portal sidebar row omitted", 0x3D3D84, branch_arm(0x3D3D84, 0xB85A0, link=True)),
        ("arm64", "empty sidebar row initializer", 0xB85A0, arm),
        ("x86_64", "xnIsland sidebar heading", 0x433A85, b"xnIsland"),
        ("x86_64", "sidebar heading length", 0x433A96, b"\xe8"),
        ("arm64", "xnIsland sidebar heading storage", 0xB86E0, b"xnIsland"),
        ("arm64", "xnIsland sidebar heading", 0x3D3230, struct.pack("<III", adrp, load, 0xD503201F)),
        ("arm64", "sidebar heading length", 0x3D3240, struct.pack("<I", 0xD2FD0001)),
    ]


def apply(binary, report):
    data = bytearray(binary.read_bytes())
    offsets = architecture_offsets(data)
    details = json.loads(report.read_text())
    patches = list(instructions())
    for architecture, start in offsets.items():
        end = min((value for value in offsets.values() if value > start), default=len(data))
        matches = list(ROW_PATTERN.finditer(data, start, end))
        if len(matches) != 17:
            raise ValueError(f"Unexpected {architecture} sidebar type layout: {len(matches)} matches.")
        for match in matches:
            optional = f"A{int(match['header'][1:-1]) + 1}_".encode()
            position = match.start() + len(match["row"]) + 2 + len(match["header"])
            if len(optional) != len(match["row"]):
                raise ValueError("Sidebar type substitution must keep its length.")
            patches.append((architecture, "Portal row becomes optional in sidebar view types", position - start, optional))
    for architecture, label, offset, replacement in patches:
        position = offsets[architecture] + offset
        before = data[position:position + len(replacement)]
        data[position:position + len(replacement)] = replacement
        details["changes"].append({"architecture": architecture, "change": label,
                                   "address": hex(0x100000000 + offset),
                                   "before": before.hex(), "after": replacement.hex()})
    details["portal"] = "Sidebar row is Optional.none; sending and receiving remain disabled"
    binary.write_bytes(data)
    report.write_text(json.dumps(details, indent=2) + "\n")


def verify(binary):
    data = binary.read_bytes()
    offsets = architecture_offsets(data)
    for architecture, label, offset, expected in instructions():
        p = offsets[architecture] + offset
        if data[p:p + len(expected)] != expected:
            raise ValueError(f"Failed sidebar verification: {architecture}, {label}.")
    for architecture, start in offsets.items():
        end = min((value for value in offsets.values() if value > start), default=len(data))
        old = list(ROW_PATTERN.finditer(data, start, end))
        new = [m for m in NEW_ROW_PATTERN.finditer(data, start, end)
               if int(m["optional"][1:-1]) == int(m["header"][1:-1]) + 1]
        if old or len(new) != 17:
            raise ValueError(f"Sidebar view types still include Portal: {architecture}.")
    print("Verified the explicit sidebar row is absent and its heading is xnIsland.")
