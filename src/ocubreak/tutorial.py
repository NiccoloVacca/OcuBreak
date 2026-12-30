"""First-run guide: a short window with pages, shown once and then remembered in the config."""

from __future__ import annotations

import tkinter as tk
from typing import Callable

from .dialogs import ACCENT, BG, FG, PANEL
from .guide import PAGES
from .i18n import LANGUAGES, language, set_language, t



def show_tutorial(root: tk.Misc, on_close: Callable[[], None],
                  on_language: Callable[[str], None] | None = None) -> tk.Toplevel:
    """Open the guide. on_close runs once, however the window is closed.

    The language buttons switch the texts at once; on_language(code) lets the app follow the choice.
    """
    win = tk.Toplevel(root)
    win.title(t("tutorial.window"))
    win.configure(bg=BG)
    win.resizable(False, False)
    win.transient(root)

    index = 0
    closed = False

    def finish() -> None:
        nonlocal closed
        if not closed:
            closed = True
            win.destroy()
            on_close()

    top = tk.Frame(win, bg=BG)
    top.pack(fill="x", padx=24, pady=(14, 0))
    language_buttons: dict[str, tk.Button] = {}

    def choose_language(code: str) -> None:
        if language() == code:
            return
        if on_language is not None:
            on_language(code)  # the app switches, saves the choice and refreshes its windows
        else:
            set_language(code)
        refresh()

    for code, name in LANGUAGES.items():
        button = tk.Button(top, text=name, command=lambda c=code: choose_language(c), bd=0, padx=10, pady=4)
        button.pack(side="right", padx=(6, 0))
        language_buttons[code] = button

    title = tk.Label(win, bg=BG, fg=ACCENT, font=("Segoe UI", 15, "bold"), anchor="w", justify="left")
    title.pack(fill="x", padx=24, pady=(20, 8))
    body = tk.Label(win, bg=BG, fg=FG, font=("Segoe UI", 11), anchor="nw", justify="left",
                    wraplength=520, width=52, height=7)
    body.pack(fill="both", padx=24)
    counter = tk.Label(win, bg=BG, fg=FG, font=("Segoe UI", 9))
    counter.pack(pady=(12, 0))

    buttons = tk.Frame(win, bg=BG)
    buttons.pack(fill="x", padx=24, pady=(10, 20))

    def refresh() -> None:
        win.title(t("tutorial.window"))
        for code, button in language_buttons.items():
            active = code == language()
            button.config(bg=ACCENT if active else PANEL, fg=BG if active else FG,
                          activebackground=ACCENT, activeforeground=BG)
        show_page(index)

    def show_page(new_index: int) -> None:
        nonlocal index
        index = max(0, min(len(PAGES) - 1, new_index))
        key = PAGES[index]
        title.config(text=t(f"{key}.title"))
        body.config(text=t(f"{key}.text"))
        counter.config(text=t("tutorial.counter", current=index + 1, total=len(PAGES)))
        back.config(state="normal" if index > 0 else "disabled")
        if index == len(PAGES) - 1:
            forward.config(text=t("tutorial.done"), command=finish)
        else:
            forward.config(text=t("tutorial.next"), command=lambda: show_page(index + 1))

    back = tk.Button(buttons, text=t("tutorial.back"), command=lambda: show_page(index - 1),
                     bg=PANEL, fg=FG, activebackground=ACCENT, activeforeground=BG, bd=0, padx=14, pady=6)
    back.pack(side="left")
    forward = tk.Button(buttons, bg=ACCENT, fg=BG, activebackground=FG, activeforeground=BG,
                        bd=0, padx=18, pady=6)
    forward.pack(side="right")

    win.protocol("WM_DELETE_WINDOW", finish)
    refresh()
    win.update_idletasks()
    x = (win.winfo_screenwidth() - win.winfo_reqwidth()) // 2
    y = (win.winfo_screenheight() - win.winfo_reqheight()) // 3
    win.geometry(f"+{max(0, x)}+{max(0, y)}")
    win.lift()
    win.focus_force()
    return win
