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
) -> OutboxEvent:
    """Stage an event row. It commits or rolls back with the caller's transaction."""
    event = OutboxEvent(
        aggregate_type=aggregate_type,
        aggregate_id=aggregate_id,
        event_type=event_type,
        payload=json.dumps(payload, sort_keys=True),
        created_at=now,
        published_at=None,
    )
    session.add(event)
    return event
