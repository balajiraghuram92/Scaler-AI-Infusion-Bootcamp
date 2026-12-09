# `investment-committee` (Port of P11 Teams of Agents)

Multi-agent investment committee graph with parallel analyst seats (`seat_technical`, `seat_fundamental`, `seat_risk`), bounded 2-round Bull/Bear debate with mandatory `fact_id` citations, deterministic Decimal risk limits, confidence-gated chair synthesis, Devil's Advocate + neutral Judge review, HITL `interrupt()` approval bound to canonical `payload_hash`, and PostgreSQL decision/audit persistence (`committee_decisions`).

## Patch points
- `PATCH-POINT SA2-a` (`chair.py`): `route_after_chair` routing function.
- `PATCH-POINT SA2-b` (`state.py`): `merge_seat_opinions` state reducer for parallel seats.
- `PATCH-POINT SA2-c` (`risk.py`): `CONFIDENCE_FLOOR` threshold.
