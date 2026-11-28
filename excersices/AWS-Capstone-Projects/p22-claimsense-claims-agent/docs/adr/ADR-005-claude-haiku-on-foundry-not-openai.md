# ADR-005: Claude Haiku on Azure AI Foundry instead of OpenAI gpt-4.1-mini

**Status:** Accepted (design only; the live model has not been called).

**Context:** The site's solution uses OpenAI gpt-4.1-mini, including direct PDF input. The learner's AGENTS.md sets the LLM provider for this repo to Azure AI Foundry through `ChatAnthropic` (the Trip Buddy path), and says LLM calls go through LangChain integrations.

**Decision:** Use `get_llm()` in `app/core/llminfo.py`, which builds `ChatAnthropic` against the Foundry endpoint, with `temperature=0` and a 30 s timeout. The key comes from Key Vault.

**Alternatives rejected:**
- OpenAI gpt-4.1-mini (site): would break the Azure path and the learner's AGENTS.md rule. The cost and latency numbers on the site do not transfer and must be measured again.
- `with_structured_output`: see ADR-002.

**Consequences:**
- PDF input is a Claude document block, not the OpenAI `input_file` the site shows. PDF extraction is design only (DESIGN.md section 0, row 29; stage 5.2 in STAGES.md).
- Every price in the cost budget is re-checked against the Foundry price list before quoting (DESIGN.md section 11).
