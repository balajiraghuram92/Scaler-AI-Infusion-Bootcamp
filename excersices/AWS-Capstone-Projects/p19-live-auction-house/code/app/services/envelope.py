"""Envelope shapes for the outbox relay. Pure functions, no I/O.

The broker gets the full envelope. Pub/sub gets only the doorbell (ADR-006).
"""

from __future__ import annotations

import json
from typing import Any

from app.db.models import OutboxEvent


def doorbell(envelope: dict[str, Any]) -> dict[str, Any]:
    """Ids and type only. The page fetches the auction over HTTP to learn the new state."""
    return {
        "event_id": envelope["event_id"],
        "event_type": envelope["event_type"],
        "aggregate_type": envelope["aggregate_type"],
        "aggregate_id": envelope["aggregate_id"],
    }


def envelope_from_row(row: OutboxEvent) -> dict[str, Any]:
    return {
        "event_id": row.id,
        "event_type": row.event_type,
        "aggregate_type": row.aggregate_type,
        "aggregate_id": row.aggregate_id,
        "data": json.loads(row.payload),
        "traceparent": row.traceparent,
    }
