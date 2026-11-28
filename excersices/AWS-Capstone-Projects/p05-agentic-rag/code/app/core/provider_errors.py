"""How ask() reads a provider's HTTP status from an exception, without assuming one SDK's attributes.

Each check looks at the SDK's status_code and at response.status_code (both via getattr).
429 is retried, 402 (no credit) fails fast, 404 (model not found) is not retried by ask()."""

RATE_LIMIT_NAMES = ("RateLimit", "TooManyRequests")  # class-name fallbacks for clients with no status code


class ProviderCreditError(RuntimeError):
    """HTTP 402 from the provider: the account has no credit. Raised at once, never retried."""


def has_status(exc: BaseException, code: int) -> bool:
    return code in (getattr(exc, "status_code", None), getattr(getattr(exc, "response", None), "status_code", None))


def is_rate_limit(exc: BaseException) -> bool:
    """HTTP 429, or a client whose class name says rate limit."""
    return has_status(exc, 429) or any(name in type(exc).__name__ for name in RATE_LIMIT_NAMES)


def is_payment_required(exc: BaseException) -> bool:
    return has_status(exc, 402)


def is_not_found(exc: BaseException) -> bool:
    return has_status(exc, 404)
