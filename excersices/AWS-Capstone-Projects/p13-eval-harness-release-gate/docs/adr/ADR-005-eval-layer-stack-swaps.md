# ADR-005: Eval-layer stack swaps from the site's lab

Status: Accepted (design only, not run). Project: P13 KYC eval harness. Date: 27 Nov 2026.

## Context

The site's lab uses the raw `anthropic` SDK, a stand-in pipeline, `scipy`-free plain Python statistics, a `claude-sonnet-5-5` model name, and no cloud target. AGENTS.md requires LangChain or LangGraph for every LLM call, Azure AI Foundry as the learner's model host, and provider-agnostic helpers that fail fast on missing config.

## Decision

- Model calls: `ChatAnthropic` from `langchain-anthropic` on the Azure endpoint, through `get_llm()` in `app/core/llminfo.py`. Not the raw `anthropic` SDK. `get_llm` adds `default_request_timeout=30.0` (the site's `timeout=30`). The kwarg name is unverified until a first install.
- Model name: read from `AZURE_HAIKU_MODEL_NAME`, never hard-coded. The manifest fingerprints it.
- Statistics: plain Python in `app/eval/stats.py` and `app/eval/drift_stats.py`, with no SciPy and no DeepEval. The site's own advice is to start with plain code (section 11.3). A platform such as Foundry evaluations is a later cross-check (DESIGN section 4).
- The KS p-value is computed with a two-branch Kolmogorov series. The site's single series returns p = 0 at D = 0. This is a correction to the site's code, not a choice.
- Cloud: no Azure resource is deployed by this project. Live items are design rows in Phase 10.

## Consequences

- Positive: every call goes through one factory, and the offline tests use the same invoke path.
- Negative: `default_request_timeout` and the other ChatAnthropic kwargs need a first-install check. Listed in code/README.md "Verify on first install".
- Negative: the site's shell commands and the `claude-sonnet-5-5` name do not apply here.

## Alternatives considered

- Raw `anthropic` SDK, as in the site. Rejected: breaks the AGENTS.md rule.
- SciPy for the statistics. Rejected for now: it hides the maths the learner is meant to see. Reconsider once the numbers are verified.
