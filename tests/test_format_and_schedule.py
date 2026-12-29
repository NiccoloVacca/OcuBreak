from ocubreak import config as config_mod
from ocubreak.format import format_remaining
from ocubreak.schedule import build_timers


def test_format_hours_minutes_seconds():
    assert format_remaining(3725) == "01:02:05"


def test_format_zero_and_negative():
    assert format_remaining(0) == "00:00:00"
    assert format_remaining(-5) == "00:00:00"


def test_format_drops_fractions():
    assert format_remaining(59.9) == "00:00:59"


def test_default_config_builds_polish_timers():
    timers = build_timers(config_mod.Config())
    assert timers.cycle_s == 60 * 60
    assert timers.break_s == 5 * 60
    assert timers.notice_s == 2 * 60
    assert timers.advisory_interval_s == 20 * 60
    assert timers.advisory_break_s == 20
    assert timers.advisory_enabled


def test_italian_preset_builds_long_cycle():
    cfg = config_mod.Config()
    cfg.mandatory.preset = "italia"
    timers = build_timers(cfg)
    assert timers.cycle_s == 120 * 60
    assert timers.break_s == 15 * 60
