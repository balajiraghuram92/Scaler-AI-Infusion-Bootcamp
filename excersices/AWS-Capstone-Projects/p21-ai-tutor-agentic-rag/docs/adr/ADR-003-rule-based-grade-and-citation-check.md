# ADR-003: Rule-based grade and citation check, no LLM judge in the loop

Status: accepted (26 Nov 2026).

## Context

Two decisions in the loop could be made by the model: "are these search results good enough?" (grade) and "does this answer cite a source?" (citation check). Using the model for both is the easy path. It adds two more LLM calls per question, makes tests depend on scripted judge replies, and makes the refusal rule depend on a model's opinion of itself.

## Decision

- **Grade:** coverage of query terms. Terms are the query's tokens minus stopwords. Coverage of a hit is the share of those terms present in its text, using the same Python tokenizer for every hit. The grade is `strong` when the best coverage among the hits is 0.5 or more, and `weak` otherwise.
- **Citation check:** a regex finds every `[file.md § Section]` in the answer. The answer is valid when there is at least one citation and every citation is a (source, section) pair in the retrieved hits. The returned `citations` list is built from those pairs.
- **Route:** an empty question goes to refusal; every other question goes to search.

## Alternatives

| Option | Why not |
|---|---|
| LLM judge for grade | An extra call per search. Scripted in tests, so the test proves the script, not the behaviour. |
| RRF score threshold for grade | RRF scores are small and depend on rank. A threshold needs tuning for each corpus size. |
| LLM judge for citations | Can agree with a made-up citation. The set check cannot. |
| Trust the model's citations | Invented citations would reach the user. Acceptance test 6 is the proof this rule exists. |

## Consequences

- Good: every grade and citation decision is deterministic and runs offline. Acceptance tests 2, 3 and 6 check the actual rule.
- Good: the refusal path needs no model call, so "I do not know" costs nothing and cannot be talked into a citation.
- Cost: coverage misses meaning. A paraphrase with no shared words scores 0 and goes weak. The rewrite step and the vector side are the mitigation, and the Recall@3 eval measures how often this bites.
- Cost: the grade threshold 0.5 is a guess until phase 8 measures it on the 15 labelled questions. Change it there, with the numbers, not by feel.
- Note: faithfulness (is the claim supported by the cited text?) is not checked here. It is a live judge task in phase 8 and is not a gate on each answer.

## When to revisit

- Recall@3 is below 0.80 and the misses are paraphrases with no shared words. Then add a model-based grade behind the same `grade` node.
- Faithfulness on live answers falls below 0.90. Then add a judge step, measured, not assumed.
