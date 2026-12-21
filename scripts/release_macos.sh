#!/usr/bin/env bash
# Build, verify, zip, and publish a Universal 2 macOS GitHub Release for Senior Fit Daily.
#
# Usage:
#   ./scripts/release_macos.sh            # build, verify, zip, and publish via gh
#   ./scripts/release_macos.sh --dry-run  # build, verify, and zip without publishing

set -euo pipefail

DRY_RUN=false
if [[ "${1:-}" == "--dry-run" ]]; then
    DRY_RUN=true
elif [[ -n "${1:-}" ]]; then
    echo "Usage: $0 [--dry-run]" >&2
    exit 1
fi

if [[ "$(uname -s)" != "Darwin" ]]; then
    echo "Error: This script must be run on macOS." >&2
    exit 1
fi

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_DIR="$(cd "$SCRIPT_DIR/.." && pwd)"
cd "$REPO_DIR"

if [[ -x ".venv/bin/python" ]]; then
    PYTHON_BIN=".venv/bin/python"
elif command -v python3.12 >/dev/null 2>&1; then
    PYTHON_BIN="$(command -v python3.12)"
else
    echo "Error: Universal2 Python 3.12 (or .venv/bin/python) not found." >&2
    exit 1
fi

REAL_PYTHON="$("$PYTHON_BIN" -c 'import os, sys; print(os.path.realpath(sys.executable))')"
PY_ARCHS="$(lipo -archs "$REAL_PYTHON")"
if [[ "$PY_ARCHS" != *"x86_64"* || "$PY_ARCHS" != *"arm64"* ]]; then
    echo "Error: Python interpreter is not Universal2 ($PY_ARCHS): $REAL_PYTHON" >&2
    exit 1
fi

PYSIDE_VER="$("$PYTHON_BIN" -c 'import PySide6; print(PySide6.__version__)')"
if [[ "$PYSIDE_VER" != "6.6.3" ]]; then
    echo "Error: Expected PySide6 6.6.3 for Big Sur compatibility, found $PYSIDE_VER" >&2
    exit 1
fi

APP_NAME="$("$PYTHON_BIN" -c 'from assets.version import APP_NAME; print(APP_NAME)')"
APP_VERSION="$("$PYTHON_BIN" -c 'from assets.version import APP_VERSION; print(APP_VERSION)')"
GITHUB_REPO="$("$PYTHON_BIN" -c 'from assets.version import GITHUB_REPO; print(GITHUB_REPO)')"
TAG="v${APP_VERSION}"
APP_BUNDLE="dist/${APP_NAME}.app"
ZIP_NAME="Senior-Fit-Daily-${TAG}-macOS-universal2.zip"
ZIP_PATH="dist/${ZIP_NAME}"

echo "==> Building ${APP_NAME} ${TAG} (Universal 2)..."
"$PYTHON_BIN" -m PyInstaller --clean --noconfirm senior_fit.spec

APP_EXE="${APP_BUNDLE}/Contents/MacOS/${APP_NAME}"
if [[ ! -x "$APP_EXE" ]]; then
    echo "Error: Expected executable not found: $APP_EXE" >&2
    exit 1
fi

APP_ARCHS="$(lipo -archs "$APP_EXE")"
echo "==> Built architectures: $APP_ARCHS"
if [[ "$APP_ARCHS" != *"x86_64"* || "$APP_ARCHS" != *"arm64"* ]]; then
    echo "Error: App binary is not Universal2 ($APP_ARCHS)" >&2
    exit 1
fi

echo "==> Packaging ${ZIP_PATH}..."
rm -f "$ZIP_PATH"
ditto -c -k --sequesterRsrc --keepParent "$APP_BUNDLE" "$ZIP_PATH"

if [[ "$DRY_RUN" == "true" ]]; then
    echo "==> Dry run complete. Archive ready at: ${ZIP_PATH}"
    exit 0
fi

if ! command -v gh >/dev/null 2>&1; then
    echo "Error: GitHub CLI (gh) is required to publish releases." >&2
    exit 1
fi

echo "==> Publishing GitHub Release ${TAG} to ${GITHUB_REPO}..."
gh release create "$TAG" "$ZIP_PATH" \
    --repo "$GITHUB_REPO" \
    --title "${APP_NAME} ${TAG}" \
    --generate-notes

echo "==> Published ${TAG} successfully."
