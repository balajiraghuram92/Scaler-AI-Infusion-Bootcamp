# ADR-002: LLM reranker that returns JSON labels, with RRF order as the fallback

Status: accepted (26 Nov 2026)

## Context

After hybrid retrieval we have up to 10 candidates. A reranker should put the most useful first. Options: a cross-encoder model (needs a hosted or local model), or an LLM that orders the candidates. The LLM must go through `get_llm` like every other model call. Its output is not reliable, so the code must handle bad output without failing the request.

## Decision

- `LLMReranker` sends the candidates labelled `S1..Sn` and asks for JSON such as `{"order": ["S2", "S1"]}`.
- Parse with Pydantic. Ignore unknown and duplicate labels. Keep unlisted candidates after the listed ones.
- If there is no JSON, the JSON is invalid, or no valid label remains, keep the RRF order. Set `reranker_fallback=true` and log `reranker_fallback` at warning level.
- The reranker is behind the `Reranker` protocol. A cross-encoder can replace it without touching the service.

## Consequences

- No extra model to host. The reranker uses the same provider as the answer.
- Each query pays for one more LLM call. The reranker is the largest cost item (DESIGN.md section 11).
- Bad output degrades quality but never fails the request. The response says so, so the rate can be measured.
- Tests use `ScriptedChatModel` for good output and for garbage, so the fallback path is covered offline.
- Not yet measured: whether the LLM reranker beats RRF alone on Recall@3. That is a live check in PHASES P7.
