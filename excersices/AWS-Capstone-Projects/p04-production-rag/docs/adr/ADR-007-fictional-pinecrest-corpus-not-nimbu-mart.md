# ADR-007: Keep the Pinecrest fixture corpus and write our own 33-question golden set

Status: accepted (27 Nov 2026).

## Context

The course page is built around the Nimbu Mart knowledge base: 14 documents, a 33-question golden set in `code/eval/golden.jsonl`, and worked examples. The page gives the document names, formats and a few facts. It does not give the document text or the golden file. This reference already had a fictional store (Pinecrest, 8 pages, 20 questions) with tests written against it.

## Decision

- Keep the Pinecrest pages and their tests. Our corpus has the same shapes the course lists: Markdown, HTML, a policy with a version, a community page with a planted injection, and a store with a holder-type table.
- Write 13 new golden questions for Pinecrest, to reach 33 in total, with 7 unanswerable (21%). The page asks for 20% or more. The question types follow the course list: keyword, paraphrase, table, unanswerable, versioned.
- Take from the page the numbers and names that are stated there: RRF k = 60, the 0.92 cache threshold, back-off 10, 30 and 60 seconds, four attempts, a 20 MB limit, the 2024/2025 refund wording, the `E102` runbook example, and the `FREE100` payload. The attack sample in `tests/fixtures/attacks/` copies the page's payload in the shape it is shown.

## Consequences

- Offline numbers (Recall@3, MRR) describe Pinecrest, not Nimbu Mart. They cannot be compared with the course's numbers.
- When the learner has the course's `code/data/raw` and `code/eval/golden.jsonl`, they can run the same evaluation on those files. The loader and runner accept any folder and any golden file with the same fields (`EvalCase`).
- Unanswerable questions are scored by `refusal_accuracy`, which needs a live model. The offline suite checks the arithmetic only.
