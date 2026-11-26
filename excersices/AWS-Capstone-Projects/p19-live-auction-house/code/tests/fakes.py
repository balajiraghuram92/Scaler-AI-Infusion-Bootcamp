"""Test doubles. Offline only.

FakePaymentProvider dedupes on idempotency_key the way a real provider does: a repeated key returns
the original charge, and a repeated key with a different amount is refused.
"""

from __future__ import annotations

import threading
from dataclasses import dataclass, field

from app.adapters.payments import ChargeResult


@dataclass
class FakePaymentProvider:
    fail_next: bool = False  # raise before charging (provider outage)
    fail_after_charge_next: bool = False  # charge, then raise (lost response)
    calls: int = 0
    charges: dict[str, ChargeResult] = field(default_factory=dict)
    amounts: dict[str, int] = field(default_factory=dict)
    _lock: threading.Lock = field(default_factory=threading.Lock, repr=False)

    @property
    def charge_count(self) -> int:
        return len(self.charges)

    def charge(
        self, *, amount_minor: int, currency: str, idempotency_key: str, reference: str
    ) -> ChargeResult:
        with self._lock:
            self.calls += 1
            if self.fail_next:
                self.fail_next = False
                raise ConnectionError("simulated provider outage")
            if idempotency_key in self.charges:
                if self.amounts[idempotency_key] != amount_minor:
                    raise ValueError("idempotency key reused with a different amount")
                result = self.charges[idempotency_key]
            else:
                result = ChargeResult(
                    charge_id=f"ch_fake_{len(self.charges) + 1}", status="succeeded"
                )
                self.charges[idempotency_key] = result
                self.amounts[idempotency_key] = amount_minor
            if self.fail_after_charge_next:
                self.fail_after_charge_next = False
                raise TimeoutError("simulated lost response after the charge")
            return result
