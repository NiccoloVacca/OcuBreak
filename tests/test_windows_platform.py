from pathlib import Path

from ocubreak.platforms import windows as win


def test_idle_is_the_difference_in_seconds():
    assert win.idle_seconds_from_ticks(now_ms=10_000, last_input_ms=4_000) == 6.0


def test_idle_handles_the_32_bit_tick_wraparound():
    # GetTickCount wraps to 0 after about 49.7 days; the last input was just before the wrap.
    last = 0xFFFFFFFF - 499
    now = 1_500
    assert win.idle_seconds_from_ticks(now_ms=now, last_input_ms=last) == 2.0


def test_config_dir_uses_appdata(tmp_path, monkeypatch):
    monkeypatch.setenv("APPDATA", str(tmp_path))
    assert win.config_dir() == tmp_path / "ocubreak"


def test_startup_folder_is_the_per_user_startup_folder(tmp_path, monkeypatch):
    monkeypatch.setenv("APPDATA", str(tmp_path / "Roaming"))
    expected = (
        tmp_path / "Roaming" / "Microsoft" / "Windows" / "Start Menu" / "Programs" / "Startup"
    )
    assert win.startup_folder() == expected


def test_autostart_script_uses_pythonw_and_hides_the_window():
    script = win.autostart_script(Path(r"C:\Python312\python.exe"))
    assert r'""C:\Python312\pythonw.exe"" -m ocubreak' in script
    assert ", 0, False" in script  # window style 0 = hidden


def test_enable_and_disable_autostart(tmp_path, monkeypatch):
    monkeypatch.setenv("APPDATA", str(tmp_path))
    assert not win.autostart_enabled()

    path = win.enable_autostart(Path(r"C:\Python312\python.exe"))
    assert path.exists()
    assert win.autostart_enabled()
    # The file is UTF-16 with a byte-order mark, as WSH expects.
    assert path.read_bytes()[:2] == b"\xff\xfe"

    win.disable_autostart()
    assert not win.autostart_enabled()
    win.disable_autostart()  # removing twice is harmless
