# ADR-004: The fast grader is a second model on the learner's stack, not Groq

Status: accepted (27 Nov 2026). Course step replaced (Groq as the fast RAG LLM).

## Context

The site's design has two brains. The main LLM (DeepSeek through OpenRouter) runs the five agents. A fast LLM on Groq sits inside the RAG tool and turns chunks into an answer, because speed matters in the middle of a run. Groq stopped serving the DeepSeek models in October 2025, and the site names a fast Groq-hosted model in its place.

Our stack is Azure AI Foundry (Claude Haiku through `ChatAnthropic`) in production and Ollama on the laptop (ADR-002). `AGENTS.md` makes the learner's stack the default and asks for an ADR for each swap.

In this design the fast model does the job that repeats most: one `grade_documents` call per retrieved passage, about three per question. That is the step where speed and cost matter most. The answer-writing step is not in the fast model's job, because the generator must follow the citation rules and the main model is better at that.

## Decision

- `get_fast_llm(max_tokens)` in `app/core/llminfo.py` builds the second model through the same provider switch as `get_llm`. It reads `OLLAMA_FAST_MODEL` or `AZURE_HAIKU_FAST_MODEL_NAME`, and raises `ValueError` naming the variable when it is unset.
- `Deps.fast_llm` carries it. Only `grade_documents` uses it (`app/graph/nodes_route.py`).
- The variable may name the same deployment as the main model. Setting it is still required, so the choice is written down in `.env` and not silently reused.
- No Groq client is added. The repo rules ask for LangChain classes, and Groq is a third provider the learner has no key for.

## Alternatives

| Option | Why not |
|---|---|
| Groq through `ChatOpenAI(base_url=...)` (the site) | A third provider, a key the learner must add, and a model list that the site itself says changes often. Not part of the learner's stack. |
| Use the main model for grading too (`RAG_LLM_MODE=same` on the site) | Works, but gives up the speed split the design depends on. Kept as the setting when both names are equal. |
| Fast model for the generator as well | The generator must follow citation rules. The main model is the safer place for that. |
| A fallback to the main model when the fast variable is missing | A silent fallback hides a config choice. The repo rules say fail fast. |

## Consequences

- Good: one provider switch serves both models; the offline tests pass the same scripted model to both roles, and one test checks the grader calls the fast model.
- Good: no key for a third provider.
- Cost: an Azure deployment for the fast model must exist before a live run. A smaller Haiku deployment or the same one both work.
- Cost: grading quality with a smaller model is not measured yet. Phase 8 reports grader agreement per model.

## When to revisit

- Phase 8 shows that the fast model misses relevant passages (passage Recall@3 falls below 0.80 with the fast model and holds with the main one). Then grade on the main model.
