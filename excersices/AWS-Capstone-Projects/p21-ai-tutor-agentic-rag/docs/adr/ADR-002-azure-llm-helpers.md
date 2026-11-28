# ADR-002: Azure AI Foundry models through LangChain helpers

Status: accepted (26 Nov 2026). Course step replaced (OpenAI models).

Site scope (27 Nov 2026): the site's "OpenAI only" rule (gpt-5.4-mini and text-embedding-3-small) is swapped here too. The docs tutor uses `get_llm(max_tokens=1024)` and `get_embeddings(768)`, the same helpers, so the swap is recorded once.

## Context

The course calls OpenAI chat and embedding models directly. The learner's models run on Azure AI Foundry: a Claude Haiku deployment for chat and an Azure OpenAI embedding deployment. The repo rules require LangChain or LangGraph classes for every LLM and embedding call, provider-agnostic helper names, and fail-fast config (`AGENTS.md`).

## Decision

`app/core/llminfo.py` exposes two helpers:

- `get_llm(max_tokens) -> ChatAnthropic`, using `AZURE_HAIKU_ENDPOINT`, `AZURE_HAIKU_MODEL_NAME` and `AZURE_API_KEY`. The endpoint is trimmed the same way as Trip Buddy (`removesuffix("/v1/messages")`). Temperature is 0 so answers are repeatable.
- `get_embeddings(dimensions=768) -> AzureOpenAIEmbeddings`, using `AZURE_OPENAI_ENDPOINT`, `AZURE_OPENAI_EMBED_DEPLOYMENT`, `AZURE_API_KEY` and `AZURE_OPENAI_API_VERSION`.

Both read the environment inside the function, not at import time, so tests can import the module without any config. Both raise `ValueError` when a value is missing. The message names the variables and never prints a value. Neither returns a fallback answer.

The graph receives a `Deps` dataclass (`llm`, `embedder`, `store`) through `build_tutor_graph(deps)`. Tests pass `RecordingFakeLLM` and `DeterministicFakeEmbedding`. Production passes the helpers.

## Alternatives

| Option | Why not |
|---|---|
| OpenAI SDK or `ChatOpenAI` pointed at OpenAI (course) | Not the learner's deployment. Rule: use the learner's stack and record the swap. |
| Raw `httpx` calls to the Foundry REST API | Breaks the LangChain-only rule for LLM and embedding calls. |
| Read config at import time | Importing the module would fail in tests and in tools that never call a model. |
| Silent fallback reply when config is missing | Hides a broken deployment behind a plausible answer. The rules forbid it. |

## Consequences

- Good: the same helper names work when the learner swaps the provider later (for example Azure OpenAI chat), because callers see `get_llm`, not the vendor class.
- Good: missing config stops the process at startup with a message that names the variables and never prints a value.
- Cost: `ChatAnthropic` on Foundry depends on the deployment exposing the Anthropic messages route. The learner's Trip Buddy setup already proves this route works; if it changes, only `get_llm` changes.
- Cost: `temperature=0` gives repeatable output but not a guarantee of identical text. The citation check does not depend on exact wording.

## When to revisit

- The deployed model changes, or tool calling is needed in the answer node (then check the model supports it).
- A second provider is added. Then add a `provider` setting and keep the helper names.
