"""Turns the values of the settings form into a validated Config. No UI here."""

from __future__ import annotations

import re

from .config import Advanced, Advisory, Config, ConfigError, Lock, Mandatory
from .presets import CUSTOM, PRESETS

# Order shown in the menu. The Polish preset is the default.
PRESET_ORDER = ["polonia_germania", "italia", "5_su_45", "10_su_90", CUSTOM]
PRESET_LABELS = {key: PRESETS[key].label for key in PRESETS} | {CUSTOM: "Custom"}
_KEY_BY_LABEL = {label: key for key, label in PRESET_LABELS.items()}

_HEX_COLOR = re.compile(r"^#[0-9A-Fa-f]{6}$")


def key_for_label(label: str) -> str:
    try:
        return _KEY_BY_LABEL[label]
    except KeyError:
        raise ConfigError(f"preset non valido: {label!r}") from None


def to_form(cfg: Config) -> dict:
    """Flatten a Config into the values shown in the form."""
    return {
        "preset": cfg.mandatory.preset,
        "cycle_minutes": str(cfg.mandatory.cycle_minutes),
        "break_minutes": str(cfg.mandatory.break_minutes),
        "notice_minutes": str(cfg.mandatory.notice_minutes),
        "advisory_enabled": cfg.advisory.enabled,
        "advisory_interval_minutes": str(cfg.advisory.interval_minutes),
        "advisory_break_seconds": str(cfg.advisory.break_seconds),
        "text_color": cfg.lock.text_color,
        "background_color": cfg.lock.background_color,
        "background": cfg.lock.background,
        "idle_threshold_minutes": str(cfg.advanced.idle_threshold_minutes),
        "show_widget_at_start": cfg.advanced.show_widget_at_start,
        "idle_detection": cfg.advanced.idle_detection,
    }


def _whole_number(form: dict, key: str, label: str) -> int:
    raw = str(form[key]).strip()
    if not raw.lstrip("-").isdigit():
        raise ConfigError(f"{label}: inserisci un numero intero")
    return int(raw)


def _color(form: dict, key: str, label: str) -> str:
    raw = str(form[key]).strip()
    if not _HEX_COLOR.match(raw):
        raise ConfigError(f"{label}: usa il formato #RRGGBB, per esempio #0E3B43")
    return raw


def from_form(form: dict) -> Config:
    """Build a Config from the form values. Raises ConfigError with a message in Italian."""
    preset = str(form["preset"])
    if preset not in PRESET_ORDER:
        raise ConfigError(f"preset non valido: {preset!r}")

    cfg = Config(
        mandatory=Mandatory(
            preset=preset,
            cycle_minutes=_whole_number(form, "cycle_minutes", "Durata ciclo"),
            break_minutes=_whole_number(form, "break_minutes", "Durata pausa"),
            notice_minutes=_whole_number(form, "notice_minutes", "Preavviso"),
        ),
        advisory=Advisory(
            enabled=bool(form["advisory_enabled"]),
            interval_minutes=_whole_number(form, "advisory_interval_minutes", "Intervallo consigliata"),
            break_seconds=_whole_number(form, "advisory_break_seconds", "Durata consigliata"),
        ),
        lock=Lock(
            text_color=_color(form, "text_color", "Colore testo"),
            background_color=_color(form, "background_color", "Colore sfondo"),
            background=str(form["background"]).strip(),
        ),
        advanced=Advanced(
            idle_threshold_minutes=_whole_number(form, "idle_threshold_minutes", "Soglia di inattività"),
            show_widget_at_start=bool(form["show_widget_at_start"]),
            idle_detection=bool(form["idle_detection"]),
        ),
    )
    cfg.validate()
    return cfg
