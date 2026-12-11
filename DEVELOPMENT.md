# Building xnIsland

[English](DEVELOPMENT.md) · [Tiếng Việt](DEVELOPMENT.vi.md)

## Build and release

The packaging tools require the supported input application bundle. Set the repository, version and build number in `update_config.json`, then run:

```sh
python3 build_local.py --source /path/to/input.app
python3 release.py
```

`dist/` contains `xnIsland.dmg`, `xnIsland.zip`, `app.json`, `SHA256SUMS` and release notes. The DMG is the installer; the built-in updater uses the ZIP.

To upload the prepared release to an existing repository, after authenticating GitHub CLI:

```sh
python3 release.py --publish
```

For the first publication, commit the project, create the version tag, then run `python3 publish.py`. This creates the public repository if needed, pushes the source and tag, and uploads the prepared release. The public repository lets the app download updates without signing in.

The update signing key is stored locally at `.keys/update.ed25519` and excluded from Git. Keep a private backup for future releases. The public key is embedded into each build.

This build uses a local ad-hoc signature. WeatherKit requires the developer's signing identity and provisioning profile. Graphical behavior has not been verified in the tool environment.

The icon is supplied by the developer and stored in [Assets/AppIcon.png](Assets/AppIcon.png).
