"""Stylesheets for Senior Fit Daily."""

from __future__ import annotations

import re
from pathlib import Path

_LARGE_TEXT_SCALE = 1.35

STYLESHEET = """
/* Senior Fit Daily — calm coastal wellness palette, large type */

* {
    font-family: "Source Sans 3", "Noto Sans", "DejaVu Sans", "Segoe UI", sans-serif;
}

QMainWindow, QWidget#central {
    background: qlineargradient(
        x1:0, y1:0, x2:1, y2:1,
        stop:0 #E8F0EC,
        stop:0.45 #F3F6F2,
        stop:1 #E4EEF2
    );
}

QLabel#brand {
    color: #145A4A;
    font-size: 28px;
    font-weight: 700;
}

QLabel#headline {
    color: #1E2F2A;
    font-size: 22px;
    font-weight: 600;
}

QLabel#celebrateTitle {
    color: #145A4A;
    font-size: 36px;
    font-weight: 700;
}

QLabel#subhead {
    color: #4A5C56;
    font-size: 15px;
}

QLabel#muted {
    color: #5F726B;
    font-size: 13px;
}

QLabel#statValue {
    color: #145A4A;
    font-size: 26px;
    font-weight: 700;
}

QLabel#statLabel {
    color: #5F726B;
    font-size: 12px;
}

QLabel#timerDisplay {
    color: #0F3D34;
    font-size: 56px;
    font-weight: 700;
    font-family: "JetBrains Mono", "DejaVu Sans Mono", "Consolas", monospace;
}

QLabel#exerciseTitle {
    color: #142822;
    font-size: 24px;
    font-weight: 700;
}

QLabel#instruction {
    color: #2C3E38;
    font-size: 16px;
}

QFrame#panel {
    background: rgba(255, 255, 255, 0.82);
    border: 1px solid #C9D8D1;
    border-radius: 14px;
}

QFrame#heroPanel {
    background: qlineargradient(
        x1:0, y1:0, x2:1, y2:1,
        stop:0 #1B6B58,
        stop:1 #2A7A8C
    );
    border-radius: 16px;
    border: none;
}

QLabel#heroTitle {
    color: #FFFFFF;
    font-size: 26px;
    font-weight: 700;
}

QLabel#heroSub {
    color: rgba(255, 255, 255, 0.88);
    font-size: 15px;
}

QLabel#heroChip {
    color: #E8FFF6;
    background: rgba(255, 255, 255, 0.16);
    border-radius: 8px;
    padding: 6px 12px;
    font-size: 13px;
    font-weight: 600;
}

QPushButton {
    background: #1B6B58;
    color: white;
    border: none;
    border-radius: 10px;
    padding: 12px 20px;
    font-size: 15px;
    font-weight: 600;
}

QPushButton:hover {
    background: #155A4A;
}

QPushButton:pressed {
    background: #0F4639;
}

QPushButton:disabled {
    background: #A8BDB6;
    color: #EEF4F1;
}

QPushButton#secondary {
    background: transparent;
    color: #1B6B58;
    border: 2px solid #1B6B58;
}

QPushButton#secondary:hover {
    background: rgba(27, 107, 88, 0.08);
}

QPushButton#ghost {
    background: rgba(255, 255, 255, 0.18);
    color: white;
    border: 1px solid rgba(255, 255, 255, 0.35);
}

QPushButton#ghost:hover {
    background: rgba(255, 255, 255, 0.28);
}

QPushButton#navBtn {
    background: transparent;
    color: #2C3E38;
    border: none;
    border-radius: 10px;
    text-align: left;
    padding: 14px 16px;
    font-size: 15px;
    font-weight: 600;
}

QPushButton#navBtn:hover {
    background: rgba(27, 107, 88, 0.10);
}

QPushButton#navBtn[active="true"] {
    background: #1B6B58;
    color: white;
}

QListWidget {
    background: transparent;
    border: none;
    outline: none;
    font-size: 15px;
}

QListWidget::item {
    background: rgba(255, 255, 255, 0.9);
    border: 1px solid #D0DED7;
    border-radius: 12px;
    padding: 14px;
    margin-bottom: 8px;
    color: #1E2F2A;
    min-height: 28px;
}

QListWidget::item:selected {
    background: #D8EDE5;
    border: 1px solid #1B6B58;
}

QListWidget::item:hover {
    background: #EEF6F2;
}

QProgressBar {
    border: none;
    background: #D5E3DC;
    border-radius: 8px;
    text-align: center;
    color: #0F3D34;
    font-weight: 600;
    font-size: 12px;
    min-height: 18px;
    max-height: 18px;
}

QProgressBar::chunk {
    background: qlineargradient(
        x1:0, y1:0, x2:1, y2:0,
        stop:0 #1B6B58,
        stop:1 #3A9B7A
    );
    border-radius: 8px;
}

QCheckBox {
    font-size: 15px;
    color: #1E2F2A;
    spacing: 10px;
}

QTextEdit, QPlainTextEdit {
    background: white;
    border: 1px solid #C9D8D1;
    border-radius: 10px;
    padding: 10px;
    font-size: 14px;
    color: #1E2F2A;
}

QScrollArea {
    border: none;
    background: transparent;
}

QScrollBar:vertical {
    background: transparent;
    width: 10px;
    margin: 4px;
}

QScrollBar::handle:vertical {
    background: #B5CBC2;
    border-radius: 5px;
    min-height: 30px;
}

QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {
    height: 0;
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
    border: 2px solid #1B6B58;
    background: white;
}}

QCheckBox::indicator:checked {{
    background: #1B6B58;
    border: 2px solid #1B6B58;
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
