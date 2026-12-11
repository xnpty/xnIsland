"""Configure xnIsland's release feed and remove the Portal entry points."""

import json
from pathlib import Path
import struct

from patch_app import architecture_offsets


ROOT = Path(__file__).resolve().parent
CONFIG = json.loads((ROOT / "update_config.json").read_text())
FEED_URL = f"https://github.com/{CONFIG['repository']}/releases/latest/download/app.json"
SOURCE_URL = b"https://hdqaraucmnhwmgwjrezg.supabase.co/functions/v1/releasesLatest"
SOURCE_KEY = b"FofbrZLQpApcijlC5sWgIQ/T+btc/jhtoEszP/0Zww4="


def substitutions():
    feed = FEED_URL.encode("ascii")
    if len(feed) >= 80:
        raise ValueError("The update feed URL must be shorter than 80 bytes.")
    public_key = (ROOT / "Assets/UpdatePublicKey.txt").read_bytes().strip()
    if len(public_key) != 44:
        raise ValueError("Expected an Ed25519 public key in base64 form.")

    # All initializer branches converge at the epilogue. Clear Portal there
    # while preserving the preceding preference stores on every branch.
    # The caves belong to the disabled trial reconciliation functions.
    settings_tail = bytes.fromhex("6641c7455600004c89e84881c4b8000000")
    settings_tail += b"\xe9" + struct.pack("<i", 0xE7B79 - (0xCB120 + len(settings_tail) + 5))
    settings_jump = b"\xe9" + struct.pack("<i", 0xCB120 - 0xE7B6F - 5) + b"\x90" * 5
    arm_tail = bytes.fromhex("9fae0079e00314aafd7b4ca9")
    arm_tail += struct.pack("<I", 0x14000000 | (((0xD4A10 - (0xB8570 + len(arm_tail))) // 4) & 0x3FFFFFF))
    arm_jump = struct.pack("<I", 0x14000000 | (((0xB8570 - 0xD4A08) // 4) & 0x3FFFFFF))
    arm_jump += bytes.fromhex("1f2003d5")
    # Only the Portal button label uses this conformance accessor. Returning
    # the existing EmptyView rendering witnesses removes the label's view
    # output while preserving the stored label's metadata and destruction.
    empty_witness_x86 = b"\x48\x8b\x05" + struct.pack("<i", 0x872C98 - 0xC4910 - 7) + b"\xc3"
    page_delta = (0x815A10 >> 12) - (0xB1DC8 >> 12)
    adrp = 0x90000008 | ((page_delta & 3) << 29) | (((page_delta >> 2) & 0x7FFFF) << 5)
    load = 0xF9400100 | (((0x815A10 & 0xFFF) // 8) << 10)
    empty_witness_arm = struct.pack("<III", adrp, load, 0xD65F03C0)
    results = [
        ("x86_64", "GitHub release feed", 0x7E0AE0, feed.ljust(80, b"\0")),
        ("x86_64", "release feed length", 0x52FC69, struct.pack("<Q", 0xD000000000000000 | len(feed))),
        ("x86_64", "xnIsland update public key", 0x7E1020, public_key),
        ("arm64", "GitHub release feed", 0x774C60, feed.ljust(80, b"\0")),
        ("arm64", "release feed length", 0x4BCE68, struct.pack("<I", 0xD2800000 | (len(feed) << 5))),
        ("arm64", "xnIsland update public key", 0x7751A0, public_key),
        ("x86_64", "Portal initialization disabled", 0xE7B6F, settings_jump),
        ("x86_64", "settings initializer completion", 0xCB120, settings_tail),
        ("arm64", "Portal initialization disabled", 0xD4A08, arm_jump),
        ("arm64", "settings initializer completion", 0xB8570, arm_tail),
        ("x86_64", "Portal onboarding skipped", 0x2F836C, b"\x06"),
        ("arm64", "Portal onboarding skipped", 0x2B5120, bytes.fromhex("c0008052")),
        ("x86_64", "Portal quick control removed", 0xC4910, empty_witness_x86),
        ("arm64", "Portal quick control removed", 0xB1DC8, empty_witness_arm),
        ("x86_64", "Portal quick control action removed", 0xC48A0, b"\xc3"),
        ("arm64", "Portal quick control action removed", 0xB1D64, bytes.fromhex("c0035fd6")),
    ]
    for offset in (0xCB030, 0xD4E90):
        results.append(("x86_64", "Portal state accessor disabled", offset, bytes.fromhex("31c0c3")))
    for offset in (0xD4AEF, 0xD501F):
        results.append(("x86_64", "Portal activation disabled", offset, bytes.fromhex("4531f6")))
    for offset in (0xB8454, 0xC2048):
        results.append(("arm64", "Portal state accessor disabled", offset, bytes.fromhex("00008052c0035fd6")))
    for offset in (0xC1C8C, 0xC21EC):
        results.append(("arm64", "Portal activation disabled", offset, bytes.fromhex("15008052")))
    visible_panels = bytes(value for value in range(16) if value != 3)
    for architecture, location in [("x86_64", 0x857C10), ("arm64", 0x7F8750)]:
        results.append((architecture, "Portal removed from settings navigation", location - 16,
                        struct.pack("<QQ", 15, 30) + visible_panels + b"\0"))
    return results


def apply(binary, report):
    data = bytearray(binary.read_bytes())
    offsets = architecture_offsets(data)
    for architecture, feed_offset, key_offset, panels in [
        ("x86_64", 0x7E0AE0, 0x7E1020, 0x857C10),
        ("arm64", 0x774C60, 0x7751A0, 0x7F8750),
    ]:
        start = offsets[architecture]
        if data[start + feed_offset:start + feed_offset + len(SOURCE_URL)] != SOURCE_URL:
            raise ValueError("Unexpected release feed in the input executable.")
        if data[start + key_offset:start + key_offset + len(SOURCE_KEY)] != SOURCE_KEY:
            raise ValueError("Unexpected release public key in the input executable.")
        if data[start + panels:start + panels + 16] != bytes(range(16)):
            raise ValueError("Unexpected settings navigation layout.")
    details = json.loads(report.read_text())
    for architecture, label, offset, replacement in substitutions():
        position = offsets[architecture] + offset
        before = data[position:position + len(replacement)]
        data[position:position + len(replacement)] = replacement
        details["changes"].append({
            "architecture": architecture, "change": label,
            "address": hex(0x100000000 + offset),
            "before": before.hex(), "after": replacement.hex(),
        })
    binary.write_bytes(data)
    details["update_feed"] = FEED_URL
    details["portal"] = "Disabled and removed from settings navigation"
    report.write_text(json.dumps(details, indent=2) + "\n")


def verify(binary):
    data = binary.read_bytes()
    offsets = architecture_offsets(data)
    for architecture, label, offset, expected in substitutions():
        position = offsets[architecture] + offset
        if data[position:position + len(expected)] != expected:
            raise ValueError(f"Verification failed for {architecture}, {label}.")
    print("Verified GitHub update feed, update key and Portal removal.")
