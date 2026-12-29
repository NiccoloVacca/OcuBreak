import pytest

from ocubreak import config as cfg


def test_missing_file_gives_defaults(tmp_path):
    loaded = cfg.load(tmp_path / "absent.toml")
    assert loaded == cfg.Config()


def test_round_trip_keeps_values(tmp_path):
    path = tmp_path / "config.toml"
    original = cfg.Config()
    original.lock.background = "/home/utente/immagini/sfondo \"bello\".png"
    original.mandatory.preset = "italia"
    cfg.save(original, path)
    assert cfg.load(path) == original


def test_unknown_keys_are_ignored(tmp_path):
    path = tmp_path / "config.toml"
    path.write_text("[mandatory]\npreset = \"italia\"\nchiave_futura = 1\n", encoding="utf-8")
    loaded = cfg.load(path)
    assert loaded.mandatory.preset == "italia"


def test_wrong_type_is_rejected(tmp_path):
    path = tmp_path / "config.toml"
    path.write_text("[advisory]\nenabled = \"sì\"\n", encoding="utf-8")
    with pytest.raises(cfg.ConfigError):
        cfg.load(path)


def test_notice_out_of_range_is_rejected():
    config = cfg.Config()
    config.mandatory.notice_minutes = 30
    with pytest.raises(cfg.ConfigError):
        config.validate()


def test_custom_break_must_be_shorter_than_cycle():
    config = cfg.Config()
    config.mandatory.preset = "custom"
    config.mandatory.cycle_minutes = 10
    config.mandatory.break_minutes = 10
    with pytest.raises(cfg.ConfigError):
        config.validate()
