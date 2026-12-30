"""Animated eye-rest tips: frames read by Tk itself, so no image library is needed."""

from __future__ import annotations

import math


def tk_animation_frames(tk, master, path: str, box_width: int, box_height: int) -> list:
    """Every frame of an animated GIF, read by Tk.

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
