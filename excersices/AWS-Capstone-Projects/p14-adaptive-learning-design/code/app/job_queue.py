"""In-process FIFO of batch ids. It stands in for SQS in the reference build (see docs/adr/ADR-004).

Messages carry only the batch id. The batch rows hold the work, so a duplicate message is harmless:
claim_batch refuses a batch that is not queued.
"""

import threading
from collections import deque


class JobQueue:
    def __init__(self) -> None:
        self._items: deque[int] = deque()
        self._lock = threading.Lock()

    def put(self, batch_id: int) -> None:
        with self._lock:
            self._items.append(batch_id)

    def get(self) -> int | None:
        with self._lock:
            return self._items.popleft() if self._items else None

    def depth(self) -> int:
        with self._lock:
            return len(self._items)
