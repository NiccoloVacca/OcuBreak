import wave

import pytest

from ocubreak import config as config_mod
from ocubreak import settings_model, sounds
from ocubreak.i18n import STRINGS
from ocubreak.guide import PAGES


@pytest.mark.parametrize("name", sounds.NAMES)
def test_each_sound_is_a_valid_mono_wav(name):
    path = sounds.sound_path(name)
    assert path.exists(), path
    with wave.open(str(path)) as fh:
        assert fh.getnchannels() == 1
        assert fh.getsampwidth() == 2
        assert fh.getframerate() == 22050
        assert fh.getnframes() / fh.getframerate() >= 0.05


def test_countdown_lasts_five_seconds():
    with wave.open(str(sounds.sound_path("countdown"))) as fh:
        assert abs(fh.getnframes() / fh.getframerate() - 5.0) < 0.05


def test_unknown_sound_is_rejected():
    with pytest.raises(ValueError):
        sounds.sound_path("trumpet")


def test_play_does_nothing_when_disabled(monkeypatch):
    calls = []
    monkeypatch.setattr(sounds, "linux_player", lambda: "paplay")
    monkeypatch.setattr(sounds.subprocess, "Popen", lambda *a, **k: calls.append(a))
    sounds.play("bubble", enabled=False)
    assert calls == []


def test_play_uses_linux_player_when_enabled(monkeypatch):
    calls = []
    monkeypatch.setattr(sounds.sys, "platform", "linux")
    monkeypatch.setattr(sounds, "linux_player", lambda: "paplay")
    monkeypatch.setattr(sounds.subprocess, "Popen", lambda cmd, **k: calls.append(cmd))
    sounds.play("wave", enabled=True)
    assert calls and calls[0][0] == "paplay" and calls[0][1].endswith("wave.wav")


def test_play_is_silent_without_any_player(monkeypatch):
    monkeypatch.setattr(sounds.sys, "platform", "linux")
    monkeypatch.setattr(sounds, "linux_player", lambda: None)
    sounds.play("breath", enabled=True)  # must not raise


def test_new_defaults_and_round_trip(tmp_path):
    cfg = config_mod.Config()
    assert cfg.sounds.enabled is True
    assert cfg.interface.tutorial_done is False
    cfg.sounds.enabled = False
    cfg.interface.tutorial_done = True
    path = tmp_path / "config.toml"
    config_mod.save(cfg, path)
    loaded = config_mod.load(path)
    assert loaded.sounds.enabled is False
    assert loaded.interface.tutorial_done is True


def test_every_guide_page_has_both_languages():
    assert len(PAGES) == 9
    for key in PAGES:
        for suffix in ("title", "text"):
            entry = STRINGS[f"{key}.{suffix}"]
            assert entry["en"].strip() and entry["it"].strip(), key


def test_sounds_checkbox_round_trips_through_the_settings_model():
    cfg = config_mod.Config()
    form = settings_model.to_form(cfg)
    assert form["sounds_enabled"] is True
    form["sounds_enabled"] = False
    assert settings_model.from_form(form).sounds.enabled is False
