#!/usr/bin/env python3
"""Apply the xnIsland local license configuration."""

import argparse
import hashlib
import json
from pathlib import Path
import struct


ORIGINAL_SHA256 = "7ab2b8d7f0a1edfc0d867458a3a5cc5cbc4044ab4ff982441bc8100264864d0c"
BASE_ADDRESS = 0x100000000
DEFAULT_LICENSE = "anhtai"


def architecture_offsets(data):
    if data[:4] != bytes.fromhex("cafebabe"):
        raise ValueError("Expected the supported universal executable.")
    offsets = {}
    count = struct.unpack_from(">I", data, 4)[0]
    for index in range(count):
        cpu, _, offset, size, _ = struct.unpack_from(">IIIII", data, 8 + index * 20)
        name = {0x1000007: "x86_64", 0x100000C: "arm64"}.get(cpu)
        if name:
            if offset + size > len(data):
                raise ValueError("Architecture extends past the end of the executable.")
            offsets[name] = offset
    if set(offsets) != {"x86_64", "arm64"}:
        raise ValueError("Expected both Intel and Apple silicon architectures.")
    return offsets


def patches():
    # The initializer keeps its original Date and ObservationRegistrar setup.
    # Only its subsequent license-loading portion is replaced. "anhtai" uses
    # Swift's inline String representation. Status.active has payload 0, tag 2.
    x86_init = bytes.fromhex(
        "48b8616e68746169000049894520"
        "48b800000000000000e649894528"
        "49c745300000000049c7453802000000"
    )
    jump_address = 0xE947C + len(x86_init)
    x86_init += b"\xe9" + struct.pack("<i", 0xE96F9 - jump_address - 5)

    arm_init = bytes.fromhex(
        "28cc8dd2088daef2282ccdf209c0fcd2"
        "882602a9480080d29f2203a9"
    )
    jump_address = 0xD61FC + len(arm_init)
    arm_init += struct.pack("<I", 0x14000000 | ((0xD63C4 - jump_address) // 4))

    # These are the same tail continuations emitted by Swift 6 for an empty,
    # non-throwing async Void function. No task, stack allocation, or suspended
    # continuation is left behind when license reconciliation completes.
    x86_completed = bytes.fromhex(
        "480fbaed3c554156488d6c2408504c89f0"
        "4883c4105d480fbaf53cff6008"
    )
    arm_completed = bytes.fromhex("c00640f900001fd6")

    result = [
        ("x86_64", "local license initialization", 0xE947C, x86_init),
        ("x86_64", "trial inactive at initialization", 0xE943B, b"\x00"),
        ("x86_64", "license resolved at initialization", 0xE9448, b"\x01"),
        ("x86_64", "local build seal", 0xE80B4, bytes.fromhex("b001909090")),
        ("x86_64", "permanent feature access", 0xCB360, bytes.fromhex("b801000000c3")),
        ("x86_64", "cached trial expiration disabled", 0xCB110, b"\xc3"),
        ("arm64", "local license initialization", 0xD61FC, arm_init),
        ("arm64", "trial inactive at initialization", 0xD61B8, bytes.fromhex("9f420139")),
        ("arm64", "license resolved at initialization", 0xD61C0, bytes.fromhex("88820139")),
        ("arm64", "local build seal", 0xD4D6C, bytes.fromhex("20008052")),
        ("arm64", "permanent feature access", 0xB87D8, bytes.fromhex("20008052c0035fd6")),
        ("arm64", "cached trial expiration disabled", 0xB855C, bytes.fromhex("c0035fd6")),
    ]
    for label, x86, arm in [
        ("startup trial request disabled", 0xCB460, 0xB88EC),
        ("remote license refresh disabled", 0xCBAB0, 0xB8E14),
        ("periodic and wake reconciliation disabled", 0xEE500, 0xDA7C4),
    ]:
        result.append(("x86_64", label, x86, x86_completed))
        result.append(("arm64", label, arm, arm_completed))
    return result


def apply(binary, report):
    original = binary.read_bytes()
    if hashlib.sha256(original).hexdigest() != ORIGINAL_SHA256:
        raise ValueError("This script requires the supported 1.3.1 build 11 input executable.")
    data = bytearray(original)
    offsets = architecture_offsets(data)
    changes = []
    for architecture, label, offset, replacement in patches():
        position = offsets[architecture] + offset
        before = data[position:position + len(replacement)]
        if len(before) != len(replacement):
            raise ValueError("Patch extends past the executable.")
        data[position:position + len(replacement)] = replacement
        changes.append({
            "architecture": architecture,
            "change": label,
            "address": hex(BASE_ADDRESS + offset),
            "before": before.hex(),
            "after": replacement.hex(),
        })
    binary.write_bytes(data)
    report.write_text(json.dumps({
        "source_sha256": ORIGINAL_SHA256,
        "patched_sha256_before_signing": hashlib.sha256(data).hexdigest(),
        "changes": changes,
    }, indent=2) + "\n")
    print(f"Applied {len(changes)} changes across Intel and Apple silicon.")


def verify(binary):
    data = binary.read_bytes()
    offsets = architecture_offsets(data)
    for architecture, label, offset, expected in patches():
        position = offsets[architecture] + offset
        if data[position:position + len(expected)] != expected:
            raise ValueError(f"Verification failed for {architecture}, {label}.")
    print("All local license changes verified after signing.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("binary", type=Path)
    parser.add_argument("--report", type=Path)
    parser.add_argument("--verify", action="store_true")
    args = parser.parse_args()
    if args.verify:
        verify(args.binary)
    elif args.report:
        apply(args.binary, args.report)
    else:
        parser.error("--report is required when applying the local changes.")


if __name__ == "__main__":
    main()
