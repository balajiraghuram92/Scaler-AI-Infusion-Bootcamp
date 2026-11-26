"""Background worker. Every tick: close due auctions, run the scheduler, then relay the outbox.

Run from the code/ folder, with the same environment variables as the API (see README):
    python -m app.worker --interval 1

The worker builds the same container as the API, so it also needs PAYMENT_API_KEY, although it
never charges. Stop it with Ctrl+C or SIGTERM. Every step is idempotent, so a tick that stops
half-way is safe to run again.
"""

from __future__ import annotations

import argparse
import logging
import os
import signal
import threading
from dataclasses import dataclass

from app.container import Container, build_container
from app.core.config import load_settings
from app.services.closing import close_due_auctions

log = logging.getLogger(__name__)

DEFAULT_INTERVAL_SECONDS = 1.0  # DESIGN.md N4: the relay runs about once a second


@dataclass(frozen=True)
class TickResult:
    closed: int  # auctions this tick closed (database sweep)
    scheduled: int  # jobs the in-memory scheduler ran (empty in a separate worker process)
    published: int  # outbox rows relayed


def run_tick(container: Container) -> TickResult:
    """One pass. Closes come first, so the events they write are relayed in the same pass."""
    now = container.clock()
    closed = close_due_auctions(container.session_factory, container.tracer, now)
    scheduled = container.scheduler.run_due(now)
    published = container.relay.run_once(now)
    return TickResult(closed=closed, scheduled=scheduled, published=published)


def run_loop(
    container: Container,
    stop: threading.Event,
    *,
    interval_seconds: float = DEFAULT_INTERVAL_SECONDS,
    max_ticks: int | None = None,
) -> int:
    """Run ticks until `stop` is set or `max_ticks` ticks have run. Returns how many ticks ran.

    A failed tick is logged and the loop carries on. Rows it did not publish stay in the outbox
    for the next tick.
    """
    ticks = 0
    while not stop.is_set() and (max_ticks is None or ticks < max_ticks):
        try:
            run_tick(container)
        except Exception:  # noqa: BLE001 - keep the worker alive through a broker or database blip
            log.exception("worker tick failed; retrying on the next tick")
        ticks += 1
        stop.wait(interval_seconds)
    return ticks


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Run the auction-close sweep and the outbox relay.")
    parser.add_argument(
        "--interval", type=float, default=DEFAULT_INTERVAL_SECONDS,
        help="seconds between ticks (default 1.0)",
    )
    args = parser.parse_args(argv)
    if args.interval <= 0:
        parser.error("--interval must be greater than zero")

    logging.basicConfig(level=logging.INFO)
    container = build_container(load_settings(os.environ))
    stop = threading.Event()
    signal.signal(signal.SIGTERM, lambda _signum, _frame: stop.set())
    log.info("worker started, tick every %.2f s; Ctrl+C or SIGTERM to stop", args.interval)
    try:
        run_loop(container, stop, interval_seconds=args.interval)
    except KeyboardInterrupt:
        stop.set()
    log.info("worker stopped")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
