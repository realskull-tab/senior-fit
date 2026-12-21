"""Unit tests for assets.program_data."""

from __future__ import annotations

import unittest

from assets import program_data


class ProgramDataTests(unittest.TestCase):
    def test_seven_days_present_with_six_exercises_each(self) -> None:
        self.assertEqual(set(program_data.PROGRAMS.keys()), set(range(7)))
        for day, program in program_data.PROGRAMS.items():
            with self.subTest(day=day):
                self.assertEqual(len(program.exercises), 6)
                self.assertGreater(program.warm_up_sec, 0)
                self.assertGreater(program.cool_down_sec, 0)
                for ex in program.exercises:
                    self.assertIn(ex.category, program_data.CATEGORY_COLORS)
                    self.assertGreater(ex.duration_sec, 0)
                    self.assertTrue(ex.name.strip())
                    self.assertTrue(ex.how_to.strip())
                    self.assertTrue(ex.tip.strip())

    def test_program_for_weekday_wraps(self) -> None:
        self.assertEqual(
            program_data.program_for_weekday(0),
            program_data.program_for_weekday(7),
        )

    def test_total_active_seconds_matches_sum(self) -> None:
        monday = program_data.program_for_weekday(0)
        expected = (
            monday.warm_up_sec
            + sum(ex.duration_sec for ex in monday.exercises)
            + monday.cool_down_sec
        )
        self.assertEqual(program_data.total_active_seconds(monday), expected)
        self.assertEqual(expected, 690)

    def test_safety_and_hydration_non_empty(self) -> None:
        self.assertGreater(len(program_data.SAFETY_TIPS), 0)
        self.assertGreater(len(program_data.HYDRATION_CUES), 0)


if __name__ == "__main__":
    unittest.main()
