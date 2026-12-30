"""Short exercises to rest the eyes, shown during breaks.

A tip is picked at random at each break, and never the same one twice in a row.
Each tip has a text and, optionally, a small animation file.
"""

from __future__ import annotations

import random
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Tip:
    key: str        # used to find the text in i18n: tip.<key>.title and tip.<key>.text
    animation: str  # file name in assets/tips, or "" for text only


TIPS: tuple[Tip, ...] = (
    Tip("far", ""),
    Tip("finger", "finger.gif"),
    Tip("blink", "blink.gif"),
    Tip("eight", "eight.gif"),
    Tip("sides", "sides.gif"),
    Tip("palm", "palm.gif"),
)


def choose_tip(previous: int | None, rng: random.Random | None = None) -> int:
    """Index of a tip, random, different from the previous one. Returns 0 when there is only one tip."""
    rng = rng or random
    candidates = [i for i in range(len(TIPS)) if i != previous]
    if not candidates:
        return 0
    return rng.choice(candidates)


def animation_path(tip: Tip) -> str:
    """Full path of the tip's animation, or "" if the tip has none."""
    if not tip.animation:
        return ""
    base = Path(__file__).resolve().parent / "assets" / "tips"
    return str(base / tip.animation)
