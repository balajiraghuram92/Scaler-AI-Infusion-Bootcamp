"""Outbox relay. Publishes unpublished rows in id order, then marks each one published.

Delivery is at-least-once. A crash after publish and before the mark publishes the row again.
Consumers dedupe by event_id (the outbox primary key). See docs/adr/ADR-001-transactional-outbox.md.
"""

from __future__ import annotations

import json
from datetime import datetime
from typing import Any

from sqlalchemy import select, update
from sqlalchemy.orm import Session, sessionmaker

from app.adapters.broker import Broker
from app.adapters.pubsub import PubSub
from app.db.models import OutboxEvent
from app.observability.tracing import Tracer


class OutboxRelay:
    def __init__(
        self,
        session_factory: sessionmaker[Session],
        broker: Broker,
        pubsub: PubSub,
        tracer: Tracer,
        *,
        batch_size: int = 50,
    ) -> None:
        self._session_factory = session_factory
        self._broker = broker
        self._pubsub = pubsub
        self._tracer = tracer
        self._batch_size = batch_size

    def run_once(self, now: datetime) -> int:
        """Publish one batch. Rows are marked published only after the broker confirms the batch.

        Order: publish each row, wait for confirms, then mark. A failure before the mark leaves the
        rows pending, so the next run sends them again. Consumers dedupe on message_id.
        """
        with self._tracer.span("outbox.relay", batch_size=self._batch_size):
            batch = self._load_batch()
            for envelope in batch:
                headers = {"traceparent": envelope["traceparent"]} if envelope["traceparent"] else {}
                self._broker.publish(
                    routing_key=envelope["event_type"],
                    message_id=str(envelope["event_id"]),
                    body=envelope,
                    headers=headers,
                )
                channel = f"{envelope['aggregate_type']}.{envelope['aggregate_id']}"
                self._pubsub.publish(channel=channel, body=envelope)
            if batch:
                self._broker.wait_for_confirms()
            for envelope in batch:
                self._mark_published(envelope["event_id"], now)
            return len(batch)

    def _load_batch(self) -> list[dict[str, Any]]:
        with self._session_factory() as session:
            rows = session.scalars(
                select(OutboxEvent)
                .where(OutboxEvent.published_at.is_(None))
                .order_by(OutboxEvent.id)
                .limit(self._batch_size)
            ).all()
            return [_envelope(row) for row in rows]

    def _mark_published(self, event_id: int, now: datetime) -> None:
        with self._session_factory() as session, session.begin():
            session.execute(
                update(OutboxEvent)
                .where(OutboxEvent.id == event_id, OutboxEvent.published_at.is_(None))
                .values(published_at=now)
                .execution_options(synchronize_session=False)
            )


def _envelope(row: OutboxEvent) -> dict[str, Any]:
    return {
        "event_id": row.id,
        "event_type": row.event_type,
        "aggregate_type": row.aggregate_type,
        "aggregate_id": row.aggregate_id,
        "data": json.loads(row.payload),
        "traceparent": row.traceparent,
    }
