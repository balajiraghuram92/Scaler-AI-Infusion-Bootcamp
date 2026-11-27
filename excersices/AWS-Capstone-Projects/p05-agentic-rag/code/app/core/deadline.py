"""Wall-clock budget for one question (RUN_DEADLINE_S). A run that is out of time stops at its next model call.

The graph checks the deadline in ask(), before each attempt and before any 429 retry pause. The clock is a
parameter, so tests move time with a fake clock and never sleep.
"""

import time
from collections.abc import Callable


class RunDeadlineExceeded(TimeoutError):
    """The question used up its time budget. The runner turns this into a timeout reply, not a crash."""


class RunDeadline:
    def __init__(self, seconds: float, clock: Callable[[], float] = time.monotonic) -> None:
        if seconds <= 0:
            raise ValueError("RUN_DEADLINE_S must be greater than 0")
        self.seconds = seconds
        self._clock = clock
        self._end = clock() + seconds

    def remaining(self) -> float:
        return self._end - self._clock()

    def check(self) -> None:
        if self.remaining() <= 0:
            raise RunDeadlineExceeded(f"run deadline of {self.seconds:g}s reached")
