"""Build the timer engine from the configuration. No UI here."""

from __future__ import annotations

from .config import Config
from .presets import resolve
from .timers import BreakKind, Timers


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


def overlay_spec(kind: BreakKind, cfg: Config, break_seconds: int) -> dict:
    """Arguments for the overlay process, as a JSON-ready dict."""
    if kind is BreakKind.MANDATORY:
        title = "Pausa obbligatoria"
        message = "Alzati, muoviti e guarda lontano."
    else:
        title = "Pausa consigliata"
        message = f"Fissa un punto distante per almeno {break_seconds} secondi."
    return {
        "title": title,
        "message": message,
        "seconds": break_seconds,
        "text_color": cfg.lock.text_color,
        "background_color": cfg.lock.background_color,
        "background": cfg.lock.background,
    }
