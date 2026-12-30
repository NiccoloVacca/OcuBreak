"""Image helpers for the break screen: scaling to fill the screen, and animations.

Pillow is optional. Without it, backgrounds are shown at their own size and
the eye-rest animations are not shown: the rest of the break works the same.
"""

from __future__ import annotations

import importlib.util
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


def animation_frames(path: str, width: int, height: int) -> list:
    """Every frame of an animated GIF, fitted to width x height. Empty if Pillow is missing or the file is unreadable."""
    try:
        from PIL import Image, ImageSequence
    except ImportError:
        return []
    try:
        with Image.open(path) as source:
            return [fit(frame.convert("RGB"), width, height) for frame in ImageSequence.Iterator(source)]
    except (OSError, ValueError):
        return []


def is_image_file(path: str) -> bool:
    return Path(path).suffix.lower() in {".png", ".jpg", ".jpeg", ".gif"}
