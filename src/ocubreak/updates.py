"""Check GitHub for a newer release. Only asks; never downloads or installs anything."""

from __future__ import annotations

import json
import re
import urllib.request
from dataclasses import dataclass

REPO = "niccolovacca/ocubreak"
API_URL = f"https://api.github.com/repos/{REPO}/releases/latest"
TIMEOUT_SECONDS = 5


@dataclass(frozen=True)
class Release:
    version: str  # e.g. "0.1.3"
    url: str      # the release page, where the user downloads it


def parse_version(text: str) -> tuple[int, ...]:
    """'v0.1.3' -> (0, 1, 3). Anything that is not a plain number is ignored."""
    numbers = re.findall(r"\d+", text.strip().lstrip("vV"))
    return tuple(int(n) for n in numbers[:3]) or (0,)


def current_version() -> str | None:
    """The installed version, or None if the package does not state one (then no check is made)."""
    try:
        from . import __version__
    except ImportError:
        return None
    return str(__version__)


def is_newer(latest: str, current: str) -> bool:
    return parse_version(latest) > parse_version(current)


def latest_release(opener=urllib.request.urlopen) -> Release | None:
    """The latest published release, or None if it cannot be read. Never raises."""
    try:
        request = urllib.request.Request(API_URL, headers={
            "Accept": "application/vnd.github+json",
            "User-Agent": "OcuBreak update check",
        })
        with opener(request, timeout=TIMEOUT_SECONDS) as response:
            data = json.loads(response.read().decode("utf-8"))
        tag = str(data.get("tag_name", "")).strip()
        url = str(data.get("html_url", "")).strip()
        if not tag or not url.startswith("https://"):
            return None
        return Release(version=tag.lstrip("vV"), url=url)
    except Exception:  # offline, rate-limited or malformed: the check is best-effort
        return None
