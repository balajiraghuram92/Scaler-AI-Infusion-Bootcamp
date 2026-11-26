# ADR-003: Web fallback behind a Protocol, called only when retrieval is weak, and labelled as untrusted

**Status:** Accepted (design). Untested against the live API.

## Context

Pattern 6 (corrective RAG) needs a source outside the policy corpus when the corpus cannot answer. Three things need deciding: when to call the web, how the code calls it, and how the model is told the result is not reliable.

## Decision

1. **Gate:** call the web only when fewer than `MIN_RELEVANT` (1) chunks are graded relevant. This is the condition the tests check.
2. **Interface:** `WebSearch` is a `Protocol` with `search(query, k) -> list[Chunk]`. `TavilyWebSearch` implements it with a synchronous `httpx` POST to the Tavily REST API. This is not an LLM call, so the "LangChain for model calls" rule does not apply.
3. **Labelling:** web chunks get `chunk_id = "web:<n>"` and `domain = "web"`. The prompt labels them `EXTERNAL, UNVERIFIED WEB`, and the answer prompt asks the model to say when a claim comes from them.
4. **Failure:** an `httpx.HTTPError`, or a reply that `parse_tavily_results` cannot read (`ValueError`), abstains. It does not produce an answer from nothing. A missing web tool when the gate opens also abstains, and the trace says so.
5. **Start-up:** the CLI calls `TavilyWebSearch.from_env()` first, so a missing `TAVILY_API_KEY` stops the run before any model call.

## Alternatives

- **LangChain's Tavily tool.** Gives tool-calling plumbing this project does not need, and the output shape would have to be checked before use.
- **Always search the web.** Adds cost and sends policy questions outside the network for no benefit when the corpus answers them.
- **An Azure-hosted search service.** Needs its own index and ingestion. Out of scope for a fictional corpus of eight policies.

## Consequences

- Web text is untrusted. Injected instructions in a web result are a real risk. The label and the groundedness judge reduce it. The model has no tools, so the worst outcome is a bad answer, not an action.
- The question text leaves the bank's network. This is a data-handling decision (design §12, open question 3). Until it is made, the web fallback should run only on questions with no customer data.
- The gate counts relevant chunks. It does not measure how good they are. A grader that says "relevant" too often will suppress the fallback when it is needed.

## Evidence

- `tests/test_corrective.py::test_web_is_not_called_when_the_evidence_is_strong` and `test_web_is_called_once_when_retrieval_is_weak` check the gate.
- `test_web_outage_abstains_instead_of_answering_from_nothing` checks the outage path.
- `tests/test_corrective.py::test_unreadable_web_reply_abstains_like_an_outage` checks the unreadable-reply path.
- `tests/test_web.py` checks the reply parser (null fields, unusable items, the `k` cap, unexpected shapes) and the request shape, offline with `httpx.MockTransport`.
- Read statically. The Tavily request and response shape were written from memory of its public REST API; check it against current docs before the first live run. The README's "Verify on first install" section lists this check.
