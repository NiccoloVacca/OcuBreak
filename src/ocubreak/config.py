"""Load and save the OcuBreak configuration (TOML)."""

from __future__ import annotations

import json
import os
import sys
import tomllib
from dataclasses import dataclass, field, fields
from pathlib import Path
from typing import Any

from .presets import CUSTOM, PRESETS


def default_config_path() -> Path:
    if sys.platform == "win32":
        from .platforms.windows import config_dir

        return config_dir() / "config.toml"
    base = os.environ.get("XDG_CONFIG_HOME") or str(Path.home() / ".config")
    return Path(base) / "ocubreak" / "config.toml"


MAX_MESSAGE_LENGTH = 140


class ConfigError(ValueError):
    """Raised when the configuration contains an invalid value."""


@dataclass
class Mandatory:
    preset: str = "polonia_germania"
    cycle_minutes: int = 60
    break_minutes: int = 5
    notice_minutes: int = 2


@dataclass
class Advisory:
    enabled: bool = True
    interval_minutes: int = 20
    break_seconds: int = 20
    message: str = ""  # empty: the standard message


@dataclass
class Lock:
    text_color: str = "#FFFFFF"
    background_color: str = "#000000"


@dataclass
class Advanced:
    idle_detection: bool = True  # off: the timers never pause for inactivity
    idle_threshold_minutes: int = 5
    show_widget_at_start: bool = True
    check_updates: bool = True  # ask GitHub for a newer release at start; nothing is downloaded


@dataclass
class Sounds:
    enabled: bool = True  # notice bubble, 5-second countdown, break start sounds


@dataclass
class Interface:
    language: str = "en"  # "en" or "it"
    tutorial_done: bool = False  # the first-run guide has been closed once


@dataclass
class Config:
    mandatory: Mandatory = field(default_factory=Mandatory)
    advisory: Advisory = field(default_factory=Advisory)
    lock: Lock = field(default_factory=Lock)
    advanced: Advanced = field(default_factory=Advanced)
    interface: Interface = field(default_factory=Interface)
    sounds: Sounds = field(default_factory=Sounds)

    def validate(self) -> None:
        if self.interface.language not in ("en", "it"):
            raise ConfigError(f"interface.language must be \"en\" or \"it\", not {self.interface.language!r}")
        m = self.mandatory
        if m.preset != CUSTOM and m.preset not in PRESETS:
            raise ConfigError(f"unknown preset: {m.preset!r}")
        if m.preset == CUSTOM:
            if not 1 <= m.break_minutes < m.cycle_minutes <= 1440:
                raise ConfigError("custom: need 1 <= break < cycle <= 1440 minutes")
        if not 1 <= m.notice_minutes <= 10:
            raise ConfigError("notice_minutes must be between 1 and 10")

        a = self.advisory
        if not 1 <= a.interval_minutes <= 240:
            raise ConfigError("advisory.interval_minutes must be between 1 and 240")
        if not 5 <= a.break_seconds <= 120:
            raise ConfigError("advisory.break_seconds must be between 5 and 120")
        if len(a.message) > MAX_MESSAGE_LENGTH:
            raise ConfigError(f"advisory.message must be at most {MAX_MESSAGE_LENGTH} characters")

        if not 1 <= self.advanced.idle_threshold_minutes <= 60:
            raise ConfigError("advanced.idle_threshold_minutes must be between 1 and 60")


def _merge(section_cls: type, raw: dict[str, Any]) -> Any:
    known = {f.name: f for f in fields(section_cls)}
    values = {}
    for key, value in raw.items():
        if key not in known:
            continue  # unknown keys are ignored, so older or newer files still load
        expected = known[key].type
        if expected in (bool, "bool") and not isinstance(value, bool):
            raise ConfigError(f"{key} must be true or false")
        if expected in (int, "int") and (isinstance(value, bool) or not isinstance(value, int)):
            raise ConfigError(f"{key} must be an integer")
        if expected in (str, "str") and not isinstance(value, str):
            raise ConfigError(f"{key} must be a string")
        values[key] = value
    return section_cls(**values)


def load(path: Path | None = None) -> Config:
    """Read the configuration. A missing file yields the defaults."""
    path = path or default_config_path()
    if not path.exists():
        return Config()
    with path.open("rb") as fh:
        raw = tomllib.load(fh)
    config = Config(
        mandatory=_merge(Mandatory, raw.get("mandatory", {})),
        advisory=_merge(Advisory, raw.get("advisory", {})),
        lock=_merge(Lock, raw.get("lock", {})),
        advanced=_merge(Advanced, raw.get("advanced", {})),
        interface=_merge(Interface, raw.get("interface", {})),
        sounds=_merge(Sounds, raw.get("sounds", {})),
    )
    config.validate()
    return config


def _dump_value(value: Any) -> str:
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, (int, float)):
        return repr(value)
    if isinstance(value, str):
        # JSON string escaping is valid TOML basic-string syntax.
        return json.dumps(value, ensure_ascii=False)
    raise TypeError(f"unsupported value: {value!r}")


def dumps(config: Config) -> str:
    config.validate()
    lines: list[str] = []
    for section_name in ("interface", "mandatory", "advisory", "lock", "advanced", "sounds"):
        section = getattr(config, section_name)
        lines.append(f"[{section_name}]")
        for f in fields(section):
            lines.append(f"{f.name} = {_dump_value(getattr(section, f.name))}")
        lines.append("")
    return "\n".join(lines)


def save(config: Config, path: Path | None = None) -> Path:
    path = path or default_config_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(dumps(config), encoding="utf-8")
    return path
