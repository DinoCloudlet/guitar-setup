#!/usr/bin/env python3
"""
Guitar Setup Helper
===================
Real-time pitch & volume analysis for pickup height adjustment + guitar tuner.
Echtzeit-Analyse von Tonhöhe und Lautstärke zum Einstellen des Abnehmer-Abstands + Stimmgerät.

Runs on / Läuft auf: Linux (ALSA/PulseAudio/PipeWire), macOS (CoreAudio), Windows (WASAPI).
"""

__version__ = "1.1.0"

import sys
import time
import tkinter as tk
from tkinter import ttk
import threading
import numpy as np
import queue

# ─── Windows: DPI awareness ─────────────────────────────────────────────────
if sys.platform == "win32":
    try:
        import ctypes
        ctypes.windll.shcore.SetProcessDpiAwareness(2)
    except Exception:
        try:
            ctypes.windll.user32.SetProcessDPIAware()
        except Exception:
            pass

# ─── Translations / Übersetzungen ───────────────────────────────────────────
STRINGS = {
    "en": {
        "subtitle":          "Real-time pitch & volume for pickup height adjustment",
        "input_device":      "Input Device:",
        "refresh":           "Refresh",
        "guitar_model":      "Guitar Model:",
        "reference_values":  "Reference Values:",
        "info_prefix":       "Info:",
        "pitch":             "PITCH",
        "cents_header":      "CENTS  (Deviation  +-50)",
        "volume":            "VOLUME",
        "history":           "HISTORY  –  Volume (green)  &  Pitch Stability (blue)",
        "start_pickup":      "  Start Analysis",
        "start_tuner":       "  Start Tuning",
        "stop":              "  Stop",
        "ready":             "Ready",
        "running":           "Running – Microphone active",
        "stopped":           "Stopped",
        "paused":            "Paused – switch tab to resume",
        "no_signal":         "(no signal)",
        "error_prefix":      "Error:",
        "install_hint":      "Please install dependencies:\npip install sounddevice aubio numpy",
        "warn_intonation":   "WARNING: Intonation problem! Pickup too close to strings \u2192 increase distance!",
        "intonation_stable": "Intonation stable",
        "default_device":    "Default Device (System Default)",
        "device_error":      "Default Device  (Error: {e})",
        "lang_btn":          "DE",
        "tab_pickup":        "Pickup Analyzer",
        "tab_tuner":         "Tuner",
        "tuner_target":      "String {number}  –  {note}   ({freq:.2f} Hz)",
        "tune_up":           "\u2191  Too low  –  tune up",
        "tune_down":         "\u2193  Too high  –  tune down",
        "in_tune_msg":       "\u2713  In tune!",
        "relative":          "RELATIVE INDICATOR",
        "auto_lbl":          "Auto-continue (2 s)",
        "next_string":       "Next String  \u203a",
        "all_tuned":         "\u2713  All strings in tune!",
        "tuner_ready":       "Press  Start  to begin tuning",
        "hold_progress":     "Hold in tune\u2026",
        "string_label":      "String",
    },
    "de": {
        "subtitle":          "Echtzeit-Tonhoehe & Lautstaerke zum Einstellen des Abnehmer-Abstands",
        "input_device":      "Eingabegeraet:",
        "refresh":           "Aktualisieren",
        "guitar_model":      "Gitarrenmodell:",
        "reference_values":  "Richtwerte:",
        "info_prefix":       "Info:",
        "pitch":             "TONHOEHE",
        "cents_header":      "CENTS  (Verstimmung  +-50)",
        "volume":            "LAUTSTAERKE",
        "history":           "VERLAUF  \u2013  Lautstaerke (gruen)  &  Pitch-Stabilitaet (blau)",
        "start_pickup":      "  Messung starten",
        "start_tuner":       "  Stimmen starten",
        "stop":              "  Stopp",
        "ready":             "Bereit",
        "running":           "Laeuft \u2013 Mikrofon aktiv",
        "stopped":           "Gestoppt",
        "paused":            "Pausiert \u2013 Tab wechseln zum Fortfahren",
        "no_signal":         "(kein Signal)",
        "error_prefix":      "Fehler:",
        "install_hint":      "Bitte Abhaengigkeiten installieren:\npip install sounddevice aubio numpy",
        "warn_intonation":   "WARNUNG: Intonationsproblem! Pickup zu nah an den Saiten \u2192 Abstand vergroessern!",
        "intonation_stable": "Intonation stabil",
        "default_device":    "Standard-Geraet (System-Default)",
        "device_error":      "Standard-Geraet  (Fehler: {e})",
        "lang_btn":          "EN",
        "tab_pickup":        "Pickup-Einstellung",
        "tab_tuner":         "Stimmgeraet",
        "tuner_target":      "Saite {number}  –  {note}   ({freq:.2f} Hz)",
        "tune_up":           "\u2191  Zu tief  –  hochstimmen",
        "tune_down":         "\u2193  Zu hoch  –  tieferstimmen",
        "in_tune_msg":       "\u2713  Gestimmt!",
        "relative":          "RELATIVANZEIGE",
        "auto_lbl":          "Auto-weiter (2 s)",
        "next_string":       "Naechste Saite  \u203a",
        "all_tuned":         "\u2713  Alle Saiten gestimmt!",
        "tuner_ready":       "Start druecken zum Stimmen",
        "hold_progress":     "Halten\u2026",
        "string_label":      "Saite",
    },
}

# ─── Guitar presets ──────────────────────────────────────────────────────────
GUITAR_PRESETS = {
    "Fender Stratocaster (Single Coil)": {
        "pickups": {
            "Neck":   {"bass": 2.4, "treble": 1.6},
            "Middle": {"bass": 2.4, "treble": 1.6},
            "Bridge": {"bass": 2.0, "treble": 1.6},
        },
        "info": {
            "en": "Strat-itis: too little distance creates a 'warbly' tone, especially in higher positions.",
            "de": "Strat-itis: Bei zu geringem Abstand entsteht ein 'warbly' Ton, besonders in hohen Lagen.",
        },
    },
    "Fender Telecaster (Single Coil)": {
        "pickups": {
            "Neck":   {"bass": 2.4, "treble": 1.6},
            "Bridge": {"bass": 2.0, "treble": 1.6},
        },
        "info": {
            "en": "Set bridge pickup slightly lower than neck for balanced output.",
            "de": "Bridge-Pickup oft etwas tiefer als Neck einstellen fuer ausgeglichenen Output.",
        },
    },
    "Gibson Les Paul (Humbucker)": {
        "pickups": {
            "Neck":   {"bass": 2.4, "treble": 1.6},
            "Bridge": {"bass": 1.6, "treble": 1.6},
        },
        "info": {
            "en": "Humbuckers tolerate slightly less distance than single coils.",
            "de": "Humbuckers tolerieren etwas weniger Abstand als Single Coils.",
        },
    },
    "Humbucker general (DiMarzio)": {
        "pickups": {
            "Neck":   {"bass": 3.2, "treble": 2.4},
            "Bridge": {"bass": 2.0, "treble": 1.6},
        },
        "info": {
            "en": "DiMarzio starting point for standard humbuckers. Fine-tune by ear afterwards.",
            "de": "DiMarzio-Startpunkt fuer Standard-Humbuckers. Danach nach Gehoer feinjustieren.",
        },
    },
    "Single Coil general (DiMarzio)": {
        "pickups": {
            "Neck":   {"bass": 3.2, "treble": 2.4},
            "Middle": {"bass": 3.2, "treble": 2.4},
            "Bridge": {"bass": 2.4, "treble": 1.6},
        },
        "info": {
            "en": "Good starting point for generic single-coil pickups.",
            "de": "Guter Ausgangspunkt fuer generische Single-Coil-Pickups.",
        },
    },
    "P90 (Soapbar / Dog Ear)": {
        "pickups": {
            "Neck":   {"bass": 3.0, "treble": 2.0},
            "Bridge": {"bass": 2.5, "treble": 1.8},
        },
        "info": {
            "en": "P90s: pole pieces individually adjustable for string balance.",
            "de": "P90s: Polstuecke individuell nachjustierbar fuer String-Balance.",
        },
    },
    "Ibanez / Super-Strat (body-mount)": {
        "pickups": {
            "Neck":   {"bass": 2.8, "treble": 2.0},
            "Bridge": {"bass": 1.8, "treble": 1.4},
        },
        "info": {
            "en": "Body-mounted pickups: turn screw COUNTER-clockwise to raise.",
            "de": "Body-montierte Pickups: Schraube GEGEN den Uhrzeigersinn = anheben.",
        },
    },
    "Bass Guitar (Humbucker)": {
        "pickups": {
            "Neck":   {"bass": 3.5, "treble": 2.5},
            "Bridge": {"bass": 2.5, "treble": 2.0},
        },
        "info": {
            "en": "Bass strings vibrate with wider excursion – keep pickups slightly lower.",
            "de": "Bass-Saiten schwingen weiter aus - Pickups etwas tiefer halten.",
        },
    },
}

# ─── Standard guitar tuning ──────────────────────────────────────────────────
GUITAR_STRINGS = [
    {"number": 6, "label": "E", "note": "E2", "freq": 82.41,  "width": 4},
    {"number": 5, "label": "A", "note": "A2", "freq": 110.00, "width": 3},
    {"number": 4, "label": "D", "note": "D3", "freq": 146.83, "width": 2.5},
    {"number": 3, "label": "G", "note": "G3", "freq": 196.00, "width": 2},
    {"number": 2, "label": "B", "note": "B3", "freq": 246.94, "width": 1.5},
    {"number": 1, "label": "e", "note": "E4", "freq": 329.63, "width": 1},
]

SAMPLERATE  = 44100
HOP_SIZE    = 1024
BUFFER_SIZE = 2048

audio_queue: queue.Queue = queue.Queue()
running = False

# ─── Note reference A1–A5 ────────────────────────────────────────────────────
_CHROMATIC = ['C', 'C#', 'D', 'D#', 'E', 'F', 'F#', 'G', 'G#', 'A', 'A#', 'B']

def _build_note_reference():
    result = []
    for semitone in range(-36, 13):
        sc4      = semitone + 9
        note_idx = sc4 % 12
        octave   = 4 + sc4 // 12
        label    = f"{_CHROMATIC[note_idx]}{octave}"
        result.append((label, note_idx == 0, '#' in label))
    return result

NOTE_REFERENCE = _build_note_reference()


# ─── Helper functions ────────────────────────────────────────────────────────
def hz_to_note(freq: float):
    notes = ['C', 'C#', 'D', 'D#', 'E', 'F', 'F#', 'G', 'G#', 'A', 'A#', 'B']
    a4 = 440.0
    semitones  = round(12 * np.log2(freq / a4))
    note_index = (semitones + 9) % 12
    octave     = (semitones + 9) // 12 + 4
    cents      = 1200 * np.log2(freq / (a4 * 2 ** (semitones / 12)))
    return f"{notes[note_index]}{octave}", cents


def cents_to_target(freq: float, target_freq: float) -> float:
    return 1200 * np.log2(freq / target_freq)


def get_input_devices(default_label: str, error_template: str):
    try:
        import sounddevice as sd
        devices = sd.query_devices()
        result = [(-1, default_label)]
        for i, d in enumerate(devices):
            if d["max_input_channels"] > 0:
                api = sd.query_hostapis(d["hostapi"])["name"]
                result.append((i, f"{d['name']}  [{api}]"))
        return result
    except Exception as e:
        return [(-1, error_template.format(e=e))]


# ─── Audio thread ────────────────────────────────────────────────────────────
def audio_thread(q: queue.Queue, device_index: int):
    try:
        import sounddevice as sd
        import aubio
    except ImportError as e:
        q.put(("error", str(e)))
        return

    pitch_detector = aubio.pitch("yin", BUFFER_SIZE, HOP_SIZE, SAMPLERATE)
    pitch_detector.set_unit("Hz")
    pitch_detector.set_silence(-40)

    global running

    def callback(indata, frames, time_info, status):
        if not running:
            raise sd.CallbackStop()
        samples     = indata[:, 0].astype(np.float32)
        pitch       = float(pitch_detector(samples)[0])
        confidence  = float(pitch_detector.get_confidence())
        rms         = float(np.sqrt(np.mean(samples ** 2)))
        loudness_db = 20.0 * np.log10(rms + 1e-10)
        q.put(("data", pitch, confidence, loudness_db))

    try:
        kwargs = dict(samplerate=SAMPLERATE, blocksize=HOP_SIZE,
                      dtype="float32", channels=1, callback=callback)
        if device_index >= 0:
            kwargs["device"] = device_index
        with sd.InputStream(**kwargs):
            while running:
                sd.sleep(40)
    except sd.CallbackStop:
        pass
    except Exception as e:
        q.put(("error", str(e)))


# ─── Colours ─────────────────────────────────────────────────────────────────
BG      = "#1a1a2e"
BG2     = "#16213e"
BG3     = "#0f3460"
BG_DARK = "#0d0d1a"
BG_BTN  = "#1565c0"
C_BLUE  = "#4fc3f7"
C_GREEN = "#69f0ae"
C_YELLOW= "#fff176"
C_RED   = "#ff5252"
C_GREY  = "#9e9e9e"
C_LABEL = "#90caf9"
C_TEXT  = "#e0e0e0"
C_MUTED = "#bdbdbd"


# ─── Application ─────────────────────────────────────────────────────────────
class PickupAnalyzerApp:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.geometry("740x940")
        self.root.minsize(620, 660)
        self.root.configure(bg=BG)
        self.root.resizable(True, True)

        self.lang       = "en"
        self.is_running = False   # audio thread active
        self.active_tab = 0       # 0 = pickup, 1 = tuner

        # Pickup state
        self.selected_guitar  = tk.StringVar(value=list(GUITAR_PRESETS.keys())[0])
        self.selected_device  = tk.StringVar()
        self.device_map: list = []
        self.pitch_history:    list = []
        self.loudness_history: list = []
        self.max_history = 90

        # Tuner state
        self.tuner_string_idx  = 0
        self.tuner_tuned: set  = set()
        self.tuner_in_tune_t   = None
        self.auto_continue_var = tk.BooleanVar(value=True)

        self._build_ui()
        self._apply_language()
        self._update_presets()
        self._refresh_devices()

    def s(self, key: str) -> str:
        return STRINGS[self.lang][key]

    # ══════════════════════════════════════════════════════════════════════
    # Top-level layout
    # ══════════════════════════════════════════════════════════════════════
    def _build_ui(self):
        style = ttk.Style()
        style.theme_use("clam")

        style.configure("TNotebook",
                         background=BG, borderwidth=0, tabmargins=[2, 4, 0, 0])
        style.configure("TNotebook.Tab",
                         background=BG2, foreground=C_MUTED,
                         font=("Helvetica", 10, "bold"), padding=(16, 6))
        style.map("TNotebook.Tab",
                  background=[("selected", BG3)],
                  foreground=[("selected", C_TEXT)])

        style.configure("TCombobox",
                         fieldbackground=BG2, background=BG_BTN,
                         foreground=C_TEXT, selectforeground=C_TEXT,
                         selectbackground=BG3, insertcolor=C_TEXT,
                         arrowcolor=C_TEXT, arrowsize=14, padding=(6, 4))
        style.map("TCombobox",
                  fieldbackground=[("readonly", BG2)],
                  foreground=[("readonly", C_TEXT)],
                  selectforeground=[("readonly", C_TEXT)],
                  selectbackground=[("readonly", BG3)],
                  background=[("active", BG_BTN), ("!active", BG_BTN)])

        for name, bg, abg in [
            ("Utility", BG_BTN,    "#1976d2"),
            ("Start",   "#2e7d32", "#43a047"),
            ("Stop",    "#c62828", "#ef5350"),
            ("Next",    BG_BTN,    "#1976d2"),
        ]:
            style.configure(f"{name}.TButton",
                             background=bg, foreground="white",
                             font=("Helvetica", 11 if name in ("Start","Stop") else 9, "bold"),
                             padding=(20 if name in ("Start","Stop") else 10, 7 if name in ("Start","Stop") else 4),
                             relief="flat", borderwidth=0)
            style.map(f"{name}.TButton",
                      background=[("active", abg), ("disabled", "#37474f"), ("!active", bg)],
                      foreground=[("active", "white"), ("disabled", "#78909c"), ("!active", "white")])

        # ── Shared header (above notebook) ────────────────────────────────
        top = tk.Frame(self.root, bg=BG)
        top.pack(fill="x", padx=14, pady=(10, 0))

        # Title row
        title_row = tk.Frame(top, bg=BG)
        title_row.pack(fill="x")

        tk.Label(title_row, text="Guitar Setup Helper",
                 font=("Helvetica", 17, "bold"), fg=C_TEXT, bg=BG).pack(side="left")

        right_row = tk.Frame(title_row, bg=BG)
        right_row.pack(side="right", anchor="s", pady=(0, 3))

        self.lang_btn = ttk.Button(right_row, style="Utility.TButton",
                                   cursor="hand2", command=self._toggle_language)
        self.lang_btn.pack(side="right", padx=(6, 0))

        tk.Label(right_row, text=f"v{__version__}",
                 font=("Helvetica", 9), fg=C_MUTED, bg=BG).pack(side="right", padx=(0, 6))

        self.subtitle_label = tk.Label(top, font=("Helvetica", 9), fg=C_MUTED, bg=BG)
        self.subtitle_label.pack(anchor="w", pady=(1, 6))

        # Device row
        dev_row = tk.Frame(top, bg=BG2, padx=12, pady=8)
        dev_row.pack(fill="x")

        self.device_label = tk.Label(dev_row, font=("Helvetica", 10, "bold"),
                                      fg=C_TEXT, bg=BG2)
        self.device_label.grid(row=0, column=0, sticky="w")

        self.device_combo = ttk.Combobox(dev_row, textvariable=self.selected_device,
                                          state="readonly", width=50, font=("Helvetica", 9))
        self.device_combo.grid(row=0, column=1, padx=(10, 0))

        self.refresh_btn = ttk.Button(dev_row, style="Utility.TButton",
                                       cursor="hand2", command=self._refresh_devices)
        self.refresh_btn.grid(row=0, column=2, padx=(8, 0))

        # Start / Stop / Status row
        ctrl_row = tk.Frame(top, bg=BG)
        ctrl_row.pack(fill="x", pady=(8, 4))

        self.start_btn = ttk.Button(ctrl_row, style="Start.TButton",
                                     cursor="hand2", command=self._start)
        self.start_btn.pack(side="left", padx=(0, 8))

        self.stop_btn = ttk.Button(ctrl_row, style="Stop.TButton",
                                    cursor="hand2", command=self._stop, state="disabled")
        self.stop_btn.pack(side="left")

        self.status_label = tk.Label(ctrl_row, font=("Helvetica", 10),
                                      fg=C_MUTED, bg=BG)
        self.status_label.pack(side="left", padx=(16, 0))

        # Separator
        tk.Frame(self.root, bg=BG3, height=1).pack(fill="x", padx=14, pady=(4, 0))

        # ── Notebook ──────────────────────────────────────────────────────
        self.notebook = ttk.Notebook(self.root)
        self.notebook.pack(fill="both", expand=True, padx=6, pady=4)
        self.notebook.bind("<<NotebookTabChanged>>", self._on_tab_change)

        tab1 = tk.Frame(self.notebook, bg=BG)
        tab2 = tk.Frame(self.notebook, bg=BG)
        self.notebook.add(tab1, text="  Pickup Analyzer  ")
        self.notebook.add(tab2, text="  Tuner  ")

        self._build_pickup_tab(tab1)
        self._build_tuner_tab(tab2)

    # ── Tab switch ────────────────────────────────────────────────────────
    def _on_tab_change(self, _event=None):
        self.active_tab = self.notebook.index("current")
        # Update start button label for the active tab
        self._update_start_label()
        # If running, reset in-tune timer (tuner) on tab switch
        if self.is_running and self.active_tab == 1:
            self.tuner_in_tune_t = None
            self._draw_hold_progress(0.0)
            self.status_label.config(text=self.s("running"), fg=C_GREEN)
        elif self.is_running and self.active_tab == 0:
            self.status_label.config(text=self.s("running"), fg=C_GREEN)

    def _update_start_label(self):
        key = "start_tuner" if self.active_tab == 1 else "start_pickup"
        self.start_btn.config(text=self.s(key))

    # ══════════════════════════════════════════════════════════════════════
    # Tab 1 – Pickup Analyzer
    # ══════════════════════════════════════════════════════════════════════
    def _build_pickup_tab(self, parent):
        # Guitar model
        sel_f = tk.Frame(parent, bg=BG2, padx=14, pady=8)
        sel_f.pack(fill="x", padx=20, pady=(14, 3))

        self.guitar_label = tk.Label(sel_f, font=("Helvetica", 10, "bold"),
                                      fg=C_TEXT, bg=BG2)
        self.guitar_label.grid(row=0, column=0, sticky="w")

        guitar_combo = ttk.Combobox(sel_f, textvariable=self.selected_guitar,
                                     values=list(GUITAR_PRESETS.keys()),
                                     state="readonly", width=53, font=("Helvetica", 9))
        guitar_combo.grid(row=0, column=1, padx=(10, 0))
        guitar_combo.bind("<<ComboboxSelected>>", lambda _: self._update_presets())

        # Presets panel
        self.preset_frame = tk.Frame(parent, bg=BG2, padx=14, pady=8)
        self.preset_frame.pack(fill="x", padx=20, pady=3)

        # Pitch panel
        pf = tk.Frame(parent, bg=BG3, padx=14, pady=10)
        pf.pack(fill="x", padx=20, pady=3)

        self.pitch_lbl = tk.Label(pf, font=("Helvetica", 9, "bold"), fg=C_LABEL, bg=BG3)
        self.pitch_lbl.grid(row=0, column=0, sticky="w")

        self.cents_hdr_lbl = tk.Label(pf, font=("Helvetica", 9, "bold"), fg=C_LABEL, bg=BG3)
        self.cents_hdr_lbl.grid(row=0, column=1, sticky="w", padx=(30, 0))

        self.note_label = tk.Label(pf, text="---", font=("Courier", 44, "bold"),
                                    fg=C_BLUE, bg=BG3)
        self.note_label.grid(row=1, column=0, sticky="w")

        self.freq_label = tk.Label(pf, text="0.0 Hz", font=("Helvetica", 12),
                                    fg="#81d4fa", bg=BG3)
        self.freq_label.grid(row=2, column=0, sticky="w")

        self.cents_label = tk.Label(pf, text="0 c", font=("Courier", 38, "bold"),
                                     fg=C_YELLOW, bg=BG3)
        self.cents_label.grid(row=1, column=1, sticky="w", padx=(30, 0))

        self.tuning_canvas = tk.Canvas(pf, width=320, height=20,
                                        bg=BG_DARK, highlightthickness=0)
        self.tuning_canvas.grid(row=2, column=1, sticky="w", padx=(30, 0))
        self._draw_tuning_bar(self.tuning_canvas, 0)

        self.note_ref_canvas = tk.Canvas(pf, width=660, height=46,
                                          bg=BG_DARK, highlightthickness=0)
        self.note_ref_canvas.grid(row=3, column=0, columnspan=2,
                                   sticky="w", pady=(10, 4))
        self._draw_note_reference(self.note_ref_canvas, None)

        # Volume
        lf = tk.Frame(parent, bg=BG3, padx=14, pady=10)
        lf.pack(fill="x", padx=20, pady=3)

        self.volume_lbl = tk.Label(lf, font=("Helvetica", 9, "bold"), fg=C_LABEL, bg=BG3)
        self.volume_lbl.pack(anchor="w")

        self.loudness_label = tk.Label(lf, text="-inf  dBFS",
                                        font=("Courier", 38, "bold"), fg=C_GREEN, bg=BG3)
        self.loudness_label.pack(anchor="w")

        self.loudness_canvas = tk.Canvas(lf, width=660, height=22,
                                          bg=BG_DARK, highlightthickness=0)
        self.loudness_canvas.pack(anchor="w", pady=(4, 0))

        # History
        gf = tk.Frame(parent, bg=BG2, padx=10, pady=6)
        gf.pack(fill="x", padx=20, pady=3)

        self.history_lbl = tk.Label(gf, font=("Helvetica", 9), fg=C_MUTED, bg=BG2)
        self.history_lbl.pack(anchor="w")

        self.graph_canvas = tk.Canvas(gf, width=680, height=80, bg=BG_DARK,
                                       highlightthickness=1, highlightbackground="#333")
        self.graph_canvas.pack()

        self.warning_label = tk.Label(parent, text="",
                                       font=("Helvetica", 11, "bold"),
                                       fg=C_RED, bg=BG, wraplength=680)
        self.warning_label.pack(pady=4)

    # ══════════════════════════════════════════════════════════════════════
    # Tab 2 – Tuner
    # ══════════════════════════════════════════════════════════════════════
    def _build_tuner_tab(self, parent):
        # Target info
        info_f = tk.Frame(parent, bg=BG2, padx=14, pady=10)
        info_f.pack(fill="x", padx=20, pady=(14, 3))

        self.tuner_target_lbl = tk.Label(info_f, text="",
                                          font=("Helvetica", 13, "bold"),
                                          fg=C_BLUE, bg=BG2)
        self.tuner_target_lbl.pack(anchor="w")

        # String visualisation
        sv_f = tk.Frame(parent, bg=BG2, padx=14, pady=10)
        sv_f.pack(fill="x", padx=20, pady=3)

        self.strings_canvas = tk.Canvas(sv_f, width=660, height=120,
                                         bg=BG_DARK, highlightthickness=0)
        self.strings_canvas.pack()
        self._draw_strings()

        # Pitch panel
        pf = tk.Frame(parent, bg=BG3, padx=14, pady=10)
        pf.pack(fill="x", padx=20, pady=3)

        self.t_pitch_lbl = tk.Label(pf, font=("Helvetica", 9, "bold"), fg=C_LABEL, bg=BG3)
        self.t_pitch_lbl.grid(row=0, column=0, sticky="w")

        self.t_cents_hdr = tk.Label(pf, font=("Helvetica", 9, "bold"), fg=C_LABEL, bg=BG3)
        self.t_cents_hdr.grid(row=0, column=1, sticky="w", padx=(30, 0))

        self.t_note_lbl = tk.Label(pf, text="---", font=("Courier", 44, "bold"),
                                    fg=C_BLUE, bg=BG3)
        self.t_note_lbl.grid(row=1, column=0, sticky="w")

        self.t_freq_lbl = tk.Label(pf, text="0.0 Hz", font=("Helvetica", 12),
                                    fg="#81d4fa", bg=BG3)
        self.t_freq_lbl.grid(row=2, column=0, sticky="w")

        self.t_cents_lbl = tk.Label(pf, text="0 c", font=("Courier", 38, "bold"),
                                     fg=C_YELLOW, bg=BG3)
        self.t_cents_lbl.grid(row=1, column=1, sticky="w", padx=(30, 0))

        self.t_tuning_canvas = tk.Canvas(pf, width=320, height=20,
                                          bg=BG_DARK, highlightthickness=0)
        self.t_tuning_canvas.grid(row=2, column=1, sticky="w", padx=(30, 0))
        self._draw_tuning_bar(self.t_tuning_canvas, 0)

        self.t_note_ref_canvas = tk.Canvas(pf, width=660, height=46,
                                            bg=BG_DARK, highlightthickness=0)
        self.t_note_ref_canvas.grid(row=3, column=0, columnspan=2,
                                     sticky="w", pady=(10, 4))
        self._draw_note_reference(self.t_note_ref_canvas, None)

        # Relative indicator
        rf = tk.Frame(parent, bg=BG3, padx=14, pady=8)
        rf.pack(fill="x", padx=20, pady=3)

        self.relative_hdr = tk.Label(rf, font=("Helvetica", 9, "bold"), fg=C_LABEL, bg=BG3)
        self.relative_hdr.pack(anchor="w")

        self.relative_canvas = tk.Canvas(rf, width=660, height=54,
                                          bg=BG_DARK, highlightthickness=0)
        self.relative_canvas.pack(pady=(4, 2))
        self._draw_relative_indicator(None)

        self.relative_msg = tk.Label(rf, text="",
                                      font=("Helvetica", 13, "bold"),
                                      fg=C_MUTED, bg=BG3)
        self.relative_msg.pack(anchor="w", pady=(2, 0))

        # Hold progress bar
        self.progress_canvas = tk.Canvas(parent, width=660, height=12,
                                          bg=BG_DARK, highlightthickness=0)
        self.progress_canvas.pack(padx=34, pady=(4, 0))
        self._draw_hold_progress(0.0)

        # Auto-continue + Next String
        ctrl_f = tk.Frame(parent, bg=BG)
        ctrl_f.pack(fill="x", padx=20, pady=(8, 2))

        self.auto_chk = ttk.Checkbutton(ctrl_f, variable=self.auto_continue_var)
        self.auto_chk.pack(side="left")

        self.auto_chk_lbl = tk.Label(ctrl_f, font=("Helvetica", 10),
                                      fg=C_MUTED, bg=BG)
        self.auto_chk_lbl.pack(side="left", padx=(4, 20))

        self.next_btn = ttk.Button(ctrl_f, style="Next.TButton", cursor="hand2",
                                    command=self._next_string, state="disabled")
        self.next_btn.pack(side="left")

    # ══════════════════════════════════════════════════════════════════════
    # Language
    # ══════════════════════════════════════════════════════════════════════
    def _toggle_language(self):
        self.lang = "de" if self.lang == "en" else "en"
        self._apply_language()
        self._update_presets()
        self._refresh_devices()

    def _apply_language(self):
        self.root.title("Guitar Setup Helper")
        self.notebook.tab(0, text=f"  {self.s('tab_pickup')}  ")
        self.notebook.tab(1, text=f"  {self.s('tab_tuner')}  ")
        # Shared controls
        self.subtitle_label.config(text=self.s("subtitle"))
        self.device_label.config(text=self.s("input_device"))
        self.refresh_btn.config(text=self.s("refresh"))
        self.stop_btn.config(text=self.s("stop"))
        self.lang_btn.config(text=self.s("lang_btn"))
        self._update_start_label()
        # Pickup tab
        self.guitar_label.config(text=self.s("guitar_model"))
        self.pitch_lbl.config(text=self.s("pitch"))
        self.cents_hdr_lbl.config(text=self.s("cents_header"))
        self.volume_lbl.config(text=self.s("volume"))
        self.history_lbl.config(text=self.s("history"))
        # Tuner tab
        self.t_pitch_lbl.config(text=self.s("pitch"))
        self.t_cents_hdr.config(text=self.s("cents_header"))
        self.relative_hdr.config(text=self.s("relative"))
        self.auto_chk_lbl.config(text=self.s("auto_lbl"))
        self.next_btn.config(text=self.s("next_string"))
        self._refresh_tuner_target()
        # Status
        if self.is_running:
            self.status_label.config(text=self.s("running"), fg=C_GREEN)
        else:
            self.status_label.config(text=self.s("ready"), fg=C_MUTED)

    # ══════════════════════════════════════════════════════════════════════
    # Devices
    # ══════════════════════════════════════════════════════════════════════
    def _refresh_devices(self):
        self.device_map = get_input_devices(
            default_label=self.s("default_device"),
            error_template=self.s("device_error"),
        )
        labels = [label for _, label in self.device_map]
        self.device_combo["values"] = labels
        if labels:
            self.device_combo.current(0)

    def _get_selected_device_index(self) -> int:
        sel = self.selected_device.get()
        for idx, label in self.device_map:
            if label == sel:
                return idx
        return -1

    # ══════════════════════════════════════════════════════════════════════
    # Presets
    # ══════════════════════════════════════════════════════════════════════
    def _update_presets(self):
        for w in self.preset_frame.winfo_children():
            w.destroy()
        guitar = self.selected_guitar.get()
        preset = GUITAR_PRESETS[guitar]

        tk.Label(self.preset_frame,
                 text=f"{self.s('reference_values')}  {guitar}",
                 font=("Helvetica", 10, "bold"), fg=C_TEXT, bg=BG2).pack(anchor="w")

        row = tk.Frame(self.preset_frame, bg=BG2)
        row.pack(fill="x", pady=(5, 0))

        for name, vals in preset["pickups"].items():
            cell = tk.Frame(row, bg=BG3, padx=10, pady=6)
            cell.pack(side="left", padx=5)
            tk.Label(cell, text=name, font=("Helvetica", 9, "bold"),
                     fg=C_BLUE, bg=BG3).pack()
            tk.Label(cell, text=f"Bass:   {vals['bass']:.1f} mm",
                     font=("Courier", 9), fg=C_GREEN, bg=BG3).pack(anchor="w")
            tk.Label(cell, text=f"Treble: {vals['treble']:.1f} mm",
                     font=("Courier", 9), fg=C_YELLOW, bg=BG3).pack(anchor="w")

        tk.Label(self.preset_frame,
                 text=f"{self.s('info_prefix')} {preset['info'][self.lang]}",
                 font=("Helvetica", 9, "italic"), fg=C_MUTED, bg=BG2,
                 wraplength=680).pack(anchor="w", pady=(6, 0))

    # ══════════════════════════════════════════════════════════════════════
    # Shared drawing helpers
    # ══════════════════════════════════════════════════════════════════════
    def _draw_tuning_bar(self, canvas: tk.Canvas, cents: float):
        canvas.delete("all")
        canvas.create_rectangle(0, 0, 320, 20, fill=BG_DARK, outline="")
        canvas.create_line(160, 0, 160, 20, fill="#555", width=1)
        for offset in (31, 62, 155):
            for x in (160 - offset, 160 + offset):
                canvas.create_line(x, 5, x, 15, fill="#444", width=1)
        clamped = max(-50.0, min(50.0, cents))
        x = int(160 + clamped * 3.1)
        color = C_GREEN if abs(cents) < 5 else (C_RED if abs(cents) > 20 else C_YELLOW)
        x0, x1 = min(160, x), max(160, x)
        if x0 == x1:
            x0, x1 = x - 2, x + 2
        canvas.create_rectangle(x0, 3, x1, 17, fill=color, outline="")

    def _draw_note_reference(self, canvas: tk.Canvas, active):
        canvas.delete("all")
        W, H, LBL = 660, 46, 12
        n = len(NOTE_REFERENCE)
        for i, (label, is_c, is_sharp) in enumerate(NOTE_REFERENCE):
            x0 = int(i * W / n)
            x1 = int((i + 1) * W / n) - 1
            cx = (x0 + x1) // 2
            is_active = (label == active)
            if is_active:
                fill, tc, w = C_BLUE, BG, "bold"
            elif is_sharp:
                fill, tc, w = "#111e35", "#3d5a7a", "normal"
            else:
                fill, tc, w = "#1a2e50", "#6a90b8", "normal"
            canvas.create_rectangle(x0, LBL + 2, x1, H - 2, fill=fill, outline="")
            if is_c:
                canvas.create_line(x0, 0, x0, H, fill="#2a3f6f", width=1)
                canvas.create_text(x0 + 3, 1, text=f"C{label[-1]}",
                                   fill="#5577aa", font=("Helvetica", 7), anchor="nw")
            canvas.create_text(cx, (LBL + 2 + H - 2) // 2, text=label[:-1],
                               fill=tc, font=("Helvetica", 7, w), anchor="center")

    def _draw_loudness_bar(self, db: float):
        c = self.loudness_canvas
        c.delete("all")
        frac = max(0.0, min(1.0, (db + 60) / 60))
        w = int(frac * 660)
        color = (C_BLUE if frac < 0.4 else C_GREEN if frac < 0.75
                 else C_YELLOW if frac < 0.9 else C_RED)
        c.create_rectangle(0, 0, 660, 22, fill=BG_DARK, outline="")
        if w > 0:
            c.create_rectangle(0, 2, w, 20, fill=color, outline="")
        for db_mark, lbl in [(-40, "-40"), (-20, "-20"), (-10, "-10"), (-6, "-6")]:
            xm = int((db_mark + 60) / 60 * 660)
            c.create_line(xm, 0, xm, 22, fill="#333", width=1)
            c.create_text(xm + 2, 3, text=lbl, fill="#555",
                           font=("Helvetica", 7), anchor="nw")

    def _draw_graph(self):
        c = self.graph_canvas
        c.delete("all")
        W, H = 680, 80
        c.create_rectangle(0, 0, W, H, fill=BG_DARK, outline="")
        n = self.max_history

        def polyline(history, to_y, color):
            if len(history) < 2:
                return
            pts = []
            for i, v in enumerate(history):
                pts.extend([int(i * W / n), to_y(v)])
            if len(pts) >= 4:
                c.create_line(*pts, fill=color, width=1, smooth=True)

        polyline(self.loudness_history,
                 lambda v: int(H - max(0.0, min(1.0, (v + 60) / 60)) * (H - 4)), C_GREEN)
        polyline(self.pitch_history,
                 lambda v: int(H - max(0.0, 1.0 - abs(v) / 50) * (H - 4)), C_BLUE)

    # ── Tuner-specific drawing ────────────────────────────────────────────
    def _draw_strings(self):
        c = self.strings_canvas
        c.delete("all")
        W, H, pad = 660, 120, 14
        spacing = (H - pad * 2) / (len(GUITAR_STRINGS) - 1)

        for i, st in enumerate(GUITAR_STRINGS):
            y         = int(pad + i * spacing)
            is_active = (i == self.tuner_string_idx) and self.is_running and self.active_tab == 1
            is_tuned  = i in self.tuner_tuned

            color = C_BLUE if is_active else C_GREEN if is_tuned else "#2a3f5f"
            lw    = st["width"] + (2 if is_active else 0)

            c.create_line(40, y, W - 40, y, fill=color, width=lw)
            c.create_text(18, y, text=str(st["number"]),
                          fill=color, font=("Helvetica", 9, "bold"), anchor="center")
            suffix = " \u2713" if is_tuned else ""
            c.create_text(W - 18, y, text=f"{st['note']}{suffix}",
                          fill=color, font=("Helvetica", 9, "bold"), anchor="center")

    def _draw_relative_indicator(self, cents):
        c = self.relative_canvas
        c.delete("all")
        W, H, cx = 660, 54, 330

        c.create_rectangle(0,      0, cx - 30, H, fill="#1a0a0a", outline="")
        c.create_rectangle(cx - 30, 0, cx + 30, H, fill="#0a1a0a", outline="")
        c.create_rectangle(cx + 30, 0, W,      H, fill="#1a0a0a", outline="")

        c.create_text(cx // 2,          H // 2, text="TOO LOW",
                      fill="#5a2020", font=("Helvetica", 10, "bold"), anchor="center")
        c.create_text(cx,               H // 2, text="IN TUNE",
                      fill="#1a4a1a", font=("Helvetica", 10, "bold"), anchor="center")
        c.create_text(cx + (W - cx)//2, H // 2, text="TOO HIGH",
                      fill="#5a2020", font=("Helvetica", 10, "bold"), anchor="center")

        c.create_line(cx, 4, cx, H - 4, fill="#2a5a2a", width=1)

        if cents is None:
            return

        scale = (W / 2 - 4) / 50.0
        pos   = max(-50.0, min(50.0, cents))
        bar_x = int(cx + pos * scale)
        color = C_GREEN if abs(cents) < 5 else (C_YELLOW if abs(cents) < 20 else C_RED)

        x0, x1 = (bar_x, cx) if bar_x < cx else (cx, bar_x)
        if x0 == x1:
            x0, x1 = cx - 3, cx + 3
        c.create_rectangle(x0, 8, x1, H - 8, fill=color, outline="")
        c.create_line(bar_x, 2, bar_x, H - 2, fill="white", width=2)

        lbl_x = min(max(bar_x, 28), W - 28)
        lbl_y = 10 if bar_x < cx else H - 10
        c.create_text(lbl_x, lbl_y, text=f"{cents:+.1f}c",
                      fill="white", font=("Helvetica", 8, "bold"), anchor="center")

    def _draw_hold_progress(self, frac: float):
        c = self.progress_canvas
        c.delete("all")
        c.create_rectangle(0, 0, 660, 12, fill=BG_DARK, outline="")
        if frac > 0:
            c.create_rectangle(0, 1, int(frac * 660), 11, fill=C_GREEN, outline="")

    def _refresh_tuner_target(self):
        if not hasattr(self, "tuner_target_lbl"):
            return
        if self.tuner_string_idx < len(GUITAR_STRINGS):
            st = GUITAR_STRINGS[self.tuner_string_idx]
            self.tuner_target_lbl.config(
                text=self.s("tuner_target").format(
                    number=st["number"], note=st["note"], freq=st["freq"]))
        else:
            self.tuner_target_lbl.config(text=self.s("all_tuned"))

    # ══════════════════════════════════════════════════════════════════════
    # Shared Start / Stop
    # ══════════════════════════════════════════════════════════════════════
    def _start(self):
        global running
        if self.is_running:
            return
        # Reset tuner state when starting fresh on tuner tab
        if self.active_tab == 1:
            self.tuner_string_idx = 0
            self.tuner_tuned.clear()
            self.tuner_in_tune_t = None
            self._draw_strings()
            self._refresh_tuner_target()
            self._draw_hold_progress(0.0)
            self._draw_relative_indicator(None)
            self.relative_msg.config(text="")
            self.next_btn.config(
                state="normal" if not self.auto_continue_var.get() else "disabled")

        self.is_running = True
        running = True
        self.start_btn.config(state="disabled")
        self.stop_btn.config(state="normal")
        self.status_label.config(text=self.s("running"), fg=C_GREEN)

        dev_idx = self._get_selected_device_index()
        threading.Thread(target=audio_thread,
                         args=(audio_queue, dev_idx), daemon=True).start()
        self.root.after(50, self._poll_queue)

    def _stop(self):
        global running
        running = False
        self.is_running = False
        self.start_btn.config(state="normal")
        self.stop_btn.config(state="disabled")
        self.next_btn.config(state="disabled")
        self.status_label.config(text=self.s("stopped"), fg=C_MUTED)
        self.tuner_in_tune_t = None
        self._draw_hold_progress(0.0)
        self._draw_relative_indicator(None)
        self.relative_msg.config(text="")
        self._draw_strings()

    # ══════════════════════════════════════════════════════════════════════
    # Tuner – Next string
    # ══════════════════════════════════════════════════════════════════════
    def _next_string(self):
        self.tuner_tuned.add(self.tuner_string_idx)
        self.tuner_string_idx += 1
        self.tuner_in_tune_t = None
        self._draw_hold_progress(0.0)
        self._draw_strings()
        self._refresh_tuner_target()

        if self.tuner_string_idx >= len(GUITAR_STRINGS):
            self.status_label.config(text=self.s("all_tuned"), fg=C_GREEN)
            self.next_btn.config(state="disabled")
            self._stop()
        elif not self.auto_continue_var.get():
            self.next_btn.config(state="normal")

    # ══════════════════════════════════════════════════════════════════════
    # Audio queue polling – routes to the visible tab only
    # ══════════════════════════════════════════════════════════════════════
    def _poll_queue(self):
        try:
            while True:
                item = audio_queue.get_nowait()
                if item[0] == "error":
                    self.status_label.config(
                        text=f"{self.s('error_prefix')} {item[1]}", fg=C_RED)
                    self.warning_label.config(
                        text=self.s("install_hint"), fg=C_RED)
                    self._stop()
                    return
                elif item[0] == "data":
                    _, pitch, confidence, loudness = item
                    # Only update the currently visible tab
                    if self.active_tab == 0:
                        self._update_pickup_display(pitch, confidence, loudness)
                    else:
                        self._update_tuner_display(pitch, confidence)
        except queue.Empty:
            pass
        if running:
            self.root.after(40, self._poll_queue)

    # ══════════════════════════════════════════════════════════════════════
    # Display updates
    # ══════════════════════════════════════════════════════════════════════
    def _update_pickup_display(self, pitch: float, confidence: float, loudness: float):
        if pitch > 20 and confidence > 0.7:
            note_str, cents = hz_to_note(pitch)
            self.note_label.config(text=note_str, fg=C_BLUE)
            self.freq_label.config(text=f"{pitch:.1f} Hz")
            self.cents_label.config(
                text=f"{cents:+.0f} c",
                fg=C_GREEN if abs(cents) < 5 else (C_RED if abs(cents) > 20 else C_YELLOW))
            self._draw_tuning_bar(self.tuning_canvas, cents)
            self._draw_note_reference(self.note_ref_canvas, note_str)
            self.pitch_history.append(cents)

            if abs(cents) > 20:
                self.warning_label.config(text=self.s("warn_intonation"), fg=C_RED)
            elif abs(cents) < 5:
                self.warning_label.config(text=self.s("intonation_stable"), fg=C_GREEN)
            else:
                self.warning_label.config(text="")
        else:
            self.note_label.config(text="---", fg="#555")
            self.freq_label.config(text=self.s("no_signal"))
            self.cents_label.config(text="-- c", fg=C_GREY)
            self._draw_tuning_bar(self.tuning_canvas, 0)
            self._draw_note_reference(self.note_ref_canvas, None)
            self.pitch_history.append(0.0)
            self.warning_label.config(text="")

        if len(self.pitch_history) > self.max_history:
            self.pitch_history.pop(0)

        self.loudness_label.config(text=f"{loudness:+.1f}  dBFS")
        self._draw_loudness_bar(loudness)
        self.loudness_history.append(loudness)
        if len(self.loudness_history) > self.max_history:
            self.loudness_history.pop(0)
        self._draw_graph()

    def _update_tuner_display(self, pitch: float, confidence: float):
        if self.tuner_string_idx >= len(GUITAR_STRINGS):
            return
        target = GUITAR_STRINGS[self.tuner_string_idx]

        if pitch > 20 and confidence > 0.7:
            note_str, _       = hz_to_note(pitch)
            cents             = cents_to_target(pitch, target["freq"])

            self.t_note_lbl.config(text=note_str, fg=C_BLUE)
            self.t_freq_lbl.config(text=f"{pitch:.1f} Hz")
            self.t_cents_lbl.config(
                text=f"{cents:+.0f} c",
                fg=C_GREEN if abs(cents) < 5 else (C_RED if abs(cents) > 20 else C_YELLOW))
            self._draw_tuning_bar(self.t_tuning_canvas, cents)
            self._draw_note_reference(self.t_note_ref_canvas, note_str)
            self._draw_relative_indicator(cents)

            if abs(cents) < 5:
                self.relative_msg.config(text=self.s("in_tune_msg"), fg=C_GREEN)
            elif cents < 0:
                self.relative_msg.config(text=self.s("tune_up"), fg=C_RED)
            else:
                self.relative_msg.config(text=self.s("tune_down"), fg=C_RED)

            # Auto-continue
            if abs(cents) <= 10:
                if self.tuner_in_tune_t is None:
                    self.tuner_in_tune_t = time.time()
                elapsed = time.time() - self.tuner_in_tune_t
                frac = min(elapsed / 2.0, 1.0)
                self._draw_hold_progress(frac)
                self.status_label.config(
                    text=f"{self.s('hold_progress')}  {elapsed:.1f} s / 2.0 s",
                    fg=C_GREEN)
                if frac >= 1.0 and self.auto_continue_var.get():
                    self._next_string()
            else:
                self.tuner_in_tune_t = None
                self._draw_hold_progress(0.0)
                self.status_label.config(text=self.s("running"), fg=C_GREEN)
        else:
            self.t_note_lbl.config(text="---", fg="#555")
            self.t_freq_lbl.config(text=self.s("no_signal"))
            self.t_cents_lbl.config(text="-- c", fg=C_GREY)
            self._draw_tuning_bar(self.t_tuning_canvas, 0)
            self._draw_note_reference(self.t_note_ref_canvas, None)
            self._draw_relative_indicator(None)
            self.relative_msg.config(text="")
            self.tuner_in_tune_t = None
            self._draw_hold_progress(0.0)


# ─── Entry point ─────────────────────────────────────────────────────────────
if __name__ == "__main__":
    root = tk.Tk()
    PickupAnalyzerApp(root)
    root.mainloop()
