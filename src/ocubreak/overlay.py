"""Full-screen break overlay.

Runs as its own process, started by the main app for each break. Exit code 0
means the break is over: the countdown finished, or the emergency key was used.
Both count as a completed break.

Tkinter is imported only inside run(), so the pure helpers can be tested
without a display.
"""

from __future__ import annotations

import json
import sys
import time
from dataclasses import dataclass
from pathlib import Path

from .format import format_remaining
from .platforms import is_windows

# Virtual-key codes for Ctrl+Alt+Shift+Q, read from the keyboard state.
EMERGENCY_KEYS = (0x11, 0x12, 0x10, 0x51)  # Ctrl, Alt, Shift, Q
REFRESH_MS = 250
IMAGE_SUFFIXES = {".png", ".gif"}  # Tk reads these natively; JPEG and video come with mpv


@dataclass(frozen=True)
class OverlaySpec:
    title: str
    message: str
    seconds: int
    text_color: str = "#FFFFFF"
    background_color: str = "#000000"
    background: str = ""


def parse_spec(raw: str) -> OverlaySpec:
    return OverlaySpec(**json.loads(raw))


def emergency_combo_pressed() -> bool:
    """True while Ctrl+Alt+Shift+Q is held. Windows only for now."""
    if not is_windows():
        return False
    import ctypes

    user32 = ctypes.windll.user32
    return all(bool(user32.GetAsyncKeyState(vk) & 0x8000) for vk in EMERGENCY_KEYS)


def run(spec: OverlaySpec) -> int:
    import tkinter as tk

    from .platforms import windows

    if is_windows():
        windows.enable_dpi_awareness()

    root = tk.Tk()
    root.withdraw()

    monitors = windows.monitors() if is_windows() else []
    if not monitors:
        monitors = [windows.Monitor(0, 0, root.winfo_screenwidth(), root.winfo_screenheight())]

    images: list[tk.PhotoImage] = []  # keep references, or Tk drops the images
    screens: list[tuple[tk.Toplevel, tk.Canvas, int]] = []

    for mon in monitors:
        win = tk.Toplevel(root)
        win.overrideredirect(True)  # no title bar, no close button
        win.geometry(f"{mon.width}x{mon.height}+{mon.x}+{mon.y}")
        win.attributes("-topmost", True)
        win.protocol("WM_DELETE_WINDOW", lambda: None)  # ignore close requests
        win.configure(bg=spec.background_color)

        canvas = tk.Canvas(
            win,
            width=mon.width,
            height=mon.height,
            bg=spec.background_color,
            highlightthickness=0,
        )
        canvas.pack(fill="both", expand=True)

        cx, cy = mon.width // 2, mon.height // 2
        if spec.background and Path(spec.background).suffix.lower() in IMAGE_SUFFIXES:
            image = tk.PhotoImage(file=spec.background)
            images.append(image)
            canvas.create_image(cx, cy, image=image)

        canvas.create_text(
            cx, cy - mon.height // 5,
            text=spec.title, fill=spec.text_color,
            font=("Segoe UI", max(18, mon.height // 30)),
        )
        countdown = canvas.create_text(
            cx, cy,
            text=format_remaining(spec.seconds), fill=spec.text_color,
            font=("Consolas", max(40, mon.height // 9), "bold"),
        )
        canvas.create_text(
            cx, cy + mon.height // 5,
            text=spec.message, fill=spec.text_color,
            font=("Segoe UI", max(14, mon.height // 45)),
        )
        screens.append((win, canvas, countdown))

    result = {"code": 0}
    deadline = time.monotonic() + spec.seconds

    def finish(code: int) -> None:
        result["code"] = code
        root.quit()

    def refresh() -> None:
        remaining = deadline - time.monotonic()
        if remaining <= 0 or emergency_combo_pressed():
            finish(0)
            return
        text = format_remaining(remaining)
        for win, canvas, countdown in screens:
            canvas.itemconfigure(countdown, text=text)
            win.lift()
        root.after(REFRESH_MS, refresh)

    first = screens[0][0]
    first.focus_force()
    try:
        first.grab_set_global()  # keep keyboard and mouse input on the overlay
    except tk.TclError:
        pass

    root.after(REFRESH_MS, refresh)
    root.mainloop()
    root.destroy()
    return result["code"]


def main(argv: list[str]) -> int:
    return run(parse_spec(argv[1]))


if __name__ == "__main__":
    sys.exit(main(sys.argv))
