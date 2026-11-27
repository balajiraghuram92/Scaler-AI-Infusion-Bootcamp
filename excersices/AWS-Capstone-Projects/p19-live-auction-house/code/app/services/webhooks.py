"""Proof of payment for hosted checkout: a signed provider webhook, and nothing else, marks an order paid.

apply_paid_webhook runs in one transaction: lock the order, check the signature (before any database
work), match the order's key, amount and currency, record the provider event id once, then move
pending to paid. A replayed event id hits the primary key and changes nothing. See docs/adr/ADR-005.
"""

from __future__ import annotations

import hashlib
import hmac
import json
from datetime import datetime, timedelta, timezone
from typing import Any

from sqlalchemy import select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, sessionmaker

from app.db.models import Order, WebhookEvent
from app.services.errors import DomainError
from app.services.outbox import add_outbox_event

EVENT_TYPE = "checkout.session.completed"
_REQUIRED_FIELDS: dict[str, type] = {
    "event_id": str,
    "type": str,
    "order_id": int,
    "idempotency_key": str,
    "amount_minor": int,
    "currency": str,
    "charge_id": str,
    "sent_at": int,  # unix seconds, UTC, inside the signed body (replay protection)
}
REPLAY_TOLERANCE = timedelta(minutes=5)  # decided 28 Nov 2026 (DESIGN section 12); reference default


class WebhookRejected(DomainError):
    """The webhook is not proof of anything. `reason` says why, and the caller returns 400."""

    def __init__(self, reason: str) -> None:
        super().__init__(reason)
        self.reason = reason


def sign_webhook(body: bytes, secret: str) -> str:
    if not secret:
        raise ValueError("webhook secret is required")
    return hmac.new(secret.encode("utf-8"), body, hashlib.sha256).hexdigest()


def verify_webhook_signature(body: bytes, signature: str | None, secret: str) -> bool:
    """Compare the HMAC of the raw body in constant time. Works on the exact bytes received."""
    expected = sign_webhook(body, secret)  # raises if the secret is missing
    if not signature or not signature.isascii():
        return False
    return hmac.compare_digest(expected, signature)


def apply_paid_webhook(
    session_factory: sessionmaker[Session],
    body: bytes,
    signature: str | None,
    secret: str,
    now: datetime,
) -> str:
    """Return "paid" (this event moved the order), "noop" (order already paid) or "duplicate"."""
    if not verify_webhook_signature(body, signature, secret):
        raise WebhookRejected("bad_signature")
    event = _parse(body)
    _check_timestamp(event["sent_at"], now)  # before any database work
    with session_factory() as session:
        try:
            with session.begin():
                order = session.scalar(
                    select(Order).where(Order.id == event["order_id"]).with_for_update()
                )
                if order is None or (
                    order.idempotency_key,
                    order.amount_minor,
                    order.currency,
                ) != (event["idempotency_key"], event["amount_minor"], event["currency"]):
                    raise WebhookRejected("does_not_match_order")
                session.add(WebhookEvent(id=event["event_id"], order_id=order.id, received_at=now))
                session.flush()  # a replayed event id fails here with IntegrityError
                changed = session.execute(
                    update(Order)
                    .where(Order.id == order.id, Order.status == "pending")
                    .values(status="paid", provider_charge_id=event["charge_id"])
                    .execution_options(synchronize_session=False)
                )
                if changed.rowcount != 1:
                    return "noop"
                add_outbox_event(
                    session,
                    aggregate_type="auction",
                    aggregate_id=str(order.auction_id),
                    event_type="order.paid",
                    payload={
                        "auction_id": order.auction_id,
                        "order_id": order.id,
                        "amount_minor": order.amount_minor,
                        "provider_charge_id": event["charge_id"],
                    },
                    now=now,
                )
                return "paid"
        except IntegrityError:
            return "duplicate"


def _check_timestamp(sent_at: int, now: datetime) -> None:
    """Refuse an event sent more than REPLAY_TOLERANCE ago, or stamped that far ahead (a replay or a clock fault)."""
    try:
        sent = datetime.fromtimestamp(sent_at, tz=timezone.utc).replace(tzinfo=None)
    except (OverflowError, OSError, ValueError) as exc:
        raise WebhookRejected("malformed") from exc
    skew = now - sent
    if skew > REPLAY_TOLERANCE:
        raise WebhookRejected("stale_timestamp")
    if -skew > REPLAY_TOLERANCE:
        raise WebhookRejected("future_timestamp")


def _parse(body: bytes) -> dict[str, Any]:
    try:
        event = json.loads(body)
    except (ValueError, UnicodeDecodeError) as exc:
        raise WebhookRejected("malformed") from exc
    if not isinstance(event, dict):
        raise WebhookRejected("malformed")
    for name, kind in _REQUIRED_FIELDS.items():
        value = event.get(name)
        if not isinstance(value, kind) or (kind is int and isinstance(value, bool)):
            raise WebhookRejected("malformed")
    if event["type"] != EVENT_TYPE:
        raise WebhookRejected("unexpected_type")
    return event
