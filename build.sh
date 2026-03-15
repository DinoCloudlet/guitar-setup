#!/usr/bin/env bash
# Guitar Pickup Analyzer – Build-Skript (macOS / Linux)
set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
VENV="$SCRIPT_DIR/.venv"

# ── Venv & Abhaengigkeiten ───────────────────────────────────────────────────
if [ ! -d "$VENV" ]; then
    echo "[build] Erstelle virtuelle Umgebung..."
    python3 -m venv "$VENV"
fi

echo "[build] Installiere Abhaengigkeiten..."
# aubio benoetigt dieses Flag unter Python 3.13 zum Kompilieren
CFLAGS="-Wno-incompatible-function-pointer-types" \
    "$VENV/bin/pip" install -r "$SCRIPT_DIR/requirements-dev.txt" --quiet

# ── Build ────────────────────────────────────────────────────────────────────
echo "[build] Starte PyInstaller..."
cd "$SCRIPT_DIR"
"$VENV/bin/pyinstaller" pickup_analyzer.spec --clean --noconfirm

# ── Ergebnis ─────────────────────────────────────────────────────────────────
if [[ "$OSTYPE" == "darwin"* ]]; then
    echo "[build] Erstelle ZIP-Archiv..."
    cd "$SCRIPT_DIR/dist"
    zip -r "GuitarSetupHelper-macOS.zip" "GuitarSetupHelper.app"
    echo "[build] Fertig: dist/GuitarSetupHelper-macOS.zip"
else
    echo "[build] Fertig: dist/GuitarSetupHelper"
fi
