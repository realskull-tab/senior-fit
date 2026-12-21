"""Automatic GitHub Releases updater for Senior Fit Daily (macOS .app)."""

from __future__ import annotations

import hashlib
import json
import os
import re
import shlex
import shutil
import ssl
import subprocess
import sys
import tempfile
import urllib.error
import urllib.request
import zipfile
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Any

from assets.version import APP_NAME, APP_VERSION, GITHUB_REPO

_LOG_MAX_BYTES = 256 * 1024
_CHUNK_SIZE = 64 * 1024
_VERSION_PART_RE = re.compile(r"\d+")


@dataclass(frozen=True)
class ReleaseInfo:
    version: str
    tag_name: str
    asset_name: str
    download_url: str
    digest: str | None = None
    release_notes: str = ""


@dataclass(frozen=True)
class StagedUpdate:
    version: str
    tag_name: str
    staged_app_path: Path
    target_app_path: Path


def _data_dir() -> Path:
    path = Path.home() / ".local" / "share" / "senior_fit"
    path.mkdir(parents=True, exist_ok=True)
    return path


def updates_dir() -> Path:
    path = _data_dir() / "updates"
    path.mkdir(parents=True, exist_ok=True)
    return path


def updater_log_path() -> Path:
    return _data_dir() / "updater.log"


def updater_state_path() -> Path:
    return updates_dir() / "state.json"


def log_updater(message: str) -> None:
    """Append a timestamped diagnostic line to updater.log without raising."""
    try:
        log_path = updater_log_path()
        if log_path.exists() and log_path.stat().st_size > _LOG_MAX_BYTES:
            # Keep the tail so the log stays bounded over years of use.
            tail = log_path.read_text(encoding="utf-8", errors="replace")[-64 * 1024 :]
            log_path.write_text(tail, encoding="utf-8")
        stamp = datetime.now().isoformat(timespec="seconds")
        with log_path.open("a", encoding="utf-8") as fh:
            fh.write(f"[{stamp}] {message}\n")
    except OSError:
        pass


def parse_version(raw: str) -> tuple[int, ...]:
    """Parse a version or tag string like 'v1.2.3' into a numeric tuple."""
    cleaned = raw.strip()
    if cleaned.lower().startswith("v"):
        cleaned = cleaned[1:]
    # Strip pre-release or build metadata (e.g. -beta.1, +build)
    core = re.split(r"[-+]", cleaned, maxsplit=1)[0]
    parts = [int(part) for part in _VERSION_PART_RE.findall(core)]
    return tuple(parts)


def is_newer_version(candidate: str, current: str) -> bool:
    """Return True if candidate represents a strictly newer version than current."""
    cand_parts = parse_version(candidate)
    curr_parts = parse_version(current)
    if not cand_parts or not curr_parts:
        return False
    width = max(len(cand_parts), len(curr_parts))
    cand_norm = cand_parts + (0,) * (width - len(cand_parts))
    curr_norm = curr_parts + (0,) * (width - len(curr_parts))
    return cand_norm > curr_norm


def current_app_bundle_path() -> Path | None:
    """Return the running .app bundle path on macOS when frozen, else None."""
    if sys.platform != "darwin" or not getattr(sys, "frozen", False):
        return None
    exe_path = Path(sys.executable).resolve()
    for parent in exe_path.parents:
        if parent.suffix == ".app":
            return parent
    return None


def can_replace_app_bundle(app_path: Path) -> bool:
    """Return True if the .app bundle and its parent directory are writable."""
    if not app_path.is_dir() or app_path.suffix != ".app":
        return False
    return os.access(app_path.parent, os.W_OK | os.X_OK) and os.access(app_path, os.W_OK)


def _load_state() -> dict[str, Any]:
    path = updater_state_path()
    if not path.is_file():
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except (OSError, json.JSONDecodeError):
        return {}


def _save_state(state: dict[str, Any]) -> None:
    path = updater_state_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(dir=path.parent, prefix=".state_", suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            fh.write(json.dumps(state, indent=2, sort_keys=True))
        os.replace(tmp_name, path)
    except Exception:
        try:
            os.unlink(tmp_name)
        except OSError:
            pass
        raise


def was_already_attempted(tag_name: str, current_version: str = APP_VERSION) -> bool:
    """Prevent infinite update loops if a release tag didn't advance APP_VERSION."""
    state = _load_state()
    return (
        state.get("last_attempted_tag") == tag_name
        and state.get("from_version") == current_version
    )


def record_update_attempt(tag_name: str, current_version: str = APP_VERSION) -> None:
    try:
        _save_state(
            {
                "last_attempted_tag": tag_name,
                "from_version": current_version,
                "attempted_at": datetime.now().isoformat(timespec="seconds"),
            }
        )
    except OSError as exc:
        log_updater(f"Could not save updater state: {exc}")


def select_macos_zip_asset(assets: list[dict[str, Any]]) -> dict[str, Any] | None:
    """Choose the best macOS .zip release asset from a GitHub release payload."""
    zip_assets: list[dict[str, Any]] = []
    for asset in assets:
        if not isinstance(asset, dict):
            continue
        name = str(asset.get("name", ""))
        url = str(asset.get("browser_download_url", ""))
        if name.lower().endswith(".zip") and url.startswith("https://"):
            zip_assets.append(asset)

    if not zip_assets:
        return None

    def _score(asset: dict[str, Any]) -> tuple[int, str]:
        lower = str(asset.get("name", "")).lower()
        score = 0
        if "macos" in lower or "darwin" in lower or "osx" in lower:
            score += 4
        if "universal" in lower:
            score += 2
        if "senior" in lower:
            score += 1
        return (-score, lower)

    zip_assets.sort(key=_score)
    return zip_assets[0]


def fetch_latest_release(
    repo: str = GITHUB_REPO,
    timeout: float = 10.0,
) -> ReleaseInfo | None:
    """Query GitHub's latest release API and return ReleaseInfo if a .zip exists."""
    url = f"https://api.github.com/repos/{repo}/releases/latest"
    req = urllib.request.Request(
        url,
        headers={
            "Accept": "application/vnd.github+json",
            "User-Agent": f"SeniorFitDaily/{APP_VERSION}",
        },
    )
    context = ssl.create_default_context()
    try:
        with urllib.request.urlopen(req, timeout=timeout, context=context) as resp:
            payload = json.loads(resp.read().decode("utf-8"))
    except (urllib.error.URLError, TimeoutError, json.JSONDecodeError, OSError) as exc:
        log_updater(f"Release check failed: {exc}")
        return None

    if not isinstance(payload, dict):
        return None
    if payload.get("draft") or payload.get("prerelease"):
        return None

    tag_name = str(payload.get("tag_name", "")).strip()
    if not tag_name or not parse_version(tag_name):
        return None

    assets = payload.get("assets")
    if not isinstance(assets, list):
        return None
    asset = select_macos_zip_asset(assets)
    if asset is None:
        log_updater(f"Release {tag_name} has no macOS .zip asset")
        return None

    digest = asset.get("digest")
    digest_str = str(digest).strip() if isinstance(digest, str) and digest.strip() else None

    return ReleaseInfo(
        version=tag_name.lstrip("vV"),
        tag_name=tag_name,
        asset_name=str(asset["name"]),
        download_url=str(asset["browser_download_url"]),
        digest=digest_str,
        release_notes=str(payload.get("body") or ""),
    )


def _validate_zip_archive(zip_path: Path) -> None:
    """Validate zip integrity, reject path traversal, and confirm an .app binary exists."""
    expected_suffix = f".app/Contents/MacOS/{APP_NAME}"
    found_executable = False
    with zipfile.ZipFile(zip_path, "r") as zf:
        bad_member = zf.testzip()
        if bad_member is not None:
            raise ValueError(f"Corrupted zip entry: {bad_member}")
        for info in zf.infolist():
            name = info.filename
            if name.startswith("/") or ".." in Path(name).parts:
                raise ValueError(f"Unsafe zip entry path: {name}")
            if name.endswith(expected_suffix):
                found_executable = True
    if not found_executable:
        raise ValueError(f"Zip does not contain a valid {APP_NAME}.app bundle")


def _extract_zip(zip_path: Path, dest_dir: Path) -> None:
    """Extract a validated zip archive, preserving macOS metadata when ditto is available."""
    ditto = shutil.which("ditto") if sys.platform == "darwin" else None
    if ditto:
        result = subprocess.run(
            [ditto, "-x", "-k", str(zip_path), str(dest_dir)],
            capture_output=True,
            text=True,
            check=False,
        )
        if result.returncode == 0:
            return
        log_updater(f"ditto extraction failed ({result.returncode}), falling back to zipfile")
    with zipfile.ZipFile(zip_path, "r") as zf:
        zf.extractall(dest_dir)


def _find_extracted_app(extract_dir: Path, expected_name: str) -> Path:
    """Locate the extracted .app bundle containing the Senior Fit Daily executable."""
    candidates: list[Path] = []
    for path in extract_dir.rglob("*.app"):
        if not path.is_dir():
            continue
        exe = path / "Contents" / "MacOS" / APP_NAME
        if exe.is_file():
            candidates.append(path)
    if not candidates:
        raise FileNotFoundError(f"No valid {APP_NAME}.app found after extraction")
    for candidate in candidates:
        if candidate.name == expected_name:
            return candidate
    return candidates[0]


def _cleanup_old_staging(root: Path, keep_name: str | None = None) -> None:
    for entry in root.iterdir():
        if entry.name == "state.json" or entry.name == keep_name:
            continue
        try:
            if entry.is_dir():
                shutil.rmtree(entry)
            else:
                entry.unlink()
        except OSError:
            pass


def download_and_stage_update(
    release: ReleaseInfo,
    target_app_path: Path,
    timeout: float = 60.0,
) -> StagedUpdate:
    """Download, verify, and extract a release zip into the user-writable updates dir."""
    root = updates_dir()
    stage_name = f"stage_{re.sub(r'[^A-Za-z0-9._-]', '_', release.tag_name)}"
    stage_dir = root / stage_name
    if stage_dir.exists():
        shutil.rmtree(stage_dir, ignore_errors=True)
    stage_dir.mkdir(parents=True, exist_ok=True)
    _cleanup_old_staging(root, keep_name=stage_name)

    zip_path = stage_dir / release.asset_name
    req = urllib.request.Request(
        release.download_url,
        headers={"User-Agent": f"SeniorFitDaily/{APP_VERSION}"},
    )
    context = ssl.create_default_context()
    hasher = hashlib.sha256()

    with urllib.request.urlopen(req, timeout=timeout, context=context) as resp:
        with zip_path.open("wb") as fh:
            while True:
                chunk = resp.read(_CHUNK_SIZE)
                if not chunk:
                    break
                fh.write(chunk)
                hasher.update(chunk)

    if release.digest and release.digest.lower().startswith("sha256:"):
        expected_hex = release.digest.split(":", 1)[1].strip().lower()
        actual_hex = hasher.hexdigest().lower()
        if actual_hex != expected_hex:
            raise ValueError(
                f"SHA-256 mismatch for {release.asset_name}: "
                f"expected {expected_hex}, got {actual_hex}"
            )

    _validate_zip_archive(zip_path)

    extract_dir = stage_dir / "extracted"
    extract_dir.mkdir(parents=True, exist_ok=True)
    _extract_zip(zip_path, extract_dir)

    staged_app = _find_extracted_app(extract_dir, target_app_path.name)
    exe_path = staged_app / "Contents" / "MacOS" / APP_NAME
    try:
        exe_path.chmod(exe_path.stat().st_mode | 0o755)
    except OSError:
        pass

    if sys.platform == "darwin" and shutil.which("xattr"):
        subprocess.run(
            ["xattr", "-dr", "com.apple.quarantine", str(staged_app)],
            capture_output=True,
            check=False,
        )

    try:
        zip_path.unlink()
    except OSError:
        pass

    log_updater(f"Staged update {release.tag_name} at {staged_app}")
    return StagedUpdate(
        version=release.version,
        tag_name=release.tag_name,
        staged_app_path=staged_app,
        target_app_path=target_app_path,
    )


def build_install_script(
    staged: StagedUpdate,
    pid: int,
    relaunch: bool = True,
) -> str:
    """Build a detached bash script that swaps the .app bundle safely with rollback."""
    target = shlex.quote(str(staged.target_app_path))
    staged_app = shlex.quote(str(staged.staged_app_path))
    backup = shlex.quote(f"{staged.target_app_path}.bak")
    stage_root = shlex.quote(str(staged.staged_app_path.parent.parent))
    relaunch_cmd = f"open -n {target}\n" if relaunch else ""

    return (
        "#!/bin/bash\n"
        "set -u\n"
        f"OLD_PID={int(pid)}\n"
        f"TARGET={target}\n"
        f"STAGED={staged_app}\n"
        f"BACKUP={backup}\n"
        f"STAGE_ROOT={stage_root}\n"
        "\n"
        "# Wait up to 30 seconds for the running app to exit cleanly.\n"
        "for _ in $(seq 1 60); do\n"
        "    if ! kill -0 \"$OLD_PID\" 2>/dev/null; then\n"
        "        break\n"
        "    fi\n"
        "    sleep 0.5\n"
        "done\n"
        "\n"
        "if [ ! -d \"$STAGED\" ]; then\n"
        "    echo \"Staged app bundle missing: $STAGED\"\n"
        "    exit 1\n"
        "fi\n"
        "\n"
        "rm -rf \"$BACKUP\"\n"
        "if [ -d \"$TARGET\" ]; then\n"
        "    if ! mv \"$TARGET\" \"$BACKUP\"; then\n"
        "        echo \"Failed to move existing app to backup.\"\n"
        "        exit 1\n"
        "    fi\n"
        "fi\n"
        "\n"
        "if ! mv \"$STAGED\" \"$TARGET\" 2>/dev/null; then\n"
        "    if ! ditto \"$STAGED\" \"$TARGET\" 2>/dev/null; then\n"
        "        echo \"Failed to install new app; rolling back.\"\n"
        "        rm -rf \"$TARGET\"\n"
        "        if [ -d \"$BACKUP\" ]; then\n"
        "            mv \"$BACKUP\" \"$TARGET\"\n"
        "        fi\n"
        "        exit 1\n"
        "    fi\n"
        "fi\n"
        "\n"
        "rm -rf \"$BACKUP\"\n"
        "rm -rf \"$STAGE_ROOT\"\n"
        f"{relaunch_cmd}"
    )


def launch_install_helper(
    staged: StagedUpdate,
    pid: int | None = None,
    relaunch: bool = True,
) -> Path:
    """Write and spawn the detached macOS helper script to apply a staged update."""
    record_update_attempt(staged.tag_name, APP_VERSION)
    script_path = updates_dir() / "apply_update.sh"
    script_content = build_install_script(
        staged,
        pid=os.getpid() if pid is None else pid,
        relaunch=relaunch,
    )
    script_path.write_text(script_content, encoding="utf-8")
    script_path.chmod(0o700)

    log_path = updater_log_path()
    with log_path.open("ab") as log_fh:
        subprocess.Popen(
            ["/bin/bash", str(script_path)],
            stdin=subprocess.DEVNULL,
            stdout=log_fh,
            stderr=log_fh,
            start_new_session=True,
            close_fds=True,
        )
    log_updater(
        f"Launched install helper for {staged.tag_name} (relaunch={relaunch})"
    )
    return script_path


def check_and_stage_update(
    repo: str = GITHUB_REPO,
    current_version: str = APP_VERSION,
) -> StagedUpdate | None:
    """Check GitHub Releases and stage an update if a newer version is available."""
    target_app = current_app_bundle_path()
    if target_app is None:
        return None
    if not can_replace_app_bundle(target_app):
        log_updater(f"App bundle is not writable, skipping auto-update: {target_app}")
        return None

    release = fetch_latest_release(repo=repo)
    if release is None:
        return None
    if not is_newer_version(release.version, current_version):
        return None
    if was_already_attempted(release.tag_name, current_version):
        log_updater(
            f"Skipping {release.tag_name}: already attempted from {current_version}"
        )
        return None

    try:
        return download_and_stage_update(release, target_app)
    except Exception as exc:
        log_updater(f"Failed to download/stage {release.tag_name}: {exc}")
        return None
