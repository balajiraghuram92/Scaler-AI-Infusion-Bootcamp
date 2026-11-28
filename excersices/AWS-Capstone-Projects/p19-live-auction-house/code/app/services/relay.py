"""Outbox relay. Publishes unpublished rows in id order, then marks each one published.

Delivery is at-least-once. A crash after publish and before the mark publishes the row again.
Consumers dedupe by event_id (the outbox primary key). See docs/adr/ADR-001-transactional-outbox.md.

Two rules added in the 27 Nov pass:
- Pub/sub gets a doorbell (ids and type, no payload). A page re-reads the state over HTTP (ADR-006).
- A row that fails to publish max_attempts times is dead-lettered and never retried (ADR-007).
- A failed row waits an exponential, capped delay before its next try (services/backoff.py, 28 Nov). Other rows behind it still go out.
- 29 Nov: a broker outage (BrokerOutage) opens a broker-wide circuit and counts against no row. Only a rejected message (MessageRejected) counts an attempt. `redrive.py` moves parked rows back.
"""

from __future__ import annotations

from datetime import datetime, timedelta
from typing import Any

from sqlalchemy import or_, select, update
from sqlalchemy.orm import Session, sessionmaker

from app.adapters.broker import Broker, BrokerOutage
from app.adapters.pubsub import PubSub
from app.db.models import DeadLetter, OutboxEvent
from app.observability.tracing import Tracer
from app.services.backoff import retry_delay_seconds
from app.services.envelope import doorbell, envelope_from_row
from app.services.relay_circuit import OutageCircuit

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
        self._circuit = OutageCircuit()

    @property
    def circuit_open_until(self) -> datetime | None:
        return self._circuit.open_until

    def run_once(self, now: datetime) -> int:
        """Publish one batch and return how many rows it marked published.

        Outage: a BrokerOutage stops the batch, opens the circuit (no row is charged) and re-raises.
        Poison row: any other failure counts one attempt against that row, and the rest of the batch goes on.
        Rows are marked published only after the broker confirms what was sent (publisher confirms).
        """
        if self._circuit.is_open(now):
            return 0
        with self._tracer.span("outbox.relay", batch_size=self._batch_size):
            sent: list[dict[str, Any]] = []
            for envelope in self._load_batch(now):
                try:
                    self._publish(envelope)
                except BrokerOutage:
                    self._circuit.record_outage(now)
                    raise
                except Exception as exc:  # noqa: BLE001 - one poison row must not stop the others
                    self._record_failure(envelope["event_id"], exc, now)
                else:
                    sent.append(envelope)
            if sent:
                self._confirm(now)
            for envelope in sent:
                self._mark_published(envelope["event_id"], now)
            if sent:
                self._circuit.record_success()
            return len(sent)

    def _confirm(self, now: datetime) -> None:
        try:
            self._broker.wait_for_confirms()
        except BrokerOutage:
            self._circuit.record_outage(now)
            raise

    def _publish(self, envelope: dict[str, Any]) -> None:
        headers = {"traceparent": envelope["traceparent"]} if envelope["traceparent"] else {}
        self._broker.publish(
            routing_key=envelope["event_type"],
            message_id=str(envelope["event_id"]),
            body=envelope,
            headers=headers,
        )
        channel = f"{envelope['aggregate_type']}.{envelope['aggregate_id']}"
        self._pubsub.publish(channel=channel, body=doorbell(envelope))

    def _load_batch(self, now: datetime) -> list[dict[str, Any]]:
        with self._session_factory() as session:
            rows = session.scalars(
                select(OutboxEvent)
                .where(
                    OutboxEvent.published_at.is_(None),
                    OutboxEvent.dead_lettered_at.is_(None),
                    or_(OutboxEvent.next_attempt_at.is_(None), OutboxEvent.next_attempt_at <= now),
                )
                .order_by(OutboxEvent.id)
                .limit(self._batch_size)
            ).all()
            return [envelope_from_row(row) for row in rows]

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
            else:
                row.next_attempt_at = now + timedelta(seconds=retry_delay_seconds(row.attempts))

    def _mark_published(self, event_id: int, now: datetime) -> None:
        with self._session_factory() as session, session.begin():
            session.execute(
                update(OutboxEvent)
                .where(OutboxEvent.id == event_id, OutboxEvent.published_at.is_(None))
                .values(published_at=now)
                .execution_options(synchronize_session=False)
            )
