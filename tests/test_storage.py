"""Unit tests for assets.storage."""

from __future__ import annotations

import json
import tempfile
import unittest
from datetime import date, timedelta
from pathlib import Path
from unittest import mock

from assets import storage


class StorageTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.tmp_dir = Path(self._tmp.name)
        self._patcher = mock.patch.object(storage, "_data_dir", return_value=self.tmp_dir)
        self._patcher.start()

    def tearDown(self) -> None:
        self._patcher.stop()
        self._tmp.cleanup()

    def test_missing_or_corrupt_files_return_empty_schema(self) -> None:
        self.assertEqual(
            storage.load_progress(),
            {"completions": {}, "notes": {}, "settings": {}},
        )
        path = storage.progress_path()
        for bad in ("{not json", "[]", "null", '"hello"', '{"completions": null, "notes": 3, "settings": []}'):
            with self.subTest(payload=bad):
                path.write_text(bad, encoding="utf-8")
                self.assertEqual(
                    storage.load_progress(),
                    {"completions": {}, "notes": {}, "settings": {}},
                )

    def test_save_progress_writes_valid_json_without_temp_files(self) -> None:
        payload = {"completions": {}, "notes": {"2026-01-01": "Felt good"}, "settings": {"large_text": True}}
        storage.save_progress(payload)
        saved = json.loads(storage.progress_path().read_text(encoding="utf-8"))
        self.assertEqual(saved, payload)
        leftovers = list(self.tmp_dir.glob(".progress_*.tmp"))
        self.assertEqual(leftovers, [])

    def test_mark_all_and_uncheck_clears_finished(self) -> None:
        day = "2026-12-20"
        storage.mark_all_exercises_and_finish(day, 6)
        state = storage.get_day_state(day)
        self.assertTrue(state["finished"])
        self.assertEqual(len(state["exercises"]), 6)
        self.assertIn("updated_at", state)

        storage.mark_exercise_done(day, 2, False)
        state_after = storage.get_day_state(day)
        self.assertFalse(state_after["finished"])
        self.assertFalse(state_after["exercises"]["2"])
        self.assertIn("updated_at", state_after)

    def test_settings_and_notes_round_trip(self) -> None:
        self.assertFalse(storage.get_large_text())
        self.assertTrue(storage.get_sound_enabled())
        storage.set_large_text(True)
        storage.set_sound_enabled(False)
        storage.save_note("2026-12-20", "Steady balance today.")
        self.assertTrue(storage.get_large_text())
        self.assertFalse(storage.get_sound_enabled())
        self.assertEqual(storage.get_note("2026-12-20"), "Steady balance today.")

    def test_streak_count_handles_today_yesterday_and_gaps(self) -> None:
        today = date.today()
        d1 = (today - timedelta(days=1)).isoformat()
        d2 = (today - timedelta(days=2)).isoformat()
        d4 = (today - timedelta(days=4)).isoformat()

        storage.mark_day_finished(d1, True)
        storage.mark_day_finished(d2, True)
        storage.mark_day_finished(d4, True)
        self.assertEqual(storage.streak_count(), 2)

        storage.mark_day_finished(today.isoformat(), True)
        self.assertEqual(storage.streak_count(), 3)

    def test_week_completion_map_ignores_bad_entries(self) -> None:
        storage.save_progress(
            {
                "completions": {
                    "2026-12-20": {"exercises": {}, "finished": True},
                    "2026-12-21": "invalid",
                },
                "notes": {},
                "settings": {},
            }
        )
        result = storage.week_completion_map(["2026-12-20", "2026-12-21", "2026-12-22"])
        self.assertEqual(
            result,
            {"2026-12-20": True, "2026-12-21": False, "2026-12-22": False},
        )


if __name__ == "__main__":
    unittest.main()
