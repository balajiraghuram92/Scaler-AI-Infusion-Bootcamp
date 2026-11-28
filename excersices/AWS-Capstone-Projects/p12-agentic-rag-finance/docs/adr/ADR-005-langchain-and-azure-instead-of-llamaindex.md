# ADR-005: LangChain and Azure instead of LlamaIndex, Claude direct and OpenAI keys

**Status:** Accepted (design). Untested.

## Context

The site's Section 10 lab is written in LlamaIndex. It uses `Settings.llm` with the Anthropic SDK, OpenAI embeddings, `QueryFusionRetriever`, `FunctionAgent`, `SubQuestionQueryEngine` and `LLMRerank`. It needs an `ANTHROPIC_API_KEY` and an `OPENAI_API_KEY`. The learner's stack is Azure AI Foundry for models and LangChain for every LLM call (AGENTS.md). The audit flagged that this swap had no ADR.

## Decision

1. **Framework.** Use LangChain classes (`BaseChatModel`, `Embeddings`, `ChatAnthropic` and `AzureOpenAIEmbeddings` through `app/core/llminfo.py`). Do not use LlamaIndex.
2. **Models.** Claude Haiku through Azure AI Foundry (`get_llm`), and Azure OpenAI embeddings (`get_embeddings`). Both fail fast when their names are missing.
3. **Retrieval.** Build the hybrid retriever ourselves (BM25 and cosine, fused with RRF) behind a `ChunkStore` interface. LlamaIndex's `QueryFusionRetriever` and `BM25Retriever` are replaced one-for-one by `app/retrieval/`.
4. **Agent.** Use a JSON action loop (pattern 9), not LlamaIndex's `FunctionAgent` or provider tool calling. ADR-006 gives the reasons.
5. **Reranker.** Write a listwise reranker in `app/retrieval/rerank.py`, not `LLMRerank`. Same batching and top-n behaviour, JSON output (ADR-006).
6. **Chunk size.** The site sets `chunk_size = 150` tokens. We keep `CHUNK_MAX_CHARS = 500` characters (D3), so each policy paragraph stays whole.

## Alternatives

- **Keep LlamaIndex.** The site's code runs unchanged, but the project would have two model stacks, two key sets and a second framework to test offline. Its OpenAI-specific question generator needs changes anyway (the site notes this).
- **LlamaIndex with Azure settings.** Possible, but it still needs the OpenAI and Anthropic classes to be swapped and gives no offline test seam for the parts that matter (fusion, caps, gates).

## Consequences

- Every site step has a named counterpart in the code (see DESIGN section 0). Behaviour is not identical: the site's `FunctionAgent` stops at the cap with a best answer, and ours abstains (ADR-004).
- Live model behaviour, and whether the Azure Haiku deployment follows the JSON formats, is untested until P10.
- The site's cross-encoder reranker is not built. It would need a local model download, which the offline test suite cannot exercise.

## Evidence

- The offline tests in `code/tests/` cover the replacements (`test_retrieval.py`, `test_rerank.py`, `test_tool_agent.py`). Nothing here has been run against Azure.
