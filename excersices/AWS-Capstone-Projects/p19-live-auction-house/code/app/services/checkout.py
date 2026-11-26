"""Winner checkout: one order per auction, one provider charge per order.

Three steps, and no database transaction is open during the provider call:
1. reserve the order (short transaction, in services/orders.py);
2. charge with a server-derived idempotency key (no transaction);
3. mark paid and write order.paid to the outbox (short transaction, in services/orders.py).
See docs/adr/ADR-003-payment-idempotency-key.md.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime

from sqlalchemy.orm import Session, sessionmaker

from app.adapters.payments import PaymentProvider
from app.observability.tracing import Tracer
from app.services.errors import PaymentFailed
from app.services.orders import ReservedOrder, mark_order_paid, reserve_order


@dataclass(frozen=True)
class CheckoutResult:
    order_id: int
    status: str
    amount_minor: int
    provider_charge_id: str | None
    provider_called: bool  # False when the order was already paid


def checkout_winner(
    session_factory: sessionmaker[Session],
    provider: PaymentProvider,
    tracer: Tracer,
    *,
    auction_id: int,
    user_id: str,
    currency: str,
    now: datetime,
) -> CheckoutResult:
    with tracer.span("checkout.winner", auction_id=auction_id):
        reserved = reserve_order(session_factory, auction_id, user_id, currency, now)
        if reserved.status == "paid":
            return _result(reserved, provider_called=False)
        try:
            charge = provider.charge(
                amount_minor=reserved.amount_minor,
                currency=reserved.currency,
                idempotency_key=reserved.idempotency_key,
                reference=f"auction-{auction_id}",
            )
        except Exception as exc:  # noqa: BLE001 - any provider failure keeps the order pending
            raise PaymentFailed(str(exc)) from exc
        mark_order_paid(session_factory, reserved.order_id, charge.charge_id, now)
        return CheckoutResult(
            order_id=reserved.order_id,
            status="paid",
            amount_minor=reserved.amount_minor,
            provider_charge_id=charge.charge_id,
            provider_called=True,
        )


def _result(reserved: ReservedOrder, *, provider_called: bool) -> CheckoutResult:
    return CheckoutResult(
        order_id=reserved.order_id,
        status=reserved.status,
        amount_minor=reserved.amount_minor,
        provider_charge_id=reserved.provider_charge_id,
        provider_called=provider_called,
    )
