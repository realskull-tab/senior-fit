# PyInstaller spec file for the macOS build of Senior Fit Daily.
# Build this on the Mac that will produce the application bundle.

import sys
from pathlib import Path

PROJECT_DIR = Path(SPECPATH).resolve()
if str(PROJECT_DIR) not in sys.path:
    sys.path.insert(0, str(PROJECT_DIR))

from assets.version import APP_NAME, APP_VERSION

ASSETS_DIR = PROJECT_DIR / "assets"
ICON_FILE = ASSETS_DIR / "senior_fit.icns"

if not ASSETS_DIR.is_dir():
    raise FileNotFoundError(f"Required assets folder not found: {ASSETS_DIR}")
if not ICON_FILE.is_file():
    raise FileNotFoundError(f"Required macOS app icon not found: {ICON_FILE}")

# Bundle media files under "assets" in the app bundle so main.py and
# assets/sounds.py can locate them in frozen mode without copying __pycache__
# or duplicate .py source files alongside the compiled PYZ archive.
datas = [
    (str(path), "assets")
    for path in sorted(ASSETS_DIR.iterdir())
    if path.is_file() and path.suffix.lower() in {".wav", ".png", ".icns"}
]

a = Analysis(
    [str(PROJECT_DIR / "main.py")],
    pathex=[str(PROJECT_DIR)],
    binaries=[],
    datas=datas,
    hiddenimports=[
        "PySide6.QtMultimedia",
    ],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    noarchive=False,
    optimize=0,
)

pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name=APP_NAME,
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    # Build a fat binary containing both Apple Silicon and Intel slices.
    # Requires Python 3.12 Universal2 and the pinned PySide6 6.6.3 Universal2 wheels.
    # PySide6 6.6.3 is selected to retain macOS 11 Big Sur compatibility.
    target_arch="universal2",
    codesign_identity=None,
    entitlements_file=None,
)

coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=False,
    upx_exclude=[],
    name=APP_NAME,
)

app = BUNDLE(
    coll,
    name=f"{APP_NAME}.app",
    icon=str(ICON_FILE),
    bundle_identifier="com.seniorfit.daily",
    version=APP_VERSION,
    info_plist={
        "CFBundleDisplayName": APP_NAME,
        "CFBundleName": APP_NAME,
        "NSPrincipalClass": "NSApplication",
        "NSHighResolutionCapable": True,
    },
)
