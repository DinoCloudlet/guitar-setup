@echo off
REM Guitar Pickup Analyzer – Setup & Start (Windows)
setlocal

set SCRIPT_DIR=%~dp0
set VENV=%SCRIPT_DIR%.venv

REM Venv erstellen falls noch nicht vorhanden
if not exist "%VENV%\Scripts\python.exe" (
    echo Erstelle virtuelle Umgebung...
    python -m venv "%VENV%"
)

REM Abhaengigkeiten installieren
"%VENV%\Scripts\python.exe" -c "import aubio, sounddevice, numpy" 2>nul
if errorlevel 1 (
    echo Installiere Abhaengigkeiten...
    "%VENV%\Scripts\pip.exe" install -r "%SCRIPT_DIR%requirements.txt"
)

REM Script starten
"%VENV%\Scripts\python.exe" "%SCRIPT_DIR%pickup_analyzer.py"
