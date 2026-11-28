# ADR-006: JSON actions for the tool agent and the reranker, not provider tool calling

**Status:** Accepted (design). Untested.

## Context

Pattern 9 (the tool agent) and pattern 10 (the reranker) both need a model to pick something: a tool and its arguments, or a relevance score per chunk. The site uses LlamaIndex's `FunctionAgent` (provider function calling) and `LLMRerank` (a numbered "Doc: n, Relevance: s" text format). TEMPLATE.md says that `GenericFakeChatModel` can script tool calls offline, and that JSON text parsed into Pydantic runs the same way offline and live.

## Decision

1. The model returns one JSON object per agent step: `{"action": "search" | "calculate" | "answer", ...}`, validated by `AgentAction` (`app/llm/outputs.py`). Code runs the tool. A domain name that is not in the corpus is rejected before any search runs.
2. The reranker returns `{"scores": [{"chunk_id", "relevance"}]}`, validated by `RerankScores`. Code sorts, cuts to `top_n`, and drops any id it did not send (`app/retrieval/rerank.py`).
3. An unreadable reply fails closed. An unreadable agent step stops the loop. An unreadable rerank batch contributes nothing.

## Alternatives

- **Provider function calling (`bind_tools`).** Native and well supported on Azure, but the offline suite would need `GenericFakeChatModel` with `tool_calls` for every step, and a different path from the live one. The learner would test two code paths.
- **The site's numbered text ("Doc: 2, Relevance: 8").** Easy to read, but the parser then has to guess which number belongs to which chunk. JSON with `chunk_id` keys is exact.

## Consequences

- The same prompt and parser run offline and live, so a passing offline test covers the parsing and the control flow.
- The model can still answer in prose. That is a failure to measure in P10 (rate of unreadable steps), not a silent success.
- The agent's domain list is in the prompt, and the code checks it again. Tool names are not free text from the model.

## Evidence

- `code/tests/test_tool_agent.py` covers the step cap, rejected domains, unreadable steps and the calculator.
- `code/tests/test_rerank.py` covers top-n, ties, invented ids, unreadable batches and batch size.
