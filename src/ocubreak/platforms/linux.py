"""Linux/X11 support: idle time, monitor geometry and autostart.

X11 libraries are loaded with ctypes. If they are missing, or the session is not
X11 (for example a pure Wayland session), every function falls back to a safe
answer: the user is treated as active and the Tk screen size is used.
"""

from __future__ import annotations

import ctypes
import ctypes.util
import os
import sys
from pathlib import Path

from .windows import Monitor  # the same plain geometry type on every platform

AUTOSTART_FILE = "ocubreak.desktop"

_display: int | None = None
_loaded = False
_x11 = None
_xss = None
_xinerama = None


class _XScreenSaverInfo(ctypes.Structure):
    _fields_ = [
        ("window", ctypes.c_ulong),
        ("state", ctypes.c_int),
        ("kind", ctypes.c_int),
        ("til_or_since", ctypes.c_ulong),
        ("idle", ctypes.c_ulong),  # milliseconds since the last input
        ("event_mask", ctypes.c_ulong),
    ]


class _XineramaScreenInfo(ctypes.Structure):
    _fields_ = [
        ("screen_number", ctypes.c_int),
        ("x_org", ctypes.c_short),
        ("y_org", ctypes.c_short),
        ("width", ctypes.c_short),
        ("height", ctypes.c_short),
    ]


def is_x11_session() -> bool:
    return bool(os.environ.get("DISPLAY"))


def _load_libraries() -> bool:
    global _loaded, _x11, _xss, _xinerama
    if _loaded:
        return _x11 is not None
    _loaded = True
    x11_name = ctypes.util.find_library("X11")
    if not x11_name or not is_x11_session():
        return False
    _x11 = ctypes.CDLL(x11_name)
    _x11.XOpenDisplay.restype = ctypes.c_void_p
    _x11.XOpenDisplay.argtypes = [ctypes.c_char_p]
    _x11.XDefaultRootWindow.restype = ctypes.c_ulong
    _x11.XDefaultRootWindow.argtypes = [ctypes.c_void_p]
    _x11.XFree.argtypes = [ctypes.c_void_p]

    xss_name = ctypes.util.find_library("Xss")
    if xss_name:
        _xss = ctypes.CDLL(xss_name)
        _xss.XScreenSaverAllocInfo.restype = ctypes.c_void_p
        _xss.XScreenSaverQueryInfo.argtypes = [ctypes.c_void_p, ctypes.c_ulong, ctypes.c_void_p]

    xin_name = ctypes.util.find_library("Xinerama")
    if xin_name:
        _xinerama = ctypes.CDLL(xin_name)
        _xinerama.XineramaIsActive.argtypes = [ctypes.c_void_p]
        _xinerama.XineramaQueryScreens.restype = ctypes.c_void_p
        _xinerama.XineramaQueryScreens.argtypes = [ctypes.c_void_p, ctypes.POINTER(ctypes.c_int)]
    return True


def _open_display() -> int | None:
    global _display
    if _display is None and _load_libraries():
        _display = _x11.XOpenDisplay(None)
    return _display


def idle_seconds() -> float | None:
    """Seconds since the last keyboard or mouse input, or None if X11 idle time is unavailable."""
    display = _open_display()
    if not display or _xss is None:
        return None
    info_ptr = _xss.XScreenSaverAllocInfo()
    if not info_ptr:
        return None
    try:
        root = _x11.XDefaultRootWindow(display)
        ok = _xss.XScreenSaverQueryInfo(display, root, info_ptr)
        if not ok:
            return None
        info = ctypes.cast(info_ptr, ctypes.POINTER(_XScreenSaverInfo)).contents
        return info.idle / 1000.0
    finally:
        _x11.XFree(info_ptr)


def monitors() -> list[Monitor]:
    """Geometry of every connected monitor, through Xinerama. Empty if unavailable."""
    display = _open_display()
    if not display or _xinerama is None or not _xinerama.XineramaIsActive(display):
        return []
    count = ctypes.c_int(0)
    array_ptr = _xinerama.XineramaQueryScreens(display, ctypes.byref(count))
    if not array_ptr:
        return []
    try:
        screens = ctypes.cast(array_ptr, ctypes.POINTER(_XineramaScreenInfo))
        return [
            Monitor(s.x_org, s.y_org, s.width, s.height)
            for s in (screens[i] for i in range(count.value))
        ]
    finally:
        _x11.XFree(array_ptr)


# ----- autostart (XDG desktop entry) -----------------------------------------

def autostart_dir() -> Path:
    base = os.environ.get("XDG_CONFIG_HOME") or str(Path.home() / ".config")
    return Path(base) / "autostart"


def icon_path() -> Path:
    return Path(__file__).resolve().parent.parent / "assets" / "icon.png"


def desktop_entry(exec_command: str) -> str:
    return (
        "[Desktop Entry]\n"
        "Type=Application\n"
        "Name=OcuBreak\n"
        "Comment=Regular breaks at the computer\n"
        f"Exec={exec_command}\n"
        f"Icon={icon_path()}\n"
        "Terminal=false\n"
        "X-GNOME-Autostart-enabled=true\n"
    )


def launch_command(python_exe: str | Path | None = None, frozen: bool | None = None) -> str:
    """The Exec line: the packaged binary, or the current Python running the package."""
    if frozen is None:
        frozen = bool(getattr(sys, "frozen", False))
    if frozen:
        return f'"{python_exe or sys.executable}"'
    return f'"{python_exe or sys.executable}" -m ocubreak'


def enable_autostart(python_exe: str | Path | None = None) -> Path:
    target = autostart_dir() / AUTOSTART_FILE
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(desktop_entry(launch_command(python_exe)), encoding="utf-8")
    return target


def disable_autostart() -> None:
    (autostart_dir() / AUTOSTART_FILE).unlink(missing_ok=True)


def autostart_enabled() -> bool:
    return (autostart_dir() / AUTOSTART_FILE).exists()
