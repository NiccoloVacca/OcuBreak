from pathlib import PureWindowsPath

from ocubreak.platforms.windows import autostart_script


def test_source_install_runs_pythonw_module():
    script = autostart_script(PureWindowsPath(r"C:\Python312\python.exe"), frozen=False)
    assert r"C:\Python312\pythonw.exe" in script
    assert "-m ocubreak" in script


def test_packaged_build_runs_the_exe_directly():
    script = autostart_script(PureWindowsPath(r"C:\Program Files\OcuBreak\OcuBreak.exe"), frozen=True)
    assert r"C:\Program Files\OcuBreak\OcuBreak.exe" in script
    assert "pythonw" not in script
    assert "-m ocubreak" not in script
