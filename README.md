# xnIsland

**The Dynamic Island, on your Mac.**

English · [Tiếng Việt](README.vi.md)

<img src="Assets/AppIcon.png" alt="xnIsland icon" width="160">

Music controls, live audio waveforms, battery information, weather and activities around your Mac's notch.

- English and Vietnamese, with an **EN / VI** menu that remembers your choice.
- Your chosen application icon and a monochrome menu bar symbol that follows macOS appearance.
- Only one instance runs at a time; Portal is removed from the settings sidebar.
- Default license: **`anhtai`**, with no expiration.
- Updates from GitHub Releases, verified with an Ed25519 signature.
- macOS 26 or later, on Intel and Apple silicon.

## Install

1. [Download xnIsland.dmg](https://github.com/xnpty/xnIsland/releases/latest/download/xnIsland.dmg).
2. Open the DMG and drag **xnIsland.app** into **Applications**.
3. Launch xnIsland and grant the permissions needed by the features you use.

To change languages, right-click xnIsland's menu bar icon and select **EN / VI**. The app restarts to apply your choice.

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
