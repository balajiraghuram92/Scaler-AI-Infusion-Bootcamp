# ADR-001: Azure chat model through get_llm (replaces Gemini)

**Status:** Accepted (26 Nov 2026). Not yet run.

## Context
The course uses Gemini. The learner's stack is Azure AI Foundry (`AZURE_REPLACEMENTS.md`, `AGENTS.md`). Agents must call models only through LangChain classes, with provider-agnostic helper names and fail-fast config.

## Decision
`app/core/llminfo.py` exposes `get_llm(max_tokens=..., timeout=...)`, which returns `AzureChatOpenAI`. It reads `AZURE_OPENAI_ENDPOINT`, `AZURE_API_KEY`, `AZURE_OPENAI_CHAT_DEPLOYMENT` and `AZURE_OPENAI_API_VERSION`. A missing value raises `ValueError`. JSON replies are parsed by `parse_json_model` and `ainvoke_json` (ADR-006).

## Alternatives
- Gemini through `ChatGoogleGenerativeAI`: matches the course, but not the learner's stack.
- `ChatAnthropic` on Azure (as Trip Buddy does): works, but this project is about Azure OpenAI deployments.
- Keep the provider name in helper names: rejected, because a later swap would rename callers.

## Consequences
- The graph takes the model as a dependency (`Deps.llm`). Tests pass `FakeListChatModel`.
- Helper names stay generic. Changing provider touches one file.
- Model choice is a deployment name, not code. Names only in `.env.example`.

## Evidence
Offline: `test_config.py` (missing key raises). Live: one planner call in Phase 6 (not run yet).
