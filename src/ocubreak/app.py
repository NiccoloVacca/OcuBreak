"""The persistent process: timers, floating widget and its menu.

Runs on Windows and Linux. Break overlays and notification popups are added
in the next package; for now their events are only printed.
"""

from __future__ import annotations

import json
import queue
import subprocess
import sys
import tkinter as tk
from tkinter import messagebox

from . import config as config_mod
from .dialogs import ask_minutes
from .format import format_remaining
from .instance import Instance
from .platforms import is_windows
from .notifications import Action, PromptKind, PromptWindow, prompt_actions
from .schedule import build_timers, overlay_spec
from .settings_window import SettingsWindow
from .timers import MIN_SNOOZE_SECONDS, BreakKind, Event, ScheduleError, Timers

BG = "#0E3B43"
FG = "#F0FDFA"
ACCENT = "#5EEAD4"
TICK_MS = 1000
REQUEST_POLL_MS = 300  # how often to check for a second launch
WIDGET_RIGHT_MARGIN = 160  # px between the widget and the right edge of the screen

# Indices of the menu entries, so they can be updated in place.
MENU_STATUS = 0
MENU_MANDATORY = 1
MENU_ADVISORY = 2
MENU_START_MANDATORY = 4
MENU_START_ADVISORY = 5
MENU_SKIP = 6
MENU_REMIND = 7
MENU_POWER = 9


def set_window_icon(window: tk.Tk) -> None:
    """Use the OcuBreak icon in the title bar and the taskbar. Silently skipped if it cannot load."""
    try:
        from importlib import resources

        icon = tk.PhotoImage(master=window, file=str(resources.files("ocubreak") / "assets" / "icon.png"))
    except (tk.TclError, OSError):
        return
    window.iconphoto(True, icon)
    window._ocubreak_icon = icon  # keep a reference, or Tk drops the image


def read_idle_seconds() -> float:
    if is_windows():
        from .platforms import windows

        return windows.idle_seconds()
    from .platforms import linux

    idle = linux.idle_seconds()
    # Without X11 idle time (no X11 session, or the library is missing) the user counts as active.
    return 0.0 if idle is None else idle


class App:
    def __init__(self, cfg: config_mod.Config, instance: Instance | None = None) -> None:
        if is_windows():
            from .platforms import windows

            windows.enable_dpi_awareness()

        self.cfg = cfg
        self.instance = instance
        self.timers: Timers = build_timers(cfg)
        self.paused = False  # "Spegni" / "Riattiva"
        self._overlay: subprocess.Popen | None = None  # the running break overlay, if any
        self._prompt: PromptWindow | None = None
        self._prompt_kind: PromptKind | None = None
        self._settings_window: SettingsWindow | None = None
        self._timers_dirty = False

        self.root = tk.Tk()
        self.root.title("OcuBreak")
        set_window_icon(self.root)
        self.root.attributes("-topmost", True)
        self.root.protocol("WM_DELETE_WINDOW", self._minimize)  # X reduces to an icon, never quits
        self.root.configure(bg=BG)

        self._build_widget()
        self._build_menu()

        self._place_widget()
        if not cfg.advanced.show_widget_at_start:
            self.root.iconify()  # running in the background, reachable from the taskbar
        self.root.after(TICK_MS, self._tick)
        if self.instance is not None:
            self.root.after(REQUEST_POLL_MS, self._poll_requests)

    def _place_widget(self) -> None:
        """Near the top-right corner, kept clear of the screen edge, using the real widget size."""
        self.root.update_idletasks()
        width = self.root.winfo_reqwidth()
        x = max(0, self.root.winfo_screenwidth() - width - WIDGET_RIGHT_MARGIN)
        self.root.geometry(f"+{x}+40")

    def _poll_requests(self) -> None:
        """A second launch of OcuBreak asks this copy to show the widget again."""
        assert self.instance is not None
        try:
            while True:
                self.instance.requests.get_nowait()
                self._show_widget()
        except queue.Empty:
            pass
        self.root.after(REQUEST_POLL_MS, self._poll_requests)

    def _show_widget(self) -> None:
        self.root.deiconify()
        self.root.lift()
        self.root.focus_force()

    # ----- widget --------------------------------------------------------

    def _build_widget(self) -> None:
        frame = tk.Frame(self.root, bg=BG, padx=14, pady=10)
        frame.pack()

        self.menu_button = tk.Button(
            frame,
            text="☰",
            command=self._open_menu_at_button,
            bg=BG,
            fg=FG,
            activebackground=BG,
            activeforeground=ACCENT,
            bd=0,
            font=("Segoe UI", 12),
            cursor="hand2",
        )
        self.menu_button.grid(row=0, column=2, sticky="ne", padx=(10, 0))

        name_font = ("Segoe UI", 10)
        value_font = ("Consolas", 14, "bold")

        tk.Label(frame, text="Obbligatoria", bg=BG, fg=FG, font=name_font).grid(row=0, column=0, sticky="w")
        self.value_mandatory = tk.Label(frame, text="", bg=BG, fg=ACCENT, font=value_font)
        self.value_mandatory.grid(row=1, column=0, sticky="w")

        tk.Label(frame, text="Consigliata", bg=BG, fg=FG, font=name_font).grid(row=0, column=1, sticky="w", padx=(14, 0))
        self.value_advisory = tk.Label(frame, text="", bg=BG, fg=ACCENT, font=value_font)
        self.value_advisory.grid(row=1, column=1, sticky="w", padx=(14, 0))

        # Right-click on the widget opens the menu. The title bar moves the window.
        for widget in [frame, *frame.winfo_children()]:
            if widget is self.menu_button:
                continue
            widget.bind("<Button-3>", self._open_menu_at_pointer)

    # ----- menu ----------------------------------------------------------

    def _build_menu(self) -> None:
        self.menu = tk.Menu(self.root, tearoff=0)
        self.menu.add_command(label="Stato: attivo", state="disabled")                    # 0
        self.menu.add_command(label="Pausa obbligatoria tra: --:--:--", state="disabled")  # 1
        self.menu.add_command(label="Pausa consigliata tra: --:--:--", state="disabled")   # 2
        self.menu.add_separator()                                                          # 3
        self.menu.add_command(label="Avvia pausa obbligatoria ora", command=lambda: self._start_break(BreakKind.MANDATORY))  # 4
        self.menu.add_command(label="Avvia pausa consigliata ora", command=lambda: self._start_break(BreakKind.ADVISORY))     # 5
        self.menu.add_command(label="Salta la prossima pausa", command=self._skip)         # 6
        self.menu.add_command(label="Richiedimelo tra…", command=self._remind)            # 7
        self.menu.add_separator()                                                          # 8
        self.menu.add_command(label="Spegni", command=self._toggle_power)                  # 9
        self.menu.add_command(label="Impostazioni…", command=self._settings)              # 10
        self.menu.add_command(label="Riduci a icona", command=self._minimize)             # 11
        self.menu.add_separator()                                                          # 12
        self.menu.add_command(label="Esci", command=self._quit)                           # 13

    def _open_menu_at_button(self) -> None:
        x = self.menu_button.winfo_rootx()
        y = self.menu_button.winfo_rooty() + self.menu_button.winfo_height()
        self._popup(x, y)

    def _open_menu_at_pointer(self, event: tk.Event) -> None:
        self._popup(event.x_root, event.y_root)

    def _popup(self, x: int, y: int) -> None:
        self._refresh_menu()  # only when opening: refreshing an open menu makes it flicker
        try:
            self.menu.tk_popup(x, y)
        finally:
            self.menu.grab_release()

    # ----- actions -------------------------------------------------------

    def _start_break(self, kind: BreakKind) -> None:
        try:
            self.timers.start_break(kind)
        except ScheduleError as exc:
            messagebox.showinfo("OcuBreak", str(exc), parent=self.root)
            return
        self._close_prompt()  # a mandatory break closes any open notice
        seconds = self.timers.break_s if kind is BreakKind.MANDATORY else self.timers.advisory_break_s
        spec = overlay_spec(kind, self.cfg, int(seconds))
        self._overlay = subprocess.Popen([sys.executable, "-m", "ocubreak.overlay", json.dumps(spec)])
        self.root.after(500, self._watch_overlay)

    def _watch_overlay(self) -> None:
        """When the overlay process exits, the break is over (completed or emergency exit)."""
        if self._overlay is None:
            return
        if self._overlay.poll() is None:
            self.root.after(500, self._watch_overlay)
            return
        self._overlay = None
        self._end_break()

    def _end_break(self) -> None:
        if self.timers.on_break:
            self.timers.end_break()
        if self._timers_dirty:
            self._rebuild_timers()

    def _quit(self) -> None:
        if self._overlay is not None:
            self._overlay.terminate()
        self.root.destroy()

    def _skip(self) -> None:
        try:
            self.timers.skip_next()
        except ScheduleError as exc:
            messagebox.showinfo("OcuBreak", str(exc), parent=self.root)

    def _remind(self) -> None:
        max_minutes = int(self.timers.max_snooze_s() // 60)
        if max_minutes < MIN_SNOOZE_SECONDS // 60:
            messagebox.showinfo("OcuBreak", "Non ci sono rinvii disponibili.", parent=self.root)
            return
        minutes = ask_minutes(
            self.root,
            "Richiedimelo tra",
            f"Quanti minuti? (da 1 a {max_minutes})",
            max_minutes,
        )
        if minutes is None:
            return
        try:
            self.timers.remind_later(minutes * 60)
        except ScheduleError as exc:
            messagebox.showinfo("OcuBreak", str(exc), parent=self.root)

    def _toggle_power(self) -> None:
        self.paused = not self.paused
        self._refresh_widget()
        self._refresh_menu()

    def _settings(self) -> None:
        if self._settings_window is not None:
            self._settings_window.top.lift()
            return
        self._settings_window = SettingsWindow(
            self.root,
            self.cfg,
            self._autostart_enabled(),
            on_save=self._apply_settings,
            on_closed=self._settings_closed,
        )

    def _settings_closed(self) -> None:
        self._settings_window = None

    def _autostart_enabled(self) -> bool:
        if is_windows():
            from .platforms import windows

            return windows.autostart_enabled()
        from .platforms import linux

        return linux.autostart_enabled()

    def _apply_settings(self, cfg: config_mod.Config, autostart: bool) -> None:
        config_mod.save(cfg)
        if is_windows():
            from .platforms import windows

            if autostart:
                windows.enable_autostart()
            else:
                windows.disable_autostart()
        else:
            from .platforms import linux

            if autostart:
                linux.enable_autostart()
            else:
                linux.disable_autostart()
        self.cfg = cfg
        if self.timers.on_break or self._overlay is not None:
            self._timers_dirty = True  # rebuilt when the current break ends
            messagebox.showinfo(
                "OcuBreak",
                "I nuovi tempi si applicheranno alla fine della pausa in corso.",
                parent=self.root,
            )
        else:
            self._rebuild_timers()

    def _rebuild_timers(self) -> None:
        self._close_prompt()
        self.timers = build_timers(self.cfg)
        self._timers_dirty = False

    def _minimize(self) -> None:
        # Iconify (taskbar), not withdraw: a hidden window could not be reopened yet.
        self.root.iconify()

    # ----- loop ----------------------------------------------------------

    def _tick(self) -> None:
        try:
            if not self.paused:
                if self.cfg.advanced.idle_detection:
                    idle_limit = self.cfg.advanced.idle_threshold_minutes * 60
                    active = read_idle_seconds() < idle_limit
                else:
                    active = True  # detection off: time counts even when no input is seen
                for event in self.timers.tick(1.0 if active else 0.0):
                    self._on_event(event)
            self._refresh_widget()
        finally:
            self.root.after(TICK_MS, self._tick)

    def _on_event(self, event: Event) -> None:
        if event is Event.MANDATORY_DUE:
            self._start_break(BreakKind.MANDATORY)
        elif event is Event.NOTICE_DUE:
            self._show_prompt(PromptKind.NOTICE)
        elif event is Event.ADVISORY_DUE:
            self._show_prompt(PromptKind.ADVISORY)

    # ----- notifications -------------------------------------------------

    def _show_prompt(self, kind: PromptKind) -> None:
        if self._prompt is not None or self.timers.on_break:
            return  # only one prompt at a time, and none during a break
        actions = prompt_actions(
            kind,
            can_skip=self.timers.can_skip(),
            can_remind=self.timers.max_snooze_s() >= MIN_SNOOZE_SECONDS,
        )
        self._prompt = PromptWindow(self.root, self._prompt_text(kind), actions, self._on_prompt_action)
        self._prompt_kind = kind

    def _prompt_text(self, kind: PromptKind) -> str:
        if kind is PromptKind.NOTICE:
            return f"Pausa obbligatoria tra {format_remaining(self.timers.t_mandatory)}"
        return f"Tempo di fissare un punto distante per {self.timers.advisory_break_s} secondi"

    def _on_prompt_action(self, action: Action) -> None:
        kind = self._prompt_kind
        self._close_prompt()
        if action is Action.BREAK_NOW:
            is_notice = kind is PromptKind.NOTICE
            self._start_break(BreakKind.MANDATORY if is_notice else BreakKind.ADVISORY)
        elif action in (Action.WAIT, Action.IGNORE):
            self.timers.dismiss_prompt()
        elif action is Action.REMIND:
            self._remind()
        elif action is Action.SKIP:
            self._skip()

    def _close_prompt(self) -> None:
        if self._prompt is not None:
            self._prompt.close()
            self._prompt = None
            self._prompt_kind = None

    def _refresh_widget(self) -> None:
        """Update the countdown labels. Called every second; the menu is not touched here."""
        t = self.timers
        if t.on_break:
            mandatory_text = advisory_text = "In pausa"
        else:
            mandatory_text = format_remaining(t.t_mandatory)
            advisory_text = format_remaining(t.t_advisory) if self.cfg.advisory.enabled else "—"
        self.value_mandatory.config(text=mandatory_text)
        self.value_advisory.config(text=advisory_text)
        if self._prompt is not None and self._prompt_kind is not None:
            self._prompt.set_text(self._prompt_text(self._prompt_kind))

    def _status_text(self) -> str:
        if self.paused:
            return "disattivato"
        if self.timers.on_break:
            return "in pausa"
        return "attivo"

    def _refresh_menu(self) -> None:
        """Update the menu entries. Called only when the menu is opened or a choice changes."""
        t = self.timers
        status = self._status_text()
        self.menu.entryconfigure(MENU_STATUS, label=f"Stato: {status}")
        self.menu.entryconfigure(MENU_MANDATORY, label=f"Pausa obbligatoria tra: {format_remaining(t.t_mandatory)}")
        self.menu.entryconfigure(MENU_ADVISORY, label=f"Pausa consigliata tra: {format_remaining(t.t_advisory)}")
        self.menu.entryconfigure(MENU_POWER, label="Riattiva" if self.paused else "Spegni")

        active = not self.paused and not t.on_break
        self.menu.entryconfigure(MENU_START_MANDATORY, state="normal" if active else "disabled")
        self.menu.entryconfigure(MENU_START_ADVISORY, state="normal" if active else "disabled")
        self.menu.entryconfigure(MENU_SKIP, state="normal" if active and t.can_skip() else "disabled")
        can_remind = active and t.max_snooze_s() >= MIN_SNOOZE_SECONDS
        self.menu.entryconfigure(MENU_REMIND, state="normal" if can_remind else "disabled")

    def run(self) -> None:
        self.root.mainloop()
