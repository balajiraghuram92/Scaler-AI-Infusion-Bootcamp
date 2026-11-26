# ADR-002: ChatOllama on the laptop, Azure models in production, both through get_llm

Status: accepted (26 Nov 2026). Course step replaced (hosted DeepSeek).

## Context

The course calls a hosted DeepSeek model. Two constraints from your setup change that:

- You run the project on your laptop, where a local model through Ollama is free and needs no key sent to a third party. The DeepSeek-R1 family runs locally through Ollama.
- Production uses your Azure AI Foundry deployment (Claude Haiku through `ChatAnthropic`, the same route Trip Buddy uses). The office network blocks DeepInfra, which is recorded in the Trip Buddy notes.

The repo rules require LangChain or LangGraph classes for every model call, helper names that do not say which vendor they use, and a `ValueError` when config is missing. The rules also forbid a silent fallback reply.

## Decision

`app/core/llminfo.py` exposes one entry point for the chat model, `get_llm(max_tokens)`, which picks the provider from `LLM_PROVIDER`:

- `ollama`: `ChatOllama(model=OLLAMA_MODEL, base_url=OLLAMA_BASE_URL, num_predict=max_tokens, temperature=0)`, with a 120 s client timeout.
- `azure`: `ChatAnthropic(model=AZURE_HAIKU_MODEL_NAME, base_url=AZURE_HAIKU_ENDPOINT, max_tokens, temperature=0)`, with a 30 s timeout. The endpoint is trimmed of `/v1/messages`, as in Trip Buddy.

Other choices that follow from this:

- `LLM_PROVIDER` has no default. If it is unset, `get_llm` raises. A quiet default could send your handbook questions to the wrong model.
- The graders do not use provider JSON modes (for example Ollama's `format="json"`). Every provider returns text, and `parse_model` (ADR-003) reads it. That keeps one code path.
- `get_embeddings(dim)` uses `AzureOpenAIEmbeddings`. The v1 graph does not call it, because the store is keyword-based. It is here for the persistent store phase.
- `enquire_llm` is a one-shot call used by `cli --ping`, to check that the configured model answers.

## Alternatives

| Option | Why not |
|---|---|
| Hosted DeepSeek API (course) | An external key and host, and not your stack. |
| `ChatOpenAI` pointed at Ollama's OpenAI-compatible route | Works, but mixes a vendor class with a local model and hides the Ollama options such as `num_predict`. |
| `AzureChatOpenAI` with a GPT deployment | Valid if you deploy a GPT model. The helper name stays `get_llm`, so only `get_llm` changes. Record the swap in this ADR when it happens. |
| Read the provider from the key that is set | A wrong model answers silently. Explicit config fails at startup. |

## Consequences

- Good: swapping the provider changes config and one branch in `get_llm`. Callers do not change.
- Good: the offline tests can check the branch without a server, because constructing `ChatOllama` or `ChatAnthropic` makes no network call.
- Cost: quality differs. An 8B local model and Haiku will score differently on the graders. Report every eval number with its provider.
- Cost: local reasoning models emit `<think>` blocks and can run out of `max_tokens` while thinking. The output is then cut off, and the grader fails closed. Raise `max_tokens` for local models. `parse_model` strips the thinking blocks when they are complete.
- Cost: a 120 s Ollama timeout means one slow call can hold a request for minutes. Phase 9 adds a run deadline.

## When to revisit

- A larger local model, or an Azure OpenAI deployment, is available. Run the phase 8 eval again on it.
- The graders need a stronger model than the generator. Then `get_llm` needs a role argument, not a new function.
