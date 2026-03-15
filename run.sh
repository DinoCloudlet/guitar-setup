#!/usr/bin/env bash
# Guitar Pickup Analyzer – Setup & Start
set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
VENV="$SCRIPT_DIR/.venv"

# Venv erstellen falls noch nicht vorhanden
if [ ! -d "$VENV" ]; then
    echo "Erstelle virtuelle Umgebung..."
    python3 -m venv "$VENV"
fi

# Abhängigkeiten installieren
if ! "$VENV/bin/python" -c "import aubio, sounddevice, numpy" 2>/dev/null; then
    echo "Installiere Abhängigkeiten..."
    CFLAGS="-Wno-incompatible-function-pointer-types" \
        "$VENV/bin/pip" install -r "$SCRIPT_DIR/requirements.txt"
fi

# Script starten
exec "$VENV/bin/python" "$SCRIPT_DIR/pickup_analyzer.py"
