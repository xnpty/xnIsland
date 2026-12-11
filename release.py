#!/usr/bin/env python3
"""Package a signed xnIsland update and its GitHub release manifest."""

import argparse
import hashlib
import json
from pathlib import Path
import plistlib
import subprocess

from customize_app import verify
from make_dmg import create as create_dmg
from sidebar_patch import verify as verify_sidebar
from runtime_bundle import verify as verify_runtime

ROOT = Path(__file__).resolve().parent


def run(*args, **kwargs):
    return subprocess.run([str(arg) for arg in args], check=True, **kwargs)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--app", type=Path, default=Path.home() / "Applications/xnIsland.app")
    parser.add_argument("--publish", action="store_true", help="Publish the prepared assets using GitHub CLI.")
    args = parser.parse_args()
    config = json.loads((ROOT / "update_config.json").read_text())
    info = plistlib.loads((args.app / "Contents/Info.plist").read_bytes())
    if (info["CFBundleName"], info["CFBundleShortVersionString"], int(info["CFBundleVersion"])) != (
            "xnIsland", config["version"], config["build"]):
        raise ValueError("Rebuild xnIsland before packaging the release.")
    verify(args.app / "Contents/MacOS" / info["CFBundleExecutable"])
    verify_sidebar(args.app / "Contents/MacOS" / info["CFBundleExecutable"])
    verify_runtime(args.app / "Contents/MacOS" / info["CFBundleExecutable"])
    run("/usr/bin/codesign", "--verify", "--deep", "--strict", args.app)
    output = ROOT / "dist"
    output.mkdir(exist_ok=True)
    archive = output / "xnIsland.zip"
    disk_image = output / "xnIsland.dmg"
    temporary = output / "xnIsland.tmp.zip"
    temporary.unlink(missing_ok=True)
    run("/usr/bin/ditto", "-c", "-k", "--sequesterRsrc", "--keepParent", args.app, temporary)
    temporary.replace(archive)
    create_dmg(args.app, disk_image)
    signature = subprocess.check_output([
        "/usr/bin/swift", str(ROOT / "sign_update.swift"), "sign",
        str(ROOT / ".keys/update.ed25519"), str(archive)
    ], text=True).strip()
    tag = f"v{config['version']}"
    changelog = {
        "new": ["Icon xnIsland mới cho ứng dụng và thanh menu.", "Bộ cài DMG kéo thả vào Applications.", "Giao diện tiếng Việt và menu chuyển EN / VI.", "License anhtai không giới hạn thời gian.",
                "Cập nhật qua GitHub với chữ ký Ed25519."],
        "fixed": ["Xóa mục Portal khỏi sidebar cài đặt và đổi tên nhóm thành xnIsland.",
                  "Sửa icon ứng dụng bị bộ icon cũ ghi đè.",
                  "Icon thanh menu đơn sắc theo giao diện macOS.",
                  "Chỉ chạy một phiên ứng dụng, tránh tạo thêm bản chạy khi đổi ngôn ngữ."]
    }
    manifest = {
        "version": config["version"], "build": config["build"], "minimum_os": config["minimumOS"],
        "url": f"https://github.com/{config['repository']}/releases/download/{tag}/xnIsland.zip",
        "changelog": changelog, "signature": signature,
    }
    (output / "app.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n")
    (output / "SHA256SUMS").write_text("".join(
        f"{hashlib.sha256(asset.read_bytes()).hexdigest()}  {asset.name}\n"
        for asset in [archive, disk_image]
    ))
    notes = "xnIsland " + config["version"] + "\n\n" + "\n".join(
        f"- {item}" for items in changelog.values() for item in items
    ) + "\n\nYêu cầu macOS 26 trở lên. Hỗ trợ Intel và Apple silicon.\n"
    (output / "release-notes.md").write_text(notes)
    print(f"Prepared {archive} and app.json for {config['repository']}.")
    if args.publish:
        run("gh", "release", "create", tag, disk_image, archive, output / "app.json", output / "SHA256SUMS",
            "--repo", config["repository"], "--title", f"xnIsland {config['version']}",
            "--notes-file", output / "release-notes.md", "--latest")


if __name__ == "__main__":
    main()
