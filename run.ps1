# Guitar Pickup Analyzer – Setup & Start (Windows PowerShell)
$ErrorActionPreference = "Stop"

$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$Venv = Join-Path $ScriptDir ".venv"
$Python = Join-Path $Venv "Scripts\python.exe"
$Pip = Join-Path $Venv "Scripts\pip.exe"

# Venv erstellen falls noch nicht vorhanden
if (-not (Test-Path $Python)) {
    Write-Host "Erstelle virtuelle Umgebung..."
    python -m venv $Venv
}

# Abhaengigkeiten installieren
$check = & $Python -c "import aubio, sounddevice, numpy" 2>&1
if ($LASTEXITCODE -ne 0) {
    Write-Host "Installiere Abhaengigkeiten..."
    & $Pip install -r (Join-Path $ScriptDir "requirements.txt")
}

# Script starten
& $Python (Join-Path $ScriptDir "pickup_analyzer.py")
