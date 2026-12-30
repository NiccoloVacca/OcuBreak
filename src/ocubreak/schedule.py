"""Build the timer engine from the configuration. No UI here."""

from __future__ import annotations

from .config import Config
from .presets import resolve
from .tips import Tip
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


def overlay_spec(kind: BreakKind, cfg: Config, break_seconds: int, tip: Tip | None = None) -> dict:
    """Arguments for the overlay process, as a JSON-ready dict."""
    from .i18n import t_in
    from .tips import animation_path

    lang = cfg.interface.language
    if kind is BreakKind.MANDATORY:
        title = t_in(lang, "overlay.mandatory_title")
        message = t_in(lang, "overlay.mandatory_message")
    else:
        title = t_in(lang, "overlay.advisory_title")
        custom = cfg.advisory.message.strip()
        message = custom or t_in(lang, "overlay.advisory_message", seconds=break_seconds)
    spec = {
        "title": title,
        "message": message,
        "seconds": break_seconds,
        "text_color": cfg.lock.text_color,
        "background_color": cfg.lock.background_color,
        "background": cfg.lock.background,
        "language": lang,
        "tip_title": "",
        "tip_text": "",
        "tip_animation": "",
    }
    if tip is not None:
        spec["tip_title"] = t_in(lang, f"tip.{tip.key}.title")
        spec["tip_text"] = t_in(lang, f"tip.{tip.key}.text")
        spec["tip_animation"] = animation_path(tip)
    return spec
