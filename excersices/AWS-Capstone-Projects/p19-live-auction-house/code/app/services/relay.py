"""Outbox relay. Publishes unpublished rows in id order, then marks each one published.

Delivery is at-least-once. A crash after publish and before the mark publishes the row again.
Consumers dedupe by event_id (the outbox primary key). See docs/adr/ADR-001-transactional-outbox.md.

Two rules added in the 27 Nov pass:
- Pub/sub gets a doorbell (ids and type, no payload). A page re-reads the state over HTTP (ADR-006).
- A row that fails to publish max_attempts times is dead-lettered and never retried (ADR-007).
"""

from __future__ import annotations

import json
from datetime import datetime
from typing import Any

from sqlalchemy import select, update
from sqlalchemy.orm import Session, sessionmaker

from app.adapters.broker import Broker
from app.adapters.pubsub import PubSub
from app.db.models import DeadLetter, OutboxEvent
from app.observability.tracing import Tracer

DEFAULT_MAX_ATTEMPTS = 5


class OutboxRelay:
    def __init__(
        self,
        session_factory: sessionmaker[Session],
        broker: Broker,
        pubsub: PubSub,
        tracer: Tracer,
        *,
        batch_size: int = 50,
        max_attempts: int = DEFAULT_MAX_ATTEMPTS,
    ) -> None:
        self._session_factory = session_factory
        self._broker = broker
        self._pubsub = pubsub
        self._tracer = tracer
        self._batch_size = batch_size
        self._max_attempts = max_attempts

    def run_once(self, now: datetime) -> int:
        """Publish one batch. Rows are marked published only after the broker confirms the batch.

        Order: publish each row, wait for confirms, then mark. A failure before the mark leaves the
        rows pending, so the next run sends them again. A failed publish also counts one attempt
        against that row, and the row is dead-lettered when it reaches max_attempts.
        """
        with self._tracer.span("outbox.relay", batch_size=self._batch_size):
            batch = self._load_batch()
            for envelope in batch:
                try:
                    self._publish(envelope)
                except Exception as exc:
                    self._record_failure(envelope["event_id"], exc, now)
                    raise
            if batch:
                self._broker.wait_for_confirms()
            for envelope in batch:
                self._mark_published(envelope["event_id"], now)
            return len(batch)

    def _publish(self, envelope: dict[str, Any]) -> None:
        headers = {"traceparent": envelope["traceparent"]} if envelope["traceparent"] else {}
        self._broker.publish(
            routing_key=envelope["event_type"],
            message_id=str(envelope["event_id"]),
            body=envelope,
            headers=headers,
        )
        channel = f"{envelope['aggregate_type']}.{envelope['aggregate_id']}"
        self._pubsub.publish(channel=channel, body=_doorbell(envelope))

    def _load_batch(self) -> list[dict[str, Any]]:
        with self._session_factory() as session:
            rows = session.scalars(
                select(OutboxEvent)
                .where(OutboxEvent.published_at.is_(None), OutboxEvent.dead_lettered_at.is_(None))
                .order_by(OutboxEvent.id)
                .limit(self._batch_size)
            ).all()
            return [_envelope(row) for row in rows]

    def _record_failure(self, event_id: int, exc: Exception, now: datetime) -> None:
        with self._session_factory() as session, session.begin():
            row = session.get(OutboxEvent, event_id)
            if row is None:
                return
            row.attempts = (row.attempts or 0) + 1
            row.last_error = f"{type(exc).__name__}: {exc}"[:500]
            if row.attempts >= self._max_attempts:
                row.dead_lettered_at = now
                session.add(
                    DeadLetter(
                        outbox_event_id=row.id,
                        event_type=row.event_type,
                        attempts=row.attempts,
                        last_error=row.last_error,
                        dead_lettered_at=now,
                    )
                )

    def _mark_published(self, event_id: int, now: datetime) -> None:
        with self._session_factory() as session, session.begin():
            session.execute(
                update(OutboxEvent)
                .where(OutboxEvent.id == event_id, OutboxEvent.published_at.is_(None))
                .values(published_at=now)
                .execution_options(synchronize_session=False)
            )


def _doorbell(envelope: dict[str, Any]) -> dict[str, Any]:
    """Ids and type only. The page fetches the auction over HTTP to learn the new state."""
    return {
        "event_id": envelope["event_id"],
        "event_type": envelope["event_type"],
        "aggregate_type": envelope["aggregate_type"],
        "aggregate_id": envelope["aggregate_id"],
    }


def _envelope(row: OutboxEvent) -> dict[str, Any]:
    return {
        "event_id": row.id,
        "event_type": row.event_type,
        "aggregate_type": row.aggregate_type,
        "aggregate_id": row.aggregate_id,
        "data": json.loads(row.payload),
        "traceparent": row.traceparent,
    }
