# ADR-005: Keyword retrieval in v1 (no ChromaDB, no bge-small), and langchain-tavily instead of tavily-python

Status: accepted (27 Nov 2026). Course steps replaced: ChromaDB with the bge-small embedding model, and the `tavily-python` client.

## Context

The site stores the PDF in ChromaDB, after embedding each chunk with `BAAI/bge-small-en-v1.5` run locally through `sentence-transformers`. Each question is embedded the same way and the top k chunks by distance come back. Its web search calls `TavilyClient` from `tavily-python` directly.

This project has one fixture handbook of 11 passages in v1, and it runs offline in tests. The repo rules say every embedding call goes through a LangChain class (`get_embeddings`, Azure), and a local model download would make the offline tests depend on a large model. `AGENTS.md` asks for an ADR for each swap.

## Decision

**Retrieval.** `MemoryChunkStore` ranks passages by term coverage with a stable tie-break, behind the `ChunkStore` protocol (`app/retrieval/store.py`). No embeddings in v1. Phase 9 adds a pgvector store with the same interface (`docs/PHASES.md`). ChromaDB and bge-small are not used. The gap is measured in Phase 8 (Recall@3 on the labelled questions).

**Web search.** `TavilyWebSearch` wraps `langchain_tavily.TavilySearch` behind the `WebSearch` protocol (`app/tools/tavily_search.py`). The graph gets a list of `WebResult`, whichever client made the call. The site's `tavily-python` client is replaced by the LangChain tool, which the repo rules prefer.

**Embeddings.** `get_embeddings` (Azure OpenAI) exists but the v1 graph does not call it (ADR-002).

## Alternatives

| Option | Why not |
|---|---|
| ChromaDB with `sentence-transformers` (site) | A local model download (about 130 MB) and a second vector database for the learner to run. Not the learner's stack. The shelf-name and dimension rules would still need to be written. |
| pgvector now | Right answer for a real corpus. For 11 passages it adds a database to the offline test path before the eval has shown the keyword miss rate. Phase 9. |
| Azure AI Search | A managed service the offline tests cannot fake. Named in `AZURE_REPLACEMENTS.md` for later. |
| `tavily-python` directly | Works. The LangChain adapter keeps every outside call behind one LangChain class, as the repo rules ask. |

## Consequences

- Good: the offline tests need no model download, no database and no key.
- Good: the store interface is the seam for pgvector later; no node changes.
- Cost: keyword misses (word forms, synonyms) are real. The README and Phase 8 list them.
- Cost: the site's chunk-size experiment (1,000 to 2,000 characters) runs on our chunker, not on embedding distance. The slider in the site is not built.

## When to revisit

- Phase 8 shows Recall@3 below 0.80 on the labelled questions because of word forms, not because of the labels. Then build phase 9's pgvector store with embeddings.
- The live Tavily reply shape differs from both shapes `parse_tavily_rows` accepts.
