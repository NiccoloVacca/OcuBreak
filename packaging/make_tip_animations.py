"""Draws the small eye-rest animations shown during breaks.

Run once, from the project root, with Pillow installed:

    python packaging/make_tip_animations.py

The animations are original drawings made with Pillow, so they carry no
third-party licence. The GIF files are written to src/ocubreak/assets/tips/.
"""

from __future__ import annotations

import math
from pathlib import Path

from PIL import Image, ImageDraw

OUT = Path(__file__).resolve().parent.parent / "src" / "ocubreak" / "assets" / "tips"
W, H = 480, 270
FRAMES = 24
DELAY_MS = 90
BG = (14, 59, 67)        # #0E3B43
ACCENT = (94, 234, 212)  # #5EEAD4
SOFT = (27, 94, 102)     # #1B5E66
LIGHT = (240, 253, 250)  # #F0FDFA


def _canvas() -> tuple[Image.Image, ImageDraw.ImageDraw]:
    img = Image.new("RGB", (W, H), BG)
    return img, ImageDraw.Draw(img)


def _save(frames: list[Image.Image], name: str) -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    frames[0].save(
        OUT / name,
        save_all=True,
        append_images=frames[1:],
        duration=DELAY_MS,
        loop=0,
        optimize=True,
    )


def finger() -> list[Image.Image]:
    """A finger comes closer to the face and goes back out."""
    frames = []
    for i in range(FRAMES):
        img, d = _canvas()
        phase = 0.5 - 0.5 * math.cos(2 * math.pi * i / FRAMES)  # 0 -> 1 -> 0
        radius = int(26 + 84 * phase)
        d.ellipse((W / 2 - radius, H / 2 - radius, W / 2 + radius, H / 2 + radius),
                  outline=ACCENT, width=6)
        d.ellipse((W / 2 - 8, H / 2 - 8, W / 2 + 8, H / 2 + 8), fill=LIGHT)
        frames.append(img)
    return frames


def blink() -> list[Image.Image]:
    """Two eyes close and open again, slowly."""
    frames = []
    for i in range(FRAMES):
        img, d = _canvas()
        openness = 0.5 + 0.5 * math.cos(2 * math.pi * i / FRAMES)  # 1 open, 0 closed
        for cx in (W / 2 - 110, W / 2 + 110):
            d.ellipse((cx - 70, H / 2 - 50, cx + 70, H / 2 + 50), outline=ACCENT, width=5)
            if openness > 0.02:
                ry = max(4, int(44 * openness))
                d.ellipse((cx - 36, H / 2 - ry, cx + 36, H / 2 + ry), fill=LIGHT)
            lid = int(50 * (1 - openness))
            d.rectangle((cx - 72, H / 2 - 52, cx + 72, H / 2 - 52 + lid), fill=BG)
        frames.append(img)
    return frames


def eight() -> list[Image.Image]:
    """A dot follows a figure eight lying on its side."""
    frames = []
    trail = []
    for i in range(FRAMES):
        img, d = _canvas()
        t = 2 * math.pi * i / FRAMES
        x = W / 2 + 150 * math.sin(t)
        y = H / 2 + 70 * math.sin(t) * math.cos(t) * 2
        trail.append((x, y))
        for px, py in trail:
            d.ellipse((px - 3, py - 3, px + 3, py + 3), fill=SOFT)
        d.ellipse((x - 12, y - 12, x + 12, y + 12), fill=ACCENT)
        frames.append(img)
    return frames


def sides() -> list[Image.Image]:
    """The eyes move between two points at the sides, the head stays still."""
    frames = []
    left, right = W / 2 - 170, W / 2 + 170
    for i in range(FRAMES):
        img, d = _canvas()
        phase = 0.5 - 0.5 * math.cos(2 * math.pi * i / FRAMES)
        x = left + (right - left) * phase
        for tx in (left, right):
            d.ellipse((tx - 16, H / 2 - 16, tx + 16, H / 2 + 16), outline=SOFT, width=3)
        d.ellipse((x - 14, H / 2 - 14, x + 14, H / 2 + 14), fill=ACCENT)
        frames.append(img)
    return frames


def palm() -> list[Image.Image]:
    """A slow, soft pulse, like breathing while the palms rest on the eyes."""
    frames = []
    for i in range(FRAMES):
        img, d = _canvas()
        breath = 0.5 - 0.5 * math.cos(2 * math.pi * i / FRAMES)
        radius = int(60 + 40 * breath)
        for ring in range(4):
            r = radius + ring * 28
            tint = tuple(int(BG[c] + (SOFT[c] - BG[c]) * (1 - ring / 4)) for c in range(3))
            d.ellipse((W / 2 - r, H / 2 - r, W / 2 + r, H / 2 + r), outline=tint, width=10)
        frames.append(img)
    return frames


if __name__ == "__main__":
    for name, builder in {
        "finger.gif": finger,
        "blink.gif": blink,
        "eight.gif": eight,
        "sides.gif": sides,
        "palm.gif": palm,
    }.items():
        _save(builder(), name)
        print("wrote", OUT / name)
