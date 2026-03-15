# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

**Guitar Setup Helper** is a cross-platform desktop application (macOS, Windows, Linux) that assists guitarists with pickup height adjustment and tuning. It uses real-time audio analysis via microphone input.

- **Language:** Python 3.11–3.13 (3.11 recommended for aubio wheel compatibility)
- **UI:** Tkinter with ttk styling
- **Audio:** sounddevice → aubio YIN pitch detection + numpy RMS volume
- **Distribution:** PyInstaller standalone executables (no Python needed on target)

## Running the App

```bash
# macOS/Linux (sets up .venv automatically)
./run.sh

# Windows cmd
run.bat

# Windows PowerShell
.\run.ps1

# Manual
python -m venv .venv
source .venv/bin/activate  # or .venv\Scripts\activate on Windows
pip install -r requirements.txt
python pickup_analyzer.py
```

## Building Standalone Executables

```bash
# macOS/Linux
./build.sh

# Windows cmd
build.bat

# Windows PowerShell
.\build.ps1

# Manual (after activating venv)
pip install -r requirements-dev.txt
pyinstaller pickup_analyzer.spec
```

Output goes to `dist/`. macOS produces a `.app` bundle (onedir mode for Tkinter stability); Windows and Linux produce single files.

**Python 3.13 note:** aubio requires `CFLAGS="-Wno-incompatible-function-pointer-types"` to compile from source.

## CI/CD

GitHub Actions (`.github/workflows/build.yml`) builds all three platforms in parallel on tag push (`git tag v1.0.0 && git push --tags`) or manual trigger. Artifacts are uploaded and a GitHub Release is created automatically.

## Architecture

Everything lives in a single file: `pickup_analyzer.py` (~1096 lines).

**Data flow:**
```
Microphone → audio_thread (background) → aubio YIN (pitch) ─┐
                                        → numpy RMS (volume) ─┤→ Queue → UI poll (40ms) → Canvas updates
```

**Key sections in `pickup_analyzer.py`:**
- `TRANSLATIONS` dict — all EN/DE UI strings; language toggles at runtime without restart
- `GUITAR_PRESETS` — 8 guitar models (Stratocaster, Telecaster, Les Paul, etc.) with bass/treble pickup height recommendations
- `hz_to_note()` — converts Hz → note name + cent deviation (A4 = 440 Hz reference)
- `audio_thread()` — runs in daemon thread; posts `(pitch_hz, loudness_dbfs)` tuples to a `queue.Queue`
- `PickupAnalyzerApp` class — entire UI; polls queue every 40ms via `after()`

**Two tabs:**
1. **Pickup Analyzer** — real-time pitch/volume display, 90-point history graph, magnetic pull warning (>20 cent deviation triggers red alert), guitar model selector
2. **Tuner** — sequential string tuning (E2→E4), auto-advance after 2-second hold in tune, visual string indicator

**State management (instance vars on `PickupAnalyzerApp`):**
- `self.is_running` — audio thread active
- `self.active_tab` — 0=Pickup, 1=Tuner
- `self.pitch_history` / `self.loudness_history` — rolling 90-value deques
- `self.tuner_string_idx` — current string (0–5)
- `self.tuner_tuned` — set of completed string indices
- `self.tuner_in_tune_t` — timestamp for 2-second hold detection

## PyInstaller Details

`pickup_analyzer.spec` handles platform differences:
- `hooks/hook-aubio.py` — custom hook that collects aubio's C dynamic libraries and submodules

## Dependencies

| Package | Version | Purpose |
|---------|---------|---------|
| numpy | 1.26.4 | Signal processing, RMS calculation |
| sounddevice | 0.5.5 | Cross-platform audio capture (PortAudio) |
| aubio | 0.4.9 | YIN pitch detection algorithm |
| pyinstaller | >=6.18.0 | Build standalone executables (dev only) |
