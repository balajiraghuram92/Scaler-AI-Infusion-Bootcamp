"""Notification consumer with an inbox table. Each outbox event is handled once (docs/adr/ADR-005).

handle() inserts the event id into consumed_events and runs the notification inside the same
transaction. If the notification raises, the insert rolls back and the caller nacks, so the broker
redelivers. A redelivery after success hits the primary key and is acknowledged as "duplicate".
Limit: an IntegrityError raised by notify() itself would also read as "duplicate".
"""

from __future__ import annotations

from collections.abc import Callable
from datetime import datetime
from typing import Any

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, sessionmaker

from app.adapters.broker import BrokerMessage
from app.db.models import ConsumedEvent
from app.services.errors import DomainError

KNOWN_EVENT_TYPES = frozenset({"bid.placed", "auction.closed", "order.paid"})
Notify = Callable[[dict[str, Any]], None]


class MalformedMessage(DomainError):
    pass


class NotificationConsumer:
    def __init__(
        self,
        session_factory: sessionmaker[Session],
        notify: Notify,
        clock: Callable[[], datetime],
    ) -> None:
        self._session_factory = session_factory
        self._notify = notify
        self._clock = clock

    def handle(self, message: BrokerMessage) -> str:
        """Return "handled" or "duplicate". Raises if notify fails, so the caller nacks."""
        envelope = _check(message)
        session = self._session_factory()
        try:
            with session.begin():
                session.add(ConsumedEvent(event_id=envelope["event_id"], consumed_at=self._clock()))
                session.flush()  # a second delivery fails here
                self._notify(envelope)
        except IntegrityError:
            return "duplicate"
        finally:
            session.close()
        return "handled"


def _check(message: BrokerMessage) -> dict[str, Any]:
    body = message.body
    event_id = body.get("event_id")
    if isinstance(event_id, bool) or not isinstance(event_id, int):
        raise MalformedMessage("event_id must be an integer")
    if str(event_id) != message.message_id:
        raise MalformedMessage("message_id does not match event_id")
    if body.get("event_type") != message.routing_key or message.routing_key not in KNOWN_EVENT_TYPES:
        raise MalformedMessage("unknown or mismatched event type")
    if not isinstance(body.get("data"), dict):
        raise MalformedMessage("data must be an object")
    return body
