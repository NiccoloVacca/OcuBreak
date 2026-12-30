import pytest

from ocubreak.timers import (
    BreakKind,
    Event,
    ScheduleError,
    Timers,
)

MIN = 60
CYCLE = 60 * MIN       # M = 60 min (Poland/Germany preset)
BREAK = 5 * MIN
NOTICE = 2 * MIN       # P = 2 min
INTERVAL = 20 * MIN
ADV_BREAK = 20


def make(interval=INTERVAL, advisory=True):
    return Timers(
        cycle_s=CYCLE,
        break_s=BREAK,
        notice_s=NOTICE,
        advisory_interval_s=interval,
        advisory_break_s=ADV_BREAK,
        advisory_enabled=advisory,
    )


def run(timers, seconds, step=1):
    """Advance by `seconds` in small steps, collecting all events."""
    events = []
    for _ in range(int(seconds / step)):
        events.extend(timers.tick(step))
    return events


# ----- basic countdown and advisory -----------------------------------------


def test_mandatory_break_is_due_after_a_full_cycle_of_active_time():
    t = make(advisory=False)
    events = run(t, CYCLE - 1)
    assert Event.MANDATORY_DUE not in events
    events = run(t, 1)
    assert events == [Event.MANDATORY_DUE]


def test_advisory_fires_when_far_from_the_mandatory_break():
    t = make()
    events = run(t, INTERVAL)
    assert events == [Event.ADVISORY_DUE]


def test_idle_time_does_not_advance_the_timers():
    t = make()
    run(t, 10 * MIN)
    before = (t.t_mandatory, t.t_advisory, t.continuous_s)
    t.tick(0)  # no active time
    assert (t.t_mandatory, t.t_advisory, t.continuous_s) == before


def test_advisory_disabled_never_fires():
    t = make(advisory=False)
    assert Event.ADVISORY_DUE not in run(t, INTERVAL + MIN)


# ----- conflict between advisory and mandatory ------------------------------


def test_heads_up_fires_once_when_mandatory_timer_reaches_notice_point():
    t = make()
    events = run(t, CYCLE - NOTICE)
    assert events.count(Event.NOTICE_DUE) == 1
    assert Event.NOTICE_DUE not in run(t, NOTICE)  # no repeat within the same cycle


def test_advisory_is_not_shown_within_the_notice_window():
    # Advisory due with 60 s left before the mandatory break: the heads-up covers it.
    t = make(interval=CYCLE - 60)
    events = run(t, CYCLE - 60)
    assert Event.ADVISORY_DUE not in events


def test_advisory_is_silent_when_mandatory_is_within_20_seconds():
    # Advisory due with 10 s left: no advisory notice; the heads-up already came at P.
    t = make(interval=CYCLE - 10)
    events = run(t, CYCLE - 10)
    assert events == [Event.NOTICE_DUE]
    assert Event.MANDATORY_DUE in run(t, 10)


def test_heads_up_is_silent_when_the_break_is_less_than_20_seconds_away():
    # Timers jump straight inside the 20 s window: no heads-up, the break starts.
    t = make()
    t.t_mandatory = 10.0
    t.t_advisory = 0.0
    events = run(t, 1)
    assert Event.NOTICE_DUE not in events


def test_mandatory_break_resets_both_timers():
    t = make()
    run(t, 30 * MIN)
    t.start_break(BreakKind.MANDATORY)
    t.end_break()
    assert t.t_mandatory == CYCLE
    assert t.t_advisory == INTERVAL
    assert t.continuous_s == 0


def test_advisory_break_resets_only_the_advisory_timer():
    t = make()
    run(t, 30 * MIN)
    mandatory_before = t.t_mandatory
    t.start_break(BreakKind.ADVISORY)
    t.end_break()
    assert t.t_advisory == INTERVAL
    assert t.t_mandatory == mandatory_before


def test_timers_are_frozen_during_a_break():
    t = make()
    run(t, 10 * MIN)
    t.start_break(BreakKind.MANDATORY)
    before = (t.t_mandatory, t.t_advisory, t.continuous_s)
    assert run(t, 5 * MIN) == []
    assert (t.t_mandatory, t.t_advisory, t.continuous_s) == before


def test_interrupted_break_counts_as_completed():
    t = make()
    run(t, 30 * MIN)
    t.start_break(BreakKind.MANDATORY)
    t.end_break()  # emergency exit after a second
    assert t.continuous_s == 0
    assert t.t_mandatory == CYCLE


def test_cannot_start_two_breaks():
    t = make()
    t.start_break(BreakKind.ADVISORY)
    with pytest.raises(ScheduleError):
        t.start_break(BreakKind.MANDATORY)


# ----- postponing -----------------------------------------------------------


def test_max_snooze_is_half_a_cycle_at_the_start():
    t = make()
    assert t.max_snooze_s() == CYCLE / 2


def test_remind_later_moves_the_mandatory_break_and_reminds_after_x():
    t = make()
    run(t, CYCLE - NOTICE)  # reach the notice point
    t.remind_later(10 * MIN)
    assert t.t_mandatory == NOTICE + 10 * MIN
    assert Event.NOTICE_DUE not in run(t, 10 * MIN - 1)
    assert Event.NOTICE_DUE in run(t, 1)


def test_remind_later_rejects_values_above_the_limit():
    t = make()
    with pytest.raises(ScheduleError):
        t.remind_later(CYCLE / 2 + MIN)


def test_remind_later_rejects_values_below_one_minute():
    t = make()
    with pytest.raises(ScheduleError):
        t.remind_later(30)


def test_remind_later_is_limited_by_the_remaining_margin():
    t = make()
    t.remind_later(CYCLE / 2)              # uses half of the 1.5 * M cap
    run(t, 0)                              # no time passes
    # margin is now cap - continuous - t_mandatory = 90 - 0 - 90 = 0
    assert t.margin_s() == 0
    with pytest.raises(ScheduleError):
        t.remind_later(MIN)


def test_skip_resets_both_timers():
    t = make()
    run(t, 10 * MIN)
    t.skip_next()
    assert t.t_mandatory == CYCLE
    assert t.t_advisory == INTERVAL


def test_skip_is_not_allowed_after_half_a_cycle_of_continuous_work():
    t = make()
    run(t, CYCLE / 2 + MIN)
    assert not t.can_skip()
    with pytest.raises(ScheduleError):
        t.skip_next()


# ----- worst case: the cap is never exceeded --------------------------------


def test_worst_case_never_exceeds_the_continuous_work_cap():
    t = make(advisory=False)
    t.remind_later(CYCLE / 2)              # maximal postpone
    events = []
    while Event.MANDATORY_DUE not in events:
        events.extend(t.tick(1))
    assert t.continuous_s == pytest.approx(t.cap_s)
