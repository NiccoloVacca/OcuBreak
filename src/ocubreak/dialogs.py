"""Styled dialogs, matching the widget. Tkinter is imported only when a dialog is shown."""

from __future__ import annotations

BG = "#0E3B43"
PANEL = "#1B5E66"
FG = "#F0FDFA"
ACCENT = "#5EEAD4"


def clamp_minutes(value: int, maximum: int) -> int:
    """Keep a chosen number of minutes between 1 and the allowed maximum."""
    return max(1, min(value, maximum))


def ask_minutes(parent, title: str, question: str, maximum: int, default: int = 1) -> int | None:
    """Ask for a number of minutes with a slider. Returns None if cancelled."""
    import tkinter as tk

    from .i18n import t

    dialog = tk.Toplevel(parent)
    dialog.title(title)
    dialog.configure(bg=BG, padx=18, pady=14)
    dialog.transient(parent)
    dialog.resizable(False, False)

    result: dict[str, int | None] = {"value": None}

    tk.Label(dialog, text=question, bg=BG, fg=FG, font=("Segoe UI", 11)).pack(anchor="w")
    shown = tk.Label(dialog, text="", bg=BG, fg=ACCENT, font=("Consolas", 22, "bold"))
    shown.pack(pady=(8, 4))

    def on_slide(value: str) -> None:
        shown.config(text=f"{int(float(value))} min")

    scale = tk.Scale(
        dialog,
        from_=1,
        to=maximum,
        orient="horizontal",
        length=320,
        showvalue=False,
        command=on_slide,
        bg=BG,
        fg=FG,
        troughcolor=PANEL,
        activebackground=ACCENT,
        highlightthickness=0,
        bd=0,
    )
    scale.set(clamp_minutes(default, maximum))
    scale.pack()
    on_slide(str(scale.get()))

    def confirm() -> None:
        result["value"] = clamp_minutes(int(scale.get()), maximum)
        dialog.destroy()

    def cancel() -> None:
        dialog.destroy()

    buttons = tk.Frame(dialog, bg=BG)
    buttons.pack(fill="x", pady=(14, 0))
    tk.Button(
        buttons, text=t("common.cancel"), command=cancel,
        bg=BG, fg=FG, activebackground=BG, activeforeground=ACCENT,
        bd=0, font=("Segoe UI", 10), cursor="hand2",
    ).pack(side="right")
    tk.Button(
        buttons, text=t("common.confirm"), command=confirm,
        bg=ACCENT, fg=BG, activebackground=ACCENT, activeforeground=BG,
        bd=0, padx=14, pady=4, font=("Segoe UI", 10, "bold"), cursor="hand2",
    ).pack(side="right", padx=(0, 12))

    dialog.bind("<Return>", lambda _event: confirm())
    dialog.bind("<Escape>", lambda _event: cancel())
    dialog.protocol("WM_DELETE_WINDOW", cancel)

    dialog.update_idletasks()
    x = parent.winfo_rootx() + (parent.winfo_width() - dialog.winfo_reqwidth()) // 2
    y = parent.winfo_rooty() + (parent.winfo_height() - dialog.winfo_reqheight()) // 2
    dialog.geometry(f"+{max(0, x)}+{max(0, y)}")

    dialog.grab_set()
    scale.focus_set()
    parent.wait_window(dialog)
    return result["value"]
