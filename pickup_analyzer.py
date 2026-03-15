#!/usr/bin/env python3
"""
Guitar Setup Helper
===================
Real-time pitch & volume analysis for pickup height adjustment.
Echtzeit-Analyse von Tonhöhe und Lautstärke zum Einstellen des Abnehmer-Abstands.

Runs on / Läuft auf: Linux (ALSA/PulseAudio/PipeWire), macOS (CoreAudio), Windows (WASAPI).
"""

__version__ = "1.0.0"

import sys
import tkinter as tk
from tkinter import ttk
import threading
import numpy as np
import queue

# ─── Windows: DPI awareness – prevents tiny window on HiDPI displays ────────
if sys.platform == "win32":
    try:
        import ctypes
        ctypes.windll.shcore.SetProcessDpiAwareness(2)  # per-monitor DPI aware
    except Exception:
        try:
            ctypes.windll.user32.SetProcessDPIAware()   # fallback: system DPI aware
        except Exception:
            pass

# ─── Translations / Übersetzungen ──────────────────────────────────────────
STRINGS = {
    "en": {
        "subtitle":            "Real-time pitch & volume for pickup height adjustment",
        "input_device":        "Input Device:",
        "refresh":             "Refresh",
        "guitar_model":        "Guitar Model:",
        "reference_values":    "Reference Values:",
        "info_prefix":         "Info:",
        "pitch":               "PITCH",
        "cents_header":        "CENTS  (Deviation  +-50)",
        "volume":              "VOLUME",
        "history":             "HISTORY  –  Volume (green)  &  Pitch Stability (blue)",
        "start":               "  Start Analysis",
        "stop":                "  Stop",
        "ready":               "Ready",
        "running":             "Running – Microphone active",
        "stopped":             "Stopped",
        "no_signal":           "(no signal)",
        "error_prefix":        "Error:",
        "install_hint":        "Please install dependencies:\npip install sounddevice aubio numpy",
        "warn_intonation":     "WARNING: Intonation problem! Pickup too close to strings \u2192 increase distance!",
        "intonation_stable":   "Intonation stable",
        "default_device":      "Default Device (System Default)",
        "device_error":        "Default Device  (Error: {e})",
        "lang_btn":            "DE",
    },
    "de": {
        "subtitle":            "Echtzeit-Tonhoehe & Lautstaerke zum Einstellen des Abnehmer-Abstands",
        "input_device":        "Eingabegeraet:",
        "refresh":             "Aktualisieren",
        "guitar_model":        "Gitarrenmodell:",
        "reference_values":    "Richtwerte:",
        "info_prefix":         "Info:",
        "pitch":               "TONHOEHE",
        "cents_header":        "CENTS  (Verstimmung  +-50)",
        "volume":              "LAUTSTAERKE",
        "history":             "VERLAUF  \u2013  Lautstaerke (gruen)  &  Pitch-Stabilitaet (blau)",
        "start":               "  Messung starten",
        "stop":                "  Stopp",
        "ready":               "Bereit",
        "running":             "Laeuft \u2013 Mikrofon aktiv",
        "stopped":             "Gestoppt",
        "no_signal":           "(kein Signal)",
        "error_prefix":        "Fehler:",
        "install_hint":        "Bitte Abhaengigkeiten installieren:\npip install sounddevice aubio numpy",
        "warn_intonation":     "WARNUNG: Intonationsproblem! Pickup zu nah an den Saiten \u2192 Abstand vergroessern!",
        "intonation_stable":   "Intonation stabil",
        "default_device":      "Standard-Geraet (System-Default)",
        "device_error":        "Standard-Geraet  (Fehler: {e})",
        "lang_btn":            "EN",
    },
}

# ─── Reference values / Richtwerte (mm, string fretted at last fret / Saite am letzten Bund) ──
# Sources / Quellen: Fender, Gibson, DiMarzio, MusicNomad, Seymour Duncan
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

SAMPLERATE  = 44100
HOP_SIZE    = 1024
BUFFER_SIZE = 2048

audio_queue: queue.Queue = queue.Queue()
running = False


# ─── Helper functions / Hilfsfunktionen ────────────────────────────────────
def hz_to_note(freq: float):
    notes = ['C', 'C#', 'D', 'D#', 'E', 'F', 'F#', 'G', 'G#', 'A', 'A#', 'B']
    a4 = 440.0
    semitones  = round(12 * np.log2(freq / a4))
    note_index = (semitones + 9) % 12
    octave     = (semitones + 9) // 12 + 4
    cents      = 1200 * np.log2(freq / (a4 * 2 ** (semitones / 12)))
    return f"{notes[note_index]}{octave}", cents


def get_input_devices(default_label: str, error_template: str):
    """Return list of (index, label) for all input devices."""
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


# ─── Audio thread / Audio-Thread ────────────────────────────────────────────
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

    def callback(indata, frames, time, status):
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


# ─── GUI ────────────────────────────────────────────────────────────────────
BG       = "#1a1a2e"
BG2      = "#16213e"
BG3      = "#0f3460"
BG_DARK  = "#0d0d1a"
C_BLUE   = "#4fc3f7"
C_GREEN  = "#69f0ae"
C_YELLOW = "#fff176"
C_RED    = "#ff5252"
C_GREY   = "#888888"


class PickupAnalyzerApp:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.geometry("720x840")
        self.root.minsize(600, 600)
        self.root.configure(bg=BG)
        self.root.resizable(True, True)

        self.lang = "en"  # default language / Standardsprache

        self.selected_guitar = tk.StringVar(value=list(GUITAR_PRESETS.keys())[0])
        self.selected_device = tk.StringVar()
        self.device_map: list = []

        self.pitch_history:    list = []
        self.loudness_history: list = []
        self.max_history = 90
        self.status_key = "ready"  # tracks current status for language switch

        self._build_ui()
        self._apply_language()
        self._refresh_devices()

    # ── s() shorthand ─────────────────────────────────────────────────────
    def s(self, key: str) -> str:
        """Return the current-language string for the given key."""
        return STRINGS[self.lang][key]

    # ── Build UI (structure only, no text) ────────────────────────────────
    def _build_ui(self):
        # Header
        header_frame = tk.Frame(self.root, bg=BG)
        header_frame.pack(fill="x", padx=20, pady=(14, 2))

        self.title_label = tk.Label(
            header_frame, text="Guitar Setup Helper",
            font=("Helvetica", 19, "bold"), fg="#e0e0e0", bg=BG
        )
        self.title_label.pack(side="left")

        right_frame = tk.Frame(header_frame, bg=BG)
        right_frame.pack(side="right", anchor="s", pady=(0, 4))

        self.lang_btn = tk.Button(
            right_frame, font=("Helvetica", 9, "bold"),
            bg=BG3, fg=C_BLUE, relief="flat", cursor="hand2", padx=6,
            command=self._toggle_language
        )
        self.lang_btn.pack(side="right", padx=(6, 0))

        tk.Label(right_frame, text=f"v{__version__}",
                 font=("Helvetica", 9), fg=C_GREY, bg=BG).pack(side="right")

        self.subtitle_label = tk.Label(
            self.root, font=("Helvetica", 10), fg=C_GREY, bg=BG
        )
        self.subtitle_label.pack(pady=(0, 8))

        # Input device / Eingabegerät
        dev_frame = tk.Frame(self.root, bg=BG2, padx=14, pady=10)
        dev_frame.pack(fill="x", padx=20, pady=3)

        self.device_label = tk.Label(
            dev_frame, font=("Helvetica", 10, "bold"), fg="#e0e0e0", bg=BG2
        )
        self.device_label.grid(row=0, column=0, sticky="w")

        self.device_combo = ttk.Combobox(
            dev_frame, textvariable=self.selected_device,
            state="readonly", width=53, font=("Helvetica", 9)
        )
        self.device_combo.grid(row=0, column=1, padx=(10, 0))

        self.refresh_btn = tk.Button(
            dev_frame, font=("Helvetica", 9),
            bg=BG3, fg=C_BLUE, relief="flat", cursor="hand2", padx=6,
            command=self._refresh_devices
        )
        self.refresh_btn.grid(row=0, column=2, padx=(8, 0))

        # Guitar model / Gitarrenmodell
        sel_frame = tk.Frame(self.root, bg=BG2, padx=14, pady=8)
        sel_frame.pack(fill="x", padx=20, pady=3)

        self.guitar_label = tk.Label(
            sel_frame, font=("Helvetica", 10, "bold"), fg="#e0e0e0", bg=BG2
        )
        self.guitar_label.grid(row=0, column=0, sticky="w")

        guitar_combo = ttk.Combobox(
            sel_frame, textvariable=self.selected_guitar,
            values=list(GUITAR_PRESETS.keys()), state="readonly",
            width=53, font=("Helvetica", 9)
        )
        guitar_combo.grid(row=0, column=1, padx=(10, 0))
        guitar_combo.bind("<<ComboboxSelected>>", lambda _: self._update_presets())

        style = ttk.Style()
        style.theme_use("clam")
        style.configure("TCombobox", fieldbackground=BG3, background=BG3,
                         foreground="white", selectbackground=BG3, arrowcolor="white")

        # Reference values / Richtwerte
        self.preset_frame = tk.Frame(self.root, bg=BG2, padx=14, pady=8)
        self.preset_frame.pack(fill="x", padx=20, pady=3)

        # Pitch / Tonhöhe
        pf = tk.Frame(self.root, bg=BG3, padx=14, pady=10)
        pf.pack(fill="x", padx=20, pady=3)

        self.pitch_lbl = tk.Label(pf, font=("Helvetica", 9, "bold"), fg=C_GREY, bg=BG3)
        self.pitch_lbl.grid(row=0, column=0, sticky="w")

        self.cents_hdr_lbl = tk.Label(pf, font=("Helvetica", 9, "bold"), fg=C_GREY, bg=BG3)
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
        self._draw_tuning_bar(0)

        # Volume / Lautstärke
        lf = tk.Frame(self.root, bg=BG3, padx=14, pady=10)
        lf.pack(fill="x", padx=20, pady=3)

        self.volume_lbl = tk.Label(lf, font=("Helvetica", 9, "bold"), fg=C_GREY, bg=BG3)
        self.volume_lbl.pack(anchor="w")

        self.loudness_label = tk.Label(lf, text="-inf  dBFS",
                                        font=("Courier", 38, "bold"),
                                        fg=C_GREEN, bg=BG3)
        self.loudness_label.pack(anchor="w")

        self.loudness_canvas = tk.Canvas(lf, width=660, height=22,
                                          bg=BG_DARK, highlightthickness=0)
        self.loudness_canvas.pack(anchor="w", pady=(4, 0))

        # History graph / Verlaufsgraph
        gf = tk.Frame(self.root, bg=BG2, padx=10, pady=6)
        gf.pack(fill="x", padx=20, pady=3)

        self.history_lbl = tk.Label(gf, font=("Helvetica", 9), fg=C_GREY, bg=BG2)
        self.history_lbl.pack(anchor="w")

        self.graph_canvas = tk.Canvas(gf, width=680, height=80, bg=BG_DARK,
                                       highlightthickness=1, highlightbackground="#333")
        self.graph_canvas.pack()

        # Warning / Warnung
        self.warning_label = tk.Label(self.root, text="",
                                       font=("Helvetica", 11, "bold"),
                                       fg=C_RED, bg=BG, wraplength=680)
        self.warning_label.pack(pady=4)

        # Buttons
        btn_frame = tk.Frame(self.root, bg=BG)
        btn_frame.pack(pady=8)

        self.start_btn = tk.Button(
            btn_frame, font=("Helvetica", 12, "bold"), bg="#43a047", fg="white",
            padx=22, pady=8, relief="flat", cursor="hand2",
            command=self.start_analysis
        )
        self.start_btn.pack(side="left", padx=8)

        self.stop_btn = tk.Button(
            btn_frame, font=("Helvetica", 12, "bold"), bg=C_RED, fg="white",
            padx=22, pady=8, relief="flat", cursor="hand2",
            command=self.stop_analysis, state="disabled"
        )
        self.stop_btn.pack(side="left", padx=8)

        self.status_label = tk.Label(self.root, font=("Helvetica", 10), fg=C_GREY, bg=BG)
        self.status_label.pack(pady=(0, 10))

    # ── Language ──────────────────────────────────────────────────────────
    def _toggle_language(self):
        self.lang = "de" if self.lang == "en" else "en"
        self._apply_language()
        self._update_presets()
        self._refresh_devices()

    def _apply_language(self):
        self.root.title("Guitar Setup Helper")
        self.subtitle_label.config(text=self.s("subtitle"))
        self.device_label.config(text=self.s("input_device"))
        self.refresh_btn.config(text=self.s("refresh"))
        self.guitar_label.config(text=self.s("guitar_model"))
        self.pitch_lbl.config(text=self.s("pitch"))
        self.cents_hdr_lbl.config(text=self.s("cents_header"))
        self.volume_lbl.config(text=self.s("volume"))
        self.history_lbl.config(text=self.s("history"))
        self.start_btn.config(text=self.s("start"))
        self.stop_btn.config(text=self.s("stop"))
        self.lang_btn.config(text=self.s("lang_btn"))
        self.status_label.config(text=self.s(self.status_key))

    # ── Device list / Geräteliste ──────────────────────────────────────────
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

    # ── Reference values panel / Richtwerte-Panel ─────────────────────────
    def _update_presets(self):
        for w in self.preset_frame.winfo_children():
            w.destroy()

        guitar = self.selected_guitar.get()
        preset = GUITAR_PRESETS[guitar]

        tk.Label(
            self.preset_frame,
            text=f"{self.s('reference_values')}  {guitar}",
            font=("Helvetica", 10, "bold"), fg="#e0e0e0", bg=BG2
        ).pack(anchor="w")

        row = tk.Frame(self.preset_frame, bg=BG2)
        row.pack(fill="x", pady=(5, 0))

        for name, vals in preset["pickups"].items():
            cell = tk.Frame(row, bg=BG3, padx=10, pady=6)
            cell.pack(side="left", padx=5)
            tk.Label(cell, text=name, font=("Helvetica", 9, "bold"),
                     fg="#90caf9", bg=BG3).pack()
            tk.Label(cell, text=f"Bass:   {vals['bass']:.1f} mm",
                     font=("Courier", 9), fg=C_GREEN, bg=BG3).pack(anchor="w")
            tk.Label(cell, text=f"Treble: {vals['treble']:.1f} mm",
                     font=("Courier", 9), fg=C_YELLOW, bg=BG3).pack(anchor="w")

        tk.Label(
            self.preset_frame,
            text=f"{self.s('info_prefix')} {preset['info'][self.lang]}",
            font=("Helvetica", 9, "italic"), fg="#aaa", bg=BG2, wraplength=680
        ).pack(anchor="w", pady=(6, 0))

    # ── Drawing / Zeichenfunktionen ────────────────────────────────────────
    def _draw_tuning_bar(self, cents: float):
        c = self.tuning_canvas
        c.delete("all")
        c.create_rectangle(0, 0, 320, 20, fill=BG_DARK, outline="")
        c.create_line(160, 0, 160, 20, fill="#555", width=1)
        for offset in (31, 62, 155):
            for x in (160 - offset, 160 + offset):
                c.create_line(x, 5, x, 15, fill="#444", width=1)
        clamped = max(-50.0, min(50.0, cents))
        x = int(160 + clamped * 3.1)
        color = C_GREEN if abs(cents) < 5 else (C_RED if abs(cents) > 20 else C_YELLOW)
        x0 = min(160, x)
        x1 = max(160, x)
        if x0 == x1:
            x0, x1 = x - 2, x + 2
        c.create_rectangle(x0, 3, x1, 17, fill=color, outline="")

    def _draw_loudness_bar(self, db: float):
        c = self.loudness_canvas
        c.delete("all")
        frac = max(0.0, min(1.0, (db + 60) / 60))
        w = int(frac * 660)
        color = (C_BLUE if frac < 0.4
                 else C_GREEN if frac < 0.75
                 else C_YELLOW if frac < 0.9
                 else C_RED)
        c.create_rectangle(0, 0, 660, 22, fill=BG_DARK, outline="")
        if w > 0:
            c.create_rectangle(0, 2, w, 20, fill=color, outline="")
        for db_mark, label in [(-40, "-40"), (-20, "-20"), (-10, "-10"), (-6, "-6")]:
            xm = int((db_mark + 60) / 60 * 660)
            c.create_line(xm, 0, xm, 22, fill="#333", width=1)
            c.create_text(xm + 2, 3, text=label, fill="#555",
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
                 lambda v: int(H - max(0.0, min(1.0, (v + 60) / 60)) * (H - 4)),
                 C_GREEN)
        polyline(self.pitch_history,
                 lambda v: int(H - max(0.0, 1.0 - abs(v) / 50) * (H - 4)),
                 C_BLUE)

    # ── Start / Stop ──────────────────────────────────────────────────────
    def start_analysis(self):
        global running
        running = True
        self.start_btn.config(state="disabled")
        self.stop_btn.config(state="normal")
        self.status_key = "running"
        self.status_label.config(text=self.s("running"), fg=C_GREEN)
        self.warning_label.config(text="")
        self.pitch_history.clear()
        self.loudness_history.clear()

        dev_idx = self._get_selected_device_index()
        threading.Thread(target=audio_thread,
                         args=(audio_queue, dev_idx), daemon=True).start()
        self.root.after(50, self._poll_queue)

    def stop_analysis(self):
        global running
        running = False
        self.start_btn.config(state="normal")
        self.stop_btn.config(state="disabled")
        self.status_key = "stopped"
        self.status_label.config(text=self.s("stopped"), fg=C_GREY)

    def _poll_queue(self):
        try:
            while True:
                item = audio_queue.get_nowait()
                if item[0] == "error":
                    self.status_label.config(
                        text=f"{self.s('error_prefix')} {item[1]}", fg=C_RED
                    )
                    self.warning_label.config(
                        text=self.s("install_hint"), fg=C_RED
                    )
                    self.stop_analysis()
                    return
                elif item[0] == "data":
                    _, pitch, confidence, loudness = item
                    self._update_display(pitch, confidence, loudness)
        except queue.Empty:
            pass
        if running:
            self.root.after(40, self._poll_queue)

    def _update_display(self, pitch: float, confidence: float, loudness: float):
        if pitch > 20 and confidence > 0.7:
            note_str, cents = hz_to_note(pitch)
            self.note_label.config(text=note_str, fg=C_BLUE)
            self.freq_label.config(text=f"{pitch:.1f} Hz")
            self.cents_label.config(
                text=f"{cents:+.0f} c",
                fg=C_GREEN if abs(cents) < 5 else (C_RED if abs(cents) > 20 else C_YELLOW)
            )
            self._draw_tuning_bar(cents)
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
            self.pitch_history.append(0.0)

        if len(self.pitch_history) > self.max_history:
            self.pitch_history.pop(0)

        self.loudness_label.config(text=f"{loudness:+.1f}  dBFS")
        self._draw_loudness_bar(loudness)
        self.loudness_history.append(loudness)
        if len(self.loudness_history) > self.max_history:
            self.loudness_history.pop(0)

        self._draw_graph()


# ─── Entry point / Einstiegspunkt ───────────────────────────────────────────
if __name__ == "__main__":
    root = tk.Tk()
    PickupAnalyzerApp(root)
    root.mainloop()
