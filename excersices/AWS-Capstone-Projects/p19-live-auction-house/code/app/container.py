"""Wiring: one object that holds the adapters and services the API and workers need.

Defaults are in-memory adapters, so the app runs without a broker or Redis. The RabbitMQ and Redis
classes are wired in Phase 5. Tests inject their own provider, broker, pub/sub and clock.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime

from sqlalchemy import Engine
from sqlalchemy.orm import Session, sessionmaker

from app.adapters.broker import Broker, InMemoryBroker
from app.adapters.payments import PaymentProvider, StripeStylePayments
from app.adapters.pubsub import InMemoryPubSub, PubSub
from app.adapters.scheduler import InMemoryScheduler, Scheduler
from app.core.clock import utc_now
from app.core.config import Settings
from app.db.session import create_schema, make_engine, make_session_factory
from app.observability.tracing import NoopTracer, Tracer
from app.services.closing import close_auction
from app.services.relay import OutboxRelay


@dataclass
class Container:
    settings: Settings
    engine: Engine
    session_factory: sessionmaker[Session]
    broker: Broker
    pubsub: PubSub
    provider: PaymentProvider
    scheduler: Scheduler
    relay: OutboxRelay
    tracer: Tracer
    clock: Callable[[], datetime]


def build_container(
    settings: Settings,
    *,
    provider: PaymentProvider | None = None,
    broker: Broker | None = None,
    pubsub: PubSub | None = None,
    tracer: Tracer | None = None,
    clock: Callable[[], datetime] = utc_now,
) -> Container:
    engine = make_engine(settings.database_url)
    create_schema(engine)
    session_factory = make_session_factory(engine)
    resolved_tracer: Tracer = tracer if tracer is not None else NoopTracer()
    resolved_broker: Broker = broker if broker is not None else InMemoryBroker()
    resolved_pubsub: PubSub = pubsub if pubsub is not None else InMemoryPubSub()
    resolved_provider: PaymentProvider = (
        provider if provider is not None else StripeStylePayments(settings.payment_api_key)
    )

    def on_close(auction_id: int, run_at: datetime) -> object:
        return close_auction(session_factory, resolved_tracer, auction_id, run_at)

    return Container(
        settings=settings,
        engine=engine,
        session_factory=session_factory,
        broker=resolved_broker,
        pubsub=resolved_pubsub,
        provider=resolved_provider,
        scheduler=InMemoryScheduler(on_close=on_close),
        relay=OutboxRelay(session_factory, resolved_broker, resolved_pubsub, resolved_tracer),
        tracer=resolved_tracer,
        clock=clock,
    )
