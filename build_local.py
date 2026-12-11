#!/usr/bin/env python3
"""Build and install xnIsland into the current user's Applications folder."""

import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import plistlib
import shutil
import subprocess
import tempfile

from patch_app import DEFAULT_LICENSE, ORIGINAL_SHA256, apply, verify
import customize_app
import runtime_bundle
import sidebar_patch
import interface_patch
from bundle_archive import archive_bundle


ROOT = Path(__file__).resolve().parent
APP_NAME = "xnIsland"
APP_ID = "com.xnisland.app"
UPDATE_CONFIG = json.loads((ROOT / "update_config.json").read_text())
LOCAL_ENTITLEMENTS = {
    "com.apple.security.app-sandbox": False,
    "com.apple.security.automation.apple-events": True,
    "com.apple.security.device.camera": True,
    "com.apple.security.network.client": True,
    "com.apple.security.personal-information.location": True,
    "com.apple.security.temporary-exception.apple-events": [
        "com.spotify.client", "com.apple.Music"
    ],
}


def command(*arguments):
    subprocess.run([str(value) for value in arguments], check=True)


def resource_hashes(bundle):
    """Compare the original player and animation resources byte for byte."""
    hashes = {}
    for path in (bundle / "Contents/Resources").rglob("*"):
        if path.is_file() and not path.is_symlink():
            relative = path.relative_to(bundle).as_posix()
            if "/_CodeSignature/" in relative or ".framework/" in relative:
                continue
            hashes[relative] = hashlib.sha256(path.read_bytes()).hexdigest()
    return hashes


def read_strings(path):
    data = subprocess.check_output(["/usr/bin/plutil", "-convert", "xml1", "-o", "-", str(path)])
    return plistlib.loads(data)


def localize(bundle):
    resources = bundle / "Contents/Resources"
    info_path = bundle / "Contents/Info.plist"
    with info_path.open("rb") as file:
        info = plistlib.load(file)
    english_info = {
        key: value.replace("Canopy", APP_NAME)
        for key, value in info.items()
        if isinstance(value, str) and (key.endswith("UsageDescription") or key == "NSHumanReadableCopyright")
    }
    existing_english = resources / "en.lproj/InfoPlist.strings"
    if existing_english.exists():
        english_info.update({key: value.replace("Canopy", APP_NAME)
                             for key, value in read_strings(existing_english).items()})
    english_info.update(CFBundleDisplayName=APP_NAME, CFBundleName=APP_NAME)
    english_info["NSLocalNetworkUsageDescription"] = "xnIsland uses the local network to discover HomePod music playback."
    for path in resources.glob("*.lproj/InfoPlist.strings"):
        values = read_strings(path)
        for key, value in values.items():
            values[key] = value.replace("Canopy", APP_NAME).replace("getcanopy.pro", f"github.com/{UPDATE_CONFIG['repository']}")
        values["NSLocalNetworkUsageDescription"] = english_info["NSLocalNetworkUsageDescription"]
        path.write_bytes(plistlib.dumps(values, fmt=plistlib.FMT_BINARY))
    (resources / "en.lproj/InfoPlist.strings").write_bytes(
        plistlib.dumps(english_info, fmt=plistlib.FMT_BINARY)
    )
    for path in resources.glob("*.lproj/Localizable.strings"):
        values = read_strings(path)
        for key in read_strings(ROOT / "vi.lproj/Localizable.strings"):
            if "canopy" in key.lower():
                values.setdefault(key, key.replace("Canopy", APP_NAME))
        for key, value in values.items():
            values[key] = value.replace("Canopy", APP_NAME).replace("getcanopy.pro", f"github.com/{UPDATE_CONFIG['repository']}")
        if path.parent.name == "en.lproj":
            for key in read_strings(resources / "fr.lproj/Localizable.strings"):
                values.setdefault(key, key.replace("Canopy", APP_NAME))
        path.write_bytes(plistlib.dumps(values, fmt=plistlib.FMT_BINARY))

    vietnamese = resources / "vi.lproj"
    vietnamese.mkdir(exist_ok=True)
    for source in (ROOT / "vi.lproj").glob("*.strings"):
        values = read_strings(source)
        (vietnamese / source.name).write_bytes(plistlib.dumps(values, fmt=plistlib.FMT_BINARY))
    required_keys = set(read_strings(resources / "fr.lproj/Localizable.strings"))
    translated_keys = set(read_strings(vietnamese / "Localizable.strings"))
    if required_keys - translated_keys:
        raise ValueError("Vietnamese localization is missing existing interface strings.")
    info.update(CFBundleDisplayName=APP_NAME, CFBundleName=APP_NAME, CFBundleIdentifier=APP_ID)
    info.pop("CFBundleIconName", None)
    info.pop("CFBundleIcons", None)
    info["CFBundleIconFile"] = "xnIslandIcon.icns"
    info["LSMultipleInstancesProhibited"] = True
    info.pop("CFBundleURLTypes", None)
    info["NSBonjourServices"] = [value for value in info.get("NSBonjourServices", []) if "canopy" not in value.lower()]
    info["CFBundleShortVersionString"] = UPDATE_CONFIG["version"]
    info["CFBundleVersion"] = str(UPDATE_CONFIG["build"])
    info["XNUpdateRepository"] = UPDATE_CONFIG["repository"]
    original_executable = info["CFBundleExecutable"]
    (bundle / "Contents/MacOS" / original_executable).rename(bundle / "Contents/MacOS" / APP_NAME)
    info["CFBundleExecutable"] = APP_NAME
    info["CFBundleLocalizations"] = sorted(path.stem for path in resources.glob("*.lproj"))
    for key, value in read_strings(vietnamese / "InfoPlist.strings").items():
        if key.endswith("UsageDescription") or key == "NSHumanReadableCopyright":
            info[key] = value
    info_path.write_bytes(plistlib.dumps(info))
    command("/usr/bin/swift", ROOT / "make_icon.swift", ROOT / "Assets/AppIcon.png", resources / "xnIslandIcon.icns")
    (resources / "AppIcon.icns").unlink(missing_ok=True)
    shutil.copyfile(ROOT / "Assets/MenuBarIcon.png", resources / "MenuBarIcon.png")
    command("/usr/bin/swift", ROOT / "make_header_icon.swift", ROOT / "Assets/AppIcon.png", resources / "XNBrand.png")


def verify_media_resources(source, bundle):
    original = resource_hashes(source)
    current = resource_hashes(bundle)
    for relative, digest in original.items():
        if relative.endswith(".strings") or relative in {"Contents/Resources/AppIcon.icns", "Contents/Resources/xnIslandIcon.icns", "Contents/Resources/MenuBarIcon.png"}:
            continue
        if current.get(relative) != digest:
            raise ValueError(f"Unexpected change to the media resource {relative}.")


def build(source, destination):
    source = source.resolve()
    original_binary = source / "Contents/MacOS/Canopy"
    if hashlib.sha256(original_binary.read_bytes()).hexdigest() != ORIGINAL_SHA256:
        raise ValueError("The input must be the original Canopy 1.3.1 build 11.")
    destination.parent.mkdir(parents=True, exist_ok=True)
    if destination.is_symlink():
        raise ValueError("The destination must be an application folder.")
    if destination.exists():
        with (destination / "Contents/Info.plist").open("rb") as file:
            previous_info = plistlib.load(file)
        if previous_info.get("CFBundleIdentifier") not in {APP_ID, "com.CanopyV2.canopy"}:
            raise ValueError("The destination belongs to another application.")

    workspace = ROOT / "build"
    workspace.mkdir(exist_ok=True)
    staging = ROOT / ".work"
    staging.mkdir(exist_ok=True)
    command("/usr/bin/swift", ROOT / "sign_update.swift", "keygen",
            ROOT / ".keys/update.ed25519", ROOT / "Assets/UpdatePublicKey.txt")
    with tempfile.TemporaryDirectory(prefix="xnisland-stage-", dir=staging) as temporary:
        stage = Path(temporary)
        bundle = stage / f"{APP_NAME}.app"
        shutil.copytree(source, bundle, symlinks=True)
        binary = bundle / "Contents/MacOS/Canopy"
        report = stage / "changes.json"
        apply(binary, report)
        customize_app.apply(binary, report)
        sidebar_patch.apply(binary, report)
        interface_patch.apply(binary, report)
        localize(bundle)
        binary = bundle / "Contents/MacOS" / APP_NAME
        runtime_bundle.install(bundle, binary)

        # WeatherKit and the application/team identifiers require the owner's
        # signing identity and provisioning profile. An ad-hoc local build uses
        # the unrestricted permissions for music, camera and location instead.
        (bundle / "Contents/embedded.provisionprofile").unlink(missing_ok=True)
        entitlements = stage / "Local.entitlements"
        entitlements.write_bytes(plistlib.dumps(LOCAL_ENTITLEMENTS))

        nested = list(bundle.rglob("*.framework")) + list(bundle.rglob("*.xpc"))
        for component in sorted(nested, key=lambda path: len(path.parts), reverse=True):
            if not component.is_symlink():
                command("/usr/bin/codesign", "--force", "--sign", "-", component)
        command("/usr/bin/codesign", "--force", "--sign", "-",
                "--entitlements", entitlements, bundle)
        command("/usr/bin/codesign", "--verify", "--deep", "--strict", bundle)
        command("/usr/bin/xcrun", "dyld_info", "-validate_only", binary)
        verify(binary)
        customize_app.verify(binary)
        runtime_bundle.verify(binary)
        sidebar_patch.verify(binary)
        interface_patch.verify(binary)
        verify_media_resources(source, bundle)

        # This executable was built locally, so its downloaded source's
        # quarantine flag is not applied to the new signed application.
        attributes = subprocess.check_output(["/usr/bin/xattr", "-r", str(bundle)], text=True)
        if "com.apple.quarantine" in attributes:
            subprocess.run(["/usr/bin/xattr", "-r", "-d", "com.apple.quarantine", str(bundle)],
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            remaining = subprocess.check_output(["/usr/bin/xattr", "-r", str(bundle)], text=True)
            if "com.apple.quarantine" in remaining:
                raise ValueError("The local build's quarantine attribute could not be cleared.")

        previous = None
        if destination.exists():
            stamp = datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S-%f")
            rollback = staging / "rollback"
            rollback.mkdir(exist_ok=True)
            previous = rollback / f"xnIsland-previous-{stamp}.app"
            destination.rename(previous)
        try:
            shutil.move(str(bundle), str(destination))
        except OSError:
            if previous:
                previous.rename(destination)
            raise
        details = json.loads(report.read_text())
        details["installed_at"] = str(destination)
        details["app_name"] = APP_NAME
        details["default_license"] = DEFAULT_LICENSE
        details["language"] = "vi"
        details["language_options"] = ["en", "vi"]
        details["signing"] = "Local ad-hoc signature"
        details["source_resource_count"] = len(resource_hashes(source))
        details["weatherkit"] = "Requires the owner's signing identity"
        details["installed_binary_sha256"] = hashlib.sha256(
            (destination / "Contents/MacOS" / APP_NAME).read_bytes()
        ).hexdigest()
        (workspace / "changes.json").write_text(json.dumps(details, indent=2) + "\n")
        if previous:
            archive_bundle(previous, workspace / "backups" / f"{previous.stem}.zip")
        destination.touch()
    print(f"Installed {destination}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    candidates = [Path("/Applications/Canopy.app"), ROOT / "build/Input.app.zip", ROOT / "build/Input.app"]
    default_source = next((path for path in candidates if path.exists()), candidates[0])
    parser.add_argument("--source", type=Path, default=default_source)
    parser.add_argument("--destination", type=Path, default=Path.home() / f"Applications/{APP_NAME}.app")
    args = parser.parse_args()
    if args.source.is_file() and args.source.suffix == ".zip":
        staging = ROOT / ".work"
        staging.mkdir(exist_ok=True)
        with tempfile.TemporaryDirectory(prefix="input-", dir=staging) as temporary:
            command("/usr/bin/ditto", "-x", "-k", args.source, temporary)
            applications = list(Path(temporary).glob("*.app"))
            if len(applications) != 1:
                raise ValueError("The input archive must contain one supported application.")
            build(applications[0], args.destination)
    else:
        build(args.source, args.destination)


if __name__ == "__main__":
    main()
