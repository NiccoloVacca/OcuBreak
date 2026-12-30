"""Small popups for the heads-up notice and the advisory break.

Which buttons appear, and which are enabled, is decided by prompt_actions(),
which needs no display and is tested directly. Tkinter is imported only when
a window is created.
"""

from __future__ import annotations

from enum import Enum, auto
from typing import Callable

BG = "#0E3B43"
FG = "#F0FDFA"
ACCENT = "#5EEAD4"


class PromptKind(Enum):
    NOTICE = auto()    # the mandatory break is close
    ADVISORY = auto()  # time for the 20-second break


class Action(Enum):
    BREAK_NOW = auto()
    WAIT = auto()
    REMIND = auto()
    SKIP = auto()
    IGNORE = auto()


_ACTION_KEYS = {
    Action.BREAK_NOW: "action.break_now",
    Action.WAIT: "action.wait",
    Action.REMIND: "action.remind",
    Action.SKIP: "action.skip",
    Action.IGNORE: "action.ignore",
}


def action_label(action: Action) -> str:
    from .i18n import t

    return t(_ACTION_KEYS[action])


def prompt_actions(kind: PromptKind, can_skip: bool, can_remind: bool) -> list[tuple[Action, bool]]:
    """Buttons for a prompt, in display order, each with its enabled state."""
    if kind is PromptKind.NOTICE:
        return [
            (Action.BREAK_NOW, True),
            (Action.WAIT, True),
            (Action.REMIND, can_remind),
            (Action.SKIP, can_skip),
        ]
    return [
        (Action.BREAK_NOW, True),
        (Action.SKIP, can_skip),
        (Action.IGNORE, True),
    ]


class PromptWindow:
    """A borderless popup in the bottom-right corner of the screen."""

    def __init__(
        self,
        root,
        text: str,
        actions: list[tuple[Action, bool]],
        on_action: Callable[[Action], None],
    ) -> None:
        import tkinter as tk

        self.win = tk.Toplevel(root)
        self.win.overrideredirect(True)
        self.win.attributes("-topmost", True)
        self.win.configure(bg=BG)

        frame = tk.Frame(self.win, bg=BG, padx=14, pady=10)
        frame.pack()
        self.label = tk.Label(frame, text=text, bg=BG, fg=FG, font=("Segoe UI", 11))
        self.label.pack(anchor="w")

        buttons = tk.Frame(frame, bg=BG)
        buttons.pack(anchor="w", pady=(8, 0))
        for action, enabled in actions:
            tk.Button(
                buttons,
                text=action_label(action),
                command=lambda a=action: on_action(a),
                state="normal" if enabled else "disabled",
                bg=BG,
                fg=ACCENT,
                activebackground=BG,
                activeforeground=FG,
                disabledforeground="#5B7F84",
                bd=0,
                font=("Segoe UI", 10),
                cursor="hand2",
            ).pack(side="left", padx=(0, 10))

        self.win.update_idletasks()
        width = self.win.winfo_reqwidth()
        height = self.win.winfo_reqheight()
        x = root.winfo_screenwidth() - width - 24
        y = root.winfo_screenheight() - height - 80  # leave room for the taskbar
        self.win.geometry(f"+{x}+{y}")

    def set_text(self, text: str) -> None:
        self.label.config(text=text)

    def close(self) -> None:
        self.win.destroy()
