"""The rate gate spaces calls evenly. A fake clock makes the timing exact and the test instant."""

import pytest

from app.core.ratelimit import RateGate


class FakeClock:
    def __init__(self) -> None:
        self.now = 1000.0
        self.sleeps: list[float] = []

    def clock(self) -> float:
        return self.now

    def sleep(self, seconds: float) -> None:
        self.sleeps.append(seconds)
        self.now += seconds


def test_calls_are_spaced_by_sixty_over_max_rpm():
    fake = FakeClock()
    gate = RateGate(max_rpm=10, clock=fake.clock, sleep=fake.sleep)  # 6 seconds between calls

    for _ in range(3):
        gate.wait()

    assert fake.sleeps == [6.0, 6.0]  # the first call starts at once; each later call waits 6 s


def test_no_wait_when_the_gap_has_already_passed():
    fake = FakeClock()
    gate = RateGate(max_rpm=10, clock=fake.clock, sleep=fake.sleep)
    gate.wait()
    fake.now += 60.0  # a long pause between two calls

    gate.wait()

    assert fake.sleeps == []


def test_max_rpm_must_be_positive():
    with pytest.raises(ValueError, match="MAX_RPM"):
        RateGate(max_rpm=0)
