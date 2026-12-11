#!/usr/bin/env python3
"""Create a read-only drag-and-drop installer for xnIsland."""

from pathlib import Path
import shutil
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parent


def create(app, output):
    output = output.resolve()
    output.parent.mkdir(parents=True, exist_ok=True)
    workspace = ROOT / "build"
    workspace.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="dmg-", dir=workspace) as temporary:
        temporary = Path(temporary)
        stage = temporary / "volume"
        stage.mkdir()
        shutil.copytree(app, stage / "xnIsland.app", symlinks=True)
        (stage / "Applications").symlink_to("/Applications")
        image = temporary / "xnIsland.dmg"
        filesystem = temporary / "filesystem.dmg"
        # DiscRecording builds HFS+ directly, without attaching a writable
        # temporary volume. Conversion produces the usual compressed UDIF DMG.
        subprocess.run([
            "/usr/bin/hdiutil", "makehybrid", "-hfs", "-hfs-volume-name", "xnIsland",
            "-hfs-openfolder", str(stage), "-o", str(filesystem), str(stage), "-ov"
        ], check=True)
        subprocess.run([
            "/usr/bin/hdiutil", "convert", str(filesystem), "-format", "UDZO", "-o", str(image), "-ov"
        ], check=True)
        subprocess.run(["/usr/bin/hdiutil", "verify", str(image)], check=True)
        image.replace(output)
    print(f"Prepared {output}")


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--app", type=Path, default=Path.home() / "Applications/xnIsland.app")
    parser.add_argument("--output", type=Path, default=ROOT / "dist/xnIsland.dmg")
    arguments = parser.parse_args()
    create(arguments.app, arguments.output)
