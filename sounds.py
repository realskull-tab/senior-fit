"""Soft UI sound effects for Senior Fit Daily."""

from __future__ import annotations

import math
import struct
import sys
import wave
from pathlib import Path

from PySide6.QtCore import QUrl
from PySide6.QtMultimedia import QSoundEffect

# Read-only application resources. PyInstaller places bundled data files beside
# the frozen Python modules, so this also works inside a macOS .app bundle.
ASSETS_DIR = Path(__file__).resolve().parent / "assets"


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


def _asset_path(name: str) -> Path:
    """Prefer the bundled WAV; use the writable cache only as a fallback."""
    bundled = ASSETS_DIR / f"{name}.wav"
    if bundled.is_file():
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
_SAMPLE_RATE = 22050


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
    for name, (_volume, notes) in _SOUND_SPECS.items():
        if not (ASSETS_DIR / f"{name}.wav").is_file():
            path = _writable_assets_dir() / f"{name}.wav"
            if not path.is_file():
                _write_chime(path, notes)


def play(name: str) -> None:
    """Play a named soft sound effect, if available."""
    if name not in _SOUND_SPECS:
        return
    ensure_assets()
    path = _asset_path(name)
    if not path.is_file():
        return

    effect = _effects.get(name)
    if effect is None:
        volume, _notes = _SOUND_SPECS[name]
        effect = QSoundEffect()
        effect.setSource(QUrl.fromLocalFile(str(path)))
        effect.setVolume(volume)
        _effects[name] = effect

    if effect.status() != QSoundEffect.Error:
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
