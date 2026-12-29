from ocubreak.dialogs import clamp_minutes
from ocubreak.overlay import HOLD_SECONDS, hold_fraction


def test_clamp_keeps_minutes_in_range():
    assert clamp_minutes(0, 30) == 1
    assert clamp_minutes(15, 30) == 15
    assert clamp_minutes(99, 30) == 30


def test_hold_is_zero_when_not_pressed():
    assert hold_fraction(None, now=100.0) == 0.0


def test_hold_grows_linearly_while_pressed():
    assert hold_fraction(100.0, now=100.0 + HOLD_SECONDS / 2) == 0.5


def test_hold_is_capped_at_one():
    assert hold_fraction(100.0, now=100.0 + HOLD_SECONDS * 5) == 1.0
