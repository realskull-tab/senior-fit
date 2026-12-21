"""Stylesheets for Senior Fit Daily — Warm Paper & Botanical Sage theme."""

from __future__ import annotations

import re
from pathlib import Path

_LARGE_TEXT_SCALE = 1.35

STYLESHEET = """
/* Senior Fit Daily — Warm Paper & Botanical Sage, high-contrast accessible typography */

* {
    font-family: "-apple-system", "SF Pro Text", "Helvetica Neue", "Source Sans 3", "Noto Sans", "DejaVu Sans", sans-serif;
}

QMainWindow, QWidget#central {
    background: #F7F5F0;
}

QFrame#topHeader {
    background: #FFFFFF;
    border-bottom: 1px solid #E2DDD2;
}

QFrame#headerDivider {
    background: #ECE7DC;
    min-height: 1px;
    max-height: 1px;
}

QLabel#brand {
    color: #145344;
    font-size: 22px;
    font-weight: 700;
}

QLabel#brandSub {
    color: #5C6B65;
    font-size: 13px;
    font-weight: 500;
}

QLabel#headline {
    color: #1A2622;
    font-size: 21px;
    font-weight: 700;
}

QLabel#sectionLabel {
    color: #465650;
    font-size: 13px;
    font-weight: 700;
}

QLabel#celebrateTitle {
    color: #145344;
    font-size: 36px;
    font-weight: 700;
}

QLabel#subhead {
    color: #485852;
    font-size: 15px;
}

QLabel#muted {
    color: #62716B;
    font-size: 13px;
}

QLabel#statValue {
    color: #145344;
    font-size: 26px;
    font-weight: 700;
}

QLabel#streakValue {
    color: #B86B14;
    font-size: 26px;
    font-weight: 700;
}

QLabel#statLabel {
    color: #5E6D67;
    font-size: 13px;
    font-weight: 600;
}

QLabel#exerciseTitle {
    color: #14221E;
    font-size: 26px;
    font-weight: 700;
}

QLabel#instruction {
    color: #24332E;
    font-size: 17px;
}

QLabel#tipText {
    color: #5A4520;
    font-size: 15px;
}

QLabel#moveTitle {
    color: #1A2622;
    font-size: 17px;
    font-weight: 600;
}

QLabel#moveTitle[done="true"] {
    color: #3D5B51;
}

QLabel#moveMeta {
    color: #5D6C66;
    font-size: 14px;
}

QLabel#chevron {
    color: #8A9892;
    font-size: 22px;
    font-weight: 600;
}

QLabel#categoryPill {
    border-radius: 9px;
    padding: 4px 11px;
    font-size: 13px;
    font-weight: 700;
}

QLabel#statusPill {
    border-radius: 9px;
    padding: 5px 12px;
    font-size: 13px;
    font-weight: 700;
    background: #F2EFE7;
    color: #5B6A64;
}

QLabel#statusPill[done="true"] {
    background: #E1F2EA;
    color: #145344;
}

QLabel#statusPill[today="true"] {
    background: #FDF1DC;
    color: #9A5810;
}

QLabel#statusPill[today="true"][done="true"] {
    background: #E1F2EA;
    color: #145344;
}

QLabel#upNext {
    color: #4F5F59;
    font-size: 14px;
    font-weight: 600;
}

QFrame#panel {
    background: #FFFFFF;
    border: 1px solid #E2DDD2;
    border-radius: 16px;
}

QFrame#softPanel {
    background: #F2EFE7;
    border: 1px solid #E2DDD2;
    border-radius: 14px;
}

QFrame#safetyBanner {
    background: #FDF8EE;
    border: 1px solid #EBD7B2;
    border-radius: 14px;
}

QFrame#moveCard {
    background: #FFFFFF;
    border: 1px solid #E2DDD2;
    border-radius: 14px;
}

QFrame#moveCard:hover {
    background: #FAFDFB;
    border: 1px solid #165B4B;
}

QFrame#moveCard[done="true"] {
    background: #F2F8F5;
    border: 1px solid #BBD8CC;
}

QFrame#moveCard[done="true"]:hover {
    background: #EBF5F0;
    border: 1px solid #165B4B;
}

QFrame#dayCard {
    background: #FFFFFF;
    border: 1px solid #E2DDD2;
    border-radius: 14px;
}

QFrame#dayCard[done="true"] {
    background: #F2F8F5;
    border: 1px solid #BBD8CC;
}

QFrame#dayCard[today="true"] {
    background: #FFFDF8;
    border: 2px solid #165B4B;
}

QFrame#dayCard[today="true"][done="true"] {
    background: #EDF7F2;
    border: 2px solid #165B4B;
}

QFrame#weekPill {
    background: #F2EFE7;
    border: 1px solid #E2DDD2;
    border-radius: 12px;
}

QFrame#weekPill[today="true"] {
    background: #FFFFFF;
    border: 2px solid #165B4B;
}

QFrame#weekPill[done="true"] {
    background: #165B4B;
    border: 1px solid #165B4B;
}

QFrame#weekPill[today="true"][done="true"] {
    background: #165B4B;
    border: 2px solid #0E3F34;
}

QLabel#weekPillDay {
    color: #4A5A54;
    font-size: 13px;
    font-weight: 700;
}

QLabel#weekPillDay[done="true"] {
    color: #E7F6F0;
}

QLabel#weekPillMark {
    color: #7A8983;
    font-size: 18px;
    font-weight: 700;
}

QLabel#weekPillMark[today="true"] {
    color: #165B4B;
}

QLabel#weekPillMark[done="true"] {
    color: #FFFFFF;
}

QFrame#heroPanel {
    background: qlineargradient(
        x1:0, y1:0, x2:1, y2:1,
        stop:0 #145344,
        stop:1 #1F725E
    );
    border-radius: 20px;
    border: none;
}

QLabel#heroTitle {
    color: #FFFFFF;
    font-size: 28px;
    font-weight: 700;
}

QLabel#heroSub {
    color: rgba(255, 255, 255, 0.90);
    font-size: 16px;
}

QLabel#heroChip {
    color: #EAF9F3;
    background: rgba(255, 255, 255, 0.16);
    border-radius: 9px;
    padding: 5px 12px;
    font-size: 13px;
    font-weight: 600;
}

QPushButton {
    background: #165B4B;
    color: #FFFFFF;
    border: none;
    border-radius: 11px;
    padding: 12px 22px;
    font-size: 15px;
    font-weight: 600;
}

QPushButton:hover {
    background: #114B3D;
}

QPushButton:pressed {
    background: #0C3B30;
}

QPushButton:disabled {
    background: #B8C7C1;
    color: #F4F7F5;
}

QPushButton#primaryLarge {
    background: #165B4B;
    color: #FFFFFF;
    border: none;
    border-radius: 13px;
    padding: 15px 28px;
    font-size: 17px;
    font-weight: 700;
}

QPushButton#primaryLarge:hover {
    background: #114B3D;
}

QPushButton#primaryLarge:pressed {
    background: #0C3B30;
}

QPushButton#heroPrimary {
    background: #FFFFFF;
    color: #145344;
    border: none;
    border-radius: 12px;
    padding: 14px 26px;
    font-size: 16px;
    font-weight: 700;
}

QPushButton#heroPrimary:hover {
    background: #EDF6F2;
}

QPushButton#heroPrimary:pressed {
    background: #DDEEE6;
}

QPushButton#secondary {
    background: #FFFFFF;
    color: #165B4B;
    border: 2px solid #165B4B;
    border-radius: 11px;
    padding: 11px 20px;
    font-size: 15px;
    font-weight: 600;
}

QPushButton#secondary:hover {
    background: #EDF6F2;
}

QPushButton#secondary:pressed {
    background: #DDEEE6;
}

QPushButton#secondary:disabled {
    background: #F4F2EC;
    color: #93A29C;
    border: 2px solid #D4CEC1;
}

QPushButton#subtleBtn {
    background: #F2EFE7;
    color: #2A3934;
    border: 1px solid #DBD5C8;
    border-radius: 10px;
    padding: 10px 18px;
    font-size: 14px;
    font-weight: 600;
}

QPushButton#subtleBtn:hover {
    background: #E8E3D8;
}

QPushButton#subtleBtn:pressed {
    background: #DFD9CB;
}

QPushButton#subtleBtn:disabled {
    background: #F5F3EE;
    color: #A0ABA6;
    border: 1px solid #E6E1D7;
}

QPushButton#ghost {
    background: rgba(255, 255, 255, 0.14);
    color: #FFFFFF;
    border: 1px solid rgba(255, 255, 255, 0.36);
    border-radius: 11px;
    padding: 12px 18px;
    font-size: 15px;
    font-weight: 600;
}

QPushButton#ghost:hover {
    background: rgba(255, 255, 255, 0.24);
}

QPushButton#ghost:disabled {
    background: rgba(255, 255, 255, 0.10);
    color: rgba(255, 255, 255, 0.72);
    border: 1px solid rgba(255, 255, 255, 0.20);
}

QPushButton#navTab {
    background: transparent;
    color: #3E4E48;
    border: none;
    border-radius: 10px;
    padding: 10px 18px;
    font-size: 15px;
    font-weight: 600;
}

QPushButton#navTab:hover {
    background: #F2EFE7;
    color: #145344;
}

QPushButton#navTab[active="true"] {
    background: #165B4B;
    color: #FFFFFF;
}

QPushButton#checkCircle {
    background: #FFFFFF;
    color: transparent;
    border: 2px solid #B6C5BE;
    border-radius: 18px;
    min-width: 36px;
    max-width: 36px;
    min-height: 36px;
    max-height: 36px;
    padding: 0px;
    font-size: 17px;
    font-weight: 700;
}

QPushButton#checkCircle:hover {
    border: 2px solid #165B4B;
    background: #EDF6F2;
}

QPushButton#checkCircle[done="true"] {
    background: #165B4B;
    border: 2px solid #165B4B;
    color: #FFFFFF;
}

QPushButton#checkCircle[done="true"]:hover {
    background: #114B3D;
    border: 2px solid #114B3D;
}

QProgressBar {
    border: none;
    background: #E5E0D5;
    border-radius: 9px;
    text-align: center;
    color: #14221E;
    font-weight: 600;
    font-size: 12px;
    min-height: 18px;
    max-height: 18px;
}

QProgressBar::chunk {
    background: qlineargradient(
        x1:0, y1:0, x2:1, y2:0,
        stop:0 #165B4B,
        stop:1 #2E8B70
    );
    border-radius: 9px;
}

QCheckBox {
    font-size: 15px;
    color: #1E2C27;
    spacing: 9px;
    font-weight: 500;
}

QTextEdit, QPlainTextEdit {
    background: #FFFFFF;
    border: 1px solid #D8D2C5;
    border-radius: 12px;
    padding: 12px;
    font-size: 15px;
    color: #1A2622;
}

QTextEdit:focus, QPlainTextEdit:focus {
    border: 2px solid #165B4B;
}

QScrollArea {
    border: none;
    background: transparent;
}

QWidget#scrollCanvas {
    background: transparent;
}

QScrollBar:vertical {
    background: transparent;
    width: 10px;
    margin: 4px 2px 4px 2px;
}

QScrollBar::handle:vertical {
    background: #C9C2B4;
    border-radius: 5px;
    min-height: 36px;
}

QScrollBar::handle:vertical:hover {
    background: #A9A190;
}

QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {
    height: 0px;
}
"""


def _checkbox_stylesheet(checkmark_path: str | Path) -> str:
    """Custom checkbox indicator with a visible checkmark image."""
    url = Path(checkmark_path).resolve().as_posix()
    return f"""
QCheckBox::indicator {{
    width: 22px;
    height: 22px;
    border-radius: 6px;
    border: 2px solid #165B4B;
    background: #FFFFFF;
}}

QCheckBox::indicator:checked {{
    background: #165B4B;
    border: 2px solid #165B4B;
    image: url("{url}");
}}
"""


def build_stylesheet(
    large_text: bool = False,
    checkmark_path: str | Path | None = None,
) -> str:
    """Return the app stylesheet, optionally with enlarged type and checkmark icon."""
    sheet = STYLESHEET
    if checkmark_path is not None:
        sheet = f"{sheet}\n{_checkbox_stylesheet(checkmark_path)}"

    if not large_text:
        return sheet

    def _bump_font(match: re.Match[str]) -> str:
        size = int(match.group(1))
        return f"font-size: {max(1, round(size * _LARGE_TEXT_SCALE))}px"

    sheet = re.sub(r"font-size:\s*(\d+)px", _bump_font, sheet)
    # Give progress labels extra room so larger type is not clipped on macOS.
    return sheet.replace(
        "min-height: 18px;\n    max-height: 18px;",
        "min-height: 28px;\n    max-height: 28px;",
    )
