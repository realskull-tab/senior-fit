"""Local progress persistence for Senior Fit Daily."""

from __future__ import annotations

import json
from datetime import date, datetime
from pathlib import Path
from typing import Any


def _data_dir() -> Path:
    path = Path.home() / ".local" / "share" / "senior_fit"
    path.mkdir(parents=True, exist_ok=True)
    return path


def progress_path() -> Path:
    return _data_dir() / "progress.json"


def load_progress() -> dict[str, Any]:
    path = progress_path()
    if not path.exists():
        return {"completions": {}, "notes": {}, "settings": {}}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        return {"completions": {}, "notes": {}, "settings": {}}
    data.setdefault("completions", {})
    data.setdefault("notes", {})
    data.setdefault("settings", {})
    return data


def save_progress(data: dict[str, Any]) -> None:
    progress_path().write_text(
        json.dumps(data, indent=2, sort_keys=True),
        encoding="utf-8",
    )


def today_key() -> str:
    return date.today().isoformat()


def mark_exercise_done(day_key: str, exercise_index: int, done: bool) -> dict[str, Any]:
    data = load_progress()
    day = data["completions"].setdefault(day_key, {"exercises": {}, "finished": False})
    day["exercises"][str(exercise_index)] = done
    if done:
        day.setdefault("updated_at", datetime.now().isoformat(timespec="seconds"))
    save_progress(data)
    return data


def mark_day_finished(day_key: str, finished: bool) -> dict[str, Any]:
    data = load_progress()
    day = data["completions"].setdefault(day_key, {"exercises": {}, "finished": False})
    day["finished"] = finished
    day["updated_at"] = datetime.now().isoformat(timespec="seconds")
    save_progress(data)
    return data


def get_day_state(day_key: str) -> dict[str, Any]:
    data = load_progress()
    return data["completions"].get(day_key, {"exercises": {}, "finished": False})


def save_note(day_key: str, note: str) -> None:
    data = load_progress()
    data.setdefault("notes", {})[day_key] = note
    save_progress(data)


def get_note(day_key: str) -> str:
    data = load_progress()
    return str(data.get("notes", {}).get(day_key, ""))


def week_completion_map(week_dates: list[str]) -> dict[str, bool]:
    data = load_progress()
    out: dict[str, bool] = {}
    for key in week_dates:
        day = data["completions"].get(key, {})
        out[key] = bool(day.get("finished"))
    return out


def get_large_text() -> bool:
    return bool(load_progress().get("settings", {}).get("large_text", False))


def set_large_text(enabled: bool) -> None:
    data = load_progress()
    data.setdefault("settings", {})["large_text"] = bool(enabled)
    save_progress(data)


def streak_count() -> int:
    """Count consecutive finished days ending today or yesterday."""
    from datetime import timedelta

    data = load_progress()
    streak = 0
    cursor = date.today()
    # Allow streak to continue if today isn't finished yet but yesterday was
    today_state = data["completions"].get(cursor.isoformat(), {})
    if not today_state.get("finished"):
        cursor = cursor - timedelta(days=1)

    while True:
        key = cursor.isoformat()
        if data["completions"].get(key, {}).get("finished"):
            streak += 1
            cursor -= timedelta(days=1)
        else:
            break
    return streak
