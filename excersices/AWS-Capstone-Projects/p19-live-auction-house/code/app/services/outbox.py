"""Outbox helper. Call it inside the same transaction as the state change it describes."""

from __future__ import annotations

import json
from datetime import datetime
from typing import Any

from sqlalchemy.orm import Session

from app.db.models import OutboxEvent


def add_outbox_event(
    session: Session,
    *,
    aggregate_type: str,
    aggregate_id: str,
    event_type: str,
    payload: dict[str, Any],
    now: datetime,
    traceparent: str | None = None,
) -> OutboxEvent:
    """Stage an event row. It commits or rolls back with the caller's transaction.

    `traceparent` is the W3C context of the span that caused the event. The relay forwards it, so a
    consumer can continue the same trace (docs/adr/ADR-005).
    """
    event = OutboxEvent(
        aggregate_type=aggregate_type,
        aggregate_id=aggregate_id,
        event_type=event_type,
        payload=json.dumps(payload, sort_keys=True),
        created_at=now,
        published_at=None,
        traceparent=traceparent,
    )
    session.add(event)
    return event
