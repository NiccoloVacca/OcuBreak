import pytest

from ocubreak.config import Config, ConfigError
from ocubreak.presets import CUSTOM
from ocubreak.settings_model import from_form, key_for_label, to_form


def test_form_round_trip_keeps_every_value():
    cfg = Config()
    cfg.mandatory.preset = "italia"
    cfg.advisory.interval_minutes = 30
    cfg.lock.background_color = "#123456"
    cfg.advanced.idle_threshold_minutes = 7
    assert from_form(to_form(cfg)) == cfg


def test_default_config_round_trips():
    assert from_form(to_form(Config())) == Config()


def test_non_numeric_value_is_rejected_with_a_message():
    form = to_form(Config())
    form["cycle_minutes"] = "sessanta"
    with pytest.raises(ConfigError, match="Cycle length"):
        from_form(form)


def test_spaces_around_numbers_are_accepted():
    form = to_form(Config())
    form["notice_minutes"] = "  3 "
    assert from_form(form).mandatory.notice_minutes == 3


def test_bad_color_is_rejected():
    form = to_form(Config())
    form["text_color"] = "bianco"
    with pytest.raises(ConfigError, match="#RRGGBB"):
        from_form(form)


def test_custom_preset_must_have_break_shorter_than_cycle():
    form = to_form(Config())
    form["preset"] = CUSTOM
    form["cycle_minutes"] = "10"
    form["break_minutes"] = "10"
    with pytest.raises(ConfigError):
        from_form(form)


def test_unknown_preset_is_rejected():
    form = to_form(Config())
    form["preset"] = "inventato"
    with pytest.raises(ConfigError):
        from_form(form)


def test_menu_label_maps_back_to_the_preset_key():
    assert key_for_label("15 min every 120") == "italia"
    assert key_for_label("Custom") == CUSTOM
