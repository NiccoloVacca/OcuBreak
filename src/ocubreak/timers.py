"""Pure timer logic for OcuBreak.

No UI and no real clock: the caller advances time with tick(), passing the
seconds of *active* use since the last call. All durations are in seconds.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum, auto

# Advisory break within this many seconds of the mandatory one is suppressed.
ADVISORY_SUPPRESS_SECONDS = 20
# Continuous work may not exceed this multiple of the cycle length.
CONTINUOUS_CAP_FACTOR = 1.5
# Shortest allowed postponement, in seconds.
MIN_SNOOZE_SECONDS = 60


class BreakKind(Enum):
    MANDATORY = auto()
    ADVISORY = auto()


class Event(Enum):
    ADVISORY_DUE = auto()    # show the advisory notification
    NOTICE_DUE = auto()      # show the heads-up notice for the mandatory break
    MANDATORY_DUE = auto()   # the mandatory break must start now


class ScheduleError(Exception):
    """Raised when an action is not allowed in the current state."""


@dataclass
class Timers:
    cycle_s: int
    break_s: int
    notice_s: int
    advisory_interval_s: int
    advisory_break_s: int = 20
    advisory_enabled: bool = True

    def __post_init__(self) -> None:
        if not 0 < self.break_s < self.cycle_s:
            raise ValueError("need 0 < break < cycle")
        if self.notice_s <= 0 or self.advisory_interval_s <= 0:
            raise ValueError("notice and advisory interval must be positive")
        self.t_mandatory: float = float(self.cycle_s)
        self.t_advisory: float = float(self.advisory_interval_s)
        self.continuous_s: float = 0.0
        self._notice_sent = False  # the heads-up for this mandatory break is out
        self.current_break: BreakKind | None = None
        self._mandatory_pending = False

    # ----- derived state -------------------------------------------------

    @property
    def cap_s(self) -> float:
        return CONTINUOUS_CAP_FACTOR * self.cycle_s

    @property
    def on_break(self) -> bool:
        return self.current_break is not None

    def margin_s(self) -> float:
        """How far the next mandatory break can still be moved."""
        return max(0.0, self.cap_s - self.continuous_s - self.t_mandatory)

    def max_snooze_s(self) -> float:
        return min(self.cycle_s / 2, self.margin_s())

    def can_skip(self) -> bool:
        return (
            not self.on_break
            and not self._mandatory_pending
            and self.continuous_s + self.cycle_s <= self.cap_s
        )

    # ----- time ----------------------------------------------------------

    def tick(self, seconds: float) -> list[Event]:
        """Advance the timers by `seconds` of active use and return events."""
        if seconds < 0:
            raise ValueError("seconds must be >= 0")
        if self.on_break or seconds == 0:
            return []

        self.continuous_s += seconds
        self.t_mandatory -= seconds
        self.t_advisory -= seconds
        events: list[Event] = []

        if self.t_mandatory <= 0:
            self.t_mandatory = 0.0
            if not self._mandatory_pending:
                self._mandatory_pending = True
                events.append(Event.MANDATORY_DUE)
            return events

        # Heads-up: once, when the mandatory timer reaches P. It is re-armed by a postponement.
        if not self._notice_sent and self.t_mandatory <= self.notice_s:
            self._notice_sent = True
            if self.t_mandatory > ADVISORY_SUPPRESS_SECONDS:
                events.append(Event.NOTICE_DUE)

        if self.advisory_enabled and self.t_advisory <= 0:
            distance = self.t_mandatory  # d in the spec
            self.t_advisory = float(self.advisory_interval_s)
            # Within P the heads-up replaces the advisory notice; within 20 s nothing is shown.
            if distance > self.notice_s:
                events.append(Event.ADVISORY_DUE)
        return events

    # ----- breaks --------------------------------------------------------

    def start_break(self, kind: BreakKind) -> None:
        if self.on_break:
            raise ScheduleError("a break is already running")
        self.current_break = kind

    def end_break(self) -> None:
        """End the current break, normal or interrupted, and reset timers."""
        if self.current_break is None:
            raise ScheduleError("no break is running")
        kind = self.current_break
        self.current_break = None
        if kind is BreakKind.MANDATORY:
            self._reset_after_mandatory()
        else:
            self.t_advisory = float(self.advisory_interval_s)

    def _reset_after_mandatory(self) -> None:
        self.continuous_s = 0.0
        self.t_mandatory = float(self.cycle_s)
        self.t_advisory = float(self.advisory_interval_s)
        self._notice_sent = False
        self._mandatory_pending = False

    # ----- user choices on the notifications -----------------------------

    def dismiss_prompt(self) -> None:
        """'Wait' on the notice, or 'Ignore' on the advisory notification."""
        self.t_advisory = float(self.advisory_interval_s)

    def remind_later(self, seconds: float) -> None:
        """Postpone the mandatory break and show the notice again after `seconds`."""
        if self.on_break:
            raise ScheduleError("cannot postpone during a break")
        if self._mandatory_pending:
            raise ScheduleError("the mandatory break is already due")
        if not MIN_SNOOZE_SECONDS <= seconds <= self.max_snooze_s():
            raise ScheduleError(
                f"postpone must be between {MIN_SNOOZE_SECONDS} s and "
                f"{self.max_snooze_s():.0f} s"
            )
        self.t_mandatory += seconds
        self._notice_sent = False  # the heads-up returns when the timer reaches P again

    def skip_next(self) -> None:
        """Skip the next mandatory break: both timers restart from a full cycle."""
        if not self.can_skip():
            raise ScheduleError("skipping would exceed the continuous-work cap")
        self.t_mandatory = float(self.cycle_s)
        self.t_advisory = float(self.advisory_interval_s)
        self._notice_sent = False
