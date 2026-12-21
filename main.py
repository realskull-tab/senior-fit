#!/usr/bin/env python3
"""Senior Fit Daily — gentle daily fitness for adults around 70."""

from __future__ import annotations

import sys
import threading
from datetime import date, datetime, timedelta
from pathlib import Path

from PySide6.QtCore import QObject, Qt, QTimer, Signal
from PySide6.QtGui import QIcon, QKeySequence, QShortcut
from PySide6.QtWidgets import (
    QApplication,
    QCheckBox,
    QFrame,
    QHBoxLayout,
    QLabel,
    QListWidget,
    QListWidgetItem,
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


def format_duration(seconds: int) -> str:
    m, s = divmod(max(0, seconds), 60)
    return f"{m:02d}:{s:02d}"


def minutes_label(seconds: int) -> str:
    mins = max(1, round(seconds / 60))
    return f"~{mins} min"


class Panel(QFrame):
    def __init__(self, object_name: str = "panel", parent=None):
        super().__init__(parent)
        self.setObjectName(object_name)


class CompletionView(QWidget):
    """Celebration screen after a workout with journaling."""

    done = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self._day_key = today_key()
        root = QVBoxLayout(self)
        root.setContentsMargins(40, 40, 40, 40)
        root.setSpacing(24)

        self.celebrate = QLabel("Session Complete!")
        self.celebrate.setObjectName("celebrateTitle")
        self.celebrate.setAlignment(Qt.AlignCenter)
        self.celebrate.setWordWrap(True)
        root.addWidget(self.celebrate)

        stats_box = Panel()
        stats_layout = QHBoxLayout(stats_box)
        stats_layout.setContentsMargins(20, 20, 20, 20)

        self.stat_moves = QLabel()
        self.stat_moves.setObjectName("statValue")
        self.stat_moves.setAlignment(Qt.AlignCenter)

        self.stat_time = QLabel()
        self.stat_time.setObjectName("statValue")
        self.stat_time.setAlignment(Qt.AlignCenter)

        self.stat_streak = QLabel()
        self.stat_streak.setObjectName("statValue")
        self.stat_streak.setAlignment(Qt.AlignCenter)

        for w, lab in [
            (self.stat_moves, "Movements"),
            (self.stat_time, "Time"),
            (self.stat_streak, "Streak"),
        ]:
            col = QVBoxLayout()
            col.addWidget(w)
            caption = QLabel(lab)
            caption.setObjectName("statLabel")
            caption.setAlignment(Qt.AlignCenter)
            col.addWidget(caption)
            stats_layout.addLayout(col, 1)

        root.addWidget(stats_box)

        journal_label = QLabel("Workout Journal")
        journal_label.setObjectName("headline")
        root.addWidget(journal_label)

        sub = QLabel("How did you feel? Any stiffness or successes?")
        sub.setObjectName("subhead")
        sub.setWordWrap(True)
        root.addWidget(sub)

        self.note_edit = QTextEdit()
        self.note_edit.setPlaceholderText("Today I felt...")
        self.note_edit.setMinimumHeight(120)
        root.addWidget(self.note_edit)

        root.addStretch()

        self.finish_btn = QPushButton("Save & Finish")
        self.finish_btn.clicked.connect(self._on_finish)
        root.addWidget(self.finish_btn, 0, Qt.AlignCenter)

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
        self.stat_moves.setText(f"{moves_done}/{total_moves}")
        self.stat_time.setText(minutes_label(seconds))
        self.stat_streak.setText(str(streak))
        self.note_edit.setPlainText(get_note(self._day_key))

    def _on_finish(self) -> None:
        save_note(self._day_key, self.note_edit.toPlainText())
        self.done.emit()


class ExerciseSession(QWidget):
    """Guided timer session for warm-up, exercises, and cool-down."""

    finished = Signal()
    closed = Signal()

    def __init__(
        self,
        program: DayProgram,
        day_key: str | None = None,
        parent=None,
    ):
        super().__init__(parent)
        self.program = program
        self._day_key = day_key or today_key()
        self._steps: list[tuple[str, str, int, str, str, int | None]] = []
        # (phase_label, title, seconds, detail, tip, exercise_index or None)
        self._steps.append(
            (
                "Warm-up",
                "Gentle Warm-Up",
                program.warm_up_sec,
                "March seated, roll shoulders, and breathe easily. "
                "Wake the body before the main work.",
                "Use a sturdy chair and keep movements slow and comfortable.",
                None,
            )
        )
        for i, ex in enumerate(program.exercises):
            self._steps.append(
                (ex.category.title(), ex.name, ex.duration_sec, ex.how_to, ex.tip, i)
            )
        self._steps.append(
            (
                "Cool-down",
                "Cool Down & Breathe",
                program.cool_down_sec,
                "Slow your pace. Soft neck rolls and easy breathing. "
                "Sip water when you finish.",
                "Rest quietly for a minute if you feel warm or tired.",
                None,
            )
        )

        self._index = 0
        self._remaining = self._steps[0][2]
        self._running = False

        self._timer = QTimer(self)
        self._timer.setInterval(1000)
        self._timer.timeout.connect(self._tick)

        root = QVBoxLayout(self)
        root.setContentsMargins(24, 24, 24, 24)
        root.setSpacing(16)

        top = QHBoxLayout()
        self.phase_label = QLabel()
        self.phase_label.setObjectName("muted")
        self.step_label = QLabel()
        self.step_label.setObjectName("muted")
        top.addWidget(self.phase_label)
        top.addStretch()
        top.addWidget(self.step_label)
        root.addLayout(top)

        self.title = QLabel()
        self.title.setObjectName("exerciseTitle")
        self.title.setWordWrap(True)
        root.addWidget(self.title)

        self.timer_display = QLabel()
        self.timer_display.setObjectName("timerDisplay")
        self.timer_display.setAlignment(Qt.AlignCenter)
        root.addWidget(self.timer_display)

        self.progress = QProgressBar()
        self.progress.setTextVisible(False)
        root.addWidget(self.progress)

        instr_panel = Panel()
        instr_layout = QVBoxLayout(instr_panel)
        instr_layout.setContentsMargins(18, 16, 18, 16)
        instr_layout.setSpacing(10)
        self.instruction = QLabel()
        self.instruction.setObjectName("instruction")
        self.instruction.setWordWrap(True)
        self.tip_label = QLabel()
        self.tip_label.setObjectName("subhead")
        self.tip_label.setWordWrap(True)
        instr_layout.addWidget(self.instruction)
        instr_layout.addWidget(self.tip_label)
        root.addWidget(instr_panel)

        root.addStretch()

        controls = QHBoxLayout()
        controls.setSpacing(10)

        self.back_btn = QPushButton("← Back")
        self.back_btn.setObjectName("secondary")
        self.back_btn.setToolTip("Return to Today (Esc)")
        self.back_btn.clicked.connect(self._go_back)

        self.prev_btn = QPushButton("Previous")
        self.prev_btn.setObjectName("secondary")
        self.prev_btn.setToolTip("Previous step (Left arrow)")
        self.prev_btn.clicked.connect(self._prev_step)

        self.toggle_btn = QPushButton("Start")
        self.toggle_btn.setToolTip("Start or pause timer (Space)")
        self.toggle_btn.clicked.connect(self._toggle)

        self.next_btn = QPushButton("Next →")
        self.next_btn.setToolTip("Mark complete and advance (Right arrow)")
        self.next_btn.clicked.connect(lambda: self._next_step(mark_done=True))

        self.skip_btn = QPushButton("Skip")
        self.skip_btn.setObjectName("secondary")
        self.skip_btn.setToolTip("Skip this step without marking it complete")
        self.skip_btn.clicked.connect(self._skip)

        controls.addWidget(self.back_btn)
        controls.addWidget(self.prev_btn)
        controls.addStretch()
        controls.addWidget(self.skip_btn)
        controls.addWidget(self.toggle_btn)
        controls.addWidget(self.next_btn)
        root.addLayout(controls)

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
        self._shortcut_back.activated.connect(self._go_back)

        self._refresh()

    @property
    def day_key(self) -> str:
        return self._day_key

    def is_running(self) -> bool:
        return self._running

    def stop(self) -> None:
        self._timer.stop()
        self._running = False
        self.toggle_btn.setText("Start")

    def _refresh(self) -> None:
        phase, title, total, detail, tip, _ex_i = self._steps[self._index]
        self.phase_label.setText(phase.upper())
        self.step_label.setText(f"Step {self._index + 1} of {len(self._steps)}")
        self.title.setText(title)
        self.instruction.setText(detail)
        if tip:
            self.tip_label.setText(f"Tip: {tip}")
            self.tip_label.setVisible(True)
        else:
            self.tip_label.setVisible(False)
        self.timer_display.setText(format_duration(self._remaining))
        self.progress.setMaximum(max(1, total))
        self.progress.setValue(max(0, total - self._remaining))
        self.prev_btn.setEnabled(self._index > 0)
        self.next_btn.setText(
            "Finish" if self._index == len(self._steps) - 1 else "Next →"
        )
        self.toggle_btn.setText("Pause" if self._running else "Start")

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
        _, _, _, _, _, ex_i = self._steps[self._index]
        if ex_i is not None:
            mark_exercise_done(self._day_key, ex_i, True)

    def _finish_session(self) -> None:
        self.stop()
        mark_day_finished(self._day_key, True)
        self.finished.emit()

    def _complete_current_and_advance(self) -> None:
        sounds.play_timer_done()
        self._mark_current_exercise()
        if self._index >= len(self._steps) - 1:
            self._finish_session()
            return
        self._index += 1
        self._remaining = self._steps[self._index][2]
        self._refresh()

    def _next_step(self, mark_done: bool = True) -> None:
        sounds.play_step()
        if mark_done:
            self._mark_current_exercise()
        if self._index >= len(self._steps) - 1:
            self._finish_session()
            return
        self._index += 1
        self._remaining = self._steps[self._index][2]
        self._refresh()

    def _prev_step(self) -> None:
        if self._index <= 0:
            return
        sounds.play_step()
        self._index -= 1
        self._remaining = self._steps[self._index][2]
        self._refresh()

    def _skip(self) -> None:
        self._next_step(mark_done=False)

    def _go_back(self) -> None:
        self.stop()
        self.closed.emit()


class TodayView(QWidget):
    start_requested = Signal()
    journal_requested = Signal()
    open_exercise = Signal(int)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.program: DayProgram | None = None

        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(16)

        self.hero = Panel("heroPanel")
        hero_layout = QVBoxLayout(self.hero)
        hero_layout.setContentsMargins(24, 22, 24, 22)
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
        self.start_btn = QPushButton("Start Today's Session")
        self.start_btn.setObjectName("ghost")
        self.start_btn.clicked.connect(self.start_requested.emit)
        self.done_btn = QPushButton("Mark Day Complete")
        self.done_btn.setObjectName("ghost")
        self.done_btn.clicked.connect(self._mark_complete)
        self.journal_btn = QPushButton("Journal")
        self.journal_btn.setObjectName("ghost")
        self.journal_btn.setToolTip("Open today's workout journal")
        self.journal_btn.clicked.connect(self.journal_requested.emit)
        hero_btns.addWidget(self.start_btn)
        hero_btns.addWidget(self.done_btn)
        hero_btns.addWidget(self.journal_btn)
        hero_btns.addStretch()

        hero_layout.addWidget(self.date_chip, 0, Qt.AlignLeft)
        hero_layout.addWidget(self.hero_title)
        hero_layout.addWidget(self.hero_sub)
        hero_layout.addSpacing(6)
        hero_layout.addLayout(hero_btns)
        root.addWidget(self.hero)

        stats = QHBoxLayout()
        stats.setSpacing(12)
        self.stat_duration = self._make_stat("Duration")
        self.stat_moves = self._make_stat("Movements")
        self.stat_streak = self._make_stat("Day streak")
        self.stat_progress = self._make_stat("Today")
        for w in (
            self.stat_duration[0],
            self.stat_moves[0],
            self.stat_streak[0],
            self.stat_progress[0],
        ):
            stats.addWidget(w)
        root.addLayout(stats)

        self.day_progress = QProgressBar()
        self.day_progress.setFormat("%p% of today's moves done")
        root.addWidget(self.day_progress)

        list_header = QLabel("Today's movements")
        list_header.setObjectName("headline")
        root.addWidget(list_header)

        self.list = QListWidget()
        self.list.itemClicked.connect(self._on_item)
        root.addWidget(self.list, 1)

        tip = Panel()
        tip_layout = QVBoxLayout(tip)
        tip_layout.setContentsMargins(16, 12, 16, 12)
        tip_title = QLabel("Safety first")
        tip_title.setObjectName("headline")
        self.tip_body = QLabel(SAFETY_TIPS[0])
        self.tip_body.setObjectName("subhead")
        self.tip_body.setWordWrap(True)
        tip_layout.addWidget(tip_title)
        tip_layout.addWidget(self.tip_body)
        root.addWidget(tip)

    def _make_stat(self, label: str) -> tuple[QFrame, QLabel]:
        frame = Panel()
        layout = QVBoxLayout(frame)
        layout.setContentsMargins(14, 12, 14, 12)
        layout.setSpacing(2)
        value = QLabel("—")
        value.setObjectName("statValue")
        caption = QLabel(label)
        caption.setObjectName("statLabel")
        layout.addWidget(value)
        layout.addWidget(caption)
        return frame, value

    def refresh(self) -> None:
        today = date.today()
        weekday = today.weekday()
        self.program = program_for_weekday(weekday)
        total_sec = total_active_seconds(self.program)
        state = get_day_state(today.isoformat())
        done_map = state.get("exercises", {})
        done_count = sum(
            1
            for i in range(len(self.program.exercises))
            if done_map.get(str(i))
        )
        total = len(self.program.exercises)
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
        self.stat_streak[1].setText(str(streak_count()))
        self.stat_progress[1].setText(f"{done_count}/{total}")
        self.day_progress.setValue(pct)

        tip_index = today.toordinal() % len(SAFETY_TIPS)
        self.tip_body.setText(SAFETY_TIPS[tip_index])

        if state.get("finished"):
            self.done_btn.setText("Day Complete ✓")
            self.done_btn.setEnabled(False)
        else:
            self.done_btn.setText("Mark Day Complete")
            self.done_btn.setEnabled(True)

        self.list.clear()
        for i, ex in enumerate(self.program.exercises):
            done = bool(done_map.get(str(i)))
            mark = "✓  " if done else "○  "
            item = QListWidgetItem(
                f"{mark}{ex.name}\n     {ex.reps}  ·  {ex.category.title()}"
            )
            item.setData(Qt.UserRole, i)
            self.list.addItem(item)

    def _on_item(self, item: QListWidgetItem) -> None:
        idx = item.data(Qt.UserRole)
        if idx is not None:
            self.open_exercise.emit(int(idx))

    def _mark_complete(self) -> None:
        if not self.program:
            return
        mark_all_exercises_and_finish(today_key(), len(self.program.exercises))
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
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(14)

        self.back_btn = QPushButton("← Back to today")
        self.back_btn.setObjectName("secondary")
        self.back_btn.setSizePolicy(QSizePolicy.Maximum, QSizePolicy.Preferred)
        self.back_btn.clicked.connect(self.back.emit)
        root.addWidget(self.back_btn, 0, Qt.AlignLeft)

        self.category = QLabel()
        self.category.setObjectName("muted")
        root.addWidget(self.category)

        self.title = QLabel()
        self.title.setObjectName("exerciseTitle")
        self.title.setWordWrap(True)
        root.addWidget(self.title)

        self.reps = QLabel()
        self.reps.setObjectName("subhead")
        root.addWidget(self.reps)

        how = Panel()
        how_layout = QVBoxLayout(how)
        how_layout.setContentsMargins(18, 16, 18, 16)
        how_title = QLabel("How to")
        how_title.setObjectName("headline")
        self.how_body = QLabel()
        self.how_body.setObjectName("instruction")
        self.how_body.setWordWrap(True)
        tip_title = QLabel("Tip")
        tip_title.setObjectName("headline")
        self.tip_body = QLabel()
        self.tip_body.setObjectName("subhead")
        self.tip_body.setWordWrap(True)
        how_layout.addWidget(how_title)
        how_layout.addWidget(self.how_body)
        how_layout.addSpacing(8)
        how_layout.addWidget(tip_title)
        how_layout.addWidget(self.tip_body)
        root.addWidget(how)

        self.done_box = QCheckBox("I've completed this movement")
        self.done_box.toggled.connect(self._on_toggle)
        root.addWidget(self.done_box)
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
        color = CATEGORY_COLORS.get(exercise.category, "#145A4A")
        cat_size = 17 if get_large_text() else 13
        self.category.setText(exercise.category.upper())
        self.category.setStyleSheet(
            f"color: {color}; font-weight: 700; font-size: {cat_size}px;"
        )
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
    def __init__(self, parent=None):
        super().__init__(parent)
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(12)

        title = QLabel("This week's plan")
        title.setObjectName("headline")
        sub = QLabel("A gentle rotation so every day has a clear purpose.")
        sub.setObjectName("subhead")
        root.addWidget(title)
        root.addWidget(sub)

        self.cards_host = QVBoxLayout()
        self.cards_host.setSpacing(10)
        root.addLayout(self.cards_host)
        root.addStretch()

    def refresh(self) -> None:
        while self.cards_host.count():
            item = self.cards_host.takeAt(0)
            w = item.widget()
            if w:
                w.deleteLater()

        today = date.today()
        monday = today - timedelta(days=today.weekday())
        keys = [(monday + timedelta(days=i)).isoformat() for i in range(7)]
        done_map = week_completion_map(keys)

        for i in range(7):
            day = monday + timedelta(days=i)
            program = program_for_weekday(i)
            card = Panel()
            layout = QHBoxLayout(card)
            layout.setContentsMargins(16, 14, 16, 14)

            left = QVBoxLayout()
            day_name = QLabel(WEEKDAY_NAMES[i])
            day_name.setObjectName("headline")
            if day == today:
                day_name.setText(f"{WEEKDAY_NAMES[i]}  ·  Today")
            focus = QLabel(f"{program.title} — {program.focus}")
            focus.setObjectName("subhead")
            focus.setWordWrap(True)
            left.addWidget(day_name)
            left.addWidget(focus)

            status = QLabel("Done ✓" if done_map.get(day.isoformat()) else "Planned")
            status.setObjectName("muted")
            status.setAlignment(Qt.AlignRight | Qt.AlignVCenter)

            layout.addLayout(left, 1)
            layout.addWidget(status)
            self.cards_host.addWidget(card)


class TipsView(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(14)

        title = QLabel("Stay safe & steady")
        title.setObjectName("headline")
        sub = QLabel(
            "General wellness guidance for adults around 70. "
            "It is not a medical prescription — ask your clinician when unsure."
        )
        sub.setObjectName("subhead")
        sub.setWordWrap(True)
        root.addWidget(title)
        root.addWidget(sub)

        for tip in SAFETY_TIPS:
            card = Panel()
            lay = QVBoxLayout(card)
            lay.setContentsMargins(16, 12, 16, 12)
            label = QLabel(f"•  {tip}")
            label.setWordWrap(True)
            label.setObjectName("instruction")
            lay.addWidget(label)
            root.addWidget(card)

        hydro = Panel()
        h_layout = QVBoxLayout(hydro)
        h_layout.setContentsMargins(16, 14, 16, 14)
        h_title = QLabel("Hydration cues")
        h_title.setObjectName("headline")
        h_layout.addWidget(h_title)
        for cue in HYDRATION_CUES:
            c = QLabel(f"•  {cue}")
            c.setObjectName("subhead")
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
        root.setContentsMargins(40, 60, 40, 40)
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
        self.resize(980, 720)
        self.setMinimumSize(820, 600)

        central = QWidget()
        central.setObjectName("central")
        self.setCentralWidget(central)
        outer = QHBoxLayout(central)
        outer.setContentsMargins(18, 18, 18, 18)
        outer.setSpacing(16)

        # Sidebar
        self.side = Panel()
        self.side.setFixedWidth(210)
        side_layout = QVBoxLayout(self.side)
        side_layout.setContentsMargins(14, 18, 14, 18)
        side_layout.setSpacing(6)

        brand = QLabel("Senior Fit")
        brand.setObjectName("brand")
        tag = QLabel("Daily · Age 70+")
        tag.setObjectName("muted")
        side_layout.addWidget(brand)
        side_layout.addWidget(tag)
        side_layout.addSpacing(18)

        self.nav_today = self._nav("Today")
        self.nav_week = self._nav("Week plan")
        self.nav_tips = self._nav("Safety tips")
        for btn in (self.nav_today, self.nav_week, self.nav_tips):
            side_layout.addWidget(btn)
        side_layout.addStretch()

        self.clock = QLabel()
        self.clock.setObjectName("muted")
        self.clock.setWordWrap(True)
        side_layout.addWidget(self.clock)

        self.large_text_box = QCheckBox("Large text")
        self.large_text_box.setChecked(get_large_text())
        self.large_text_box.toggled.connect(self._toggle_large_text)
        side_layout.addWidget(self.large_text_box)

        self.sound_box = QCheckBox("Sound cues")
        self.sound_box.setChecked(get_sound_enabled())
        self.sound_box.toggled.connect(self._toggle_sound)
        side_layout.addWidget(self.sound_box)

        self.version_label = QLabel(f"Version {APP_VERSION}")
        self.version_label.setObjectName("muted")
        side_layout.addWidget(self.version_label)
        outer.addWidget(self.side)

        # Main stack
        self.stack = QStackedWidget()
        outer.addWidget(self.stack, 1)

        # Page: home (scrollable today, detail, completion, and session nested)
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
        layout = QVBoxLayout(wrap)
        layout.setContentsMargins(4, 0, 8, 0)
        layout.addWidget(widget)
        scroll.setWidget(wrap)
        return scroll

    def _nav(self, text: str) -> QPushButton:
        btn = QPushButton(text)
        btn.setObjectName("navBtn")
        btn.setCursor(Qt.PointingHandCursor)
        btn.setProperty("active", False)
        return btn

    def _set_nav_active(self, active: QPushButton) -> None:
        for btn in (self.nav_today, self.nav_week, self.nav_tips):
            btn.setProperty("active", btn is active)
            btn.style().unpolish(btn)
            btn.style().polish(btn)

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
            now.strftime("%I:%M %p").lstrip("0")
            + "\n"
            + now.strftime("%A")
        )

    def _toggle_large_text(self, enabled: bool) -> None:
        set_large_text(enabled)
        sounds.play_check() if enabled else sounds.play_step()
        app = QApplication.instance()
        if app is not None:
            app.setStyleSheet(_app_stylesheet(enabled))
        # Refresh detail category font if that page is open.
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
        sounds.play_step()
        self.today_view.refresh()
        self.home_stack.setCurrentIndex(0)

    def _start_session(self) -> None:
        day_key = today_key()
        program = program_for_weekday(date.fromisoformat(day_key).weekday())
        # Stop and remove old session widget if present
        if self.session_view is not None:
            self.session_view.stop()
            self.session_view = None
        if self.session_scroll is not None:
            self.home_stack.removeWidget(self.session_scroll)
            self.session_scroll.deleteLater()
            self.session_scroll = None

        sounds.play_start()
        self.session_view = ExerciseSession(program, day_key=day_key)
        self.session_view.closed.connect(self._back_to_today)
        self.session_view.finished.connect(self._session_finished)
        self.session_scroll = self._wrap_scroll(self.session_view)
        self.home_stack.addWidget(self.session_scroll)
        self.home_stack.setCurrentWidget(self.session_scroll)

    def _session_finished(self) -> None:
        sounds.play_complete()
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
        self.side.setEnabled(False)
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
            self.side.setEnabled(True)
            self._show_page(0)
            return
        app = QApplication.instance()
        if app is not None:
            app.quit()

    def closeEvent(self, event) -> None:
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
