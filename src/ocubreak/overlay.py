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
HOLD_SECONDS = 3.0  # press and hold the on-screen button this long to leave the break
HOLD_BAR_WIDTH = 380  # pixels, matches the button width
IMAGE_SUFFIXES = {".png", ".jpg", ".jpeg", ".gif"}  # pictures only; video is not supported
ANIMATION_MS = 90  # frame delay of the eye-rest animations


@dataclass(frozen=True)
class OverlaySpec:
    title: str
    message: str
    seconds: int
    text_color: str = "#FFFFFF"
    background_color: str = "#000000"
    background: str = ""
    language: str = "en"
    tip_title: str = ""
    tip_text: str = ""
    tip_animation: str = ""  # path to an animated GIF, or ""


def parse_spec(raw: str) -> OverlaySpec:
    return OverlaySpec(**json.loads(raw))


def hold_fraction(pressed_since: float | None, now: float, hold_seconds: float = HOLD_SECONDS) -> float:
    """How much of the hold is done, from 0.0 (not pressed) to 1.0 (complete)."""
    if pressed_since is None:
        return 0.0
    return min(1.0, max(0.0, (now - pressed_since) / hold_seconds))


_linux_emergency = {"pressed": False}  # set by the key handler on Linux


def _note_linux_key(event) -> None:
    """Tk key handler: records Ctrl+Alt+Shift+Q while the overlay has the keyboard."""
    ctrl, shift, alt = bool(event.state & 0x4), bool(event.state & 0x1), bool(event.state & 0x8)
    if ctrl and shift and alt and str(event.keysym).lower() == "q":
        _linux_emergency["pressed"] = True


def emergency_combo_pressed() -> bool:
    """True while Ctrl+Alt+Shift+Q is held. Windows polls the keyboard; Linux listens to key events."""
    if not is_windows():
        return _linux_emergency["pressed"]
    import ctypes

    user32 = ctypes.windll.user32
    return all(bool(user32.GetAsyncKeyState(vk) & 0x8000) for vk in EMERGENCY_KEYS)


def _to_photo(pil_image, master, tk):
    from PIL import ImageTk

    return ImageTk.PhotoImage(pil_image, master=master)


def _draw_background(canvas, path, width, height, keep, master, tk) -> None:
    """The picture fills the whole screen, keeping its proportions. Without Pillow it is shown at its own size."""
    from . import images as pictures

    scaled = pictures.background_image(path, width, height)
    if scaled is not None:
        photo = _to_photo(scaled, master, tk)
        keep.append(photo)
        canvas.create_image(0, 0, anchor="nw", image=photo)
        return
    image = tk.PhotoImage(file=path)
    keep.append(image)
    canvas.create_image(width // 2, height // 2, image=image)


def _cycle(root, canvas, item, photos, index: int) -> None:
    """Show the next frame of an eye-rest animation, forever."""
    canvas.itemconfigure(item, image=photos[index])
    root.after(ANIMATION_MS, lambda: _cycle(root, canvas, item, photos, (index + 1) % len(photos)))


def run(spec: OverlaySpec) -> int:
    import tkinter as tk

    from .i18n import set_language, t
    from .platforms import windows

    set_language(spec.language)
    if is_windows():
        windows.enable_dpi_awareness()

    root = tk.Tk()
    root.withdraw()

    if is_windows():
        monitors = windows.monitors()
    else:
        from .platforms import linux

        monitors = linux.monitors()
    if not monitors:
        monitors = [windows.Monitor(0, 0, root.winfo_screenwidth(), root.winfo_screenheight())]

    images: list[tk.PhotoImage] = []  # keep references, or Tk drops the images
    screens: list[tuple[tk.Toplevel, tk.Canvas, int]] = []

    progress: list[tuple[tk.Canvas, int, int, int, int]] = []  # (canvas, bar, left, top, bottom)
    animated: list[tuple[tk.Canvas, int, list]] = []  # (canvas, item, frames) of the eye-rest animations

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
            _draw_background(canvas, spec.background, mon.width, mon.height, images, win, tk)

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
            width=int(mon.width * 0.6), justify="center",
        )

        if spec.tip_title:
            from . import images as pictures

            top = int(mon.height * 0.06)
            canvas.create_text(
                cx, top, text=spec.tip_title, fill=spec.text_color,
                font=("Segoe UI", max(12, mon.height // 60), "bold"),
            )
            canvas.create_text(
                cx, top + max(24, mon.height // 30), text=spec.tip_text, fill=spec.text_color,
                font=("Segoe UI", max(10, mon.height // 80)),
                width=int(mon.width * 0.6), justify="center",
            )
            if spec.tip_animation:
                frames = pictures.animation_frames(spec.tip_animation, int(mon.width * 0.25), int(mon.height * 0.12))
                if frames:
                    photos = [_to_photo(frame, win, tk) for frame in frames]
                    images.extend(photos)
                    item = canvas.create_image(cx, int(mon.height * 0.22), image=photos[0])
                    animated.append((canvas, item, photos))

        canvas.create_text(
            cx, mon.height - 30,
            text=t("overlay.exit_hint"), fill=spec.text_color,
            font=("Segoe UI", max(10, mon.height // 80)),
        )
        hold_y = cy + int(mon.height * 0.35)
        canvas.create_rectangle(
            cx - 190, hold_y - 24, cx + 190, hold_y + 24,
            outline=spec.text_color, fill=spec.background_color, width=2,
            tags=("hold",),
        )
        canvas.create_text(
            cx, hold_y,
            text=t("overlay.hold_hint"), fill=spec.text_color,
            font=("Segoe UI", max(11, mon.height // 75)),
            tags=("hold",),
        )
        bar_left, bar_top, bar_bottom = cx - 190, hold_y + 36, hold_y + 44
        bar = canvas.create_rectangle(bar_left, bar_top, bar_left, bar_bottom, fill="#5EEAD4", outline="")
        progress.append((canvas, bar, bar_left, bar_top, bar_bottom))
        screens.append((win, canvas, countdown))

    hold: dict[str, float | None] = {"since": None}

    def press(_event) -> None:
        hold["since"] = time.monotonic()

    def release(_event) -> None:
        hold["since"] = None

    for _, canvas, _ in screens:
        canvas.tag_bind("hold", "<ButtonPress-1>", press)
        canvas.bind("<ButtonRelease-1>", release)

    result = {"code": 0}
    deadline = time.monotonic() + spec.seconds

    def finish(code: int) -> None:
        result["code"] = code
        root.quit()

    def refresh() -> None:
        remaining = deadline - time.monotonic()
        fraction = hold_fraction(hold["since"], time.monotonic())
        if remaining <= 0 or emergency_combo_pressed() or fraction >= 1.0:
            finish(0)
            return
        for canvas, bar, left, top, bottom in progress:
            canvas.coords(bar, left, top, left + HOLD_BAR_WIDTH * fraction, bottom)
        text = format_remaining(remaining)
        for win, canvas, countdown in screens:
            canvas.itemconfigure(countdown, text=text)
            win.lift()
        root.after(REFRESH_MS, refresh)

    if not is_windows():
        root.bind_all("<KeyPress>", _note_linux_key)  # the emergency combo, on Linux

    first = screens[0][0]
    first.focus_force()
    try:
        first.grab_set_global()  # keep keyboard and mouse input on the overlay
    except tk.TclError:
        pass

    for canvas, item, photos in animated:
        _cycle(root, canvas, item, photos, 0)

    root.after(REFRESH_MS, refresh)
    root.mainloop()
    root.destroy()
    return result["code"]


def main(argv: list[str]) -> int:
    return run(parse_spec(argv[1]))


if __name__ == "__main__":
    sys.exit(main(sys.argv))
