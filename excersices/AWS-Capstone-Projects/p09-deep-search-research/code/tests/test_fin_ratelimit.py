"""Rate gate: the per-minute window and the concurrency slot, with a fake clock. Nothing sleeps for real."""
import pytest

from app.fin.ratelimit import MAX_TOOL_CALLS, CallCap, RateGate, ToolCapReached
from tests.fin_fakes import ManualClock


def _gate(clock: ManualClock, max_per_minute: int) -> RateGate:
    def fake_sleep(seconds: float) -> None:
        clock.advance(seconds)  # sleeping moves the fake clock forward

    return RateGate(max_concurrent=4, max_per_minute=max_per_minute, clock=clock, sleep=fake_sleep)


def test_calls_inside_the_window_do_not_wait():
    clock = ManualClock()
    gate = _gate(clock, max_per_minute=2)
    assert gate.wait_turn() == 0.0
    assert gate.wait_turn() == 0.0


def test_the_third_call_in_a_minute_waits_for_the_window_to_clear():
    clock = ManualClock()
    gate = _gate(clock, max_per_minute=2)
    gate.wait_turn()
    clock.advance(10.0)
    gate.wait_turn()  # calls at t=0 and t=10
    waited = gate.wait_turn()  # the first call leaves the window at t=60
    assert waited == pytest.approx(50.0)
    assert clock() == pytest.approx(60.0)


def test_old_calls_leave_the_window_and_stop_counting():
    clock = ManualClock()
    gate = _gate(clock, max_per_minute=1)
    gate.wait_turn()
    clock.advance(61.0)
    assert gate.wait_turn() == 0.0


def test_slot_releases_its_permit_even_when_the_call_raises():
    clock = ManualClock()
    gate = _gate(clock, max_per_minute=100)
    for _ in range(10):  # more than max_concurrent: a leaked permit would hang here
        with pytest.raises(RuntimeError):
            with gate.slot():
                raise RuntimeError("provider outage")
    with gate.slot():
        pass


def test_bad_limits_are_rejected():
    with pytest.raises(ValueError):
        RateGate(max_concurrent=0)
    with pytest.raises(ValueError):
        RateGate(max_per_minute=0)


def test_the_call_cap_refuses_the_call_after_its_limit():
    cap = CallCap(max_calls=2)
    cap.take()
    cap.take()
    with pytest.raises(ToolCapReached):
        cap.take()
    assert cap.used == 2  # the refused call is not counted as used


def test_the_default_cap_covers_three_attempts_of_the_seven_task_plan():
    assert MAX_TOOL_CALLS >= 3 * 7
    with pytest.raises(ValueError):
        CallCap(max_calls=0)
