# ADR-005: Claude Haiku on Azure AI Foundry through ChatAnthropic, instead of OpenAI gpt-4o-mini

**Status:** accepted for this project. **Date:** 27 Nov 2026.

## Context

The course's app calls `ChatOpenAI` with `gpt-4o-mini`, and its settings name `OPENAI_API_KEY` and `OPENAI_MODEL`. This project runs on Azure (ADR-003), and the learner's rule for model calls is LangChain classes only (AGENTS.md). The learner's Azure AI Foundry deployment serves Claude Haiku. Trip Buddy already uses `ChatAnthropic` through `core/llminfo.py`, so this project reuses that pattern.

## Decision

Use `ChatAnthropic` pointed at the Foundry endpoint, through `get_llm(max_tokens)` in `code/app/core/llminfo.py`. The settings are `AZURE_HAIKU_ENDPOINT`, `AZURE_HAIKU_MODEL_NAME` and `AZURE_API_KEY`. The client is built with `temperature=0`, `timeout=45` and `max_retries=2`, the same numbers as the course's `ChatOpenAI` setup.

## Alternatives

| Option | Why not |
|---|---|
| `ChatOpenAI` with `gpt-4o-mini` (the course) | Needs a second cloud account and key. Mixes two providers into an Azure deployment |
| `AzureChatOpenAI` on an Azure OpenAI deployment | Valid on Azure, but the learner's Foundry deployment is Claude. Revisit if the learner moves the model |
| A raw HTTP call to the endpoint | Breaks the LangChain-only rule (AGENTS.md) |

## Consequences

- The course's `OPENAI_MODEL` setting becomes `AZURE_HAIKU_MODEL_NAME`. The course's switch to `gpt-4.1-mini` becomes a change of deployment name, with no code change.
- The model must support tool calling in the shape `ChatAnthropic.bind_tools` expects. This is open until the live eval runs (DESIGN open question 7).
- Cost figures are the Foundry price sheet for Haiku, read on the day. The course's `$0.15` and `$0.60` per million tokens do not apply here.
- `temperature=0` is set in code, so the same question gets nearly the same answer on either provider.
