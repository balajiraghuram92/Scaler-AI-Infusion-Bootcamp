"""Rate gate: at most `max_concurrent` calls in flight, and at most `max_per_minute` calls in any 60-second window.
Plain Python with an injected clock and sleep, so tests wait by moving a fake clock (ADR-005)."""
import threading
import time
from collections import deque
from collections.abc import Callable, Iterator
from contextlib import contextmanager

WINDOW_S = 60.0


class RateGate:
    def __init__(
        self,
        max_concurrent: int = 4,
        max_per_minute: int = 60,
        clock: Callable[[], float] = time.monotonic,
        sleep: Callable[[float], None] = time.sleep,
    ) -> None:
        if max_concurrent < 1 or max_per_minute < 1:
            raise ValueError("max_concurrent and max_per_minute must be at least 1")
        self._max_per_minute = max_per_minute
        self._clock = clock
        self._sleep = sleep
        self._slots = threading.BoundedSemaphore(max_concurrent)
        self._lock = threading.Lock()
        self._stamps: deque = deque()  # start times of the calls in the last 60 s

    def wait_turn(self) -> float:
        """Block until one more call fits in the window. Returns the seconds it waited."""
        waited = 0.0
        while True:
            with self._lock:
                now = self._clock()
                while self._stamps and now - self._stamps[0] >= WINDOW_S:
                    self._stamps.popleft()
                if len(self._stamps) < self._max_per_minute:
                    self._stamps.append(now)
                    return waited
                pause = WINDOW_S - (now - self._stamps[0])
            self._sleep(pause)
            waited += pause

    @contextmanager
    def slot(self) -> Iterator[None]:
        """One call: take a concurrency slot, wait for the per-minute window, run the call, release the slot."""
        self._slots.acquire()
        try:
            self.wait_turn()
            yield
        finally:
            self._slots.release()


MAX_TOOL_CALLS = 24  # three attempts of the site's seven-task plan make 3 x 7 = 21 tool calls, plus three spare


class ToolCapReached(RuntimeError):
    """The run has used all its tool calls. The task fails before a request is sent."""


class CallCap:
    """Counts the tool calls of one run, across re-plans. Thread-safe. The check runs before the call, so a refused call sends nothing."""

    def __init__(self, max_calls: int = MAX_TOOL_CALLS) -> None:
        if max_calls < 1:
            raise ValueError("max_calls must be at least 1")
        self._max = max_calls
        self._used = 0
        self._lock = threading.Lock()

    def take(self) -> None:
        with self._lock:
            if self._used >= self._max:
                raise ToolCapReached(f"tool-call cap of {self._max} reached")
            self._used += 1

    @property
    def used(self) -> int:
        with self._lock:
            return self._used
