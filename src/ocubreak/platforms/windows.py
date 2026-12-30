"""Windows support: idle time, monitors, configuration folder and autostart.

Only the standard library is used (ctypes). Functions that call the Windows API
are imported lazily, so this module can be imported on any system and its pure
helpers can be tested everywhere.
"""

from __future__ import annotations

import os
import sys
from dataclasses import dataclass
from pathlib import Path, PureWindowsPath

APP_NAME = "ocubreak"
AUTOSTART_FILE = f"{APP_NAME}.vbs"


# ----- pure helpers (testable on any system) -------------------------------


def idle_seconds_from_ticks(now_ms: int, last_input_ms: int) -> float:
    """Seconds since the last input, handling the 32-bit GetTickCount wrap-around."""
    return ((now_ms - last_input_ms) & 0xFFFFFFFF) / 1000.0


def config_dir() -> Path:
    base = os.environ.get("APPDATA") or str(Path.home() / "AppData" / "Roaming")
    return Path(base) / APP_NAME


def startup_folder() -> Path:
    """The per-user Startup folder, which does not require administrator rights."""
    return config_dir().parent / "Microsoft" / "Windows" / "Start Menu" / "Programs" / "Startup"


def autostart_script(python_exe: Path, frozen: bool | None = None) -> str:
    """VBScript that starts OcuBreak without a console window.

    From source it runs pythonw.exe -m ocubreak. From the packaged build
    (PyInstaller sets sys.frozen) it runs OcuBreak.exe itself.
    """
    if frozen is None:
        frozen = bool(getattr(sys, "frozen", False))
    if frozen:
        target = str(PureWindowsPath(str(python_exe)))
        command = f'""{target}""'  # inside a VBScript string, a double quote is written as ""
    else:
        pythonw = PureWindowsPath(str(python_exe)).with_name("pythonw.exe")
        command = f'""{pythonw}"" -m {APP_NAME}'
    return 'Set shell = CreateObject("WScript.Shell")\r\n' f'shell.Run "{command}", 0, False\r\n'


def enable_autostart(python_exe: Path | None = None) -> Path:
    target = startup_folder() / AUTOSTART_FILE
    target.parent.mkdir(parents=True, exist_ok=True)
    # WSH reads Unicode scripts reliably only as UTF-16 with a byte-order mark.
    target.write_text(autostart_script(Path(python_exe or sys.executable)), encoding="utf-16")
    return target


def start_menu_folder() -> Path:
    return config_dir().parent / "Microsoft" / "Windows" / "Start Menu" / "Programs"


def install_start_menu_entry(python_exe: Path | None = None) -> Path:
    """Write the 'OcuBreak' entry in the Start menu. Rewritten at every start, so it follows the Python in use."""
    target = start_menu_folder() / f"{APP_NAME}.vbs"
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(autostart_script(Path(python_exe or sys.executable)), encoding="utf-16")
    return target


def disable_autostart() -> None:
    (startup_folder() / AUTOSTART_FILE).unlink(missing_ok=True)


def autostart_enabled() -> bool:
    return (startup_folder() / AUTOSTART_FILE).exists()


# ----- Windows API (imported and used only on Windows) ----------------------


@dataclass(frozen=True)
class Monitor:
    x: int
    y: int
    width: int
    height: int


def enable_dpi_awareness() -> None:
    """Use physical pixels, so monitor coordinates match on scaled displays."""
    import ctypes

    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(2)  # PROCESS_PER_MONITOR_DPI_AWARE
    except (AttributeError, OSError):
        pass  # older Windows versions: keep the default behavior


def idle_seconds() -> float:
    """Seconds since the last mouse or keyboard input, for the whole session."""
    import ctypes
    from ctypes import wintypes

    class LASTINPUTINFO(ctypes.Structure):
        _fields_ = [("cbSize", wintypes.UINT), ("dwTime", wintypes.DWORD)]

    user32 = ctypes.windll.user32
    kernel32 = ctypes.windll.kernel32
    kernel32.GetTickCount.restype = wintypes.DWORD

    info = LASTINPUTINFO()
    info.cbSize = ctypes.sizeof(info)
    if not user32.GetLastInputInfo(ctypes.byref(info)):
        raise OSError("GetLastInputInfo failed")
    return idle_seconds_from_ticks(kernel32.GetTickCount(), info.dwTime)


def monitors() -> list[Monitor]:
    """Geometry of every connected monitor, in physical pixels."""
    import ctypes
    from ctypes import wintypes

    class RECT(ctypes.Structure):
        _fields_ = [
            ("left", wintypes.LONG),
            ("top", wintypes.LONG),
            ("right", wintypes.LONG),
            ("bottom", wintypes.LONG),
        ]

    class MONITORINFO(ctypes.Structure):
        _fields_ = [
            ("cbSize", wintypes.DWORD),
            ("rcMonitor", RECT),
            ("rcWork", RECT),
            ("dwFlags", wintypes.DWORD),
        ]

    user32 = ctypes.windll.user32
    found: list[Monitor] = []
    proc_type = ctypes.WINFUNCTYPE(
        ctypes.c_int,
        wintypes.HMONITOR,
        wintypes.HDC,
        ctypes.POINTER(RECT),
        wintypes.LPARAM,
    )

    def on_monitor(hmonitor, hdc, rect, data):
        info = MONITORINFO()
        info.cbSize = ctypes.sizeof(info)
        user32.GetMonitorInfoW(hmonitor, ctypes.byref(info))
        r = info.rcMonitor
        found.append(Monitor(r.left, r.top, r.right - r.left, r.bottom - r.top))
        return 1

    user32.EnumDisplayMonitors(None, None, proc_type(on_monitor), 0)
    return found
