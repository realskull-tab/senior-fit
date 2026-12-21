"""Local progress persistence for Senior Fit Daily."""

from __future__ import annotations

import json
import os
import tempfile
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Any


def _empty_data() -> dict[str, Any]:
    return {"completions": {}, "notes": {}, "settings": {}}


def _data_dir() -> Path:
    path = Path.home() / ".local" / "share" / "senior_fit"
    path.mkdir(parents=True, exist_ok=True)
    return path


def progress_path() -> Path:
    return _data_dir() / "progress.json"


def load_progress() -> dict[str, Any]:
    path = progress_path()
    if not path.exists():
        return _empty_data()
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        return _empty_data()
    if not isinstance(data, dict):
        return _empty_data()
    for key in ("completions", "notes", "settings"):
        if not isinstance(data.get(key), dict):
            data[key] = {}
    return data


def save_progress(data: dict[str, Any]) -> None:
    target = progress_path()
    target.parent.mkdir(parents=True, exist_ok=True)
    payload = json.dumps(data, indent=2, sort_keys=True)
    fd, tmp_name = tempfile.mkstemp(dir=target.parent, prefix=".progress_", suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as tmp_file:
            tmp_file.write(payload)
            tmp_file.flush()
            os.fsync(tmp_file.fileno())
        os.replace(tmp_name, target)
    except Exception:
        try:
            os.unlink(tmp_name)
        except OSError:
            pass
        raise


def today_key() -> str:
    return date.today().isoformat()


def mark_exercise_done(day_key: str, exercise_index: int, done: bool) -> dict[str, Any]:
    data = load_progress()
    day = data["completions"].setdefault(day_key, {"exercises": {}, "finished": False})
    if not isinstance(day.get("exercises"), dict):
        day["exercises"] = {}
    day["exercises"][str(exercise_index)] = bool(done)
    if not done:
        day["finished"] = False
    day["updated_at"] = datetime.now().isoformat(timespec="seconds")
    save_progress(data)
    return data


def mark_day_finished(day_key: str, finished: bool) -> dict[str, Any]:
    data = load_progress()
    day = data["completions"].setdefault(day_key, {"exercises": {}, "finished": False})
    if not isinstance(day.get("exercises"), dict):
        day["exercises"] = {}
    day["finished"] = bool(finished)
    day["updated_at"] = datetime.now().isoformat(timespec="seconds")
    save_progress(data)
    return data


def mark_all_exercises_and_finish(day_key: str, exercise_count: int) -> dict[str, Any]:
    """Mark every exercise done and finish the day in a single atomic save."""
    data = load_progress()
    day = data["completions"].setdefault(day_key, {"exercises": {}, "finished": False})
    if not isinstance(day.get("exercises"), dict):
        day["exercises"] = {}
    for i in range(exercise_count):
        day["exercises"][str(i)] = True
    day["finished"] = True
    day["updated_at"] = datetime.now().isoformat(timespec="seconds")
    save_progress(data)
    return data


def get_day_state(day_key: str) -> dict[str, Any]:
    data = load_progress()
    state = data["completions"].get(day_key)
    if not isinstance(state, dict):
        return {"exercises": {}, "finished": False}
    exercises = state.get("exercises")
    if not isinstance(exercises, dict):
        exercises = {}
    return {
        "exercises": exercises,
        "finished": bool(state.get("finished", False)),
        **({"updated_at": state["updated_at"]} if "updated_at" in state else {}),
    }


def save_note(day_key: str, note: str) -> None:
    data = load_progress()
    data["notes"][day_key] = note
    save_progress(data)


def get_note(day_key: str) -> str:
    data = load_progress()
    return str(data["notes"].get(day_key, ""))


def week_completion_map(week_dates: list[str]) -> dict[str, bool]:
    data = load_progress()
    out: dict[str, bool] = {}
    for key in week_dates:
        day = data["completions"].get(key)
        out[key] = bool(day.get("finished")) if isinstance(day, dict) else False
    return out


def get_large_text() -> bool:
    return bool(load_progress()["settings"].get("large_text", False))


def set_large_text(enabled: bool) -> None:
    data = load_progress()
    data["settings"]["large_text"] = bool(enabled)
    save_progress(data)


def get_sound_enabled() -> bool:
    return bool(load_progress()["settings"].get("sound_enabled", True))


def set_sound_enabled(enabled: bool) -> None:
    data = load_progress()
    data["settings"]["sound_enabled"] = bool(enabled)
    save_progress(data)


def streak_count() -> int:
    """Count consecutive finished days ending today or yesterday."""
    data = load_progress()
    completions = data["completions"]
    streak = 0
    cursor = date.today()
    # Allow streak to continue if today isn't finished yet but yesterday was
    today_state = completions.get(cursor.isoformat())
    if not (isinstance(today_state, dict) and today_state.get("finished")):
        cursor = cursor - timedelta(days=1)

    while True:
        state = completions.get(cursor.isoformat())
        if isinstance(state, dict) and state.get("finished"):
            streak += 1
            cursor -= timedelta(days=1)
        else:
            break
    return streak
