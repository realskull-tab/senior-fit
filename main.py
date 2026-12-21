#!/usr/bin/env python3
"""Senior Fit Daily — gentle daily fitness for adults around 70."""

from __future__ import annotations

import sys
import threading
from datetime import date, datetime, timedelta
from pathlib import Path

from PySide6.QtCore import QObject, QRectF, Qt, QTimer, Signal
from PySide6.QtGui import (
    QColor,
    QFont,
    QIcon,
    QKeySequence,
    QPainter,
    QPen,
    QPixmap,
    QShortcut,
)
from PySide6.QtWidgets import (
    QApplication,
    QCheckBox,
    QFrame,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QMessageBox,
    QProgressBar,
    QPushButton,
    QScrollArea,
    QSizePolicy,
    QStackedWidget,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

from assets import sounds
from assets.program_data import (
    CATEGORY_COLORS,
    HYDRATION_CUES,
    SAFETY_TIPS,
    DayProgram,
    Exercise,
    program_for_weekday,
    total_active_seconds,
)
from assets.storage import (
    get_day_state,
    get_large_text,
    get_note,
    get_sound_enabled,
    mark_all_exercises_and_finish,
    mark_day_finished,
    mark_exercise_done,
    save_note,
    set_large_text,
    set_sound_enabled,
    streak_count,
    today_key,
    week_completion_map,
)
from assets.styles import build_stylesheet
from assets.updater import (
    StagedUpdate,
    check_and_stage_update,
    launch_install_helper,
    log_updater,
)
from assets.version import APP_VERSION


WEEKDAY_NAMES = (
    "Monday",
    "Tuesday",
    "Wednesday",
    "Thursday",
    "Friday",
    "Saturday",
    "Sunday",
)
WEEKDAY_SHORT = ("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun")

# Soft background tints paired with CATEGORY_COLORS for accessible category pills.
CATEGORY_TINTS = {
    "balance": "#E3F2F0",
    "strength": "#E4EEF5",
    "stretch": "#EDF2E1",
    "cardio": "#F7E9E3",
    "breath": "#ECE8F4",
    "warm-up": "#E3F2EC",
    "cool-down": "#E6EFF5",
}


def format_duration(seconds: int) -> str:
    m, s = divmod(max(0, seconds), 60)
    return f"{m:02d}:{s:02d}"


def minutes_label(seconds: int) -> str:
    mins = max(1, round(seconds / 60))
    return f"~{mins} min"


def streak_label(days: int) -> str:
    return f"{days} day" if days == 1 else f"{days} days"


def _set_prop(widget: QWidget, name: str, value: object) -> None:
    """Update a Qt dynamic property and re-polish the widget for QSS."""
    widget.setProperty(name, value)
    style = widget.style()
    if style is not None:
        style.unpolish(widget)
        style.polish(widget)
    widget.update()


def _style_category_pill(
    label: QLabel,
    category: str,
    large_text: bool | None = None,
) -> None:
    """Apply accessible tinted pill styling that scales cleanly in Large Text."""
    key = category.lower().strip()
    fg = CATEGORY_COLORS.get(key, "#145344")
    bg = CATEGORY_TINTS.get(key, "#E3F2EC")
    is_large = get_large_text() if large_text is None else large_text
    font_px = 17 if is_large else 13
    label.setText(category.title())
    label.setStyleSheet(
        f"background: {bg}; color: {fg}; border-radius: 9px; "
        f"padding: 4px 11px; font-size: {font_px}px; font-weight: 700;"
    )


class Panel(QFrame):
    def __init__(self, object_name: str = "panel", parent=None):
        super().__init__(parent)
        self.setObjectName(object_name)
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)


class CircularTimerWidget(QWidget):
    """Crisp vector countdown ring for the Guided Workout Session."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self._remaining = 0
        self._total = 1
        self._accent = QColor("#165B4B")
        self._status_text = "Ready"
        self._large_text = get_large_text()
        self.setFixedSize(216, 216)

    def set_state(
        self,
        remaining: int,
        total: int,
        *,
        accent_hex: str = "#165B4B",
        status_text: str = "Ready",
        large_text: bool | None = None,
    ) -> None:
        self._remaining = max(0, remaining)
        self._total = max(1, total)
        self._accent = QColor(accent_hex)
        self._status_text = status_text
        if large_text is not None:
            self._large_text = large_text
        self.update()

    def set_large_text(self, enabled: bool) -> None:
        self._large_text = enabled
        self.update()

    def paintEvent(self, event) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        side = min(self.width(), self.height())
        stroke = 12
        margin = stroke / 2 + 6
        rect = QRectF(
            (self.width() - side) / 2 + margin,
            (self.height() - side) / 2 + margin,
            side - 2 * margin,
            side - 2 * margin,
        )

        # Soft white disk inside the ring
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor("#FFFFFF"))
        painter.drawEllipse(rect)

        # Outer neutral track
        track_pen = QPen(QColor("#E5E0D5"), stroke)
        track_pen.setCapStyle(Qt.PenCapStyle.RoundCap)
        painter.setPen(track_pen)
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.drawEllipse(rect)

        # Remaining fraction arc (clockwise from 12 o'clock)
        fraction = max(0.0, min(1.0, self._remaining / self._total))
        if fraction > 0:
            arc_pen = QPen(self._accent, stroke)
            arc_pen.setCapStyle(Qt.PenCapStyle.RoundCap)
            painter.setPen(arc_pen)
            painter.drawArc(rect, 90 * 16, int(-round(fraction * 360 * 16)))

        # Center countdown text (monospace so digits never jitter each second)
        time_font = QFont("SF Mono")
        time_font.setStyleHint(QFont.StyleHint.Monospace)
        time_font.setPixelSize(42 if self._large_text else 36)
        time_font.setWeight(QFont.Weight.Bold)
        painter.setFont(time_font)
        painter.setPen(QColor("#14221E"))
        time_rect = QRectF(
            rect.left(),
            rect.top() + rect.height() * 0.27,
            rect.width(),
            rect.height() * 0.34,
        )
        painter.drawText(
            time_rect,
            Qt.AlignmentFlag.AlignCenter,
            format_duration(self._remaining),
        )

        # Subtle status caption beneath time
        status_font = QFont(self.font())
        status_font.setPixelSize(16 if self._large_text else 13)
        status_font.setWeight(QFont.Weight.DemiBold)
        painter.setFont(status_font)
        painter.setPen(QColor("#5C6B65"))
        status_rect = QRectF(
            rect.left(),
            rect.top() + rect.height() * 0.62,
            rect.width(),
            rect.height() * 0.18,
        )
        painter.drawText(
            status_rect,
            Qt.AlignmentFlag.AlignCenter,
            self._status_text,
        )
        painter.end()


class MovementCard(QFrame):
    """Clickable exercise card with an inline quick-check circle."""

    opened = Signal(int)
    toggled = Signal(int, bool)

    def __init__(
        self,
        index: int,
        exercise: Exercise,
        done: bool,
        parent=None,
    ):
        super().__init__(parent)
        self._index = index
        self._exercise = exercise
        self._done = done
        self.setObjectName("moveCard")
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self.setCursor(Qt.PointingHandCursor)

        layout = QHBoxLayout(self)
        layout.setContentsMargins(16, 14, 16, 14)
        layout.setSpacing(14)

        self.check_btn = QPushButton("✓" if done else "")
        self.check_btn.setObjectName("checkCircle")
        self.check_btn.setCursor(Qt.PointingHandCursor)
        self.check_btn.setToolTip(
            "Mark movement incomplete" if done else "Mark movement complete"
        )
        self.check_btn.clicked.connect(self._on_check_clicked)
        layout.addWidget(self.check_btn, 0, Qt.AlignVCenter)

        text_col = QVBoxLayout()
        text_col.setContentsMargins(0, 0, 0, 0)
        text_col.setSpacing(3)

        self.title_label = QLabel(exercise.name)
        self.title_label.setObjectName("moveTitle")
        self.title_label.setWordWrap(True)
        self.title_label.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Preferred)

        self.meta_label = QLabel(
            f"{exercise.reps}  ·  {format_duration(exercise.duration_sec)}"
        )
        self.meta_label.setObjectName("moveMeta")
        self.meta_label.setWordWrap(True)
        self.meta_label.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Preferred)

        text_col.addWidget(self.title_label)
        text_col.addWidget(self.meta_label)
        layout.addLayout(text_col, 1)

        self.category_pill = QLabel()
        self.category_pill.setObjectName("categoryPill")
        self.category_pill.setSizePolicy(QSizePolicy.Maximum, QSizePolicy.Maximum)
        _style_category_pill(self.category_pill, exercise.category)
        layout.addWidget(self.category_pill, 0, Qt.AlignVCenter)

        chevron = QLabel("›")
        chevron.setObjectName("chevron")
        layout.addWidget(chevron, 0, Qt.AlignVCenter)

        self._apply_done_state()

    def _apply_done_state(self) -> None:
        self.check_btn.setText("✓" if self._done else "")
        self.check_btn.setToolTip(
            "Mark movement incomplete" if self._done else "Mark movement complete"
        )
        _set_prop(self, "done", self._done)
        _set_prop(self.check_btn, "done", self._done)
        _set_prop(self.title_label, "done", self._done)

    def refresh_pill_scale(self, large_text: bool) -> None:
        _style_category_pill(self.category_pill, self._exercise.category, large_text)

    def _on_check_clicked(self) -> None:
        self._done = not self._done
        self._apply_done_state()
        self.toggled.emit(self._index, self._done)

    def mouseReleaseEvent(self, event) -> None:
        if (
            event.button() == Qt.MouseButton.LeftButton
            and self.rect().contains(event.position().toPoint())
        ):
            self.opened.emit(self._index)
        super().mouseReleaseEvent(event)


class CompletionView(QWidget):
    """Celebration screen after a workout with journaling."""

    done = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self._day_key = today_key()
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 8, 0, 12)
        root.setSpacing(18)

        header_card = Panel()
        header_layout = QVBoxLayout(header_card)
        header_layout.setContentsMargins(24, 24, 24, 24)
        header_layout.setSpacing(8)

        self.celebrate = QLabel("Session Complete!")
        self.celebrate.setObjectName("celebrateTitle")
        self.celebrate.setAlignment(Qt.AlignCenter)
        self.celebrate.setWordWrap(True)
        header_layout.addWidget(self.celebrate)

        self.subtitle = QLabel("Well done — every gentle step keeps you moving well.")
        self.subtitle.setObjectName("subhead")
        self.subtitle.setAlignment(Qt.AlignCenter)
        self.subtitle.setWordWrap(True)
        header_layout.addWidget(self.subtitle)
        root.addWidget(header_card)

        stats_box = Panel()
        stats_layout = QHBoxLayout(stats_box)
        stats_layout.setContentsMargins(20, 18, 20, 18)
        stats_layout.setSpacing(12)

        self.stat_moves = QLabel()
        self.stat_moves.setObjectName("statValue")
        self.stat_moves.setAlignment(Qt.AlignCenter)

        self.stat_time = QLabel()
        self.stat_time.setObjectName("statValue")
        self.stat_time.setAlignment(Qt.AlignCenter)

        self.stat_streak = QLabel()
        self.stat_streak.setObjectName("streakValue")
        self.stat_streak.setAlignment(Qt.AlignCenter)

        for w, lab in [
            (self.stat_moves, "Movements"),
            (self.stat_time, "Session time"),
            (self.stat_streak, "Day streak"),
        ]:
            col = QVBoxLayout()
            col.setSpacing(4)
            col.addWidget(w)
            caption = QLabel(lab)
            caption.setObjectName("statLabel")
            caption.setAlignment(Qt.AlignCenter)
            caption.setWordWrap(True)
            col.addWidget(caption)
            stats_layout.addLayout(col, 1)

        root.addWidget(stats_box)

        journal_card = Panel()
        j_layout = QVBoxLayout(journal_card)
        j_layout.setContentsMargins(22, 20, 22, 20)
        j_layout.setSpacing(10)

        journal_label = QLabel("Workout Journal")
        journal_label.setObjectName("headline")
        j_layout.addWidget(journal_label)

        sub = QLabel("How did you feel today? Any stiffness, comfort, or small wins?")
        sub.setObjectName("subhead")
        sub.setWordWrap(True)
        j_layout.addWidget(sub)

        self.note_edit = QTextEdit()
        self.note_edit.setPlaceholderText("Today I felt...")
        self.note_edit.setMinimumHeight(130)
        j_layout.addWidget(self.note_edit)
        root.addWidget(journal_card)

        btn_row = QHBoxLayout()
        btn_row.addStretch()
        self.finish_btn = QPushButton("Save & Return to Today")
        self.finish_btn.setObjectName("primaryLarge")
        self.finish_btn.setCursor(Qt.PointingHandCursor)
        self.finish_btn.clicked.connect(self._on_finish)
        btn_row.addWidget(self.finish_btn)
        btn_row.addStretch()
        root.addLayout(btn_row)
        root.addStretch()

    def set_stats(
        self,
        moves_done: int,
        total_moves: int,
        seconds: int,
        streak: int,
        *,
        day_key: str | None = None,
        title: str = "Session Complete!",
    ) -> None:
        self._day_key = day_key or today_key()
        self.celebrate.setText(title)
        if title == "Workout Journal":
            self.subtitle.setText(
                "Jot down a quick note about how your body feels today."
            )
        else:
            self.subtitle.setText(
                "Well done — every gentle step keeps you strong and steady."
            )
        self.stat_moves.setText(f"{moves_done}/{total_moves}")
        self.stat_time.setText(minutes_label(seconds))
        self.stat_streak.setText(streak_label(streak))
        self.note_edit.setPlainText(get_note(self._day_key))

    def _on_finish(self) -> None:
        save_note(self._day_key, self.note_edit.toPlainText())
        self.done.emit()


class ExerciseSession(QWidget):
    """Distraction-free guided timer session for warm-up, exercises, and cool-down."""

    finished = Signal()
    exit_requested = Signal()

    def __init__(
        self,
        program: DayProgram,
        day_key: str | None = None,
        parent=None,
    ):
        super().__init__(parent)
        self.program = program
        self._day_key = day_key or today_key()
        # (phase_label, category_key, title, reps, seconds, detail, tip, exercise_index)
        self._steps: list[tuple[str, str, str, str, int, str, str, int | None]] = []
        self._steps.append(
            (
                "Warm-up",
                "warm-up",
                "Gentle Warm-Up",
                f"About {minutes_label(program.warm_up_sec)}",
                program.warm_up_sec,
                "March seated, roll shoulders, and breathe easily. "
                "Wake the body gently before the main movements.",
                "Use a sturdy chair and keep movements slow and comfortable.",
                None,
            )
        )
        for i, ex in enumerate(program.exercises):
            self._steps.append(
                (
                    ex.category.title(),
                    ex.category,
                    ex.name,
                    ex.reps,
                    ex.duration_sec,
                    ex.how_to,
                    ex.tip,
                    i,
                )
            )
        self._steps.append(
            (
                "Cool-down",
                "cool-down",
                "Cool Down & Breathe",
                f"About {minutes_label(program.cool_down_sec)}",
                program.cool_down_sec,
                "Slow your pace. Soft neck rolls and easy breathing. "
                "Sip water when you finish.",
                "Rest quietly for a minute if you feel warm or tired.",
                None,
            )
        )

        self._index = 0
        self._remaining = self._steps[0][4]
        self._running = False

        self._timer = QTimer(self)
        self._timer.setInterval(1000)
        self._timer.timeout.connect(self._tick)

        root = QVBoxLayout(self)
        root.setContentsMargins(0, 6, 0, 12)
        root.setSpacing(14)

        # Top focus header
        top = QHBoxLayout()
        top.setSpacing(12)
        self.exit_btn = QPushButton("← Exit Session")
        self.exit_btn.setObjectName("subtleBtn")
        self.exit_btn.setCursor(Qt.PointingHandCursor)
        self.exit_btn.setToolTip("Return to Today (Esc)")
        self.exit_btn.clicked.connect(self.exit_requested.emit)

        self.program_label = QLabel(program.title)
        self.program_label.setObjectName("muted")
        self.program_label.setWordWrap(True)

        self.step_pill = QLabel()
        self.step_pill.setObjectName("statusPill")
        self.step_pill.setSizePolicy(QSizePolicy.Maximum, QSizePolicy.Maximum)

        top.addWidget(self.exit_btn)
        top.addWidget(self.program_label, 1)
        top.addWidget(self.step_pill)
        root.addLayout(top)

        self.overall_progress = QProgressBar()
        self.overall_progress.setMaximum(len(self._steps))
        self.overall_progress.setTextVisible(False)
        root.addWidget(self.overall_progress)

        # Main two-column movement card (circular timer on left, instructions on right)
        main_card = Panel()
        main_layout = QHBoxLayout(main_card)
        main_layout.setContentsMargins(24, 22, 24, 22)
        main_layout.setSpacing(24)

        left_col = QVBoxLayout()
        left_col.setAlignment(Qt.AlignCenter)
        left_col.setSpacing(10)
        self.timer_ring = CircularTimerWidget()
        left_col.addWidget(self.timer_ring, 0, Qt.AlignCenter)

        self.reps_caption = QLabel()
        self.reps_caption.setObjectName("muted")
        self.reps_caption.setAlignment(Qt.AlignCenter)
        self.reps_caption.setWordWrap(True)
        left_col.addWidget(self.reps_caption)
        main_layout.addLayout(left_col, 0)

        right_col = QVBoxLayout()
        right_col.setSpacing(12)

        self.phase_pill = QLabel()
        self.phase_pill.setObjectName("categoryPill")
        self.phase_pill.setSizePolicy(QSizePolicy.Maximum, QSizePolicy.Maximum)
        right_col.addWidget(self.phase_pill, 0, Qt.AlignLeft)

        self.title = QLabel()
        self.title.setObjectName("exerciseTitle")
        self.title.setWordWrap(True)
        self.title.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Preferred)
        right_col.addWidget(self.title)

        self.instruction = QLabel()
        self.instruction.setObjectName("instruction")
        self.instruction.setWordWrap(True)
        self.instruction.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Preferred)
        right_col.addWidget(self.instruction)

        self.tip_box = Panel("safetyBanner")
        tip_layout = QVBoxLayout(self.tip_box)
        tip_layout.setContentsMargins(14, 11, 14, 11)
        tip_layout.setSpacing(2)
        self.tip_label = QLabel()
        self.tip_label.setObjectName("tipText")
        self.tip_label.setWordWrap(True)
        self.tip_label.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Preferred)
        tip_layout.addWidget(self.tip_label)
        right_col.addWidget(self.tip_box)
        right_col.addStretch()

        main_layout.addLayout(right_col, 1)
        root.addWidget(main_card)

        # Quiet "Up next" bar
        up_next_box = Panel("softPanel")
        up_layout = QHBoxLayout(up_next_box)
        up_layout.setContentsMargins(16, 10, 16, 10)
        self.up_next_label = QLabel()
        self.up_next_label.setObjectName("upNext")
        self.up_next_label.setWordWrap(True)
        up_layout.addWidget(self.up_next_label)
        root.addWidget(up_next_box)

        # Spacious two-row controls so nothing clips at 820×600 in Large Text
        primary_row = QHBoxLayout()
        primary_row.setSpacing(14)
        primary_row.addStretch()

        self.toggle_btn = QPushButton("Start Timer")
        self.toggle_btn.setObjectName("primaryLarge")
        self.toggle_btn.setCursor(Qt.PointingHandCursor)
        self.toggle_btn.setMinimumWidth(185)
        self.toggle_btn.setToolTip("Start or pause timer (Space)")
        self.toggle_btn.clicked.connect(self._toggle)

        self.next_btn = QPushButton("Next Movement →")
        self.next_btn.setObjectName("secondary")
        self.next_btn.setCursor(Qt.PointingHandCursor)
        self.next_btn.setMinimumWidth(195)
        self.next_btn.setToolTip("Mark complete and advance (Right arrow)")
        self.next_btn.clicked.connect(lambda: self._next_step(mark_done=True))

        primary_row.addWidget(self.toggle_btn)
        primary_row.addWidget(self.next_btn)
        primary_row.addStretch()
        root.addLayout(primary_row)

        secondary_row = QHBoxLayout()
        secondary_row.setSpacing(12)
        secondary_row.addStretch()

        self.prev_btn = QPushButton("← Previous")
        self.prev_btn.setObjectName("subtleBtn")
        self.prev_btn.setCursor(Qt.PointingHandCursor)
        self.prev_btn.setToolTip("Previous step (Left arrow)")
        self.prev_btn.clicked.connect(self._prev_step)

        self.skip_btn = QPushButton("Skip Step")
        self.skip_btn.setObjectName("subtleBtn")
        self.skip_btn.setCursor(Qt.PointingHandCursor)
        self.skip_btn.setToolTip("Skip this step without marking it complete")
        self.skip_btn.clicked.connect(self._skip)

        secondary_row.addWidget(self.prev_btn)
        secondary_row.addWidget(self.skip_btn)
        secondary_row.addStretch()
        root.addLayout(secondary_row)
        root.addStretch()

        self._shortcut_toggle = QShortcut(
            QKeySequence(Qt.Key.Key_Space),
            self,
            context=Qt.ShortcutContext.WidgetWithChildrenShortcut,
        )
        self._shortcut_toggle.activated.connect(self._toggle)

        self._shortcut_prev = QShortcut(
            QKeySequence(Qt.Key.Key_Left),
            self,
            context=Qt.ShortcutContext.WidgetWithChildrenShortcut,
        )
        self._shortcut_prev.activated.connect(self._prev_step)

        self._shortcut_next = QShortcut(
            QKeySequence(Qt.Key.Key_Right),
            self,
            context=Qt.ShortcutContext.WidgetWithChildrenShortcut,
        )
        self._shortcut_next.activated.connect(lambda: self._next_step(mark_done=True))

        self._shortcut_back = QShortcut(
            QKeySequence(Qt.Key.Key_Escape),
            self,
            context=Qt.ShortcutContext.WidgetWithChildrenShortcut,
        )
        self._shortcut_back.activated.connect(self.exit_requested.emit)

        self._refresh()

    @property
    def day_key(self) -> str:
        return self._day_key

    def is_running(self) -> bool:
        return self._running

    def stop(self) -> None:
        self._timer.stop()
        self._running = False
        self._refresh()

    def refresh_large_text(self, enabled: bool) -> None:
        self.timer_ring.set_large_text(enabled)
        self._refresh()

    def _refresh(self) -> None:
        phase, cat_key, title, reps, total, detail, tip, _ex_i = self._steps[self._index]
        accent = CATEGORY_COLORS.get(cat_key, "#165B4B")
        _style_category_pill(self.phase_pill, phase)
        self.step_pill.setText(f"Step {self._index + 1} of {len(self._steps)}")
        self.overall_progress.setValue(self._index + 1)
        self.title.setText(title)
        self.reps_caption.setText(reps)
        self.instruction.setText(detail)
        if tip:
            self.tip_label.setText(f"Tip: {tip}")
            self.tip_box.setVisible(True)
        else:
            self.tip_box.setVisible(False)

        if self._running:
            status_text = "Active"
        elif self._remaining < total:
            status_text = "Paused"
        else:
            status_text = "Ready"

        self.timer_ring.set_state(
            self._remaining,
            total,
            accent_hex=accent,
            status_text=status_text,
            large_text=get_large_text(),
        )

        if self._index + 1 < len(self._steps):
            next_step = self._steps[self._index + 1]
            self.up_next_label.setText(
                f"Up next: {next_step[2]}  ·  {format_duration(next_step[4])}"
            )
        else:
            self.up_next_label.setText("Up next: Finish & Workout Journal")

        self.prev_btn.setEnabled(self._index > 0)
        self.next_btn.setText(
            "Finish Session ✓" if self._index == len(self._steps) - 1 else "Next Movement →"
        )
        self.toggle_btn.setText("Pause Timer" if self._running else "Start Timer")

    def _toggle(self) -> None:
        if self._running:
            self._timer.stop()
            self._running = False
            sounds.play_pause()
        else:
            self._timer.start()
            self._running = True
            sounds.play_start()
        self._refresh()

    def _tick(self) -> None:
        if self._remaining <= 0:
            self._complete_current_and_advance()
            return
        self._remaining -= 1
        self._refresh()

    def _mark_current_exercise(self) -> None:
        _, _, _, _, _, _, _, ex_i = self._steps[self._index]
        if ex_i is not None:
            mark_exercise_done(self._day_key, ex_i, True)

    def _finish_session(self) -> None:
        self._timer.stop()
        self._running = False
        mark_day_finished(self._day_key, True)
        self.finished.emit()

    def _complete_current_and_advance(self) -> None:
        sounds.play_timer_done()
        self._mark_current_exercise()
        if self._index >= len(self._steps) - 1:
            self._finish_session()
            return
        self._index += 1
        self._remaining = self._steps[self._index][4]
        self._refresh()

    def _next_step(self, mark_done: bool = True) -> None:
        sounds.play_step()
        if mark_done:
            self._mark_current_exercise()
        if self._index >= len(self._steps) - 1:
            self._finish_session()
            return
        self._index += 1
        self._remaining = self._steps[self._index][4]
        self._refresh()

    def _prev_step(self) -> None:
        if self._index <= 0:
            return
        sounds.play_step()
        self._index -= 1
        self._remaining = self._steps[self._index][4]
        self._refresh()

    def _skip(self) -> None:
        self._next_step(mark_done=False)


class TodayView(QWidget):
    start_requested = Signal()
    journal_requested = Signal()
    open_exercise = Signal(int)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.program: DayProgram | None = None
        self._day_key = today_key()
        self._cards: list[MovementCard] = []

        root = QVBoxLayout(self)
        root.setContentsMargins(0, 4, 0, 16)
        root.setSpacing(18)

        # Warm Botanical Hero Card
        self.hero = Panel("heroPanel")
        hero_layout = QVBoxLayout(self.hero)
        hero_layout.setContentsMargins(26, 24, 26, 24)
        hero_layout.setSpacing(10)

        self.date_chip = QLabel()
        self.date_chip.setObjectName("heroChip")
        self.date_chip.setSizePolicy(QSizePolicy.Maximum, QSizePolicy.Preferred)

        self.hero_title = QLabel()
        self.hero_title.setObjectName("heroTitle")
        self.hero_title.setWordWrap(True)

        self.hero_sub = QLabel()
        self.hero_sub.setObjectName("heroSub")
        self.hero_sub.setWordWrap(True)

        hero_btns = QHBoxLayout()
        hero_btns.setSpacing(10)

        self.start_btn = QPushButton("▶  Start Today's Session")
        self.start_btn.setObjectName("heroPrimary")
        self.start_btn.setCursor(Qt.PointingHandCursor)
        self.start_btn.clicked.connect(self.start_requested.emit)

        self.journal_btn = QPushButton("Journal")
        self.journal_btn.setObjectName("ghost")
        self.journal_btn.setCursor(Qt.PointingHandCursor)
        self.journal_btn.setToolTip("Open today's workout journal")
        self.journal_btn.clicked.connect(self.journal_requested.emit)

        self.done_btn = QPushButton("Mark Complete")
        self.done_btn.setObjectName("ghost")
        self.done_btn.setCursor(Qt.PointingHandCursor)
        self.done_btn.clicked.connect(self._mark_complete)

        hero_btns.addWidget(self.start_btn)
        hero_btns.addWidget(self.journal_btn)
        hero_btns.addWidget(self.done_btn)
        hero_btns.addStretch()

        hero_layout.addWidget(self.date_chip, 0, Qt.AlignLeft)
        hero_layout.addWidget(self.hero_title)
        hero_layout.addWidget(self.hero_sub)
        hero_layout.addSpacing(8)
        hero_layout.addLayout(hero_btns)
        root.addWidget(self.hero)

        # Stat tiles
        stats = QHBoxLayout()
        stats.setSpacing(12)
        self.stat_duration = self._make_stat("Duration")
        self.stat_moves = self._make_stat("Movements")
        self.stat_streak = self._make_stat("Streak", value_object_name="streakValue")
        self.stat_progress = self._make_stat("Completed")
        for w in (
            self.stat_duration[0],
            self.stat_moves[0],
            self.stat_streak[0],
            self.stat_progress[0],
        ):
            stats.addWidget(w, 1)
        root.addLayout(stats)

        self.day_progress = QProgressBar()
        self.day_progress.setFormat("%p% of today's movements done")
        root.addWidget(self.day_progress)

        # Movements section header
        list_head_col = QVBoxLayout()
        list_head_col.setSpacing(2)
        list_header = QLabel("Today's movements")
        list_header.setObjectName("headline")
        list_hint = QLabel(
            "Tap the circle to check a movement off, or tap a card to read how to do it."
        )
        list_hint.setObjectName("muted")
        list_hint.setWordWrap(True)
        list_head_col.addWidget(list_header)
        list_head_col.addWidget(list_hint)
        root.addLayout(list_head_col)

        # Interactive movement cards (single outer scroll — no nested QListWidget)
        self.cards_host = QVBoxLayout()
        self.cards_host.setSpacing(10)
        root.addLayout(self.cards_host)

        # Warm daily safety tip banner
        tip = Panel("safetyBanner")
        tip_layout = QVBoxLayout(tip)
        tip_layout.setContentsMargins(18, 14, 18, 14)
        tip_layout.setSpacing(4)
        tip_title = QLabel("Safety first")
        tip_title.setObjectName("sectionLabel")
        self.tip_body = QLabel(SAFETY_TIPS[0])
        self.tip_body.setObjectName("tipText")
        self.tip_body.setWordWrap(True)
        tip_layout.addWidget(tip_title)
        tip_layout.addWidget(self.tip_body)
        root.addWidget(tip)
        root.addStretch()

    def _make_stat(
        self,
        label: str,
        *,
        value_object_name: str = "statValue",
    ) -> tuple[QFrame, QLabel]:
        frame = Panel()
        layout = QVBoxLayout(frame)
        layout.setContentsMargins(16, 14, 16, 14)
        layout.setSpacing(2)
        value = QLabel("—")
        value.setObjectName(value_object_name)
        caption = QLabel(label)
        caption.setObjectName("statLabel")
        caption.setWordWrap(True)
        layout.addWidget(value)
        layout.addWidget(caption)
        return frame, value

    def refresh_large_text(self, enabled: bool) -> None:
        for card in self._cards:
            card.refresh_pill_scale(enabled)

    def _clear_cards(self) -> None:
        self._cards.clear()
        while self.cards_host.count():
            item = self.cards_host.takeAt(0)
            w = item.widget()
            if w is not None:
                w.deleteLater()

    def _update_summary(self) -> dict[str, object]:
        today = date.today()
        self._day_key = today.isoformat()
        weekday = today.weekday()
        self.program = program_for_weekday(weekday)
        total_sec = total_active_seconds(self.program)
        state = get_day_state(self._day_key)
        done_map = state.get("exercises", {})
        total = len(self.program.exercises)
        done_count = sum(1 for i in range(total) if done_map.get(str(i)))
        pct = int(100 * done_count / total) if total else 0

        self.date_chip.setText(
            f"{WEEKDAY_NAMES[weekday]}  ·  {today.strftime('%B %d, %Y')}"
        )
        self.hero_title.setText(self.program.title)
        self.hero_sub.setText(
            f"{self.program.focus} focus — {self.program.summary}"
        )
        self.stat_duration[1].setText(minutes_label(total_sec))
        self.stat_moves[1].setText(str(total))
        self.stat_streak[1].setText(streak_label(streak_count()))
        self.stat_progress[1].setText(f"{done_count}/{total}")
        self.day_progress.setValue(pct)

        tip_index = today.toordinal() % len(SAFETY_TIPS)
        self.tip_body.setText(SAFETY_TIPS[tip_index])

        if state.get("finished"):
            self.done_btn.setText("Day Complete ✓")
            self.done_btn.setEnabled(False)
        else:
            self.done_btn.setText("Mark Complete")
            self.done_btn.setEnabled(True)
        return state

    def refresh(self) -> None:
        state = self._update_summary()
        done_map = state.get("exercises", {})
        assert self.program is not None

        self._clear_cards()
        for i, ex in enumerate(self.program.exercises):
            done = bool(done_map.get(str(i)))
            card = MovementCard(i, ex, done)
            card.opened.connect(self.open_exercise.emit)
            card.toggled.connect(self._on_card_toggled)
            self._cards.append(card)
            self.cards_host.addWidget(card)

    def _on_card_toggled(self, index: int, done: bool) -> None:
        mark_exercise_done(self._day_key, index, done)
        if done:
            sounds.play_check()
        else:
            sounds.play_step()
        self._update_summary()

    def _mark_complete(self) -> None:
        if not self.program:
            return
        mark_all_exercises_and_finish(self._day_key, len(self.program.exercises))
        sounds.play_complete()
        self.refresh()


class DetailView(QWidget):
    back = Signal()
    toggled = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self._index = 0
        self._day_key = today_key()
        self._exercise: Exercise | None = None

        root = QVBoxLayout(self)
        root.setContentsMargins(0, 4, 0, 16)
        root.setSpacing(16)

        self.back_btn = QPushButton("← Back to Today")
        self.back_btn.setObjectName("subtleBtn")
        self.back_btn.setCursor(Qt.PointingHandCursor)
        self.back_btn.setSizePolicy(QSizePolicy.Maximum, QSizePolicy.Preferred)
        self.back_btn.clicked.connect(self.back.emit)
        root.addWidget(self.back_btn, 0, Qt.AlignLeft)

        card = Panel()
        card_layout = QVBoxLayout(card)
        card_layout.setContentsMargins(24, 22, 24, 22)
        card_layout.setSpacing(12)

        self.category = QLabel()
        self.category.setObjectName("categoryPill")
        self.category.setSizePolicy(QSizePolicy.Maximum, QSizePolicy.Maximum)
        card_layout.addWidget(self.category, 0, Qt.AlignLeft)

        self.title = QLabel()
        self.title.setObjectName("exerciseTitle")
        self.title.setWordWrap(True)
        card_layout.addWidget(self.title)

        self.reps = QLabel()
        self.reps.setObjectName("subhead")
        self.reps.setWordWrap(True)
        card_layout.addWidget(self.reps)

        divider = Panel("headerDivider")
        card_layout.addWidget(divider)

        how_title = QLabel("HOW TO DO IT")
        how_title.setObjectName("sectionLabel")
        self.how_body = QLabel()
        self.how_body.setObjectName("instruction")
        self.how_body.setWordWrap(True)
        card_layout.addWidget(how_title)
        card_layout.addWidget(self.how_body)

        tip_box = Panel("safetyBanner")
        tip_layout = QVBoxLayout(tip_box)
        tip_layout.setContentsMargins(16, 12, 16, 12)
        tip_layout.setSpacing(4)
        tip_title = QLabel("Form & safety tip")
        tip_title.setObjectName("sectionLabel")
        self.tip_body = QLabel()
        self.tip_body.setObjectName("tipText")
        self.tip_body.setWordWrap(True)
        tip_layout.addWidget(tip_title)
        tip_layout.addWidget(self.tip_body)
        card_layout.addWidget(tip_box)

        root.addWidget(card)

        check_panel = Panel("softPanel")
        check_layout = QHBoxLayout(check_panel)
        check_layout.setContentsMargins(20, 16, 20, 16)
        self.done_box = QCheckBox("I've completed this movement today")
        self.done_box.setCursor(Qt.PointingHandCursor)
        self.done_box.toggled.connect(self._on_toggle)
        check_layout.addWidget(self.done_box)
        root.addWidget(check_panel)
        root.addStretch()

    def show_exercise(
        self,
        index: int,
        exercise: Exercise,
        day_key: str | None = None,
    ) -> None:
        self._index = index
        self._day_key = day_key or today_key()
        self._exercise = exercise
        _style_category_pill(self.category, exercise.category)
        self.title.setText(exercise.name)
        self.reps.setText(
            f"{exercise.reps}  ·  about {format_duration(exercise.duration_sec)}"
        )
        self.how_body.setText(exercise.how_to)
        self.tip_body.setText(exercise.tip)
        state = get_day_state(self._day_key)
        done = bool(state.get("exercises", {}).get(str(index)))
        self.done_box.blockSignals(True)
        self.done_box.setChecked(done)
        self.done_box.blockSignals(False)

    def _on_toggle(self, checked: bool) -> None:
        mark_exercise_done(self._day_key, self._index, checked)
        if checked:
            sounds.play_check()
        else:
            sounds.play_step()
        self.toggled.emit()


class WeekView(QWidget):
    """Clean 7-day overview with visual completion strip and today highlight."""

    def __init__(self, parent=None):
        super().__init__(parent)
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 4, 0, 16)
        root.setSpacing(16)

        head = QVBoxLayout()
        head.setSpacing(4)
        title = QLabel("This week's plan")
        title.setObjectName("headline")
        sub = QLabel("A gentle rotation so every day has a clear purpose.")
        sub.setObjectName("subhead")
        sub.setWordWrap(True)
        head.addWidget(title)
        head.addWidget(sub)
        root.addLayout(head)

        # 7-day visual rhythm strip
        strip_card = Panel()
        strip_layout = QVBoxLayout(strip_card)
        strip_layout.setContentsMargins(20, 16, 20, 18)
        strip_layout.setSpacing(12)

        strip_head = QHBoxLayout()
        strip_title = QLabel("WEEKLY RHYTHM")
        strip_title.setObjectName("sectionLabel")
        self.week_summary_pill = QLabel("0 of 7 days done")
        self.week_summary_pill.setObjectName("statusPill")
        self.week_summary_pill.setSizePolicy(QSizePolicy.Maximum, QSizePolicy.Maximum)
        strip_head.addWidget(strip_title)
        strip_head.addStretch()
        strip_head.addWidget(self.week_summary_pill)
        strip_layout.addLayout(strip_head)

        self.strip_row = QHBoxLayout()
        self.strip_row.setSpacing(8)
        strip_layout.addLayout(self.strip_row)
        root.addWidget(strip_card)

        self.cards_host = QVBoxLayout()
        self.cards_host.setSpacing(10)
        root.addLayout(self.cards_host)
        root.addStretch()

    def _clear_layout(self, layout: QHBoxLayout | QVBoxLayout) -> None:
        while layout.count():
            item = layout.takeAt(0)
            w = item.widget()
            if w is not None:
                w.deleteLater()

    def refresh(self) -> None:
        self._clear_layout(self.strip_row)
        self._clear_layout(self.cards_host)

        today = date.today()
        monday = today - timedelta(days=today.weekday())
        keys = [(monday + timedelta(days=i)).isoformat() for i in range(7)]
        done_map = week_completion_map(keys)

        completed_days = sum(1 for k in keys if done_map.get(k))
        self.week_summary_pill.setText(f"{completed_days} of 7 days done")
        _set_prop(self.week_summary_pill, "done", completed_days > 0)

        for i in range(7):
            day = monday + timedelta(days=i)
            is_today = day == today
            is_done = bool(done_map.get(day.isoformat()))
            program = program_for_weekday(i)

            # Mini pill in the 7-day completion strip
            pill = Panel("weekPill")
            p_layout = QVBoxLayout(pill)
            p_layout.setContentsMargins(6, 10, 6, 10)
            p_layout.setSpacing(4)

            day_lbl = QLabel(WEEKDAY_SHORT[i])
            day_lbl.setObjectName("weekPillDay")
            day_lbl.setAlignment(Qt.AlignCenter)

            mark_lbl = QLabel("✓" if is_done else ("●" if is_today else "○"))
            mark_lbl.setObjectName("weekPillMark")
            mark_lbl.setAlignment(Qt.AlignCenter)

            p_layout.addWidget(day_lbl)
            p_layout.addWidget(mark_lbl)
            _set_prop(pill, "today", is_today)
            _set_prop(pill, "done", is_done)
            _set_prop(day_lbl, "done", is_done)
            _set_prop(mark_lbl, "today", is_today)
            _set_prop(mark_lbl, "done", is_done)
            self.strip_row.addWidget(pill, 1)

            # Clean non-expandable day overview card
            card = Panel("dayCard")
            layout = QHBoxLayout(card)
            layout.setContentsMargins(18, 15, 18, 15)
            layout.setSpacing(14)

            left = QVBoxLayout()
            left.setSpacing(3)
            day_name = QLabel(
                f"{WEEKDAY_NAMES[i]}  ·  Today" if is_today else WEEKDAY_NAMES[i]
            )
            day_name.setObjectName("moveTitle")
            day_name.setWordWrap(True)

            total_sec = total_active_seconds(program)
            focus = QLabel(
                f"{program.title}  —  {program.focus}  ({minutes_label(total_sec)})"
            )
            focus.setObjectName("moveMeta")
            focus.setWordWrap(True)

            left.addWidget(day_name)
            left.addWidget(focus)

            status_text = (
                "Done ✓" if is_done else ("Today" if is_today else "Planned")
            )
            status = QLabel(status_text)
            status.setObjectName("statusPill")
            status.setSizePolicy(QSizePolicy.Maximum, QSizePolicy.Maximum)
            _set_prop(status, "done", is_done)
            _set_prop(status, "today", is_today)

            layout.addLayout(left, 1)
            layout.addWidget(status, 0, Qt.AlignVCenter)
            _set_prop(card, "today", is_today)
            _set_prop(card, "done", is_done)
            self.cards_host.addWidget(card)


class TipsView(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 4, 0, 16)
        root.setSpacing(14)

        intro = Panel("safetyBanner")
        intro_layout = QVBoxLayout(intro)
        intro_layout.setContentsMargins(20, 18, 20, 18)
        intro_layout.setSpacing(6)

        title = QLabel("Stay safe & steady")
        title.setObjectName("headline")
        sub = QLabel(
            "General wellness guidance for adults around 70. "
            "It is not a medical prescription — ask your clinician when unsure."
        )
        sub.setObjectName("tipText")
        sub.setWordWrap(True)
        intro_layout.addWidget(title)
        intro_layout.addWidget(sub)
        root.addWidget(intro)

        for idx, tip in enumerate(SAFETY_TIPS, start=1):
            card = Panel()
            lay = QHBoxLayout(card)
            lay.setContentsMargins(18, 14, 18, 14)
            lay.setSpacing(14)

            num = QLabel(str(idx))
            num.setObjectName("statusPill")
            num.setAlignment(Qt.AlignCenter)
            num.setSizePolicy(QSizePolicy.Maximum, QSizePolicy.Maximum)
            _set_prop(num, "done", True)

            label = QLabel(tip)
            label.setWordWrap(True)
            label.setObjectName("instruction")
            label.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Preferred)

            lay.addWidget(num, 0, Qt.AlignTop)
            lay.addWidget(label, 1)
            root.addWidget(card)

        hydro = Panel("softPanel")
        h_layout = QVBoxLayout(hydro)
        h_layout.setContentsMargins(20, 16, 20, 16)
        h_layout.setSpacing(6)
        h_title = QLabel("Hydration cues")
        h_title.setObjectName("headline")
        h_layout.addWidget(h_title)
        for cue in HYDRATION_CUES:
            c = QLabel(f"•  {cue}")
            c.setObjectName("subhead")
            c.setWordWrap(True)
            h_layout.addWidget(c)
        root.addWidget(hydro)
        root.addStretch()


class _UpdateBridge(QObject):
    """Thread-safe signal bridge from the background update worker to MainWindow."""

    update_ready = Signal(object)


class UpdatingView(QWidget):
    """Calm full-page notice shown briefly while applying an automatic update."""

    def __init__(self, parent=None):
        super().__init__(parent)
        root = QVBoxLayout(self)
        root.setContentsMargins(24, 48, 24, 40)
        root.setSpacing(20)
        root.addStretch()

        card = Panel()
        card_layout = QVBoxLayout(card)
        card_layout.setContentsMargins(32, 32, 32, 32)
        card_layout.setSpacing(16)

        self.title = QLabel("Updating Senior Fit Daily")
        self.title.setObjectName("celebrateTitle")
        self.title.setAlignment(Qt.AlignCenter)
        self.title.setWordWrap(True)
        card_layout.addWidget(self.title)

        self.message = QLabel(
            "Installing the newest version. The app will reopen in a moment."
        )
        self.message.setObjectName("instruction")
        self.message.setAlignment(Qt.AlignCenter)
        self.message.setWordWrap(True)
        card_layout.addWidget(self.message)

        bar = QProgressBar()
        bar.setRange(0, 0)
        bar.setTextVisible(False)
        card_layout.addWidget(bar)

        root.addWidget(card)
        root.addStretch()

    def set_version(self, version: str) -> None:
        self.message.setText(
            f"Installing version {version}. The app will reopen in a moment."
        )


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Senior Fit Daily")
        self.resize(980, 740)
        self.setMinimumSize(820, 600)

        central = QWidget()
        central.setObjectName("central")
        self.setCentralWidget(central)
        outer = QVBoxLayout(central)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)

        # Two-row top header (hidden during distraction-free workout sessions & updates)
        self.top_header = Panel("topHeader")
        header_layout = QVBoxLayout(self.top_header)
        header_layout.setContentsMargins(24, 14, 24, 12)
        header_layout.setSpacing(10)

        # Row 1: Logo + brand/clock on left, accessibility toggles on right
        top_row = QHBoxLayout()
        top_row.setSpacing(12)

        logo_path = app_asset_path("senior_fit_logo.png")
        if logo_path is not None:
            logo_lbl = QLabel()
            pix = QPixmap(str(logo_path))
            if not pix.isNull():
                logo_lbl.setPixmap(
                    pix.scaled(
                        38,
                        38,
                        Qt.AspectRatioMode.KeepAspectRatio,
                        Qt.TransformationMode.SmoothTransformation,
                    )
                )
                top_row.addWidget(logo_lbl, 0, Qt.AlignVCenter)

        brand_col = QVBoxLayout()
        brand_col.setContentsMargins(0, 0, 0, 0)
        brand_col.setSpacing(1)
        brand = QLabel("Senior Fit Daily")
        brand.setObjectName("brand")
        self.clock = QLabel()
        self.clock.setObjectName("brandSub")
        brand_col.addWidget(brand)
        brand_col.addWidget(self.clock)
        top_row.addLayout(brand_col)
        top_row.addStretch()

        self.large_text_box = QCheckBox("Large text")
        self.large_text_box.setCursor(Qt.PointingHandCursor)
        self.large_text_box.setChecked(get_large_text())
        self.large_text_box.toggled.connect(self._toggle_large_text)

        self.sound_box = QCheckBox("Sound cues")
        self.sound_box.setCursor(Qt.PointingHandCursor)
        self.sound_box.setChecked(get_sound_enabled())
        self.sound_box.toggled.connect(self._toggle_sound)

        top_row.addWidget(self.large_text_box)
        top_row.addSpacing(12)
        top_row.addWidget(self.sound_box)
        header_layout.addLayout(top_row)

        header_layout.addWidget(Panel("headerDivider"))

        # Row 2: Three unmistakable navigation tabs + quiet version caption
        nav_row = QHBoxLayout()
        nav_row.setSpacing(8)
        self.nav_today = self._nav("Today")
        self.nav_week = self._nav("Week Plan")
        self.nav_tips = self._nav("Safety Tips")
        for btn in (self.nav_today, self.nav_week, self.nav_tips):
            nav_row.addWidget(btn)
        nav_row.addStretch()

        self.version_label = QLabel(f"Version {APP_VERSION}")
        self.version_label.setObjectName("muted")
        nav_row.addWidget(self.version_label, 0, Qt.AlignVCenter)
        header_layout.addLayout(nav_row)

        outer.addWidget(self.top_header)

        # Full-width main stack
        self.stack = QStackedWidget()
        outer.addWidget(self.stack, 1)

        # Page 0: home (today, detail, completion, and on-demand session nested)
        self.home_stack = QStackedWidget()

        self.today_view = TodayView()
        self.detail_view = DetailView()
        self.completion_view = CompletionView()
        self.session_view: ExerciseSession | None = None  # created on demand
        self.session_scroll: QScrollArea | None = None

        self.home_stack.addWidget(self._wrap_scroll(self.today_view))  # 0
        self.home_stack.addWidget(self._wrap_scroll(self.detail_view))  # 1
        self.home_stack.addWidget(self._wrap_scroll(self.completion_view))  # 2

        self.week_view = WeekView()
        self.tips_view = TipsView()
        self.updating_view = UpdatingView()

        self.stack.addWidget(self.home_stack)
        self.stack.addWidget(self._wrap_scroll(self.week_view))
        self.stack.addWidget(self._wrap_scroll(self.tips_view))
        self.stack.addWidget(self._wrap_scroll(self.updating_view))

        self.nav_today.clicked.connect(lambda: self._show_page(0))
        self.nav_week.clicked.connect(lambda: self._show_page(1))
        self.nav_tips.clicked.connect(lambda: self._show_page(2))

        self.today_view.start_requested.connect(self._start_session)
        self.today_view.journal_requested.connect(self._open_journal)
        self.today_view.open_exercise.connect(self._open_detail)
        self.detail_view.back.connect(self._back_to_today)
        self.detail_view.toggled.connect(self.today_view.refresh)
        self.completion_view.done.connect(self._back_to_today)

        self._clock_timer = QTimer(self)
        self._clock_timer.setInterval(30_000)
        self._clock_timer.timeout.connect(self._update_clock)
        self._clock_timer.start()
        self._update_clock()

        self._pending_update: StagedUpdate | None = None
        self._update_install_launched = False
        self._update_bridge = _UpdateBridge(self)
        self._update_bridge.update_ready.connect(self._on_update_ready)
        QTimer.singleShot(1_500, self._start_update_check)

        self._show_page(0)
        self.refresh_all()

    def _wrap_scroll(self, widget: QWidget) -> QScrollArea:
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        wrap = QWidget()
        wrap.setObjectName("scrollCanvas")
        outer_row = QHBoxLayout(wrap)
        outer_row.setContentsMargins(24, 18, 24, 18)
        outer_row.setSpacing(0)

        # Cap max line width on wide monitors while staying 100% fluid at 820px
        widget.setMaximumWidth(920)
        widget.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Preferred)
        outer_row.addStretch()
        outer_row.addWidget(widget, 1)
        outer_row.addStretch()
        scroll.setWidget(wrap)
        return scroll

    def _nav(self, text: str) -> QPushButton:
        btn = QPushButton(text)
        btn.setObjectName("navTab")
        btn.setCursor(Qt.PointingHandCursor)
        btn.setProperty("active", False)
        return btn

    def _set_nav_active(self, active: QPushButton) -> None:
        for btn in (self.nav_today, self.nav_week, self.nav_tips):
            _set_prop(btn, "active", btn is active)

    def _is_session_active(self) -> bool:
        return (
            self.session_view is not None
            and self.stack.currentIndex() == 0
            and self.session_scroll is not None
            and self.home_stack.currentWidget() is self.session_scroll
        )

    def _confirm_leave_active_session(self) -> bool:
        if self.session_view is None:
            return True
        if self._is_session_active() and self.session_view.is_running():
            answer = QMessageBox.question(
                self,
                "Leave current session?",
                "Your timer is still running. Pause and leave this session?",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                QMessageBox.StandardButton.No,
            )
            if answer != QMessageBox.StandardButton.Yes:
                return False
        self.session_view.stop()
        return True

    def _show_page(self, index: int) -> None:
        if not self._confirm_leave_active_session():
            return
        if self.stack.currentIndex() != index:
            sounds.play_step()
        self.top_header.setVisible(True)
        self.stack.setCurrentIndex(index)
        mapping = {0: self.nav_today, 1: self.nav_week, 2: self.nav_tips}
        self._set_nav_active(mapping[index])
        if index == 0:
            self.home_stack.setCurrentIndex(0)
            self.today_view.refresh()
        elif index == 1:
            self.week_view.refresh()

    def _update_clock(self) -> None:
        now = datetime.now()
        self.clock.setText(
            f"{now.strftime('%A')}  ·  {now.strftime('%I:%M %p').lstrip('0')}"
        )

    def _toggle_large_text(self, enabled: bool) -> None:
        set_large_text(enabled)
        sounds.play_check() if enabled else sounds.play_step()
        app = QApplication.instance()
        if app is not None:
            app.setStyleSheet(_app_stylesheet(enabled))
        self.today_view.refresh_large_text(enabled)
        if self.session_view is not None:
            self.session_view.refresh_large_text(enabled)
        if (
            self.home_stack.currentIndex() == 1
            and self.detail_view._exercise is not None
        ):
            self.detail_view.show_exercise(
                self.detail_view._index,
                self.detail_view._exercise,
                day_key=self.detail_view._day_key,
            )

    def _toggle_sound(self, enabled: bool) -> None:
        set_sound_enabled(enabled)
        sounds.set_enabled(enabled)
        if enabled:
            sounds.preload()
            sounds.play_check()

    def refresh_all(self) -> None:
        self.today_view.refresh()
        self.week_view.refresh()

    def _open_detail(self, index: int) -> None:
        day_key = today_key()
        program = program_for_weekday(date.fromisoformat(day_key).weekday())
        sounds.play_step()
        self.detail_view.show_exercise(index, program.exercises[index], day_key=day_key)
        self.home_stack.setCurrentIndex(1)

    def _open_journal(self) -> None:
        day_key = today_key()
        program = program_for_weekday(date.fromisoformat(day_key).weekday())
        total_sec = total_active_seconds(program)
        total_moves = len(program.exercises)
        state = get_day_state(day_key)
        done_count = sum(
            1
            for i in range(total_moves)
            if state.get("exercises", {}).get(str(i))
        )
        sounds.play_step()
        self.completion_view.set_stats(
            done_count,
            total_moves,
            total_sec,
            streak_count(),
            day_key=day_key,
            title="Workout Journal",
        )
        self.home_stack.setCurrentIndex(2)

    def _back_to_today(self) -> None:
        self.top_header.setVisible(True)
        sounds.play_step()
        self.today_view.refresh()
        self.home_stack.setCurrentIndex(0)

    def _exit_session_requested(self) -> None:
        if not self._confirm_leave_active_session():
            return
        self._back_to_today()

    def _start_session(self) -> None:
        day_key = today_key()
        program = program_for_weekday(date.fromisoformat(day_key).weekday())
        if self.session_view is not None:
            self.session_view.stop()
            self.session_view = None
        if self.session_scroll is not None:
            self.home_stack.removeWidget(self.session_scroll)
            self.session_scroll.deleteLater()
            self.session_scroll = None

        sounds.play_start()
        self.top_header.setVisible(False)
        self.session_view = ExerciseSession(program, day_key=day_key)
        self.session_view.exit_requested.connect(self._exit_session_requested)
        self.session_view.finished.connect(self._session_finished)
        self.session_scroll = self._wrap_scroll(self.session_view)
        self.home_stack.addWidget(self.session_scroll)
        self.home_stack.setCurrentWidget(self.session_scroll)

    def _session_finished(self) -> None:
        sounds.play_complete()
        self.top_header.setVisible(True)
        day_key = self.session_view.day_key if self.session_view else today_key()
        program = program_for_weekday(date.fromisoformat(day_key).weekday())
        total_sec = total_active_seconds(program)
        total_moves = len(program.exercises)

        state = get_day_state(day_key)
        done_count = sum(
            1
            for i in range(total_moves)
            if state.get("exercises", {}).get(str(i))
        )
        streak = streak_count()

        self.completion_view.set_stats(
            done_count,
            total_moves,
            total_sec,
            streak,
            day_key=day_key,
            title="Session Complete!",
        )
        self.home_stack.setCurrentIndex(2)
        self.refresh_all()

    def _start_update_check(self) -> None:
        def _worker() -> None:
            staged = check_and_stage_update()
            if staged is not None:
                self._update_bridge.update_ready.emit(staged)

        threading.Thread(target=_worker, name="senior-fit-updater", daemon=True).start()

    def _on_update_ready(self, staged: StagedUpdate) -> None:
        self._pending_update = staged
        if self._is_session_active():
            log_updater(
                f"Update {staged.tag_name} ready; deferring install until app closes"
            )
            return
        self.top_header.setVisible(False)
        self.updating_view.set_version(staged.version)
        self.stack.setCurrentIndex(3)
        QTimer.singleShot(1_500, self._apply_update_and_restart)

    def _apply_update_and_restart(self) -> None:
        if self._pending_update is None or self._update_install_launched:
            return
        self._update_install_launched = True
        try:
            launch_install_helper(self._pending_update, relaunch=True)
        except Exception as exc:
            log_updater(f"Failed to launch update helper: {exc}")
            self._update_install_launched = False
            self.top_header.setVisible(True)
            self._show_page(0)
            return
        app = QApplication.instance()
        if app is not None:
            app.quit()

    def closeEvent(self, event) -> None:
        if self.session_view is not None:
            self.session_view.stop()
        if self._pending_update is not None and not self._update_install_launched:
            self._update_install_launched = True
            try:
                launch_install_helper(self._pending_update, relaunch=False)
            except Exception as exc:
                log_updater(f"Failed to launch update helper on quit: {exc}")
        super().closeEvent(event)


def app_asset_path(filename: str) -> Path | None:
    """Find an asset in source mode or inside a PyInstaller macOS app bundle."""
    module_dir = Path(__file__).resolve().parent
    frozen_dir = Path(getattr(sys, "_MEIPASS", module_dir)).resolve()

    candidates = (
        frozen_dir / "assets" / filename,
        module_dir / "assets" / filename,
        frozen_dir.parent / "Resources" / "assets" / filename,
        module_dir.parent / "Resources" / "assets" / filename,
    )

    for candidate in candidates:
        if candidate.is_file():
            return candidate
    return None


def _app_stylesheet(large_text: bool) -> str:
    return build_stylesheet(
        large_text=large_text,
        checkmark_path=app_asset_path("check_mark.png"),
    )


def make_app_icon() -> QIcon:
    """Load the app's real logo instead of drawing a temporary SF placeholder."""
    logo_path = app_asset_path("senior_fit_logo.png")
    return QIcon(str(logo_path)) if logo_path else QIcon()


def main() -> int:
    QApplication.setHighDpiScaleFactorRoundingPolicy(
        Qt.HighDpiScaleFactorRoundingPolicy.PassThrough
    )
    app = QApplication(sys.argv)
    app.setApplicationName("Senior Fit Daily")
    app.setStyle("Fusion")
    app.setStyleSheet(_app_stylesheet(get_large_text()))
    sounds.set_enabled(get_sound_enabled())
    sounds.preload()

    app_icon = make_app_icon()
    app.setWindowIcon(app_icon)

    window = MainWindow()
    window.setWindowIcon(app_icon)
    window.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
