# AGENTS.md

Instructions and repository context for AI coding agents working on **Senior Fit Daily** (`realskull-tab/senior-fit`).

## Project Overview

Senior Fit Daily is an offline-first desktop fitness app built with Python and PySide6 for adults around 70 years old. It emphasizes chair-friendly, low-impact exercises, readable typography, calm colors, soft audio chimes, and local progress persistence.

There is no backend, database server, or network API. `main.py` sits at the repository root as the sole entry-point module, while all supporting Python modules and bundled media live inside `assets/`.

## Critical Constraints

1. **Keep `PySide6==6.6.3` pinned in `requirements.txt`.**
   - PySide6 6.6.3 is the version targeted for **macOS 11 Big Sur+** Universal 2 (`x86_64` + `arm64`) wheels. Newer Qt/PySide6 releases raise the minimum macOS version and can break launching on Big Sur.
   - Do not relax or upgrade this pin unless explicitly instructed by the user.
2. **Respect Python compatibility (`3.8–3.12`).**
   - PySide6 6.6.3 supports Python 3.8 through 3.12; macOS Universal 2 packaging specifically uses **Python 3.12 Universal2** (from python.org, not ARM-only Homebrew Python).
   - Avoid syntax or stdlib features introduced after Python 3.12.
3. **Never write into the application bundle at runtime.**
   - Bundled assets in `assets/` are read-only inside `Senior Fit Daily.app`. Any runtime-generated fallback files must go to a user-writable directory (see `assets.sounds._writable_assets_dir()` and `assets.storage._data_dir()`).
4. **Preserve macOS Universal 2 packaging.**
   - Keep `target_arch="universal2"`, `hiddenimports=["PySide6.QtMultimedia"]`, and media file bundling into `"assets"` in `senior_fit.spec`.
   - `senior_fit.spec` bundles only media files (`.wav`, `.png`, `.icns`) from `assets/` as PyInstaller `datas`; the `.py` modules inside `assets/` are compiled into `PYZ` automatically via imports in `main.py`.
   - Note that `BUILD_MACOS.md` reflects the project's Big Sur build workflow; keep it in sync if packaging settings change.
5. **Maintain accessibility and wellness tone.**
   - Preserve the calm, encouraging, non-medical tone and safety disclaimers in `assets/program_data.py` and `main.py` (`TipsView` / `TodayView`).
   - Any new UI text or widgets must work cleanly with **Large text** mode (`1.35×` font scaling) and within the minimum window size (`820×600`).
6. **Keep it offline and dependency-light.**
   - Prefer Python standard library + PySide6. Do not add telemetry, external network calls, or heavy dependencies without being asked.

## Architecture & File Map

| File | Responsibility |
| --- | --- |
| `main.py` | Entry point (`main()`), `MainWindow` (sidebar + `QStackedWidget`), nested `home_stack` (`TodayView`, `DetailView`, `CompletionView`, on-demand `ExerciseSession`), `WeekView`, `TipsView`, `app_asset_path()`, `make_app_icon()`. |
| `assets/__init__.py` | Package initializer for supporting Python modules under `assets/`. |
| `assets/program_data.py` | Immutable dataclasses `Exercise` and `DayProgram`, `PROGRAMS` dict (`0=Monday` … `6=Sunday`, 6 exercises each), `SAFETY_TIPS`, `HYDRATION_CUES`, `CATEGORY_COLORS`, `program_for_weekday()`, `total_active_seconds()`. |
| `assets/storage.py` | Local JSON persistence in `~/.local/share/senior_fit/progress.json`. Manages daily completions, finished flags, workout journal notes, `large_text` setting, weekly completion map, and `streak_count()`. |
| `assets/styles.py` | `STYLESHEET` (QSS using `#1B6B58` / `#145A4A` coastal wellness palette) and `build_stylesheet(large_text: bool)` which multiplies all `font-size: Npx` rules by `_LARGE_TEXT_SCALE = 1.35` and bumps `QProgressBar` height from `16px` to `22px`. |
| `assets/sounds.py` | Loads and plays WAV effects via `PySide6.QtMultimedia.QSoundEffect`. Resolves bundled WAVs via `_bundled_asset_path()`, contains `_SOUND_SPECS`, and includes `_write_chime()` fallback generator. |
| `assets/*.wav`, `senior_fit_logo.png`, `senior_fit.icns` | 6 UI WAV files (`check`, `complete`, `pause`, `start`, `step`, `timer_done`), window logo, and macOS app bundle icon. |
| `senior_fit.spec` | PyInstaller build spec producing `dist/Senior Fit Daily.app` (`bundle_identifier="com.seniorfit.daily"`, version `"1.0.0"`, `target_arch="universal2"`). |
| `requirements.txt` | Pinned runtime and build dependencies (`PySide6==6.6.3`, `PyInstaller>=6.6,<7`). |
| `run.sh` | Executable shell wrapper running `python3 main.py "$@"` from the repo directory. |
| `BUILD_MACOS.md` | Step-by-step macOS Big Sur + Intel/Apple Silicon Universal 2 build guide. |

## Important Implementation Details

### Asset resolution (`main.py` and `assets/sounds.py`)
- `main.py` uses `app_asset_path(filename)` checking `sys._MEIPASS/assets`, `module_dir/assets`, `sys._MEIPASS/../Resources/assets`, and `module_dir/../Resources/assets` (for `senior_fit_logo.png`).
- `assets/sounds.py` lives *inside* `assets/`, so `ASSETS_DIR = Path(__file__).resolve().parent`. Its `_bundled_asset_path(name)` checks `sys._MEIPASS/assets`, `ASSETS_DIR`, `sys._MEIPASS/../Resources/assets`, and `ASSETS_DIR/../Resources/assets` before falling back to `_writable_assets_dir()`.

### Data schema (`~/.local/share/senior_fit/progress.json`)
```json
{
  "completions": {
    "YYYY-MM-DD": {
      "exercises": {
        "0": true
      },
      "finished": true,
      "updated_at": "YYYY-MM-DDTHH:MM:SS"
    }
  },
  "notes": {
    "YYYY-MM-DD": "Free-text workout journal note"
  },
  "settings": {
    "large_text": false,
    "sound_enabled": true
  }
}
```
- Exercise keys inside `"exercises"` are stringified 0-based indices (`str(exercise_index)`), matching their order in `DayProgram.exercises`. Changing or reordering exercises for a day can shift historical index meanings.
- `storage.streak_count()` counts consecutive finished days ending today, or ending yesterday if today is not yet finished.
- `storage.load_progress()` validates dict types and falls back cleanly to empty dicts on missing, corrupted, or mistyped JSON.
- `storage.save_progress()` writes atomically via a temp file + `os.replace()`.
- Unchecking an exercise via `mark_exercise_done(..., False)` also clears `"finished"` so the day status and streak remain consistent.

### Styling & Large Text gotchas
- Most widgets are styled via `objectName` selectors in `assets/styles.py` (e.g., `brand`, `headline`, `celebrateTitle`, `subhead`, `muted`, `statValue`, `statLabel`, `timerDisplay`, `exerciseTitle`, `instruction`, `panel`, `heroPanel`, `heroTitle`, `heroSub`, `heroChip`, `secondary`, `ghost`, `navBtn`).
- `build_stylesheet(large_text, checkmark_path=...)` scales all `font-size: Npx` rules by `1.35×`, bumps `QProgressBar` height from `18px` to `28px`, and injects `assets/check_mark.png` into `QCheckBox::indicator:checked` so checkmarks render cleanly under Qt `Fusion`.
- `DetailView.show_exercise()` explicitly sets `cat_size = 17 if get_large_text() else 13` in an inline stylesheet. If you add inline `font-size` styles, handle `get_large_text()` explicitly or move them to `assets/styles.py`.
- Avoid unsupported Qt QSS properties such as `line-height` and fractional `letter-spacing`.
- Sidebar `active` navigation styling uses dynamic property `active` followed by `unpolish()`/`polish()`.

### Session flow
- `ExerciseSession` is instantiated fresh on every session start with `day_key`, `warm_up` + all `program.exercises` + `cool_down` (each including a safety tip), and keyboard shortcuts (`Space`, `Left`, `Right`, `Escape`).
- Skipping a step (`_skip()`) calls `_next_step(mark_done=False)` so it does not mark skipped movements complete.
- Navigating away via the sidebar while a timer is running prompts to confirm and stops the timer via `ExerciseSession.stop()`.
- Advancing past or skipping the final step (or letting its timer expire after showing `00:00`) marks the session's `day_key` finished and emits `finished`, transitioning to `CompletionView`.
- Clicking a movement row in `TodayView` opens `DetailView`, where checking/unchecking writes immediately via `mark_exercise_done()` for that `day_key`.

## Common Tasks

- **Add or edit an exercise:** Update the appropriate `DayProgram` in `assets/program_data.py`. Keep `category` in `{"balance", "strength", "stretch", "cardio", "breath"}` so `CATEGORY_COLORS` stays consistent.
- **Add or adjust a sound effect:** Add the WAV to `assets/`, add its spec tuple to `assets.sounds._SOUND_SPECS`, and add a thin `play_<name>()` helper if useful.
- **Change UI styles:** Edit `assets/styles.py` (`STYLESHEET`) using `px` integers for `font-size` so the regex scaler in `build_stylesheet()` scales them automatically.
- **Update macOS app metadata:** Edit `APP_NAME`, `bundle_identifier`, `version`, or `info_plist` in `senior_fit.spec` (keep `APP_NAME` consistent with `BUILD_MACOS.md`).

## Verification & Commands

- **Syntax check (works headless on Linux/macOS):**
  ```bash
  python3 -m py_compile main.py assets/*.py tests/*.py senior_fit.spec
  ```
- **Run unit tests (stdlib `unittest`, headless, no PySide6 required):**
  ```bash
  python3 -m unittest discover -s tests -v
  ```
- **Run from source (requires display server):**
  ```bash
  python main.py
  ```
- **Build macOS Universal 2 `.app` (macOS with Universal2 Python 3.12 only):**
  ```bash
  python -m PyInstaller --clean --noconfirm senior_fit.spec
  lipo -archs "dist/Senior Fit Daily.app/Contents/MacOS/Senior Fit Daily"
  ```
  Expect both `x86_64` and `arm64` in `lipo -archs` output.
