"""Payment provider port. Every charge carries an idempotency key (see docs/adr/ADR-003).

StripeStylePayments is a stub. Tests use FakePaymentProvider in tests/fakes.py.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol


@dataclass(frozen=True)
class ChargeResult:
    charge_id: str
    status: str  # "succeeded"


class PaymentProvider(Protocol):
    def charge(
        self, *, amount_minor: int, currency: str, idempotency_key: str, reference: str
    ) -> ChargeResult: ...


class StripeStylePayments:
    """Stub. Fails fast when the key is missing. Charging is not implemented yet."""

    def __init__(self, api_key: str | None) -> None:
        if not api_key:
            raise ValueError("PAYMENT_API_KEY is not set")
        self._api_key = api_key

    def charge(
        self, *, amount_minor: int, currency: str, idempotency_key: str, reference: str
    ) -> ChargeResult:
        raise NotImplementedError("Phase 5: call the provider SDK and send idempotency_key on the request")
