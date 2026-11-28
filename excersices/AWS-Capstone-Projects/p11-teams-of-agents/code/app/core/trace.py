"""Tracing and cost control for model calls: one correlation id per run, a hard call budget, and token totals.

Pass the handler in the run config: config = {"configurable": {...}, "callbacks": [handler]}.
Calls made inside a node are seen only if LangChain passes the run callbacks down (verify on first run; code/README.md).
"""

import json
import uuid
from decimal import Decimal
from typing import Any

from langchain_core.callbacks import BaseCallbackHandler


class BudgetExceeded(RuntimeError):
    """The run has used its model-call budget. Raised before the call is made, so the model is never reached."""


class CallTrace(BaseCallbackHandler):
    raise_error = True  # a budget error must reach the node, not be logged and ignored by LangChain

    def __init__(self, correlation_id: str | None = None, max_calls: int = 20) -> None:
        self.correlation_id = correlation_id or uuid.uuid4().hex[:12]
        self.max_calls = max_calls
        self.calls = 0
        self.input_tokens = 0
        self.output_tokens = 0
        self.events: list[dict[str, Any]] = []

    def _start(self, run_id: Any) -> None:
        if self.calls >= self.max_calls:
            raise BudgetExceeded(f"model-call budget of {self.max_calls} is used up")
        self.calls += 1
        self.events.append({"cid": self.correlation_id, "seq": self.calls, "event": "llm_start", "run_id": str(run_id)})

    def on_chat_model_start(self, serialized: Any, messages: Any, **kwargs: Any) -> None:
        self._start(kwargs.get("run_id"))

    def on_llm_start(self, serialized: Any, prompts: Any, **kwargs: Any) -> None:
        self._start(kwargs.get("run_id"))

    def on_llm_end(self, response: Any, **kwargs: Any) -> None:
        try:
            usage = getattr(response.generations[0][0].message, "usage_metadata", None) or {}
        except (AttributeError, IndexError):
            usage = {}  # a plain completion has no message and no usage metadata
        taken_in, taken_out = int(usage.get("input_tokens", 0)), int(usage.get("output_tokens", 0))
        self.input_tokens += taken_in
        self.output_tokens += taken_out
        self.events.append({"cid": self.correlation_id, "event": "llm_end",
                            "input_tokens": taken_in, "output_tokens": taken_out})

    def summary(self) -> dict[str, Any]:
        return {"cid": self.correlation_id, "calls": self.calls,
                "input_tokens": self.input_tokens, "output_tokens": self.output_tokens}


def estimate_cost(input_tokens: int, output_tokens: int, in_per_million: Decimal, out_per_million: Decimal) -> Decimal:
    """Money in Decimal. Prices are arguments: take them from the provider's price page on the day you measure."""
    total = Decimal(input_tokens) * in_per_million + Decimal(output_tokens) * out_per_million
    return (total / Decimal(1_000_000)).quantize(Decimal("0.0001"))


def dump_events(events: list[dict[str, Any]]) -> str:
    """One JSON object per line, sorted keys: the shape a log shipper or an auditor can read."""
    return "\n".join(json.dumps(event, sort_keys=True) for event in events)
