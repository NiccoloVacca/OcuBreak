"""The persistent process: timers, floating widget and its menu.

Runs on Windows and Linux. Break overlays and notification popups are added
in the next package; for now their events are only printed.
"""

from __future__ import annotations

import json
import queue
import tempfile
from pathlib import Path
import threading
import webbrowser
import subprocess
import sys
import tkinter as tk
from tkinter import messagebox

from . import config as config_mod
from . import updates
from .dialogs import ask_minutes
from .format import format_remaining
from .i18n import LANGUAGES, language, set_language, t, translate_timer_error
from .instance import Instance
from .platforms import is_windows
from .notifications import Action, PromptKind, PromptWindow, prompt_actions
from .schedule import build_timers, overlay_spec
from .settings_window import SettingsWindow
from .sounds import play as play_sound
from .tutorial import show_tutorial
from .timers import MIN_SNOOZE_SECONDS, BreakKind, Event, ScheduleError, Timers
from .tips import TIPS, choose_tip

BG = "#0E3B43"
FG = "#F0FDFA"
ACCENT = "#5EEAD4"
PANEL = "#1B5E66"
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
OVERLAY_LOG = Path(tempfile.gettempdir()) / "ocubreak-overlay.log"
MENU_SOUNDS = 10
MENU_SETTINGS = 11
MENU_LANGUAGE = 12
MENU_MINIMIZE = 13
MENU_QUIT = 15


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

        set_language(cfg.interface.language)
        self.cfg = cfg
        self.instance = instance
        self.timers: Timers = build_timers(cfg)
        self.paused = False  # "Turn off" / "Turn on"
        self._overlay: subprocess.Popen | None = None  # the running break overlay, if any
        self._prompt: PromptWindow | None = None
        self._prompt_kind: PromptKind | None = None
        self._settings_window: SettingsWindow | None = None
        self._timers_dirty = False
        self._last_tip: int | None = None  # so the same tip is never shown twice in a row
        self._countdown_done = False  # the 5-second sound plays once per mandatory break
        self._update: updates.Release | None = None  # a newer release found at start
        self._update_announced = False
        self._update_menu_index: int | None = None
        self._overlay_log = None  # file receiving the break screen's error output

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

        self.name_mandatory = tk.Label(frame, text=t("widget.mandatory"), bg=BG, fg=FG, font=name_font)
        self.name_mandatory.grid(row=0, column=0, sticky="w")
        self.value_mandatory = tk.Label(frame, text="", bg=BG, fg=ACCENT, font=value_font)
        self.value_mandatory.grid(row=1, column=0, sticky="w")

        self.name_advisory = tk.Label(frame, text=t("widget.advisory"), bg=BG, fg=FG, font=name_font)
        self.name_advisory.grid(row=0, column=1, sticky="w", padx=(14, 0))
        self.value_advisory = tk.Label(frame, text="", bg=BG, fg=ACCENT, font=value_font)
        self.value_advisory.grid(row=1, column=1, sticky="w", padx=(14, 0))

        # Language switch, always visible: the current language is highlighted.
        languages = tk.Frame(frame, bg=BG)
        languages.grid(row=2, column=0, columnspan=3, sticky="w", pady=(8, 0))
        self.language_buttons: dict[str, tk.Button] = {}
        for code, name in LANGUAGES.items():
            button = tk.Button(
                languages, text=name, command=lambda c=code: self._set_language(c),
                bd=0, padx=8, pady=1, font=("Segoe UI", 9), cursor="hand2",
            )
            button.pack(side="left", padx=(0, 6))
            self.language_buttons[code] = button
        self._update_language_buttons()

        # Right-click on the widget opens the menu. The title bar moves the window.
        for widget in [frame, *frame.winfo_children(), *languages.winfo_children()]:
            if widget is self.menu_button:
                continue
            widget.bind("<Button-3>", self._open_menu_at_pointer)

    def _update_language_buttons(self) -> None:
        current = language()
        for code, button in self.language_buttons.items():
            active = code == current
            button.config(
                bg=ACCENT if active else PANEL,
                fg=BG if active else FG,
                activebackground=ACCENT if active else PANEL,
                activeforeground=BG if active else FG,
            )

    def _set_language(self, code: str) -> None:
        """Switch the interface at once, and remember the choice."""
        if code == language():
            return
        set_language(code)
        self.cfg.interface.language = code
        config_mod.save(self.cfg)
        self._retranslate()

    def _retranslate(self) -> None:
        """Update every visible text after a language change."""
        self.name_mandatory.config(text=t("widget.mandatory"))
        self.name_advisory.config(text=t("widget.advisory"))
        self._update_language_buttons()
        self._refresh_menu()
        if self._prompt_kind is not None:
            kind = self._prompt_kind
            self._close_prompt()
            self._show_prompt(kind)  # reopen the notice in the new language

    # ----- menu ----------------------------------------------------------

    def _build_menu(self) -> None:
        self.menu = tk.Menu(self.root, tearoff=0)
        self.menu.add_command(label="", state="disabled")                  # 0 status
        self.menu.add_command(label="", state="disabled")                  # 1 mandatory in
        self.menu.add_command(label="", state="disabled")                  # 2 advisory in
        self.menu.add_separator()                                          # 3
        self.menu.add_command(label="", command=lambda: self._start_break(BreakKind.MANDATORY))  # 4
        self.menu.add_command(label="", command=lambda: self._start_break(BreakKind.ADVISORY))   # 5
        self.menu.add_command(label="", command=self._skip)                # 6
        self.menu.add_command(label="", command=self._remind)              # 7
        self.menu.add_separator()                                          # 8
        self.menu.add_command(label="", command=self._toggle_power)        # 9
        self.sounds_var = tk.BooleanVar(master=self.root, value=self.cfg.sounds.enabled)
        self.menu.add_checkbutton(label="", variable=self.sounds_var, command=self._toggle_sounds)  # 10
        self.menu.add_command(label="", command=self._settings)            # 11

        self.language_var = tk.StringVar(master=self.root, value=language())
        language_menu = tk.Menu(self.menu, tearoff=0)
        for code, name in LANGUAGES.items():
            language_menu.add_radiobutton(
                label=name, value=code, variable=self.language_var,
                command=lambda c=code: self._set_language(c),
            )
        self.menu.add_cascade(label="", menu=language_menu)                # 11 language

        self.menu.add_command(label="", command=self._minimize)            # 13
        self.menu.add_separator()                                          # 14
        self.menu.add_command(label="", command=self._quit)                # 15
        self._refresh_menu()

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
            messagebox.showinfo("OcuBreak", translate_timer_error(str(exc)), parent=self.root)
            return
        self._close_prompt()  # a mandatory break closes any open notice
        seconds = self.timers.break_s if kind is BreakKind.MANDATORY else self.timers.advisory_break_s
        self._last_tip = choose_tip(self._last_tip)
        spec = overlay_spec(kind, self.cfg, int(seconds), tip=TIPS[self._last_tip])
        self._overlay_log = open(OVERLAY_LOG, "w", encoding="utf-8", errors="replace")
        self._overlay = subprocess.Popen([sys.executable, "-m", "ocubreak.overlay", json.dumps(spec)],
                                         stderr=self._overlay_log)
        play_sound("wave" if kind is BreakKind.MANDATORY else "breath", self.cfg.sounds.enabled)
        self.root.after(500, self._watch_overlay)

    def _watch_overlay(self) -> None:
        """When the overlay process exits, the break is over (completed or emergency exit)."""
        if self._overlay is None:
            return
        if self._overlay.poll() is None:
            self.root.after(500, self._watch_overlay)
            return
        code = self._overlay.returncode
        self._overlay = None
        self._close_overlay_log()
        if code != 0:
            self._report_overlay_error(code)
        else:
            play_sound("resume", self.cfg.sounds.enabled)  # back to work: played here, the main app stays alive
        self._end_break()

    def _close_overlay_log(self) -> None:
        if self._overlay_log is not None:
            self._overlay_log.close()
            self._overlay_log = None

    def _report_overlay_error(self, code: int) -> None:
        """The break screen crashed: say so, with the last lines of its log, instead of hiding it."""
        try:
            lines = OVERLAY_LOG.read_text(encoding="utf-8", errors="replace").strip().splitlines()
        except OSError:
            lines = []
        details = "\n".join(lines[-12:]) or t("overlay.error_no_details")
        messagebox.showerror(
            "OcuBreak",
            t("overlay.error", code=code, details=details, log=str(OVERLAY_LOG)),
            parent=self.root,
        )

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
            messagebox.showinfo("OcuBreak", translate_timer_error(str(exc)), parent=self.root)

    def _remind(self) -> None:
        max_minutes = int(self.timers.max_snooze_s() // 60)
        if max_minutes < MIN_SNOOZE_SECONDS // 60:
            messagebox.showinfo("OcuBreak", t("msg.no_postpone"), parent=self.root)
            return
        minutes = ask_minutes(
            self.root,
            t("action.remind"),
            t("msg.minutes_question", max=max_minutes),
            max_minutes,
        )
        if minutes is None:
            return
        try:
            self.timers.remind_later(minutes * 60)
        except ScheduleError as exc:
            messagebox.showinfo("OcuBreak", translate_timer_error(str(exc)), parent=self.root)

    def _toggle_sounds(self) -> None:
        """Mute or unmute every sound from the menu. The same setting lives in Settings > Advanced."""
        self.cfg.sounds.enabled = bool(self.sounds_var.get())
        config_mod.save(self.cfg)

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
            on_language_preview=self._preview_language,
        )

    def _settings_closed(self) -> None:
        self._settings_window = None

    def _preview_language(self, code: str) -> None:
        """Show a language while the settings are open. Saved only when the settings are saved."""
        set_language(code)
        self._retranslate()

    def _autostart_enabled(self) -> bool:
        if is_windows():
            from .platforms import windows

            return windows.autostart_enabled()
        from .platforms import linux

        return linux.autostart_enabled()

    def _apply_settings(self, cfg: config_mod.Config, autostart: bool) -> None:
        cfg.interface.tutorial_done = self.cfg.interface.tutorial_done  # saving settings must not replay the guide
        self.sounds_var.set(cfg.sounds.enabled)  # keep the menu checkbox in step with Settings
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
        language_changed = cfg.interface.language != self.cfg.interface.language
        self.cfg = cfg
        if language_changed:
            set_language(cfg.interface.language)
            self._retranslate()
        if self.timers.on_break or self._overlay is not None:
            self._timers_dirty = True  # rebuilt when the current break ends
            messagebox.showinfo("OcuBreak", t("msg.settings_after_break"), parent=self.root)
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
                self._check_countdown()
            self._announce_update()
            self._refresh_widget()
        finally:
            self.root.after(TICK_MS, self._tick)

    def _on_event(self, event: Event) -> None:
        if event is Event.MANDATORY_DUE:
            self._start_break(BreakKind.MANDATORY)
        elif event is Event.NOTICE_DUE:
            play_sound("bubble", self.cfg.sounds.enabled)
            self._show_prompt(PromptKind.NOTICE)
        elif event is Event.ADVISORY_DUE:
            play_sound("bubble", self.cfg.sounds.enabled)
            self._show_prompt(PromptKind.ADVISORY)

    def _check_for_update(self) -> None:
        """Runs in a background thread: the main thread reads the result in _announce_update."""
        current = updates.current_version()
        if current is None:
            return  # unknown installed version: better no notice than a wrong one
        release = updates.latest_release()
        if release is not None and updates.is_newer(release.version, current):
            self._update = release

    def _announce_update(self) -> None:
        release = self._update
        if release is None or self._update_announced:
            return
        self._update_announced = True
        self.menu.add_command(label="", command=lambda: webbrowser.open(release.url))
        self._update_menu_index = self.menu.index("end")
        self._refresh_menu()
        if messagebox.askyesno("OcuBreak", t("update.popup", version=release.version), parent=self.root):
            webbrowser.open(release.url)

    def _check_countdown(self) -> None:
        """Play the alarm countdown once, when the mandatory break is 5 seconds away."""
        t_ = self.timers
        if t_.t_mandatory > 6:
            self._countdown_done = False  # re-armed for the next cycle or after a postponement
        if not self._countdown_done and not t_.on_break and t_.t_mandatory <= 5:
            self._countdown_done = True
            play_sound("countdown", self.cfg.sounds.enabled)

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
            return t("prompt.notice", time=format_remaining(self.timers.t_mandatory))
        return t("prompt.advisory", seconds=self.timers.advisory_break_s)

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
        t_ = self.timers
        if t_.on_break:
            mandatory_text = advisory_text = t("widget.on_break")
        else:
            mandatory_text = format_remaining(t_.t_mandatory)
            advisory_text = format_remaining(t_.t_advisory) if self.cfg.advisory.enabled else "—"
        self.value_mandatory.config(text=mandatory_text)
        self.value_advisory.config(text=advisory_text)
        if self._prompt is not None and self._prompt_kind is not None:
            self._prompt.set_text(self._prompt_text(self._prompt_kind))

    def _status_text(self) -> str:
        if self.paused:
            return t("status.off")
        if self.timers.on_break:
            return t("status.on_break")
        return t("status.active")

    def _refresh_menu(self) -> None:
        """Update the menu entries. Called only when the menu is opened or a choice changes."""
        t_ = self.timers
        if self._update is not None and self._update_menu_index is not None:
            self.menu.entryconfigure(self._update_menu_index, label=t("update.menu", version=self._update.version))
        self.menu.entryconfigure(MENU_STATUS, label=t("menu.status", status=self._status_text()))
        self.menu.entryconfigure(MENU_MANDATORY, label=t("menu.mandatory_in", time=format_remaining(t_.t_mandatory)))
        self.menu.entryconfigure(MENU_ADVISORY, label=t("menu.advisory_in", time=format_remaining(t_.t_advisory)))
        self.menu.entryconfigure(MENU_START_MANDATORY, label=t("menu.start_mandatory"))
        self.menu.entryconfigure(MENU_START_ADVISORY, label=t("menu.start_advisory"))
        self.menu.entryconfigure(MENU_SKIP, label=t("action.skip"))
        self.menu.entryconfigure(MENU_REMIND, label=t("action.remind"))
        self.menu.entryconfigure(MENU_POWER, label=t("menu.turn_on") if self.paused else t("menu.turn_off"))
        self.menu.entryconfigure(MENU_SOUNDS, label=t("menu.sounds"))
        self.menu.entryconfigure(MENU_SETTINGS, label=t("menu.settings"))
        self.menu.entryconfigure(MENU_LANGUAGE, label=t("menu.language"))
        self.menu.entryconfigure(MENU_MINIMIZE, label=t("menu.minimize"))
        self.menu.entryconfigure(MENU_QUIT, label=t("menu.quit"))
        self.language_var.set(language())

        active = not self.paused and not t_.on_break
        self.menu.entryconfigure(MENU_START_MANDATORY, state="normal" if active else "disabled")
        self.menu.entryconfigure(MENU_START_ADVISORY, state="normal" if active else "disabled")
        self.menu.entryconfigure(MENU_SKIP, state="normal" if active and t_.can_skip() else "disabled")
        can_remind = active and t_.max_snooze_s() >= MIN_SNOOZE_SECONDS
        self.menu.entryconfigure(MENU_REMIND, state="normal" if can_remind else "disabled")

    def run(self) -> None:
        if self.cfg.advanced.check_updates:
            threading.Thread(target=self._check_for_update, daemon=True).start()
        if not self.cfg.interface.tutorial_done:
            self.root.after(400, self._show_tutorial)  # after the widget is on screen
        self.root.mainloop()

    def _show_tutorial(self) -> None:
        show_tutorial(self.root, self._tutorial_closed, on_language=self._set_language)

    def _tutorial_closed(self) -> None:
        self.cfg.interface.tutorial_done = True
        config_mod.save(self.cfg)
