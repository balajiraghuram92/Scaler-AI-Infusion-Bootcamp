"""Re-drive: move dead-lettered outbox rows back into the outbox (docs/adr/ADR-007, amended 29 Nov).

An operator calls this once the cause is fixed (a broker setting, a bad message). Each parked row starts
again: attempts go back to 0, next_attempt_at is cleared so the next relay run takes it, and its
outbox_dead_letters row is removed. last_error stays on the outbox row as history until the next failure.
Pass event_ids to re-drive only some rows; leave it None to re-drive every parked row.
"""

from __future__ import annotations

from collections.abc import Iterable

from sqlalchemy import select
from sqlalchemy.orm import Session, sessionmaker

from app.db.models import DeadLetter, OutboxEvent


def redrive_dead_letters(
    session_factory: sessionmaker[Session], event_ids: Iterable[int] | None = None
) -> int:
    """Return how many parked rows were moved back. One transaction: all of them, or none."""
    with session_factory() as session, session.begin():
        query = select(DeadLetter).order_by(DeadLetter.outbox_event_id)
        if event_ids is not None:
            query = query.where(DeadLetter.outbox_event_id.in_(list(event_ids)))
        parked = session.scalars(query).all()
        for letter in parked:
            row = session.get(OutboxEvent, letter.outbox_event_id)
            if row is not None and row.published_at is None:
                row.dead_lettered_at = None
                row.attempts = 0
                row.next_attempt_at = None
            session.delete(letter)
        return len(parked)
