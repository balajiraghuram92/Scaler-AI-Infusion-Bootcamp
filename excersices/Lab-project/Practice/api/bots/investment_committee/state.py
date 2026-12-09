"""Committee graph state and deterministic reducers for parallel seats, transcript, and audit."""

import operator
from typing import Annotated, Any, TypedDict


# PATCH-POINT SA2-b: Custom state reducer for parallel seat opinions.
# Why: parallel fan-out branches return single-element lists simultaneously; merging by `seat` key
# keeps each seat's latest opinion in deterministic sorted order without losing concurrent updates.
def merge_seat_opinions(
    existing: list[dict[str, Any]] | None,
    incoming: list[dict[str, Any]] | None,
) -> list[dict[str, Any]]:
    by_seat: dict[str, dict[str, Any]] = {}
    for item in existing or []:
        seat = str(item.get("seat", ""))
        if seat:
            by_seat[seat] = item
    for item in incoming or []:
        seat = str(item.get("seat", ""))
        if seat:
            by_seat[seat] = item
    return [by_seat[k] for k in sorted(by_seat)]


class CommitteeState(TypedDict, total=False):
    message: str
    reply: str
    case_id: str
    company_id: str
    position_pct: str
    current_exposure_pct: str
    company: dict[str, Any]
    seat_opinions: Annotated[list[dict[str, Any]], merge_seat_opinions]
    rounds: int
    transcript: Annotated[list[dict[str, Any]], operator.add]
    risk: dict[str, Any]
    verdict: dict[str, Any]
    review: dict[str, Any]
    approval_result: dict[str, Any]
    decision_id: str
    audit: Annotated[list[dict[str, Any]], operator.add]
