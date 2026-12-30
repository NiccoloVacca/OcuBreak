"""Play OcuBreak's sounds. Windows uses winsound; Linux uses a system player if one is installed.

Playback never raises: if no player is available, the sound is skipped silently.
"""

from __future__ import annotations

import shutil
import subprocess
import sys
from pathlib import Path

NAMES = ("bubble", "countdown", "wave", "breath", "tick", "resume")
# notice, 5-second countdown, mandatory start, advisory start, tick in the last 5 seconds, resume after a break
LINUX_PLAYERS = ("paplay", "pw-play", "aplay")


def sound_path(name: str) -> Path:
    if name not in NAMES:
        raise ValueError(f"unknown sound: {name!r}")
    return Path(__file__).resolve().parent / "assets" / "sounds" / f"{name}.wav"


def linux_player() -> str | None:
    for player in LINUX_PLAYERS:
        if shutil.which(player):
            return player
    return None


def play(name: str, enabled: bool = True) -> None:
    """Play one sound in the background. Does nothing when disabled or unavailable."""
    if not enabled:
        return
    path = sound_path(name)
    if not path.exists():
        return
    try:
        if sys.platform == "win32":
            import winsound  # standard library, Windows only

            winsound.PlaySound(str(path), winsound.SND_FILENAME | winsound.SND_ASYNC)
        else:
            player = linux_player()
            if player:
                subprocess.Popen([player, str(path)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except (OSError, RuntimeError):
        pass  # a missing or busy audio device must never stop a break
