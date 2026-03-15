# Guitar Pickup Analyzer – Build-Skript (Windows PowerShell)
$ErrorActionPreference = "Stop"

$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$Venv      = Join-Path $ScriptDir ".venv"
$Pip       = Join-Path $Venv "Scripts\pip.exe"
$PyInst    = Join-Path $Venv "Scripts\pyinstaller.exe"

# ── Venv & Abhaengigkeiten ─────────────────────────────────────────────────
if (-not (Test-Path (Join-Path $Venv "Scripts\python.exe"))) {
    Write-Host "[build] Erstelle virtuelle Umgebung..."
    python -m venv $Venv
}

Write-Host "[build] Installiere Abhaengigkeiten..."
& $Pip install -r (Join-Path $ScriptDir "requirements-dev.txt") --quiet

# ── Build ──────────────────────────────────────────────────────────────────
Write-Host "[build] Starte PyInstaller..."
Set-Location $ScriptDir
& $PyInst pickup_analyzer.spec --clean --noconfirm

Write-Host "[build] Fertig: dist\GuitarSetupHelper.exe"
