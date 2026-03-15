"""
PyInstaller Spec – Guitar Setup Helper
Unterstuetzt: macOS (onedir/.app), Windows (onefile), Linux (onefile)

Build-Befehl:
    pyinstaller pickup_analyzer.spec
"""
import sys
from PyInstaller.utils.hooks import collect_all

block_cipher = None

# Pakete vollstaendig einsammeln (Python-Module + Binaries + Daten)
aubio_datas,    aubio_binaries,    aubio_imports    = collect_all("aubio")
sd_datas,       sd_binaries,       sd_imports       = collect_all("sounddevice")
numpy_datas,    numpy_binaries,    numpy_imports    = collect_all("numpy")

a = Analysis(
    ["pickup_analyzer.py"],
    pathex=[],
    binaries=aubio_binaries + sd_binaries + numpy_binaries,
    datas=aubio_datas + sd_datas + numpy_datas,
    hiddenimports=aubio_imports + sd_imports + numpy_imports,
    hookspath=["hooks"],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    cipher=block_cipher,
    noarchive=False,
)

pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

# ── macOS: Ordner-Bundle (.app) ─────────────────────────────────────────────
# onefile + windowed ist auf macOS mit tkinter instabil → onedir
if sys.platform == "darwin":
    exe = EXE(
        pyz, a.scripts, [],
        exclude_binaries=True,
        name="GuitarSetupHelper",
        debug=False,
        bootloader_ignore_signals=False,
        strip=False,
        upx=False,
        console=False,
        disable_windowed_traceback=False,
        argv_emulation=False,      # wichtig fuer tkinter auf macOS
        target_arch=None,
        codesign_identity=None,
        entitlements_file=None,
    )
    coll = COLLECT(
        exe, a.binaries, a.zipfiles, a.datas,
        strip=False,
        upx=False,
        upx_exclude=[],
        name="GuitarSetupHelper",
    )
    app = BUNDLE(
        coll,
        name="GuitarSetupHelper.app",
        icon=None,
        bundle_identifier="com.guitarsetup.pickupanalyzer",
        info_plist={
            "NSMicrophoneUsageDescription":
                "Benoetigt Mikrofonzugriff fuer die Echtzeit-Tonhoehenanalyse.",
            "LSMinimumSystemVersion": "10.13.0",
            "NSHighResolutionCapable": True,
        },
    )

# ── Windows / Linux: einzelne ausfuehrbare Datei ────────────────────────────
else:
    exe = EXE(
        pyz, a.scripts, a.binaries, a.zipfiles, a.datas, [],
        name="GuitarSetupHelper",
        debug=False,
        bootloader_ignore_signals=False,
        strip=False,
        upx=True,
        upx_exclude=[],
        runtime_tmpdir=None,
        console=False,             # kein Konsolenfenster
        disable_windowed_traceback=False,
        argv_emulation=False,
        target_arch=None,
        codesign_identity=None,
        entitlements_file=None,
    )
