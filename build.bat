@echo off
REM Guitar Pickup Analyzer – Build-Skript (Windows)
setlocal

set SCRIPT_DIR=%~dp0
set VENV=%SCRIPT_DIR%.venv

REM ── Venv & Abhaengigkeiten ────────────────────────────────────────────────
if not exist "%VENV%\Scripts\python.exe" (
    echo [build] Erstelle virtuelle Umgebung...
    python -m venv "%VENV%"
)

echo [build] Installiere Abhaengigkeiten...
"%VENV%\Scripts\pip.exe" install -r "%SCRIPT_DIR%requirements-dev.txt" --quiet

REM ── Build ─────────────────────────────────────────────────────────────────
echo [build] Starte PyInstaller...
cd /d "%SCRIPT_DIR%"
"%VENV%\Scripts\pyinstaller.exe" pickup_analyzer.spec --clean --noconfirm

echo [build] Fertig: dist\GuitarSetupHelper.exe
