"""Build the timer engine from the configuration. No UI here."""

from __future__ import annotations

from .config import Config
from .presets import resolve
from .timers import Timers


def build_timers(cfg: Config) -> Timers:
    cycle_min, break_min = resolve(
        cfg.mandatory.preset,
        cfg.mandatory.cycle_minutes,
        cfg.mandatory.break_minutes,
    )
    return Timers(
        cycle_s=cycle_min * 60,
        break_s=break_min * 60,
        notice_s=cfg.mandatory.notice_minutes * 60,
        advisory_interval_s=cfg.advisory.interval_minutes * 60,
        advisory_break_s=cfg.advisory.break_seconds,
        advisory_enabled=cfg.advisory.enabled,
    )
