"""Settings window with tabs. Values are checked by settings_model before saving."""

from __future__ import annotations

import tkinter as tk
from tkinter import colorchooser, filedialog, messagebox
from typing import Callable

from .config import Config, ConfigError
from .platforms import is_windows
from .presets import CUSTOM
from .settings_model import PRESET_LABELS, PRESET_ORDER, from_form, key_for_label, to_form

BG = "#0E3B43"
PANEL = "#1B5E66"
FG = "#F0FDFA"
ACCENT = "#5EEAD4"
MUTED = "#8FB8BC"

TABS = ["Pausa obbligatoria", "Pausa consigliata", "Aspetto blocco", "Scorciatoie", "Avanzate"]
IMAGE_TYPES = [("Immagini PNG o GIF", "*.png *.gif")]


class SettingsWindow:
    def __init__(
        self,
        root: tk.Tk,
        cfg: Config,
        autostart_on: bool,
        on_save: Callable[[Config, bool], None],
        on_closed: Callable[[], None],
    ) -> None:
        self.on_save = on_save
        self.on_closed = on_closed

        self.top = tk.Toplevel(root)
        self.top.title("OcuBreak – Impostazioni")
        self.top.configure(bg=BG)
        self.top.resizable(False, False)
        self.top.transient(root)
        self.top.protocol("WM_DELETE_WINDOW", self.close)

        self.vars: dict[str, tk.Variable] = {}
        self.preset_label = tk.StringVar(master=self.top)
        self.advisory_enabled = tk.BooleanVar(master=self.top)
        self.autostart = tk.BooleanVar(master=self.top, value=autostart_on)
        self.show_widget_at_start = tk.BooleanVar(master=self.top)
        self.idle_detection = tk.BooleanVar(master=self.top)
        self.widgets: dict[str, tk.Widget] = {}
        self.pages: dict[str, tk.Frame] = {}
        self.tab_buttons: dict[str, tk.Button] = {}

        self._build(cfg)
        self._show(TABS[0])

        self._center_on_screen()

    def _center_on_screen(self) -> None:
        """Centre the window on the screen, never letting its edges go off-screen."""
        self.top.update_idletasks()
        width = self.top.winfo_reqwidth()
        height = self.top.winfo_reqheight()
        x = max(0, (self.top.winfo_screenwidth() - width) // 2)
        y = max(0, (self.top.winfo_screenheight() - height) // 2)
        self.top.geometry(f"+{x}+{y}")

    # ----- layout --------------------------------------------------------

    def _build(self, cfg: Config) -> None:
        header = tk.Frame(self.top, bg=BG, padx=12, pady=10)
        header.pack(fill="x", side="top")
        for title in TABS:
            button = tk.Button(
                header, text=title, command=lambda t=title: self._show(t),
                bg=PANEL, fg=FG, activebackground=ACCENT, activeforeground=BG,
                bd=0, padx=10, pady=4, font=("Segoe UI", 10), cursor="hand2",
            )
            button.pack(side="left", padx=(0, 6))
            self.tab_buttons[title] = button
            self.pages[title] = tk.Frame(self.top, bg=BG, padx=20, pady=14)

        footer = tk.Frame(self.top, bg=BG, padx=12, pady=12)
        footer.pack(fill="x", side="bottom")
        self._button(footer, "Ripristina", self._reset, BG, FG).pack(side="left")
        self._button(footer, "Salva", self._save, ACCENT, BG, bold=True).pack(side="right")
        self._button(footer, "Annulla", self.close, BG, FG).pack(side="right", padx=(0, 10))

        self._build_mandatory(self.pages[TABS[0]])
        self._build_advisory(self.pages[TABS[1]])
        self._build_lock(self.pages[TABS[2]])
        self._build_shortcuts(self.pages[TABS[3]])
        self._build_advanced(self.pages[TABS[4]])

        self._load(to_form(cfg), autostart_on=self.autostart.get())

    def _show(self, title: str) -> None:
        for name, page in self.pages.items():
            page.pack_forget()
            self.tab_buttons[name].config(bg=ACCENT if name == title else PANEL,
                                          fg=BG if name == title else FG)
        self.pages[title].pack(fill="both", expand=True, side="top")

    def _button(self, parent, text, command, bg, fg, bold=False) -> tk.Button:
        font = ("Segoe UI", 10, "bold") if bold else ("Segoe UI", 10)
        return tk.Button(
            parent, text=text, command=command, bg=bg, fg=fg,
            activebackground=bg, activeforeground=fg, bd=0,
            padx=14, pady=4, font=font, cursor="hand2",
        )

    def _label(self, parent, text: str, row: int) -> None:
        tk.Label(parent, text=text, bg=BG, fg=FG, font=("Segoe UI", 10)).grid(
            row=row, column=0, sticky="w", pady=6, padx=(0, 16)
        )

    def _spin(self, parent, key: str, text: str, low: int, high: int, row: int) -> None:
        self._label(parent, text, row)
        var = tk.StringVar(master=self.top)
        self.vars[key] = var
        spin = tk.Spinbox(
            parent, from_=low, to=high, textvariable=var, width=8,
            bg=PANEL, fg=FG, buttonbackground=PANEL, insertbackground=FG,
            highlightthickness=0, bd=0, font=("Segoe UI", 10),
        )
        spin.grid(row=row, column=1, sticky="w")
        self.widgets[key] = spin

    def _note(self, parent, text: str, row: int) -> None:
        tk.Label(parent, text=text, bg=BG, fg=MUTED, font=("Segoe UI", 9), justify="left",
                 wraplength=460).grid(row=row, column=0, columnspan=3, sticky="w", pady=(10, 0))

    # ----- pages ---------------------------------------------------------

    def _build_mandatory(self, page: tk.Frame) -> None:
        self._label(page, "Preset", 0)
        menu = tk.OptionMenu(
            page, self.preset_label,
            *[PRESET_LABELS[key] for key in PRESET_ORDER],
            command=lambda _value: self._update_states(),
        )
        menu.config(bg=PANEL, fg=FG, activebackground=ACCENT, activeforeground=BG,
                    highlightthickness=0, bd=0, font=("Segoe UI", 10))
        menu["menu"].config(bg=PANEL, fg=FG, activebackground=ACCENT, activeforeground=BG)
        menu.grid(row=0, column=1, sticky="w")

        self._spin(page, "cycle_minutes", "Durata ciclo (minuti)", 1, 1440, 1)
        self._spin(page, "break_minutes", "Durata pausa (minuti)", 1, 1440, 2)
        self._spin(page, "notice_minutes", "Preavviso (minuti)", 1, 10, 3)
        self._note(page, "Cicli e pause si modificano solo con il preset Personalizzato. "
                         "Le modifiche ai tempi ripartono dal nuovo ciclo.", 4)

    def _build_advisory(self, page: tk.Frame) -> None:
        self._label(page, "Pausa consigliata attiva", 0)
        tk.Checkbutton(
            page, variable=self.advisory_enabled, bg=BG, fg=FG, selectcolor=PANEL,
            activebackground=BG, activeforeground=FG,
        ).grid(row=0, column=1, sticky="w")
        self._spin(page, "advisory_interval_minutes", "Intervallo (minuti)", 1, 240, 1)
        self._spin(page, "advisory_break_seconds", "Durata pausa (secondi)", 5, 120, 2)

    def _build_lock(self, page: tk.Frame) -> None:
        self._color_row(page, "text_color", "Colore testo", 0)
        self._color_row(page, "background_color", "Colore sfondo", 1)

        self._label(page, "Immagine di sfondo", 2)
        var = tk.StringVar(master=self.top)
        self.vars["background"] = var
        entry = tk.Entry(page, textvariable=var, width=28, bg=PANEL, fg=FG,
                         insertbackground=FG, highlightthickness=0, bd=0)
        entry.grid(row=2, column=1, sticky="w")
        self._button(page, "Sfoglia…", self._pick_image, PANEL, FG).grid(row=2, column=2, padx=(8, 0))
        self._button(page, "Rimuovi", self._clear_image, PANEL, FG).grid(row=2, column=3, padx=(8, 0))
        self._note(page, "Per ora sono supportate le immagini PNG e GIF. JPEG e video arrivano con mpv.", 3)

    def _color_row(self, page: tk.Frame, key: str, text: str, row: int) -> None:
        self._label(page, text, row)
        var = tk.StringVar(master=self.top)
        self.vars[key] = var
        entry = tk.Entry(page, textvariable=var, width=12, bg=PANEL, fg=FG,
                         insertbackground=FG, highlightthickness=0, bd=0)
        entry.grid(row=row, column=1, sticky="w")
        self._button(page, "Scegli…", lambda: self._pick_color(key), PANEL, FG).grid(
            row=row, column=2, padx=(8, 0))

    def _build_shortcuts(self, page: tk.Frame) -> None:
        self._label(page, "Uscita d'emergenza dalla pausa", 0)
        tk.Label(page, text="Ctrl+Alt+Shift+Q", bg=BG, fg=ACCENT,
                 font=("Consolas", 11, "bold")).grid(row=0, column=1, sticky="w")
        self._note(page, "Per ora la scorciatoia è fissa. Sarà modificabile in una prossima versione.", 1)

    def _build_advanced(self, page: tk.Frame) -> None:
        self._label(page, "Rileva inattività", 0)
        tk.Checkbutton(
            page, variable=self.idle_detection, bg=BG, fg=FG, selectcolor=PANEL,
            activebackground=BG, activeforeground=FG, command=self._update_states,
        ).grid(row=0, column=1, sticky="w")
        self._note(page, "Se attivo, il conteggio si ferma quando non usi mouse né tastiera. "
                         "Se lo disattivi, il conteggio non si ferma mai: utile se guardi un corso "
                         "ma vuoi comunque fare le pause.", 1)
        self._spin(page, "idle_threshold_minutes", "Soglia di inattività (minuti)", 1, 60, 2)

        self._label(page, "Avvia OcuBreak all'accesso a Windows", 3)
        state = "normal" if is_windows() else "disabled"
        tk.Checkbutton(
            page, variable=self.autostart, bg=BG, fg=FG, selectcolor=PANEL,
            activebackground=BG, activeforeground=FG, state=state,
        ).grid(row=3, column=1, sticky="w")
        self._note(page, "Se attivo, OcuBreak parte da solo ogni volta che accedi a Windows. "
                         "Se è disattivato, lo avvii tu dal menu Start.", 4)

        self._label(page, "Mostra il widget quando OcuBreak parte", 5)
        tk.Checkbutton(
            page, variable=self.show_widget_at_start, bg=BG, fg=FG, selectcolor=PANEL,
            activebackground=BG, activeforeground=FG,
        ).grid(row=5, column=1, sticky="w")
        self._note(page, "Se attivo, il widget compare appena OcuBreak parte. Se è disattivato, "
                         "OcuBreak resta ridotto a icona nella barra delle applicazioni: "
                         "le pause funzionano comunque.", 6)
        if not is_windows():
            self._note(page, "L'avvio automatico è disponibile solo su Windows per ora.", 7)

    # ----- form values ---------------------------------------------------

    def _load(self, form: dict, autostart_on: bool) -> None:
        self.preset_label.set(PRESET_LABELS.get(form["preset"], PRESET_LABELS[CUSTOM]))
        for key in ("cycle_minutes", "break_minutes", "notice_minutes",
                    "advisory_interval_minutes", "advisory_break_seconds",
                    "idle_threshold_minutes", "text_color", "background_color", "background"):
            self.vars[key].set(str(form[key]))
        self.advisory_enabled.set(bool(form["advisory_enabled"]))
        self.show_widget_at_start.set(bool(form["show_widget_at_start"]))
        self.idle_detection.set(bool(form["idle_detection"]))
        self.autostart.set(autostart_on)
        self._update_states()

    def _collect(self) -> dict:
        form = {key: var.get() for key, var in self.vars.items()}
        form["preset"] = key_for_label(self.preset_label.get())
        form["advisory_enabled"] = self.advisory_enabled.get()
        form["show_widget_at_start"] = self.show_widget_at_start.get()
        form["idle_detection"] = self.idle_detection.get()
        return form

    def _update_states(self) -> None:
        custom = key_for_label(self.preset_label.get()) == CUSTOM
        for key in ("cycle_minutes", "break_minutes"):
            self.widgets[key].config(state="normal" if custom else "disabled")
        detecting = self.idle_detection.get()
        self.widgets["idle_threshold_minutes"].config(state="normal" if detecting else "disabled")

    # ----- actions -------------------------------------------------------

    def _pick_color(self, key: str) -> None:
        _rgb, hex_value = colorchooser.askcolor(color=self.vars[key].get(), parent=self.top)
        if hex_value:
            self.vars[key].set(hex_value.upper())

    def _pick_image(self) -> None:
        path = filedialog.askopenfilename(parent=self.top, filetypes=IMAGE_TYPES)
        if path:
            self.vars["background"].set(path)

    def _clear_image(self) -> None:
        """Remove the background image: the overlay then uses only the background colour."""
        self.vars["background"].set("")

    def _reset(self) -> None:
        self._load(to_form(Config()), autostart_on=self.autostart.get())

    def _save(self) -> None:
        try:
            cfg = from_form(self._collect())
        except ConfigError as exc:
            messagebox.showerror("OcuBreak", str(exc), parent=self.top)
            return
        self.on_save(cfg, bool(self.autostart.get()))
        self.close()

    def close(self) -> None:
        if self.top.winfo_exists():
            self.top.destroy()
        self.on_closed()
