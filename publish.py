#!/usr/bin/env python3
"""Publish the committed xnIsland project and prepared release to its owner's GitHub."""

import hashlib
import json
from pathlib import Path
import shutil
import shlex
import subprocess
import sys

ROOT = Path(__file__).resolve().parent


def run(*args, capture=False, check=True):
    return subprocess.run([str(arg) for arg in args], cwd=ROOT, text=True, check=check,
                          stdout=subprocess.PIPE if capture else None,
                          stderr=subprocess.PIPE if capture else None)


def main():
    config = json.loads((ROOT / "update_config.json").read_text())
    repository = config["repository"]
    owner, _ = repository.split("/", 1)
    gh = shutil.which("gh") or str(Path.home() / ".local/bin/gh")
    tag = f"v{config['version']}"
    if run("git", "status", "--porcelain", capture=True).stdout:
        raise ValueError("Commit the project changes before publishing.")
    commit = run("git", "rev-parse", "HEAD", capture=True).stdout.strip()
    tagged_commit = run("git", "rev-parse", f"{tag}^{{commit}}", capture=True).stdout.strip()
    if tagged_commit != commit:
        raise ValueError(f"The local {tag} tag must point to the current release commit.")
    manifest = json.loads((ROOT / "dist/app.json").read_text())
    expected_url = f"https://github.com/{repository}/releases/download/{tag}/xnIsland.zip"
    if (manifest["url"] != expected_url or manifest["build"] != config["build"]
            or manifest["version"] != config["version"]):
        raise ValueError("Prepare the current release with release.py before publishing.")
    assets = [ROOT / "dist" / name for name in ["xnIsland.dmg", "xnIsland.zip", "app.json", "SHA256SUMS"]]
    if any(not asset.is_file() for asset in assets):
        raise ValueError("The prepared release is incomplete.")
    for line in (ROOT / "dist/SHA256SUMS").read_text().splitlines():
        digest, name = line.split(maxsplit=1)
        if hashlib.sha256((ROOT / "dist" / name).read_bytes()).hexdigest() != digest:
            raise ValueError(f"Release checksum mismatch: {name}")
    account = run(gh, "api", "user", "--jq", ".login", capture=True)
    if account.stdout.strip().casefold() != owner.casefold():
        raise ValueError(f"Sign in to the {owner} account before publishing this repository.")
    remote = run("git", "remote", "get-url", "origin", capture=True).stdout.strip().removesuffix(".git")
    if remote not in {f"https://github.com/{repository}", f"git@github.com:{repository}"}:
        raise ValueError("The Git origin does not match update_config.json.")
    repo = run(gh, "api", f"repos/{repository}", capture=True, check=False)
    if repo.returncode:
        if "404" not in repo.stderr:
            raise RuntimeError(repo.stderr.strip())
        run(gh, "repo", "create", repository, "--public", "--description", "The Dynamic Island, on your Mac.")
    elif json.loads(repo.stdout)["private"]:
        raise ValueError("This repository is private. The application's unauthenticated update feed requires a public repository.")
    git_auth = ["git", "-c", "credential.helper=", "-c", f"credential.helper=!{shlex.quote(gh)} auth git-credential"]
    run(*git_auth, "push", "--atomic", "--set-upstream", "origin", "HEAD:main", tag)
    run(gh, "release", "create", tag, *assets, "--repo", repository,
        "--verify-tag", "--target", commit, "--title", f"xnIsland {config['version']}",
        "--notes-file", ROOT / "dist/release-notes.md", "--latest")
    print(f"Published https://github.com/{repository}")
    print(f"Release: https://github.com/{repository}/releases/tag/{tag}")


if __name__ == "__main__":
    try:
        main()
    except (ValueError, RuntimeError, subprocess.CalledProcessError) as error:
        print(f"Publication stopped: {error}", file=sys.stderr)
        if isinstance(error, subprocess.CalledProcessError) and error.stderr:
            print(error.stderr.strip(), file=sys.stderr)
        raise SystemExit(1)
