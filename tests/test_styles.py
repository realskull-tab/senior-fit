"""Unit tests for assets.styles."""

from __future__ import annotations

import unittest
from pathlib import Path

from assets import styles


class StylesTests(unittest.TestCase):
    def test_unsupported_css_properties_removed(self) -> None:
        sheet = styles.build_stylesheet(False)
        self.assertNotIn("line-height:", sheet)
        self.assertNotIn("letter-spacing:", sheet)

    def test_celebrate_title_scales_in_large_text(self) -> None:
        normal = styles.build_stylesheet(False)
        large = styles.build_stylesheet(True)
        self.assertIn("QLabel#celebrateTitle", normal)
        self.assertIn("font-size: 36px;", normal)
        self.assertIn("font-size: 49px;", large)

    def test_progress_bar_height_bumps_in_large_text(self) -> None:
        normal = styles.build_stylesheet(False)
        large = styles.build_stylesheet(True)
        self.assertIn("min-height: 18px;\n    max-height: 18px;", normal)
        self.assertIn("min-height: 28px;\n    max-height: 28px;", large)

    def test_checkmark_indicator_only_customized_when_path_given(self) -> None:
        without_icon = styles.build_stylesheet(False)
        self.assertNotIn("QCheckBox::indicator:checked", without_icon)

        icon_path = Path("assets/check_mark.png").resolve()
        with_icon = styles.build_stylesheet(False, checkmark_path=icon_path)
        self.assertIn("QCheckBox::indicator:checked", with_icon)
        self.assertIn(icon_path.as_posix(), with_icon)


if __name__ == "__main__":
    unittest.main()
