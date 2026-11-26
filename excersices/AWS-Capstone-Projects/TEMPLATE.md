# AWS AI Capstone projects: shared design template

Written 26 Nov 2026. Every project folder in this directory is a **work assignment** done the learner's way: frame the problem, set requirements (including non-functional ones), design with trade-offs, build a thin slice first, plan the evals, build in milestones, measure, then ship and retro.

Trip Buddy (`excersices/Lab-project/Practice/`) is the reference design. The code here is written but **not run yet**. The learner tests everything after all batches are done.

## Folder layout (one per project)

```
excersices/AWS-Capstone-Projects/
  README.md                    # index of projects and batch status
  TEMPLATE.md                  # this file
  pNN-<slug>/
    docs/
      DESIGN.md                # system design (sections below)
      PHASES.md                # milestones, each with a "done when" check
      adr/ADR-001-<topic>.md   # one short ADR per real trade-off
    code/
      README.md                # what it does; setup; offline tests; live run (variable NAMES only)
      requirements.txt
      .env.example             # variable NAMES with placeholder text, never values
      app/                     # Python package: core/llminfo.py, config, graph/agents, tools, schemas
      tests/                   # offline pytest: fake chat model, fake embeddings, no network
        fixtures/              # small FICTIONAL json/csv/md files, labelled as fictional
      deploy/                  # Dockerfile and/or Azure CLI or Bicep files, only if the project needs hosting
```

## DESIGN.md: sections, in this order

1. **Problem framing:** the work ask in 3 to 4 lines; who asks; what a good result looks like.
2. **Requirements:** functional (numbered). Non-functional with numbers: p95 latency, cost per run (₹ or $), quality target (Recall@3, faithfulness, pass rate), data retention.
3. **What we reuse from Trip Buddy:** a table of Trip Buddy parts, each marked *reused*, *changed* or *new here*.
4. **Decisions and trade-offs:** a table with decision, alternatives, chosen, why.
5. **Architecture:** one Mermaid diagram and a component list.
6. **State and contracts:** typed state (TypedDict or Pydantic) and the API events or payloads.
7. **Data and memory:** tables, namespaces, and where the per-user filter sits.
8. **Security and isolation:** `user_id` from the authenticated request only. The LLM never chooses ids or amounts. Approvals bind to a payload hash.
9. **Failure modes:** a table of failure (restart, double click, bad LLM output, timeout, cross-user access, provider down, money maths drift) → handling → the test that proves it.
10. **Evaluation plan:** dataset size, metrics, targets. Say which checks are offline pytest and which are live evals.
11. **Cost and latency budget:** calls per run × tokens × price; p95 target.
12. **Open questions.**
13. **Four senior interview questions** grounded in this design, each with a short answer hint.

Length: a full project is about 200 to 350 lines. If one agent covers several related projects, each DESIGN.md can be shorter (about 120 to 200 lines), but every section must still be there.

## PHASES.md

A table with the columns: Phase | Build | Done when (testable) | Concepts | Time.

- Start with a scaffold phase. End with a ship-and-retro phase. Aim for 6 to 9 phases.
- Mark every phase that Trip Buddy does not already have with **(extra)**. The learner asked for these to be visible.
- Each phase ends with something runnable that is covered by offline tests. Name the eval or failure-mode test that the phase adds.

## Trip Buddy building blocks (reference)

- FastAPI with SSE streaming. One router per bot. `X-User-Id` header → `get_current_user` dependency.
- LangGraph `StateGraph`. `interrupt()` plus `Command(resume=...)` for human approval or input.
- A Postgres checkpointer for resume. A `BaseStore` with a per-user namespace for preferences and memories.
- Hybrid retrieval: vector plus keyword ranked with Reciprocal Rank Fusion (RRF). `eval_rag.py` reports Recall@3 and MRR@3.
- Bookings: the approved payload is hashed, and the write checks the hash with `hmac.compare_digest`.
- Azure path: Container Apps (Consumption), PostgreSQL Flexible Server with pgvector, Key Vault, managed identity.
- Full request flow and decisions: `excersices/Lab-project/Practice/TRIP_BUDDY_DESIGN_SUMMARY.md`.

## Code rules (from `AGENTS.md`, non-negotiable)

- **LLM and embedding calls go through LangChain or LangGraph classes only:** `ChatAnthropic`, `AzureChatOpenAI`, `ChatOpenAI` (DeepInfra), `ChatOllama` (local), `AzureOpenAIEmbeddings`. No raw `httpx` or `requests` calls to an LLM or embedding API.
- **Provider-agnostic helpers** in `app/core/llminfo.py`: `get_llm(max_tokens=...)`, `enquire_llm(...)`, `get_embeddings(dim=...)`. Read config from environment variables. If config is missing, `raise ValueError("...")`. Never return a hard-coded fallback answer.
- **The learner's stack is the default:** Azure AI Foundry for models, PostgreSQL with pgvector for data. Where the course uses OpenAI, ChromaDB, SQLite, CrewAI or AWS, use the learner's stack and record the swap in an ADR. Keep a course service only if the project is about that service, and then name its Azure equivalent (see `AZURE_REPLACEMENTS.md`).
- **`user_id`** comes only from the authenticated request, passed as `config["configurable"]["user_id"]`. Every per-user query filters by it.
- **Money and cost maths** are plain Python (`Decimal`, or integer minor units). Never LLM output.
- **No side-effecting writes above an `interrupt()`.** Nodes re-run from the top on resume.
- Non-LLM REST calls (weather, market data) may use `httpx.AsyncClient`.
- Secrets: variable names go in `.env.example`. Never read or print `.env` or `.env.txt`.
- Pydantic v2 for contracts. Type hints everywhere. One responsibility per module. Keep modules small (under about 150 lines).
- **Tests are offline.** Fake chat model: `langchain_core.language_models.fake_chat_models.FakeListChatModel`. Fake embeddings: `langchain_core.embeddings.DeterministicFakeEmbedding`. No network. Use `tmp_path` for files.
- Seed data lives in fixture files under `code/tests/fixtures/`, not hard-coded in Python modules.
- **Offline tool calls and structured output:** `FakeListChatModel` cannot bind tools and cannot run `with_structured_output`. For scripted tool calls, use `GenericFakeChatModel` from `langchain_core.language_models.fake_chat_models`; it returns `AIMessage` objects, including `tool_calls`. For graders, planners, routers and judges, prefer JSON text parsed into a Pydantic model. The same path then runs offline and with any provider. Record that choice in an ADR.
- **One code path:** the function that calls the model is the same function the tests call. Do not keep a separate test-only branch.
- **Not tested:** Gradio, Streamlit and React screens. Say so in the code README.
- Pronouns: write about the learner as "you" or "the learner". Never assign them a gender.

## Hard limits for this batch

- **Do not run, install, build or test anything.** No `pip`, `pytest`, `python`, `docker`, `az`, `terraform`, `npm` or `git`. Read and write files only.
- Create files only inside your own project folders. Do not edit any existing file. Do not create a `.github/` folder at the repo root (workflows go under the project's `code/` folder).
- Do not read `.env` or `.env.txt`. Do not write real keys, endpoints or personal data.

## Final report (to the lead, under 200 words)

- Files created (folder paths).
- The three main design decisions.
- The extra phases beyond Trip Buddy.
- **Evidence Ledger:**
  - *Ran & Passed:* none (nothing was run, by instruction).
  - *Read statically:* files you re-read to check imports, names and syntax.
  - *Untested:* everything.
