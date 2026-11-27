"""Broker-wide circuit for the outbox relay. Pure state, no I/O: the caller passes in `now`.

A broker outage is not a fault of any row, so it must not count against a row's attempts (ADR-007,
amended 29 Nov). Instead the relay opens this circuit: it stops the batch, and it sends nothing until
`open_until`. Each outage in a row doubles the wait (1, 2, 4 ... 60 s, services/backoff.py). The first
publish that succeeds closes the circuit again.
"""

from __future__ import annotations

from datetime import datetime, timedelta

from app.services.backoff import retry_delay_seconds


class OutageCircuit:
    def __init__(self) -> None:
        self._outages_in_a_row = 0
        self._open_until: datetime | None = None

    @property
    def open_until(self) -> datetime | None:
        return self._open_until

    def is_open(self, now: datetime) -> bool:
        return self._open_until is not None and now < self._open_until

    def record_outage(self, now: datetime) -> None:
        """Open (or extend) the circuit after a connection failure at `now`."""
        self._outages_in_a_row += 1
        self._open_until = now + timedelta(seconds=retry_delay_seconds(self._outages_in_a_row))

    def record_success(self) -> None:
        """A publish got through, so the broker is back. Close the circuit and reset the wait."""
        self._outages_in_a_row = 0
        self._open_until = None
