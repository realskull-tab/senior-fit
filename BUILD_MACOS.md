# Build Senior Fit Daily for Big Sur + Intel + Apple Silicon

This build targets **macOS 11 Big Sur and newer**, with a Universal 2 executable
containing both `arm64` (Apple Silicon) and `x86_64` (Intel) slices.

## Why these versions are pinned

`PySide6==6.6.3` provides macOS 11.0+ Universal 2 wheels. Newer Qt/PySide6
releases have raised their minimum supported macOS version, so leaving
`PySide6>=6.6` unpinned can silently install a release that will not run on Big Sur.

PySide6 6.6.3 supports Python 3.8 through 3.12. Use **Python 3.12 Universal2**
on the M5 build Mac. Do not use an ARM-only Homebrew Python interpreter for
this Universal 2 build.

## 1. Install Universal2 Python 3.12

Install the macOS 64-bit universal2 Python 3.12 installer from:
https://www.python.org/downloads/macos/

In Terminal, from this project folder, check the interpreter:

```bash
PYTHON_BIN="$(python3.12 -c 'import os, sys; print(os.path.realpath(sys.executable))')"
lipo -archs "$PYTHON_BIN"
```

The output must include both `x86_64` and `arm64`. If it only prints one,
install/select the Universal2 Python 3.12 build before continuing.

## 2. Create a fresh environment and install pinned dependencies

```bash
rm -rf .venv build dist
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

Confirm the installed versions:

```bash
python -c "import PySide6; print('PySide6', PySide6.__version__)"
python -c "import PyInstaller; print('PyInstaller', PyInstaller.__version__)"
```

PySide6 should report `6.6.3`.

## 3. Build the Universal 2 app

```bash
python -m PyInstaller --clean --noconfirm senior_fit.spec
```

The app will be created at:

```text
dist/Senior Fit Daily.app
```

## 4. Verify both architectures

```bash
lipo -archs "dist/Senior Fit Daily.app/Contents/MacOS/Senior Fit Daily"
```

The output must include both `x86_64` and `arm64`.

## 5. Test the app and capture startup errors

First try:

```bash
open "dist/Senior Fit Daily.app"
```

If it still closes immediately, run the executable directly so the error appears
in Terminal:

```bash
"./dist/Senior Fit Daily.app/Contents/MacOS/Senior Fit Daily"
```

Copy the complete Terminal output when asking for help. This is much more useful
than the macOS crash dialog alone.

## 6. Publish a GitHub Release for the auto-updater

Senior Fit Daily automatically checks `realskull-tab/senior-fit` GitHub Releases
on every launch when running as a packaged `.app` bundle. If a newer version is
available, it downloads the `.zip` in the background, replaces the `.app` bundle
safely, and relaunches (or installs on quit if a workout is already active).

1. Bump `APP_VERSION` in `assets/version.py` (shared by both `main.py` and
   `senior_fit.spec`) and commit your changes.
2. Make sure `realskull-tab/senior-fit` is **public** on GitHub so the app can
   fetch `/releases/latest` without a token.
3. Run the release script from your build Mac:

```bash
./scripts/release_macos.sh
```

Use `./scripts/release_macos.sh --dry-run` to build, verify `lipo -archs`, and
create `dist/Senior-Fit-Daily-v<VERSION>-macOS-universal2.zip` without
publishing yet.

## Important notes

- This is a compatibility-targeted build configuration, not a guarantee that
  every Big Sur Mac will run it. Test on a real Intel Mac running Big Sur.
- Universal 2 solves the CPU architecture difference; the pinned Qt runtime
  addresses the Big Sur minimum-version issue.
- The app still needs proper Developer ID signing and notarization for smooth
  Gatekeeper distribution. Removing quarantine is not code signing.
- All six WAV effects, the PNG window logo, and the ICNS app icon are bundled.
- Auto-updater diagnostics are written to `~/.local/share/senior_fit/updater.log`.

