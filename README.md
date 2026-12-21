# Senior Fit Daily

A calm, accessible desktop fitness app designed for adults around 70 years old. Built with Python and PySide6, it provides gentle daily chair-friendly and low-impact routines with guided timers, soft audio cues, local progress tracking, and macOS 11 Big Sur+ Universal 2 packaging.

> **Wellness Disclaimer:** All exercises and tips are general wellness guidance — not medical advice. Users should check with a clinician before starting a new routine, especially if they have heart issues, dizziness, recent surgery, or uncontrolled blood pressure.

## Features

- **7-Day Rotating Program** — A dedicated daily routine for Monday through Sunday covering balance, upper and lower body strength, flexibility, light cardio, full-body circuits, and restorative recovery.
- **Guided Timer Sessions** — Step-by-step countdown sessions (`Warm-up` → 6 daily movements → `Cool-down`) with start/pause, previous, next, skip (without marking done), safety tips, progress bar, and keyboard shortcuts (`Space`, `←`, `→`, `Esc`).
- **Exercise Details & Checklists** — View reps, estimated duration, step-by-step instructions, and safety tips for each movement, and mark items complete individually or mark the whole day complete.
- **Workout Journal & Streaks** — Completion summary screen with movements completed, total time, consecutive day streak, and a daily journal note accessible anytime via the **Journal** button.
- **Week Plan & Safety Tips** — Overview of the current week's completed/planned days, rotating daily safety tip, full safety checklist, and hydration cues.
- **Accessibility Controls** — Sidebar toggles for **Large text** mode (1.35× font scaling) and **Sound cues** (mute/unmute), both persisted across sessions.
- **Soft Audio Chimes** — Six gentle WAV sound effects (`start`, `pause`, `step`, `check`, `timer_done`, `complete`) bundled in `assets/`, preloaded at startup with automatic runtime fallback synthesis if a bundled file is missing.
- **Offline-First & Private** — All progress, notes, and settings are stored locally as JSON with no accounts, analytics, or network calls.

## Weekly Schedule

| Day | Title | Focus | Approx. Time |
| --- | --- | --- | --- |
| Monday | Balance & Steady Steps | Balance | ~12 min |
| Tuesday | Upper Body Gentle Strength | Strength | ~11 min |
| Wednesday | Flexibility & Ease | Flexibility | ~11 min |
| Thursday | Lower Body Strength | Strength | ~12 min |
| Friday | Walk & Mobility Day | Cardio | ~13 min |
| Saturday | Full-Body Light Circuit | Mixed | ~12 min |
| Sunday | Restorative Sunday | Recovery | ~9 min |

*Approximate times include each day's warm-up, six exercises, and cool-down.*

## Requirements

- **Python:** 3.8–3.12 (Python 3.12 Universal2 is required for building the macOS Universal 2 `.app` bundle)
- **GUI & Audio:** `PySide6==6.6.3` (pinned intentionally for macOS 11 Big Sur+ Universal 2 wheels)
- **Packaging:** `PyInstaller>=6.6,<7`

## Running from Source

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python main.py
```

Alternatively, use the helper script once your environment is active:

```bash
./run.sh
```

## Building for macOS (Big Sur + Intel + Apple Silicon)

This repository is configured to produce a Universal 2 (`x86_64` + `arm64`) app bundle at `dist/Senior Fit Daily.app` targeting **macOS 11 Big Sur and newer**.

See [BUILD_MACOS.md](BUILD_MACOS.md) for the full step-by-step build and verification guide, including:

1. Installing the Universal2 Python 3.12 installer from python.org and verifying architectures with `lipo -archs`.
2. Creating a fresh `.venv` and installing pinned dependencies from `requirements.txt`.
3. Building with `python -m PyInstaller --clean --noconfirm senior_fit.spec`.
4. Verifying both `x86_64` and `arm64` slices and testing launch output.

> **Distribution Note:** Developer ID signing and notarization are still required for smooth Gatekeeper distribution on macOS.

## Local Data & Cache Paths

- **Progress, notes, and settings:** `~/.local/share/senior_fit/progress.json`
- **Fallback generated audio cache** (only used if a bundled WAV in `assets/` is missing):
  - macOS: `~/Library/Application Support/Senior Fit Daily/assets/`
  - Windows: `~/AppData/Local/Senior Fit Daily/assets/`
  - Linux: `~/.cache/senior_fit/assets/`

## Project Structure

```text
.
├── main.py                  # PySide6 GUI, views, navigation, timer session, and entry point
├── senior_fit.spec          # PyInstaller spec for Universal 2 macOS bundle (com.seniorfit.daily)
├── requirements.txt         # Pinned dependencies for macOS 11 Big Sur+ compatibility
├── run.sh                   # Convenience launcher script (prefers .venv/bin/python)
├── BUILD_MACOS.md           # macOS Big Sur + Intel/Apple Silicon build instructions
├── AGENTS.md                # Guidance and constraints for AI coding agents
├── tests/                   # Headless stdlib unittest suite (`python3 -m unittest discover -s tests -v`)
└── assets/
    ├── __init__.py          # Package initializer
    ├── program_data.py      # 7-day exercise catalog, safety tips, hydration cues, category colors
    ├── storage.py           # Local JSON persistence (completions, notes, settings, streaks)
    ├── styles.py            # Coastal wellness QSS stylesheet and 1.35× large-text scaler
    ├── sounds.py            # QSoundEffect playback, preload/mute, and fallback chime generator
    ├── check_mark.png       # Crisp white checkmark icon for checked checkboxes
    ├── senior_fit.icns      # macOS app bundle icon
    ├── senior_fit_logo.png  # Window/app logo
    ├── check.wav
    ├── complete.wav
    ├── pause.wav
    ├── start.wav
    ├── step.wav
    └── timer_done.wav
```

## Contributing

For AI coding agents and contributors, please read [AGENTS.md](AGENTS.md) for architecture notes, version-pinning constraints, and UI/accessibility conventions before making changes.
