"""Headless unit tests for assets.updater."""

from __future__ import annotations

import hashlib
import io
import json
import subprocess
import tempfile
import unittest
import urllib.error
import zipfile
from pathlib import Path
from unittest import mock

from assets import updater
from assets.version import APP_NAME


class _FakeHTTPResponse:
    def __init__(self, payload: bytes):
        self._buf = io.BytesIO(payload)

    def read(self, size: int = -1) -> bytes:
        return self._buf.read(size)

    def __enter__(self) -> _FakeHTTPResponse:
        return self

    def __exit__(self, exc_type, exc, tb) -> None:
        self._buf.close()


def _make_app_zip_bytes(
    *,
    app_name: str = APP_NAME,
    include_executable: bool = True,
    extra_entries: dict[str, bytes] | None = None,
) -> bytes:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr(f"{app_name}.app/Contents/Info.plist", b"<plist/>")
        if include_executable:
            zf.writestr(
                f"{app_name}.app/Contents/MacOS/{app_name}",
                b"#!/bin/sh\necho ok\n",
            )
        for name, data in (extra_entries or {}).items():
            zf.writestr(name, data)
    return buf.getvalue()


class UpdaterTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.tmp_dir = Path(self._tmp.name)
        self._home_patch = mock.patch.object(
            updater, "_data_dir", return_value=self.tmp_dir
        )
        self._home_patch.start()

    def tearDown(self) -> None:
        self._home_patch.stop()
        self._tmp.cleanup()

    def test_version_parsing_and_comparison(self) -> None:
        self.assertEqual(updater.parse_version("v1.2.3"), (1, 2, 3))
        self.assertEqual(updater.parse_version("1.0"), (1, 0))
        self.assertTrue(updater.is_newer_version("v1.0.1", "1.0.0"))
        self.assertTrue(updater.is_newer_version("1.2", "1.1.9"))
        self.assertFalse(updater.is_newer_version("v1.0.0", "1.0.0"))
        self.assertFalse(updater.is_newer_version("1.0", "1.0.0"))
        self.assertFalse(updater.is_newer_version("0.9.9", "1.0.0"))
        self.assertFalse(updater.is_newer_version("not-a-version", "1.0.0"))

    def test_select_macos_zip_asset_prefers_universal_macos_zip(self) -> None:
        assets = [
            {
                "name": "Senior-Fit-Daily-v1.1.0.dmg",
                "browser_download_url": "https://github.com/realskull-tab/senior-fit/releases/download/v1.1.0/app.dmg",
            },
            {
                "name": "source.zip",
                "browser_download_url": "https://github.com/realskull-tab/senior-fit/releases/download/v1.1.0/source.zip",
            },
            {
                "name": "Senior-Fit-Daily-v1.1.0-macOS-universal2.zip",
                "browser_download_url": "https://github.com/realskull-tab/senior-fit/releases/download/v1.1.0/Senior-Fit-Daily-v1.1.0-macOS-universal2.zip",
            },
            {
                "name": "insecure-macos.zip",
                "browser_download_url": "http://example.com/insecure-macos.zip",
            },
        ]
        chosen = updater.select_macos_zip_asset(assets)
        self.assertIsNotNone(chosen)
        assert chosen is not None
        self.assertEqual(chosen["name"], "Senior-Fit-Daily-v1.1.0-macOS-universal2.zip")

    def test_fetch_latest_release_parses_payload_and_skips_drafts(self) -> None:
        payload = {
            "tag_name": "v1.1.0",
            "draft": False,
            "prerelease": False,
            "body": "Bug fixes",
            "assets": [
                {
                    "name": "Senior-Fit-Daily-v1.1.0-macOS-universal2.zip",
                    "browser_download_url": "https://github.com/realskull-tab/senior-fit/releases/download/v1.1.0/app.zip",
                    "digest": "sha256:abc123",
                }
            ],
        }
        raw = json.dumps(payload).encode("utf-8")
        with mock.patch("urllib.request.urlopen", return_value=_FakeHTTPResponse(raw)):
            info = updater.fetch_latest_release()
        self.assertIsNotNone(info)
        assert info is not None
        self.assertEqual(info.version, "1.1.0")
        self.assertEqual(info.tag_name, "v1.1.0")
        self.assertEqual(info.digest, "sha256:abc123")

        draft_raw = json.dumps({**payload, "draft": True}).encode("utf-8")
        with mock.patch("urllib.request.urlopen", return_value=_FakeHTTPResponse(draft_raw)):
            self.assertIsNone(updater.fetch_latest_release())

        with mock.patch(
            "urllib.request.urlopen",
            side_effect=urllib.error.URLError("offline"),
        ):
            self.assertIsNone(updater.fetch_latest_release())

    def test_download_and_stage_update_validates_and_extracts(self) -> None:
        zip_bytes = _make_app_zip_bytes()
        digest = "sha256:" + hashlib.sha256(zip_bytes).hexdigest()
        target_app = self.tmp_dir / f"{APP_NAME}.app"
        target_app.mkdir()

        release = updater.ReleaseInfo(
            version="1.1.0",
            tag_name="v1.1.0",
            asset_name="Senior-Fit-Daily-v1.1.0-macOS-universal2.zip",
            download_url="https://github.com/realskull-tab/senior-fit/releases/download/v1.1.0/app.zip",
            digest=digest,
        )
        with mock.patch("urllib.request.urlopen", return_value=_FakeHTTPResponse(zip_bytes)):
            staged = updater.download_and_stage_update(release, target_app)

        self.assertEqual(staged.version, "1.1.0")
        self.assertTrue(staged.staged_app_path.is_dir())
        self.assertTrue(
            (staged.staged_app_path / "Contents" / "MacOS" / APP_NAME).is_file()
        )

    def test_download_and_stage_rejects_bad_digest_traversal_or_missing_exe(self) -> None:
        target_app = self.tmp_dir / f"{APP_NAME}.app"
        target_app.mkdir()

        # Bad SHA-256 digest
        good_zip = _make_app_zip_bytes()
        bad_digest_release = updater.ReleaseInfo(
            version="1.1.0",
            tag_name="v1.1.0",
            asset_name="app.zip",
            download_url="https://github.com/realskull-tab/senior-fit/releases/download/v1.1.0/app.zip",
            digest="sha256:" + "0" * 64,
        )
        with mock.patch("urllib.request.urlopen", return_value=_FakeHTTPResponse(good_zip)):
            with self.assertRaises(ValueError):
                updater.download_and_stage_update(bad_digest_release, target_app)

        # Zip-slip path traversal
        traversal_zip = _make_app_zip_bytes(extra_entries={"../evil.txt": b"nope"})
        release = updater.ReleaseInfo(
            version="1.1.0",
            tag_name="v1.1.0",
            asset_name="app.zip",
            download_url="https://github.com/realskull-tab/senior-fit/releases/download/v1.1.0/app.zip",
        )
        with mock.patch("urllib.request.urlopen", return_value=_FakeHTTPResponse(traversal_zip)):
            with self.assertRaises(ValueError):
                updater.download_and_stage_update(release, target_app)

        # Missing app executable inside zip
        no_exe_zip = _make_app_zip_bytes(include_executable=False)
        with mock.patch("urllib.request.urlopen", return_value=_FakeHTTPResponse(no_exe_zip)):
            with self.assertRaises(ValueError):
                updater.download_and_stage_update(release, target_app)

    def test_loop_protection_tracks_attempted_tag(self) -> None:
        self.assertFalse(updater.was_already_attempted("v1.0.1", "1.0.0"))
        updater.record_update_attempt("v1.0.1", "1.0.0")
        self.assertTrue(updater.was_already_attempted("v1.0.1", "1.0.0"))
        # A newer tag or a different current version is allowed again.
        self.assertFalse(updater.was_already_attempted("v1.0.2", "1.0.0"))
        self.assertFalse(updater.was_already_attempted("v1.0.1", "1.0.1"))

    def test_build_install_script_syntax_and_relaunch_flag(self) -> None:
        staged = updater.StagedUpdate(
            version="1.1.0",
            tag_name="v1.1.0",
            staged_app_path=self.tmp_dir / "stage" / "extracted" / f"{APP_NAME}.app",
            target_app_path=Path("/Applications") / f"{APP_NAME}.app",
        )
        with_relaunch = updater.build_install_script(staged, pid=12345, relaunch=True)
        without_relaunch = updater.build_install_script(staged, pid=12345, relaunch=False)

        self.assertIn("open -n", with_relaunch)
        self.assertNotIn("open -n", without_relaunch)
        self.assertIn("BACKUP=", with_relaunch)

        # Verify valid bash syntax using `bash -n`.
        script_file = self.tmp_dir / "apply_update.sh"
        script_file.write_text(with_relaunch, encoding="utf-8")
        result = subprocess.run(["bash", "-n", str(script_file)], capture_output=True)
        self.assertEqual(result.returncode, 0, result.stderr.decode("utf-8", errors="replace"))

    def test_check_and_stage_skips_when_running_from_source(self) -> None:
        with mock.patch.object(updater, "current_app_bundle_path", return_value=None):
            with mock.patch.object(updater, "fetch_latest_release") as fetch_mock:
                self.assertIsNone(updater.check_and_stage_update())
                fetch_mock.assert_not_called()


if __name__ == "__main__":
    unittest.main()
