"""Turns the values of the settings form into a validated Config. No UI here."""

from __future__ import annotations

import re

from .config import MAX_MESSAGE_LENGTH, Advanced, Advisory, Config, ConfigError, Interface, Lock, Mandatory, Sounds
from .i18n import LANGUAGES, t
from .presets import CUSTOM, PRESETS

# Order shown in the preset menu. The first entry is the default.
PRESET_ORDER = ["polonia_germania", "italia", "5_su_45", "10_su_90", CUSTOM]

_HEX_COLOR = re.compile(r"^#[0-9A-Fa-f]{6}$")


def preset_label(key: str) -> str:
    """The name of a preset in the current language. Preset names with numbers stay the same."""
    if key == CUSTOM:
        return t("preset.custom")
    return PRESETS[key].label


def key_for_label(label: str) -> str:
    for key in PRESET_ORDER:
        if preset_label(key) == label:
            return key
    raise ConfigError(t("msg.invalid_preset", value=label))


def language_for_name(name: str) -> str:
    for code, display in LANGUAGES.items():
        if display == name:
            return code
    raise ConfigError(t("msg.invalid_language", value=name))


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
        "advisory_message": cfg.advisory.message,
        "text_color": cfg.lock.text_color,
        "background_color": cfg.lock.background_color,
        "idle_threshold_minutes": str(cfg.advanced.idle_threshold_minutes),
        "show_widget_at_start": cfg.advanced.show_widget_at_start,
        "idle_detection": cfg.advanced.idle_detection,
        "language": cfg.interface.language,
        "sounds_enabled": cfg.sounds.enabled,
        "check_updates": cfg.advanced.check_updates,
    }


def _whole_number(form: dict, key: str, label_key: str) -> int:
    raw = str(form[key]).strip()
    if not raw.lstrip("-").isdigit():
        raise ConfigError(t("msg.whole_number", label=t(label_key)))
    return int(raw)


def _color(form: dict, key: str, label_key: str) -> str:
    raw = str(form[key]).strip()
    if not _HEX_COLOR.match(raw):
        raise ConfigError(t("msg.color", label=t(label_key)))
    return raw


def from_form(form: dict) -> Config:
    """Build a Config from the form values. Raises ConfigError with a message in the current language."""
    preset = str(form["preset"])
    if preset not in PRESET_ORDER:
        raise ConfigError(t("msg.invalid_preset", value=preset))

    message = str(form["advisory_message"]).strip()
    if len(message) > MAX_MESSAGE_LENGTH:
        raise ConfigError(t("msg.message_too_long", max=MAX_MESSAGE_LENGTH))

    cfg = Config(
        mandatory=Mandatory(
            preset=preset,
            cycle_minutes=_whole_number(form, "cycle_minutes", "label.cycle"),
            break_minutes=_whole_number(form, "break_minutes", "label.break"),
            notice_minutes=_whole_number(form, "notice_minutes", "label.notice"),
        ),
        advisory=Advisory(
            enabled=bool(form["advisory_enabled"]),
            interval_minutes=_whole_number(form, "advisory_interval_minutes", "label.advisory_interval"),
            break_seconds=_whole_number(form, "advisory_break_seconds", "label.advisory_break"),
            message=message,
        ),
        lock=Lock(
            text_color=_color(form, "text_color", "label.text_color"),
            background_color=_color(form, "background_color", "label.background_color"),
        ),
        advanced=Advanced(
            idle_threshold_minutes=_whole_number(form, "idle_threshold_minutes", "label.idle"),
            show_widget_at_start=bool(form["show_widget_at_start"]),
            idle_detection=bool(form["idle_detection"]),
            check_updates=bool(form["check_updates"]),
        ),
        interface=Interface(language=str(form["language"])),
        sounds=Sounds(enabled=bool(form["sounds_enabled"])),
    )
    cfg.validate()
    return cfg
