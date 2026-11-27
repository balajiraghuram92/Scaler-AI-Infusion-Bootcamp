"""Underwriting enrichment (site Section 9.5): independent checks run at the same time, each with a timeout.

The providers passed in are async functions. Live adapters (credit bureau, driving records, valuation) are not written;
see code/README.md. Tests pass short stand-ins.
"""

import asyncio
from collections.abc import Awaitable, Callable
from typing import Any

TIMEOUT_S = 2.0
# Credit-based insurance scores are restricted in some states, and a consumer report carries FCRA duties.
# The rule lives in this config, per state, never in a prompt.
CREDIT_CHECK_ALLOWED = {"TX": True, "FL": True, "CA": False, "HI": False, "MA": False}

Provider = Callable[[dict[str, Any]], Awaitable[dict[str, Any]]]


async def _guarded(check: Awaitable[dict[str, Any]], timeout_s: float) -> dict[str, Any]:
    """One slow or failing provider becomes a note for a human, not a crash."""
    try:
        return await asyncio.wait_for(check, timeout=timeout_s)
    except Exception as exc:
        return {"status": "unavailable -> manual review", "reason": type(exc).__name__}


async def enrich_application(
    application: dict[str, Any],
    providers: dict[str, Provider],
    timeout_s: float = TIMEOUT_S,
    allowed: dict[str, bool] | None = None,
) -> dict[str, Any]:
    """Run the providers together. A provider named 'credit' is skipped where the state's rule forbids it."""
    rules = CREDIT_CHECK_ALLOWED if allowed is None else allowed
    state = application["state"]
    names = [name for name in providers if name != "credit" or rules.get(state, False)]
    results = await asyncio.gather(*[_guarded(providers[name](application), timeout_s) for name in names])
    out = dict(zip(names, results))
    if "credit" in providers and "credit" not in names:
        out["credit"] = {"status": f"skipped: not permitted in {state}"}
    return out
