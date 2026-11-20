# Repository guidance

When the user asks **“what are the replacements on Azure?”**, asks for an AWS-to-Azure mapping, or asks which Azure services should be used in this repository, read [AZURE_REPLACEMENTS.md](./AZURE_REPLACEMENTS.md) first and use it as the project reference.

Treat its priority list as guidance, not a mandatory service checklist. Inspect the current code and requirements, include a service only when it is needed and is a suitable choice, and implement it properly when selected.

## Coding & Architecture Rules
- **Always use LangChain / LangGraph integrations for LLM and Embedding calls** (e.g., `ChatAnthropic`, `AzureChatOpenAI`, `ChatOpenAI`, `AzureOpenAIEmbeddings`) rather than raw HTTP calls (`httpx` / `requests`).
- **Keep LLM and embedding helper names provider/model-agnostic** (e.g., `enquire_llm`, `get_embeddings` centralized in `core/llminfo.py`) and **fail fast** (`raise ValueError(...)`) when credentials/endpoints are missing rather than silently returning hardcoded fallback responses.
