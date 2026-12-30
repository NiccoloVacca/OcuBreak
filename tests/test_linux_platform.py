from pathlib import Path

from ocubreak.platforms import linux


def test_desktop_entry_has_the_exec_line_and_name():
    entry = linux.desktop_entry('"/usr/bin/python3" -m ocubreak')
    assert "[Desktop Entry]" in entry
    assert "Name=OcuBreak" in entry
    assert 'Exec="/usr/bin/python3" -m ocubreak' in entry


def test_launch_command_for_source_and_packaged_builds():
    assert linux.launch_command("/usr/bin/python3", frozen=False) == '"/usr/bin/python3" -m ocubreak'
    assert linux.launch_command("/opt/OcuBreak/ocubreak", frozen=True) == '"/opt/OcuBreak/ocubreak"'


def test_autostart_follows_xdg_config_home(tmp_path, monkeypatch):
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path))
    assert linux.autostart_dir() == Path(tmp_path) / "autostart"


def test_enable_and_disable_autostart(tmp_path, monkeypatch):
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path))
    assert linux.autostart_enabled() is False
    target = linux.enable_autostart("/usr/bin/python3")
    assert target.name == "ocubreak.desktop"
    assert "Exec=" in target.read_text(encoding="utf-8")
    assert linux.autostart_enabled() is True
    linux.disable_autostart()
    assert linux.autostart_enabled() is False


def test_idle_falls_back_to_none_without_x11(monkeypatch):
    monkeypatch.delenv("DISPLAY", raising=False)
    monkeypatch.setattr(linux, "_display", None)
    monkeypatch.setattr(linux, "_loaded", False)
    assert linux.idle_seconds() is None
    assert linux.monitors() == []
