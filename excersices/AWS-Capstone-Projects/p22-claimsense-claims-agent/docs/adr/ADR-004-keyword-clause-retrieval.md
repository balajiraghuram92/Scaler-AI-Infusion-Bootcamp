# ADR-004: Core clauses plus keyword matches, not a vector store or search service

**Status:** Accepted.

**Context:** A motor policy has a few dozen numbered clauses. The fixture has 12. Trip Buddy uses pgvector with hybrid RRF for a corpus of about 80 travel tips. AZURE_REPLACEMENTS.md lists Azure AI Search as a priority area, but its own guidance says to include a service only when a requirement calls for it.

**Decision:** Always retrieve the core clauses (insuring agreement, parts and labour, depreciation, deductible, co-pay, sum-insured cap), because the payable maths depends on them. Add up to 3 non-core clauses whose keywords overlap the incident description, highest overlap first, ties broken by clause id. The store is a list loaded from `tests/fixtures/policy.json`. No embedding model, no vector index, no search service.

**Alternatives rejected:**
- Pure keyword top-k (no core rule): an incident described as "car park dent" would retrieve no payable clause, so the verdict could not cite the clauses the maths relies on.
- pgvector with RRF (Trip Buddy design): sound, but it needs a database and an embedding call for a few dozen short clauses, which adds failure modes with no gain at this size.
- Azure AI Search: managed ingestion and hybrid search are not needed for this corpus. It would add cost and an offline-testing gap.

**Consequences:**
- Keyword overlap can miss an exclusion that uses different words for the same idea. The live retrieval eval (later, not built) will measure recall@5 against labelled clause ids. If recall is below 0.9, the next step is to add embeddings in a new ADR, not to switch to a search service by default.
- Retrieved clause text is data. It goes into the prompt as quoted context, never as instructions.
