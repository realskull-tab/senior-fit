"""Unit tests for assets.styles and theme contracts."""

from __future__ import annotations

import re
import unittest
from pathlib import Path

from assets import styles
from assets.version import APP_VERSION


class StylesTests(unittest.TestCase):
    def test_unsupported_css_properties_removed(self) -> None:
        sheet = styles.build_stylesheet(False)
        for forbidden in ("line-height:", "letter-spacing:", "box-shadow:", "transition:"):
            self.assertNotIn(forbidden, sheet)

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

    def test_redesigned_warm_paper_selectors_present(self) -> None:
        sheet = styles.build_stylesheet(False)
        for selector in (
            "QFrame#topHeader",
            "QPushButton#navTab",
            "QPushButton#heroPrimary",
            "QFrame#moveCard",
            "QPushButton#checkCircle",
            "QFrame#weekPill",
            "QFrame#dayCard",
            "QFrame#safetyBanner",
        ):
            self.assertIn(selector, sheet)

    def test_all_font_sizes_scale_up_in_large_text(self) -> None:
        normal_sizes = [
            int(m) for m in re.findall(r"font-size:\s*(\d+)px", styles.build_stylesheet(False))
        ]
        large_sizes = [
            int(m) for m in re.findall(r"font-size:\s*(\d+)px", styles.build_stylesheet(True))
        ]
        self.assertEqual(len(normal_sizes), len(large_sizes))
        self.assertGreater(len(normal_sizes), 15)
        for normal_px, large_px in zip(normal_sizes, large_sizes):
            self.assertGreater(large_px, normal_px)

    def test_version_bumped_for_redesign(self) -> None:
        self.assertEqual(APP_VERSION, "1.1.0")


if __name__ == "__main__":
    unittest.main()
