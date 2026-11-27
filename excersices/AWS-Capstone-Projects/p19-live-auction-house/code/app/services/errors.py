"""Domain errors. The API layer maps each one to an HTTP status code."""

from __future__ import annotations


class DomainError(Exception):
    """Base class for expected business-rule failures."""


class BidRejected(DomainError):
    """A bid was not accepted. `reason` is one of the codes in DESIGN.md section 6.

    `minimum_minor` is set only for below_minimum: the smallest amount accepted on the fresh view.
    """

    def __init__(self, reason: str, minimum_minor: int | None = None) -> None:
        super().__init__(reason)
        self.reason = reason
        self.minimum_minor = minimum_minor


class AuctionNotFound(DomainError):
    pass


class CloseTooEarly(DomainError):
    pass


class CheckoutDenied(DomainError):
    pass


class PaymentFailed(DomainError):
    pass
