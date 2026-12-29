import pytest

from ocubreak.presets import CUSTOM, PRESETS, resolve


def test_polish_preset_is_the_default_value():
    assert resolve("polonia_germania", 0, 0) == (60, 5)


def test_italian_preset():
    assert resolve("italia", 0, 0) == (120, 15)


def test_custom_uses_the_given_values():
    assert resolve(CUSTOM, 90, 7) == (90, 7)


def test_unknown_preset_is_rejected():
    with pytest.raises(ValueError):
        resolve("inventato", 0, 0)


def test_every_preset_has_break_shorter_than_cycle():
    for preset in PRESETS.values():
        assert 0 < preset.break_minutes < preset.cycle_minutes
