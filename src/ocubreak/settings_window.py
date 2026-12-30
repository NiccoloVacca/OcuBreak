"""Settings window with tabs. Values are checked by settings_model before saving."""

from __future__ import annotations

import re
import tkinter as tk
from tkinter import colorchooser, messagebox
from typing import Callable

from .config import Config, ConfigError
from .i18n import LANGUAGES, language, t
from .presets import CUSTOM
from .settings_model import PRESET_ORDER, from_form, key_for_label, language_for_name, preset_label, to_form

BG = "#0E3B43"
PANEL = "#1B5E66"
FG = "#F0FDFA"
ACCENT = "#5EEAD4"
MUTED = "#8FB8BC"

HEX_COLOR = re.compile(r"^#[0-9A-Fa-f]{6}$")

TAB_KEYS = ["tab.mandatory", "tab.advisory", "tab.lock", "tab.shortcuts", "tab.advanced"]


class SettingsWindow:
    def __init__(
        self,
        root: tk.Tk,
        cfg: Config,
        autostart_on: bool,
        on_save: Callable[[Config, bool], None],
        on_closed: Callable[[], None],
        on_language_preview: Callable[[str], None],
    ) -> None:
        self.on_save = on_save
        self.on_closed = on_closed
        self.on_language_preview = on_language_preview
        self.saved_language = cfg.interface.language  # restored if the window is cancelled
        self._saved = False

        self.top = tk.Toplevel(root)
        self.top.configure(bg=BG)
        self.top.resizable(False, False)
        self.top.transient(root)
        self.top.protocol("WM_DELETE_WINDOW", self.close)

        self.preset_label = tk.StringVar(master=self.top)
        self.language_name = tk.StringVar(master=self.top)
        self.advisory_enabled = tk.BooleanVar(master=self.top)
        self.autostart = tk.BooleanVar(master=self.top, value=autostart_on)
        self.show_widget_at_start = tk.BooleanVar(master=self.top)
        self.sounds_enabled = tk.BooleanVar(master=self.top)
        self.check_updates = tk.BooleanVar(master=self.top)
        self.idle_detection = tk.BooleanVar(master=self.top)
        self.current_tab = TAB_KEYS[0]

        self.vars: dict[str, tk.Variable] = {}
        self.widgets: dict[str, tk.Widget] = {}
        self.pages: dict[str, tk.Frame] = {}
        self.tab_buttons: dict[str, tk.Button] = {}
        self.swatches: dict[str, tk.Button] = {}
        self.preview: tk.Label | None = None

        self._build(to_form(cfg))
        self._show(self.current_tab)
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

    def _build(self, form: dict) -> None:
        """Build every widget from scratch with the current language and the given values."""
        self.top.title(t("settings.title"))
        self.vars = {}
        self.widgets = {}
        self.pages = {}
        self.tab_buttons = {}
        self.swatches = {}
        self.preview = None

        header = tk.Frame(self.top, bg=BG, padx=12, pady=10)
        header.pack(fill="x", side="top")
        for key in TAB_KEYS:
            button = tk.Button(
                header, text=t(key), command=lambda k=key: self._show(k),
                bg=PANEL, fg=FG, activebackground=ACCENT, activeforeground=BG,
                bd=0, padx=10, pady=4, font=("Segoe UI", 10), cursor="hand2",
            )
            button.pack(side="left", padx=(0, 6))
            self.tab_buttons[key] = button
            self.pages[key] = tk.Frame(self.top, bg=BG, padx=20, pady=14)

        footer = tk.Frame(self.top, bg=BG, padx=12, pady=12)
        footer.pack(fill="x", side="bottom")
        self._button(footer, t("common.reset"), self._reset, BG, FG).pack(side="left")
        self._button(footer, t("common.save"), self._save, ACCENT, BG, bold=True).pack(side="right")
        self._button(footer, t("common.cancel"), self.close, BG, FG).pack(side="right", padx=(0, 10))

        self._build_mandatory(self.pages[TAB_KEYS[0]])
        self._build_advisory(self.pages[TAB_KEYS[1]])
        self._build_lock(self.pages[TAB_KEYS[2]])
        self._build_shortcuts(self.pages[TAB_KEYS[3]])
        self._build_advanced(self.pages[TAB_KEYS[4]])

        self._load(form, autostart_on=self.autostart.get())

    def _rebuild(self, form: dict) -> None:
        """Rebuild the texts after a language change, keeping what the user has typed."""
        for child in self.top.winfo_children():
            child.destroy()
        self._build(form)
        self._show(self.current_tab)

    def _snapshot(self) -> dict:
        """The current values of the form, without validating them."""
        form = {key: var.get() for key, var in self.vars.items()}
        form["preset"] = key_for_label(self.preset_label.get())
        form["language"] = language_for_name(self.language_name.get())
        form["advisory_enabled"] = self.advisory_enabled.get()
        form["show_widget_at_start"] = self.show_widget_at_start.get()
        form["sounds_enabled"] = self.sounds_enabled.get()
        form["check_updates"] = self.check_updates.get()
        form["idle_detection"] = self.idle_detection.get()
        return form

    def _show(self, key: str) -> None:
        self.current_tab = key
        for name, page in self.pages.items():
            page.pack_forget()
            self.tab_buttons[name].config(bg=ACCENT if name == key else PANEL,
                                          fg=BG if name == key else FG)
        self.pages[key].pack(fill="both", expand=True, side="top")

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

    def _checkbox(self, parent, variable, row: int, command=None, state="normal") -> None:
        tk.Checkbutton(
            parent, variable=variable, bg=BG, fg=FG, selectcolor=PANEL,
            activebackground=BG, activeforeground=FG, command=command, state=state,
        ).grid(row=row, column=1, sticky="w")

    # ----- pages ---------------------------------------------------------

    def _build_mandatory(self, page: tk.Frame) -> None:
        self._label(page, t("settings.preset"), 0)
        menu = tk.OptionMenu(
            page, self.preset_label,
            *[preset_label(key) for key in PRESET_ORDER],
            command=lambda _value: self._update_states(),
        )
        menu.config(bg=PANEL, fg=FG, activebackground=ACCENT, activeforeground=BG,
                    highlightthickness=0, bd=0, font=("Segoe UI", 10))
        menu["menu"].config(bg=PANEL, fg=FG, activebackground=ACCENT, activeforeground=BG)
        menu.grid(row=0, column=1, sticky="w")

        self._spin(page, "cycle_minutes", t("settings.cycle"), 1, 1440, 1)
        self._spin(page, "break_minutes", t("settings.break"), 1, 1440, 2)
        self._spin(page, "notice_minutes", t("settings.notice"), 1, 10, 3)
        self._note(page, t("settings.note_custom"), 4)
        self._note(page, t("settings.note_notice"), 5)

    def _build_advisory(self, page: tk.Frame) -> None:
        self._label(page, t("settings.advisory_on"), 0)
        self._checkbox(page, self.advisory_enabled, 0)
        self._spin(page, "advisory_interval_minutes", t("settings.interval"), 1, 240, 1)
        self._spin(page, "advisory_break_seconds", t("settings.advisory_break"), 5, 120, 2)
        self._label(page, t("settings.advisory_message"), 3)
        message_var = tk.StringVar(master=self.top)
        self.vars["advisory_message"] = message_var
        tk.Entry(page, textvariable=message_var, width=40, bg=PANEL, fg=FG,
                 insertbackground=FG, highlightthickness=0, bd=0).grid(row=3, column=1, sticky="w")
        self._note(page, t("settings.note_advisory_message"), 4)
        self._note(page, t("settings.note_advisory"), 5)

    def _build_lock(self, page: tk.Frame) -> None:
        self._color_row(page, "text_color", t("label.text_color"), 0)
        self._color_row(page, "background_color", t("label.background_color"), 1)
        self._build_preview(page, 2)
        self._note(page, t("settings.note_lock"), 3)

    def _color_row(self, page: tk.Frame, key: str, text: str, row: int) -> None:
        self._label(page, text, row)
        var = tk.StringVar(master=self.top)
        self.vars[key] = var
        tk.Entry(page, textvariable=var, width=12, bg=PANEL, fg=FG,
                 insertbackground=FG, highlightthickness=0, bd=0).grid(row=row, column=1, sticky="w")
        swatch = tk.Button(
            page, width=5, bg=BG, activebackground=BG, bd=2, relief="solid", cursor="hand2",
            command=lambda: self._pick_color(key),
        )
        swatch.grid(row=row, column=2, padx=(10, 0))
        self.swatches[key] = swatch
        var.trace_add("write", lambda *_args: self._refresh_color(key))

    def _build_preview(self, page: tk.Frame, row: int) -> None:
        self.preview = tk.Label(page, text="00:05:00", font=("Consolas", 16, "bold"),
                                padx=24, pady=12, bd=0)
        self.preview.grid(row=row, column=0, columnspan=3, sticky="w", pady=(16, 0))
        self._refresh_preview()

    def _refresh_color(self, key: str) -> None:
        value = self.vars[key].get().strip()
        if HEX_COLOR.match(value):
            self.swatches[key].config(bg=value, activebackground=value)
        self._refresh_preview()

    def _refresh_preview(self) -> None:
        if self.preview is None:
            return
        text_color = self.vars["text_color"].get().strip()
        background = self.vars["background_color"].get().strip()
        if HEX_COLOR.match(text_color) and HEX_COLOR.match(background):
            self.preview.config(fg=text_color, bg=background)

    def _build_shortcuts(self, page: tk.Frame) -> None:
        self._label(page, t("settings.emergency"), 0)
        tk.Label(page, text="Ctrl+Alt+Shift+Q", bg=BG, fg=ACCENT,
                 font=("Consolas", 11, "bold")).grid(row=0, column=1, sticky="w")
        self._note(page, t("settings.note_shortcut"), 1)

    def _build_advanced(self, page: tk.Frame) -> None:
        self._label(page, t("settings.language"), 0)
        language_menu = tk.OptionMenu(
            page, self.language_name, *LANGUAGES.values(),
            command=lambda _value: self._language_chosen(),
        )
        language_menu.config(bg=PANEL, fg=FG, activebackground=ACCENT, activeforeground=BG,
                             highlightthickness=0, bd=0, font=("Segoe UI", 10))
        language_menu["menu"].config(bg=PANEL, fg=FG, activebackground=ACCENT, activeforeground=BG)
        language_menu.grid(row=0, column=1, sticky="w")
        self._note(page, t("settings.note_language"), 1)

        self._label(page, t("settings.detect"), 2)
        self._checkbox(page, self.idle_detection, 2, command=self._update_states)
        self._note(page, t("settings.note_detect"), 3)
        self._spin(page, "idle_threshold_minutes", t("settings.idle_threshold"), 1, 60, 4)

        self._label(page, t("settings.autostart"), 5)
        self._checkbox(page, self.autostart, 5)
        self._note(page, t("settings.note_autostart"), 6)

        self._label(page, t("settings.show_widget"), 7)
        self._checkbox(page, self.show_widget_at_start, 7)
        self._note(page, t("settings.note_show"), 8)

        self._label(page, t("settings.sounds"), 9)
        self._checkbox(page, self.sounds_enabled, 9)
        self._note(page, t("settings.note_sounds"), 10)

        self._label(page, t("settings.check_updates"), 11)
        self._checkbox(page, self.check_updates, 11)
        self._note(page, t("settings.note_check_updates"), 12)

    # ----- form values ---------------------------------------------------

    def _load(self, form: dict, autostart_on: bool) -> None:
        self.preset_label.set(preset_label(form["preset"]))
        self.language_name.set(LANGUAGES[form["language"]])
        for key in ("cycle_minutes", "break_minutes", "notice_minutes",
                    "advisory_interval_minutes", "advisory_break_seconds",
                    "idle_threshold_minutes", "text_color", "background_color",
                    "advisory_message"):
            self.vars[key].set(str(form[key]))
        self.advisory_enabled.set(bool(form["advisory_enabled"]))
        self.show_widget_at_start.set(bool(form["show_widget_at_start"]))
        self.sounds_enabled.set(bool(form["sounds_enabled"]))
        self.check_updates.set(bool(form["check_updates"]))
        self.idle_detection.set(bool(form["idle_detection"]))
        self.autostart.set(autostart_on)
        self._update_states()

    def _collect(self) -> dict:
        return self._snapshot()

    def _update_states(self) -> None:
        custom = key_for_label(self.preset_label.get()) == CUSTOM
        for key in ("cycle_minutes", "break_minutes"):
            self.widgets[key].config(state="normal" if custom else "disabled")
        detecting = self.idle_detection.get()
        self.widgets["idle_threshold_minutes"].config(state="normal" if detecting else "disabled")

    def _language_chosen(self) -> None:
        """Show the new language now, in the window and in the app. Saved only with Save."""
        form = self._snapshot()  # read the values before the preset names change language
        self.top.after_idle(lambda: self._rebuild(form))  # rebuild after the menu has closed
        self.on_language_preview(form["language"])

    # ----- actions -------------------------------------------------------

    def _pick_color(self, key: str) -> None:
        current = self.vars[key].get().strip()
        _rgb, hex_value = colorchooser.askcolor(
            color=current if HEX_COLOR.match(current) else None, parent=self.top,
        )
        if hex_value:
            self.vars[key].set(hex_value.upper())

    def _reset(self) -> None:
        form = to_form(Config())
        form["language"] = language()  # reset the values, not the language on screen
        self._load(form, autostart_on=self.autostart.get())

    def _save(self) -> None:
        try:
            cfg = from_form(self._collect())
        except ConfigError as exc:
            messagebox.showerror("OcuBreak", str(exc), parent=self.top)
            return
        self._saved = True  # the new language stays, even though the window closes
        self.on_save(cfg, bool(self.autostart.get()))
        self.close()

    def close(self) -> None:
        if not self._saved and language() != self.saved_language:
            self.on_language_preview(self.saved_language)  # cancelled: back to the saved language
        if self.top.winfo_exists():
            self.top.destroy()
        self.on_closed()
