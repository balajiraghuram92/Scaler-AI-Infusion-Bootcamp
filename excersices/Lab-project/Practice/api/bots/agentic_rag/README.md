# `agentic-rag` (Port of P05 Agentic RAG)

Adaptive retrieval loop reusing `bots.doc_rag`'s hybrid `RagService.retrieve(...)` (`pgvector` cosine + Postgres `TSVECTOR` RRF):
`retrieve -> grade -> (rewrite -> retrieve, max 2 retries) -> answer | fallback`.

## Patch points
- `PATCH-POINT SA4-a` (`graph.py`): `MAX_REWRITE_RETRIES = 2` and loop-cap check in `route_after_grade`.
- `PATCH-POINT SA4-b` (`graph.py`): `MIN_EVIDENCE_CHUNKS` and `NOT_ENOUGH_EVIDENCE` fallback threshold/message.
