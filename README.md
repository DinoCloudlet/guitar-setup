# Guitar Setup Helper

Real-time pitch & volume analysis to assist with guitar pickup height adjustment.
Runs on **macOS**, **Windows** and **Linux** – no Python required on the target system.

---

## Features

- Real-time pitch detection (note + Hz + cent deviation)
- Volume measurement in dBFS with bar display
- History graph for volume and pitch stability
- Intonation warning when magnetic pull is detected (> 20 cents deviation)
- Reference values for 8 guitar and bass models (Fender, Gibson, DiMarzio, P90 etc.)
- Free selection of input device
- Language switch between English and German (button in the top-right corner)

## Quick Start (with Python)

**Requirement:** Python 3.11–3.13

```bash
# macOS / Linux
./run.sh

# Windows (cmd)
run.bat

# Windows (PowerShell)
.\run.ps1
```

All dependencies are automatically installed into `.venv/` – nothing is changed globally.

## Build – Standalone Executable

The resulting executables require no Python on the target system.

### Build locally

```bash
# macOS / Linux
./build.sh

# Windows (cmd)
build.bat

# Windows (PowerShell)
.\build.ps1
```

| Platform | Output |
|----------|--------|
| macOS    | `dist/GuitarSetupHelper.app` + ZIP |
| Windows  | `dist/GuitarSetupHelper.exe` |
| Linux    | `dist/GuitarSetupHelper` |

> **Note:** PyInstaller always builds for the current OS only.
> For all three platforms at once → use GitHub Actions (see below).

### Automated build via GitHub Actions

Push a tag and GitHub does the rest:

```bash
git tag v1.0.0
git push --tags
```

GitHub Actions launches three parallel jobs (Linux, Windows, macOS) and attaches all executables to the release. A manual start is also available in the GitHub UI under **Actions → Build Executables → Run workflow**.

## Pickup Reference Values

| Model | Pickup | Bass | Treble |
|-------|--------|------|--------|
| Fender Stratocaster (Single Coil) | Neck / Middle | 2.4 mm | 1.6 mm |
| | Bridge | 2.0 mm | 1.6 mm |
| Fender Telecaster (Single Coil) | Neck | 2.4 mm | 1.6 mm |
| | Bridge | 2.0 mm | 1.6 mm |
| Gibson Les Paul (Humbucker) | Neck | 2.4 mm | 1.6 mm |
| | Bridge | 1.6 mm | 1.6 mm |
| Humbucker general (DiMarzio) | Neck | 3.2 mm | 2.4 mm |
| | Bridge | 2.0 mm | 1.6 mm |
| P90 (Soapbar / Dog Ear) | Neck | 3.0 mm | 2.0 mm |
| | Bridge | 2.5 mm | 1.8 mm |
| Bass Guitar (Humbucker) | Neck | 3.5 mm | 2.5 mm |
| | Bridge | 2.5 mm | 2.0 mm |

All values in mm, string fretted at the last fret.
Sources: Fender, Gibson, DiMarzio, MusicNomad, Seymour Duncan.

## Dependencies

| Package | Version | Purpose |
|---------|---------|---------|
| `numpy` | 1.26.4 | Signal processing |
| `sounddevice` | 0.5.5 | Audio input (PortAudio) |
| `aubio` | 0.4.9 | Pitch detection (YIN algorithm) |

> Under Python 3.13, `aubio` must be compiled from source.
> The build scripts set the required compiler flag automatically.
> For hassle-free installation, Python 3.11 is recommended.

## Project Structure

```
guitar-setup/
├── pickup_analyzer.py        # Main application
├── pickup_analyzer.spec      # PyInstaller configuration
├── requirements.txt          # Runtime dependencies
├── requirements-dev.txt      # + PyInstaller (build)
├── hooks/
│   └── hook-aubio.py         # Bundle aubio C libraries
├── run.sh / run.bat / run.ps1
├── build.sh / build.bat / build.ps1
├── .github/workflows/
│   └── build.yml             # CI/CD for all 3 platforms
└── .gitignore
```

---

---

# Guitar Setup Helper *(Deutsch)*

Echtzeit-Analyse von Tonhöhe und Lautstärke zur Unterstützung beim Einstellen des Pickup-Abstands.
Läuft auf **macOS**, **Windows** und **Linux** – kein Python auf dem Zielsystem erforderlich.

---

## Funktionen

- Echtzeit-Tonhöhenerkennung (Note + Hz + Cent-Abweichung)
- Lautstärkemessung in dBFS mit Balkenanzeige
- Verlaufsgraph für Lautstärke und Pitch-Stabilität
- Intonationswarnung bei Pickup-Magnetzug (> 20 Cent Abweichung)
- Richtwerte für 8 Gitarren- und Bass-Modelle (Fender, Gibson, DiMarzio, P90 u.a.)
- Freie Auswahl des Eingabegeräts
- Sprachwechsel Englisch/Deutsch (Schaltfläche oben rechts)

## Schnellstart (mit Python)

**Voraussetzung:** Python 3.11–3.13

```bash
# macOS / Linux
./run.sh

# Windows (cmd)
run.bat

# Windows (PowerShell)
.\run.ps1
```

Alle Abhängigkeiten werden automatisch in `.venv/` installiert – nichts wird global verändert.

## Build – Standalone Executable

Die fertigen Executables benötigen kein Python auf dem Zielsystem.

### Lokal bauen

```bash
# macOS / Linux
./build.sh

# Windows (cmd)
build.bat

# Windows (PowerShell)
.\build.ps1
```

| Plattform | Ausgabe |
|-----------|---------|
| macOS     | `dist/GuitarSetupHelper.app` + ZIP |
| Windows   | `dist/GuitarSetupHelper.exe` |
| Linux     | `dist/GuitarSetupHelper` |

> **Hinweis:** PyInstaller baut immer nur für das aktuelle Betriebssystem.
> Für alle drei Plattformen → GitHub Actions verwenden (siehe unten).

### Automatischer Build via GitHub Actions

Einen Tag pushen, GitHub erledigt den Rest:

```bash
git tag v1.0.0
git push --tags
```

GitHub Actions startet parallel drei Jobs (Linux, Windows, macOS) und hängt alle Executables als Release-Anhänge an. Manueller Start auch im GitHub UI unter **Actions → Build Executables → Run workflow** möglich.

## Pickup-Richtwerte

| Modell | Pickup | Bass | Treble |
|--------|--------|------|--------|
| Fender Stratocaster (Single Coil) | Neck / Middle | 2,4 mm | 1,6 mm |
| | Bridge | 2,0 mm | 1,6 mm |
| Fender Telecaster (Single Coil) | Neck | 2,4 mm | 1,6 mm |
| | Bridge | 2,0 mm | 1,6 mm |
| Gibson Les Paul (Humbucker) | Neck | 2,4 mm | 1,6 mm |
| | Bridge | 1,6 mm | 1,6 mm |
| Humbucker allg. (DiMarzio) | Neck | 3,2 mm | 2,4 mm |
| | Bridge | 2,0 mm | 1,6 mm |
| P90 (Soapbar / Dog Ear) | Neck | 3,0 mm | 2,0 mm |
| | Bridge | 2,5 mm | 1,8 mm |
| Bass-Gitarre (Humbucker) | Neck | 3,5 mm | 2,5 mm |
| | Bridge | 2,5 mm | 2,0 mm |

Alle Werte in mm, Saite am letzten Bund gedrückt.
Quellen: Fender, Gibson, DiMarzio, MusicNomad, Seymour Duncan.

## Abhängigkeiten

| Paket | Version | Zweck |
|-------|---------|-------|
| `numpy` | 1.26.4 | Signalverarbeitung |
| `sounddevice` | 0.5.5 | Audio-Eingabe (PortAudio) |
| `aubio` | 0.4.9 | Pitch-Erkennung (YIN-Algorithmus) |

> Unter Python 3.13 muss `aubio` aus dem Quellcode kompiliert werden.
> Die Build-Skripte setzen dafür automatisch das nötige Compiler-Flag.
> Für unkomplizierte Installation empfiehlt sich Python 3.11.

## Projektstruktur

```
guitar-setup/
├── pickup_analyzer.py        # Hauptprogramm
├── pickup_analyzer.spec      # PyInstaller-Konfiguration
├── requirements.txt          # Runtime-Abhängigkeiten
├── requirements-dev.txt      # + PyInstaller (Build)
├── hooks/
│   └── hook-aubio.py         # Aubio C-Bibliotheken einbinden
├── run.sh / run.bat / run.ps1
├── build.sh / build.bat / build.ps1
├── .github/workflows/
│   └── build.yml             # CI/CD für alle 3 Plattformen
└── .gitignore
```
