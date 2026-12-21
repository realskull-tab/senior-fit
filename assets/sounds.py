"""Soft UI sound effects for Senior Fit Daily."""

from __future__ import annotations

import math
import struct
import sys
import wave
from pathlib import Path

from PySide6.QtCore import QUrl
from PySide6.QtMultimedia import QSoundEffect

# Read-only application resources. sounds.py lives inside assets/, and PyInstaller
# bundles media files under assets/ inside the app bundle.
ASSETS_DIR = Path(__file__).resolve().parent


def _writable_assets_dir() -> Path:
    """Return a user-writable location for any sounds generated at runtime."""
    if sys.platform == "darwin":
        base = Path.home() / "Library" / "Application Support" / "Senior Fit Daily"
    elif sys.platform == "win32":
        base = Path.home() / "AppData" / "Local" / "Senior Fit Daily"
    else:
        base = Path.home() / ".cache" / "senior_fit"

    path = base / "assets"
    path.mkdir(parents=True, exist_ok=True)
    return path


def _bundled_asset_path(name: str) -> Path | None:
    """Find a bundled WAV in source mode or inside a PyInstaller macOS app bundle."""
    filename = f"{name}.wav"
    frozen_dir = Path(getattr(sys, "_MEIPASS", ASSETS_DIR)).resolve()
    candidates = (
        frozen_dir / "assets" / filename,
        ASSETS_DIR / filename,
        frozen_dir.parent / "Resources" / "assets" / filename,
        ASSETS_DIR.parent / "Resources" / "assets" / filename,
    )
    for candidate in candidates:
        if candidate.is_file():
            return candidate
    return None


def _asset_path(name: str) -> Path:
    """Prefer the bundled WAV; use the writable cache only as a fallback."""
    bundled = _bundled_asset_path(name)
    if bundled is not None:
        return bundled
    return _writable_assets_dir() / f"{name}.wav"


# name -> (volume, generator notes)
# Each note: (frequency_hz, duration_sec)
_SOUND_SPECS: dict[str, tuple[float, list[tuple[float, float]]]] = {
    "timer_done": (0.55, [(440.0, 0.28), (523.25, 0.38)]),
    "start": (0.45, [(523.25, 0.12), (659.25, 0.18)]),
    "pause": (0.35, [(392.0, 0.14), (329.63, 0.16)]),
    "step": (0.30, [(587.33, 0.08)]),
    "check": (0.50, [(659.25, 0.12), (783.99, 0.22)]),
    "complete": (0.58, [(523.25, 0.16), (659.25, 0.16), (783.99, 0.42)]),
}

_effects: dict[str, QSoundEffect] = {}
_resolved_paths: dict[str, Path] = {}
_assets_checked = False
_enabled = True
_SAMPLE_RATE = 22050


def is_enabled() -> bool:
    return _enabled


def set_enabled(enabled: bool) -> None:
    global _enabled
    _enabled = bool(enabled)


def _error_status() -> object:
    status_enum = getattr(QSoundEffect, "Status", QSoundEffect)
    return status_enum.Error


def _write_chime(
    path: Path,
    notes: list[tuple[float, float]],
    *,
    gap: float = 0.05,
    amplitude: float = 0.35,
) -> None:
    attack = 0.015
    release = 0.08
    frames: list[float] = []

    for i, (freq, dur) in enumerate(notes):
        n = int(_SAMPLE_RATE * dur)
        attack_n = max(1, int(attack * _SAMPLE_RATE))
        release_n = max(1, int(release * _SAMPLE_RATE))
        for t in range(n):
            env = 1.0
            if t < attack_n:
                env = t / attack_n
            rem = n - t
            if rem < release_n:
                env *= rem / release_n
            x = t / _SAMPLE_RATE
            sample = math.sin(2 * math.pi * freq * x)
            sample += 0.22 * math.sin(2 * math.pi * freq * 2 * x)
            sample *= env * amplitude / 1.22
            frames.append(max(-1.0, min(1.0, sample)))
        if i < len(notes) - 1:
            frames.extend([0.0] * int(_SAMPLE_RATE * gap))

    path.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(path), "w") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(_SAMPLE_RATE)
        w.writeframes(b"".join(struct.pack("<h", int(s * 32767)) for s in frames))


def ensure_assets() -> None:
    """Ensure every effect exists without writing into the app bundle."""
    global _assets_checked
    for name, (_volume, notes) in _SOUND_SPECS.items():
        bundled = _bundled_asset_path(name)
        if bundled is not None:
            _resolved_paths[name] = bundled
            continue
        path = _writable_assets_dir() / f"{name}.wav"
        if not path.is_file():
            _write_chime(path, notes)
        _resolved_paths[name] = path
    _assets_checked = True


def _get_effect(name: str) -> QSoundEffect | None:
    effect = _effects.get(name)
    if effect is not None:
        return effect

    if not _assets_checked:
        ensure_assets()
    path = _resolved_paths.get(name) or _asset_path(name)
    if not path.is_file():
        return None

    volume, _notes = _SOUND_SPECS[name]
    effect = QSoundEffect()
    effect.setSource(QUrl.fromLocalFile(str(path)))
    effect.setVolume(volume)
    _effects[name] = effect
    return effect


def preload() -> None:
    """Preload all sound effects so async decoding completes before first click."""
    if not _enabled:
        return
    if not _assets_checked:
        ensure_assets()
    for name in _SOUND_SPECS:
        _get_effect(name)


def play(name: str) -> None:
    """Play a named soft sound effect, if enabled and available."""
    if not _enabled or name not in _SOUND_SPECS:
        return
    effect = _get_effect(name)
    if effect is not None and effect.status() != _error_status():
        effect.play()


def play_timer_done() -> None:
    play("timer_done")


def play_start() -> None:
    play("start")


def play_pause() -> None:
    play("pause")


def play_step() -> None:
    play("step")


def play_check() -> None:
    play("check")


def play_complete() -> None:
    play("complete")
