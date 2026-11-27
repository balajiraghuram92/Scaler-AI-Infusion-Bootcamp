"""Contract-net for committee seats: the manager announces a question, each seat bids with a confidence and a cost,
and the manager awards the task to the best eligible bid. A seat may bid only for itself.

Offline: seats are plain callables in tests. A live seat would wrap an LLM call; its cost is the tokens it used.
"""

from collections.abc import Callable
from dataclasses import dataclass
from decimal import Decimal
from typing import Any

Seat = Callable[[str], "Bid"]


@dataclass(frozen=True)
class Bid:
    seat: str
    confidence: Decimal  # 0 to 1
    cost_tokens: int


def award(bids: list[Bid], max_cost_tokens: int) -> Bid | None:
    """Highest confidence wins; ties go to the cheaper bid, then to the seat name, so the result never varies."""
    eligible = [b for b in bids if b.cost_tokens <= max_cost_tokens and Decimal("0") <= b.confidence <= Decimal("1")]
    if not eligible:
        return None
    return sorted(eligible, key=lambda b: (-b.confidence, b.cost_tokens, b.seat))[0]


def run_contract_net(task: str, seats: dict[str, Seat], max_cost_tokens: int) -> dict[str, Any]:
    bids: list[Bid] = []
    for name, seat in seats.items():
        bid = seat(task)
        if bid.seat != name:  # a seat cannot bid in another seat's name
            raise ValueError(f"seat {name!r} bid as {bid.seat!r}")
        bids.append(bid)
    winner = award(bids, max_cost_tokens)
    return {"task": task, "bids": [b.__dict__ for b in bids], "winner": winner.seat if winner else None}
