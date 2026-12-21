"""Unit tests for assets.sounds (with lightweight PySide6 stubs)."""

from __future__ import annotations

import sys
import tempfile
import types
import unittest
from pathlib import Path
from unittest import mock


def _install_pyside_stubs() -> list[str]:
    plays: list[str] = []

    class FakeStatus:
        Error = -1
        Ready = 2

    class FakeQSoundEffect:
        Status = FakeStatus
        Error = FakeStatus.Error

        def __init__(self) -> None:
            self._source = ""
            self._volume = 0.0

        def setSource(self, url: str) -> None:
            self._source = url

        def setVolume(self, volume: float) -> None:
            self._volume = volume

        def status(self) -> int:
            return FakeStatus.Ready

        def play(self) -> None:
            plays.append(self._source)

    pyside6 = types.ModuleType("PySide6")
    qtcore = types.ModuleType("PySide6.QtCore")
    qtcore.QUrl = type("QUrl", (), {"fromLocalFile": staticmethod(lambda p: p)})
    qtmm = types.ModuleType("PySide6.QtMultimedia")
    qtmm.QSoundEffect = FakeQSoundEffect

    sys.modules.setdefault("PySide6", pyside6)
    sys.modules.setdefault("PySide6.QtCore", qtcore)
    sys.modules.setdefault("PySide6.QtMultimedia", qtmm)
    return plays


_PLAYS = _install_pyside_stubs()
from assets import sounds  # noqa: E402


class SoundsTests(unittest.TestCase):
    def setUp(self) -> None:
        _PLAYS.clear()
        sounds._effects.clear()
        sounds._resolved_paths.clear()
        sounds._assets_checked = False
        sounds.set_enabled(True)

    def tearDown(self) -> None:
        sounds.set_enabled(True)

    def test_all_bundled_wavs_resolve_in_source_mode(self) -> None:
        for name in sounds._SOUND_SPECS:
            found = sounds._bundled_asset_path(name)
            self.assertIsNotNone(found, f"Missing bundled WAV: {name}")
            self.assertTrue(found.is_file())
            self.assertEqual(found, sounds.ASSETS_DIR / f"{name}.wav")

    def test_frozen_meipass_resolution_takes_priority(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            meipass = Path(tmp)
            (meipass / "assets").mkdir()
            dummy = meipass / "assets" / "start.wav"
            dummy.write_bytes(b"RIFF")
            with mock.patch.object(sys, "_MEIPASS", str(meipass), create=True):
                self.assertEqual(sounds._bundled_asset_path("start"), dummy.resolve())

    def test_mute_prevents_playback(self) -> None:
        sounds.set_enabled(False)
        sounds.play("start")
        self.assertEqual(_PLAYS, [])

        sounds.set_enabled(True)
        sounds.preload()
        sounds.play("start")
        self.assertEqual(len(_PLAYS), 1)
        self.assertTrue(_PLAYS[0].endswith("start.wav"))

    def test_fallback_generates_chime_into_writable_dir(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            writable = Path(tmp) / "assets"
            with (
                mock.patch.object(sounds, "_bundled_asset_path", return_value=None),
                mock.patch.object(sounds, "_writable_assets_dir", return_value=writable),
            ):
                sounds.ensure_assets()
                for name in sounds._SOUND_SPECS:
                    self.assertTrue((writable / f"{name}.wav").is_file())


if __name__ == "__main__":
    unittest.main()
