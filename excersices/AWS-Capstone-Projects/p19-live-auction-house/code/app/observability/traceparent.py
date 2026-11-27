"""W3C traceparent helpers. A traceparent is `00-<32 hex trace id>-<16 hex span id>-<2 hex flags>`.

The value is stored on the outbox row and sent as a broker header, so a consumer can continue the
bid's trace. A malformed or all-zero value is ignored, never trusted (see parse_traceparent).
"""

from __future__ import annotations

import re

_PATTERN = re.compile(r"^00-([0-9a-f]{32})-([0-9a-f]{16})-([0-9a-f]{2})$")
_ZERO_TRACE = "0" * 32
_ZERO_SPAN = "0" * 16


def format_traceparent(trace_id: str, span_id: str, sampled: bool = True) -> str:
    value = f"00-{trace_id}-{span_id}-{'01' if sampled else '00'}"
    if parse_traceparent(value) is None:
        raise ValueError("invalid trace id or span id")
    return value


def parse_traceparent(value: object) -> tuple[str, str] | None:
    """Return (trace_id, span_id), or None when the value is not a usable traceparent."""
    if not isinstance(value, str):
        return None
    match = _PATTERN.match(value)
    if match is None:
        return None
    trace_id, span_id, _flags = match.groups()
    if trace_id == _ZERO_TRACE or span_id == _ZERO_SPAN:
        return None
    return trace_id, span_id
