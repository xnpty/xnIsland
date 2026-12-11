"""Preserve build inputs and backups without leaving discoverable .app copies."""

from pathlib import Path
import shutil
import subprocess
import zipfile


def archive_bundle(bundle, destination):
    bundle, destination = Path(bundle), Path(destination)
    destination.parent.mkdir(parents=True, exist_ok=True)
    temporary = destination.with_suffix(destination.suffix + ".tmp")
    subprocess.run(["/usr/bin/ditto", "-c", "-k", "--sequesterRsrc", "--keepParent", str(bundle), str(temporary)], check=True)
    with zipfile.ZipFile(temporary) as archive:
        if archive.testzip() is not None or not any(name.endswith("Contents/Info.plist") for name in archive.namelist()):
            raise ValueError("The application backup could not be verified.")
    temporary.replace(destination)
    shutil.rmtree(bundle)
