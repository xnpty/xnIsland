"""Build the native EN/VI menu and load it with xnIsland."""

from pathlib import Path
import struct
import subprocess

from patch_app import architecture_offsets

ROOT = Path(__file__).resolve().parent
LIBRARY_PATH = "@executable_path/../Frameworks/XNLanguage.dylib"


def install(bundle, binary):
    workspace = ROOT / "build/runtime"
    workspace.mkdir(parents=True, exist_ok=True)
    slices = []
    for architecture in ("x86_64", "arm64"):
        target = f"{architecture}-apple-macos26.0"
        bootstrap = workspace / f"bootstrap-{architecture}.o"
        instance_lock = workspace / f"instance-lock-{architecture}.o"
        view_cleanup = workspace / f"view-cleanup-{architecture}.o"
        library = workspace / f"XNLanguage-{architecture}.dylib"
        subprocess.run(["/usr/bin/clang", "-target", target, "-c", str(ROOT / "Runtime/bootstrap.c"), "-o", str(bootstrap)], check=True)
        subprocess.run(["/usr/bin/clang", "-target", target, "-c", str(ROOT / "Runtime/instance_lock.c"), "-o", str(instance_lock)], check=True)
        subprocess.run(["/usr/bin/clang", "-target", target, "-c", str(ROOT / "Runtime/ViewCleanup.c"), "-o", str(view_cleanup)], check=True)
        subprocess.run(["/usr/bin/swiftc", "-target", target, "-emit-library", "-module-name", "XNLanguage",
                        "-Xlinker", "-install_name", "-Xlinker", LIBRARY_PATH,
                        str(ROOT / "Runtime/LanguageMenu.swift"), str(ROOT / "Runtime/StatusIcon.swift"),
                        str(ROOT / "Runtime/SingleInstance.swift"), str(bootstrap), str(instance_lock), str(view_cleanup),
                        "-framework", "SwiftUI",
                        "-o", str(library)], check=True)
        slices.append(library)
    destination = bundle / "Contents/Frameworks/XNLanguage.dylib"
    subprocess.run(["/usr/bin/lipo", "-create", *map(str, slices), "-output", str(destination)], check=True)
    subprocess.run(["/usr/bin/codesign", "--force", "--sign", "-", str(destination)], check=True)
    data = bytearray(binary.read_bytes())
    path = LIBRARY_PATH.encode() + b"\0"
    size = (24 + len(path) + 7) & ~7
    addition = struct.pack("<IIIIII", 0xC, size, 24, 0, 0x10000, 0x10000) + path
    addition = addition.ljust(size, b"\0")
    for base in architecture_offsets(data).values():
        count, length = struct.unpack_from("<II", data, base + 16)
        position = base + 32
        exists = False
        for _ in range(count):
            command, command_size = struct.unpack_from("<II", data, position)
            if command == 0xC:
                name_offset = struct.unpack_from("<I", data, position + 8)[0]
                exists |= data[position + name_offset:position + command_size].split(b"\0", 1)[0] == LIBRARY_PATH.encode()
            position += command_size
        if exists:
            continue
        end = base + 32 + length
        if any(data[end:end + size]):
            raise ValueError("Insufficient executable header space for the language menu.")
        data[end:end + size] = addition
        struct.pack_into("<II", data, base + 16, count + 1, length + size)
    binary.write_bytes(data)


def verify(binary):
    data = binary.read_bytes()
    for base in architecture_offsets(data).values():
        count, _ = struct.unpack_from("<II", data, base + 16)
        p = base + 32
        found = False
        for _ in range(count):
            command, length = struct.unpack_from("<II", data, p)
            if command == 0xC:
                offset = struct.unpack_from("<I", data, p + 8)[0]
                found |= data[p + offset:p + length].split(b"\0", 1)[0].decode() == LIBRARY_PATH
            p += length
        if not found:
            raise ValueError("The EN/VI menu is not linked into the executable.")
