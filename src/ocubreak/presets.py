"""Presets for mandatory breaks: how long to work and how long to rest."""

from __future__ import annotations

from dataclasses import dataclass

CUSTOM = "custom"


@dataclass(frozen=True)
class Preset:
    key: str
    label: str
    cycle_minutes: int
    break_minutes: int


PRESETS: dict[str, Preset] = {
    p.key: p
    for p in (
        Preset("polonia_germania", "5 min every 60", 60, 5),
        Preset("italia", "15 min every 120", 120, 15),
        Preset("5_su_45", "5 min every 45", 45, 5),
        Preset("10_su_90", "10 min every 90", 90, 10),
    )
}


def resolve(key: str, custom_cycle: int, custom_break: int) -> tuple[int, int]:
    """Return (cycle_minutes, break_minutes) for a preset key or for CUSTOM."""
    if key == CUSTOM:
        return custom_cycle, custom_break
    try:
        preset = PRESETS[key]
    except KeyError:
        raise ValueError(f"unknown preset: {key!r}") from None
    return preset.cycle_minutes, preset.break_minutes
