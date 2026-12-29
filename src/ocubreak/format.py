"""Text formatting for the widget."""

from __future__ import annotations


def format_remaining(seconds: float) -> str:
    """Format a duration as HH:MM:SS, like a phone timer. Negative values show zero."""
    total = max(0, int(seconds))
    hours, rest = divmod(total, 3600)
    minutes, secs = divmod(rest, 60)
    return f"{hours:02d}:{minutes:02d}:{secs:02d}"
