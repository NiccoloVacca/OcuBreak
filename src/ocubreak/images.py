"""Image helpers for the break screen: scaling to fill the screen, and animations.

Pillow is optional. Without it, backgrounds are shown at their own size and
the eye-rest animations are not shown: the rest of the break works the same.
"""

from __future__ import annotations

import importlib.util
import math
from pathlib import Path


def pillow_available() -> bool:
    return importlib.util.find_spec("PIL") is not None


def _resample():
    from PIL import Image

    return getattr(Image, "Resampling", Image).LANCZOS


def cover(image, width: int, height: int):
    """Scale an image so it fills width x height, keeping its proportions, and crop the overflow.

    Nothing is stretched: a 16:9 picture on a 4:3 screen loses the sides, not the shape.
    """
    scale = max(width / image.width, height / image.height)
    new_size = (max(width, round(image.width * scale)), max(height, round(image.height * scale)))
    scaled = image.resize(new_size, _resample())
    left = (scaled.width - width) // 2
    top = (scaled.height - height) // 2
    return scaled.crop((left, top, left + width, top + height))


def fit(image, width: int, height: int):
    """Scale an image to fit inside width x height, keeping its proportions."""
    scale = min(width / image.width, height / image.height)
    return image.resize((max(1, round(image.width * scale)), max(1, round(image.height * scale))), _resample())


def background_image(path: str, width: int, height: int):
    """The background picture filling the screen, or None if Pillow is missing or the file cannot be read."""
    try:
        from PIL import Image
    except ImportError:
        return None
    try:
        with Image.open(path) as source:
            return cover(source.convert("RGB"), width, height)
    except OSError:
        return None


def tk_animation_frames(tk, master, path: str, box_width: int, box_height: int) -> list:
    """Every frame of an animated GIF, read by Tk itself, so Pillow is not needed.

    Frames are reduced by a whole factor when they are larger than the box, to keep the scaling sharp.
    Returns an empty list if the file cannot be read.
    """
    frames = []
    index = 0
    while True:
        try:
            frames.append(tk.PhotoImage(master=master, file=path, format=f"gif -index {index}"))
        except tk.TclError:
            break  # past the last frame
        index += 1
    if not frames:
        return []
    factor = max(1, math.ceil(max(frames[0].width() / box_width, frames[0].height() / box_height)))
    if factor > 1:
        frames = [frame.subsample(factor) for frame in frames]
    return frames


def is_image_file(path: str) -> bool:
    return Path(path).suffix.lower() in {".png", ".jpg", ".jpeg", ".gif"}
