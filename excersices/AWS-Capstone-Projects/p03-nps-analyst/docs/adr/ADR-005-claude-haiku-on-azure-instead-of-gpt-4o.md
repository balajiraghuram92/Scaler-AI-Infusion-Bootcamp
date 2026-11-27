# ADR-005: Claude Haiku on Azure AI Foundry instead of gpt-4o

- **Status:** accepted (model and provider swap from the course page; fix pass 27 Nov 2026)
- **Date:** 27 Nov 2026

## Context
The site runs on gpt-4o through `OPENAI_API_KEY`, with an optional `NPS_MODEL`, and quotes about $0.20 per full run. The learner's platform is Azure AI Foundry (AGENTS.md), and the cost budget in this project is in rupees (DESIGN section 11). The site's price is not a target for this build.

## Decision
- `app/core/llminfo.py::get_llm` builds a `ChatAnthropic` for Claude Haiku on Azure AI Foundry, with `AZURE_HAIKU_ENDPOINT`, `AZURE_API_KEY` and `AZURE_HAIKU_MODEL_NAME`. It raises `ValueError` when any is missing and never prints a value.
- Analysts use `max_tokens=500`; the writer uses `max_tokens=1500` (C6).
- Tests never call a model: `RoutedFakeChat` stands in through the same `enquire_llm` path.

## Alternatives
1. **gpt-4o through `ChatOpenAI` (the site).** Works with the same code path, but the learner's key and platform are Azure. Kept as a one-line change: any `BaseChatModel` works.
2. **Local Ollama.** No cost, but the brief quality and speed are not measured on this project.
3. **Claude Haiku on Azure (chosen).** Same platform as Trip Buddy; the JSON-text path (ADR-002) works with it.

## Consequences
- Good: one provider for the whole learner stack; the config names are shared with Trip Buddy.
- Cost: the site's "$0.20 per run" does not apply. The rupee estimate in DESIGN section 11 is a budget, not a measurement. The learner measures it in the live run (PHASES P9).
- Risk: the `ChatAnthropic` keyword names depend on the installed `langchain-anthropic` version. `code/README.md` "Verify on first install" lists them.

## Verify
- `get_llm()` with the variables unset raises `ValueError` (live check; the offline suite does not call it).
- Every analyst test uses `RoutedFakeChat`, so the offline suite does not depend on the provider.
