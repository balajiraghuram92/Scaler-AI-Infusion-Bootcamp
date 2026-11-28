# ADR-008: Azure AI Foundry and LangChain adapters instead of a vendor SDK per provider

- **Status:** Accepted, 28 Nov 2026. Not yet run against live endpoints.
- **Context:** The learner's models sit on Azure AI Foundry: Claude behind an Anthropic-compatible endpoint, and an Azure OpenAI embedding deployment. The course used another cloud and its own SDK. AGENTS.md asks for LangChain or LangGraph integrations for every LLM and embedding call, and for provider-agnostic helper names.
- **Options:**
  - (a) Call each provider's SDK directly, with one wrapper per provider. Full control of retries and errors, and no adapter layer. Each graph node then knows which SDK it talks to.
  - (b) LangChain adapters: `ChatAnthropic` pointed at the Azure base URL for chat, and `AzureOpenAIEmbeddings` for embeddings, both built in `app/core/llminfo.py`. Graders and policy answers only see `BaseChatModel`.
  - (c) One model gateway that hides every provider behind an HTTP proxy. Adds a service to run, which the offline-first design (ADR-004) does not need.
- **Decision:** (b). `get_llm()` and `get_embeddings()` are the only functions that know the provider. Helper names stay provider-agnostic. Missing config raises `ValueError` at call time, with no fallback answer.
- **Why:**
  - The tests use LangChain's own fake chat model (`GenericFakeChatModel`), so the graph is tested with the same interface it uses live (ADR-004).
  - Swapping the provider is a change in one file. The graders, the policy answers and the retry helper do not change.
  - Trade-off accepted: the adapter adds a layer between us and the SDK. Provider errors arrive as SDK exception classes, so the retry rule (S15) imports them from the provider SDK in `llminfo.py::LLM_TRANSIENT`. A provider or adapter upgrade can change those classes, so that tuple is the first thing to check after an upgrade.
  - Trade-off accepted: two Azure-facing SDKs are installed (`langchain-anthropic` for chat, `langchain-openai` for embeddings) because the endpoints differ. Option (c) would hide that, at the price of a service to run.
- **Consequences:**
  - `get_llm()` strips a trailing `/v1/messages` from the endpoint, so the base URL the adapter expects is the one the learner pastes from the portal.
  - Live behaviour of both adapters is untested until the learner runs them with the `.env` names in `code/.env.example`. DESIGN section 12 lists what to check first.
  - Embeddings are configured but not used by the v1 API. The policy store is BM25 (ADR-007), so `get_embeddings` has no caller in the offline path.
- **Tests:** `tests/test_retry.py` (the transient tuple includes `RateLimitError`; the graders retry it and then fail closed). No test calls a live endpoint.
- **Revisit when:** a live call shows that the adapter hides an error the retry rule should see, or when the learner moves to a provider that Azure's Anthropic endpoint does not serve.
