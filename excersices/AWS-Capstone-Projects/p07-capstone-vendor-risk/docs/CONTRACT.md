# P7 capstone: shared contract

Read this before you write any code. The lead wrote it. The three build agents follow it exactly, so the pieces fit when they are joined. If you need a change, do not edit the shared files. Say what you need in your final report.

## Owners

| Agent | Owns (may create and edit) |
|---|---|
| A: design and orchestration | `docs/DESIGN.md`, `docs/PHASES.md`, `docs/adr/*`, `code/README.md`, `code/requirements.txt`, `code/.env.example`, `code/pytest.ini`, `code/app/config.py`, `code/app/core/llminfo.py`, `code/app/graph/*`, `code/app/gate.py`, `code/app/api.py`, `code/tests/conftest.py`, `code/tests/fakes.py`, `code/tests/test_graph_flow.py`, `code/tests/test_gate.py`, `deploy/*` |
| B: policy and matcher | `code/app/policy/*`, `code/app/matcher/*`, `code/app/questionnaire/*`, `code/tests/test_policy.py`, `code/tests/test_matcher.py`, `code/tests/test_questionnaire.py`, `code/tests/fixtures/policies/*`, `code/tests/fixtures/requirements.json` |
| C: research and evaluation | `code/app/research/*`, `code/app/evaluation/*`, `code/app/starter/*`, `code/tests/test_research.py`, `code/tests/test_evaluation.py`, `code/tests/fixtures/vendors/*`, `docs/DEMO_CHECKLIST.md`, `docs/EVAL_REPORT_TEMPLATE.md` |

Shared, read-only for everyone: `code/app/schemas.py` (the lead's file, copied below by reference), and this file.

## Shared models

Import them with `from app.schemas import ...`. Never redefine them.
`Citation`, `Requirement`, `Finding`, `Vendor`, `SearchHit`, `VendorCheck`, `QuestionnaireItem`, `Budget`, `RiskReview`.

Identity: the field is `user_id`, not `tenant_id`. Every query into the policy store filters on `user_id`.

## Functions each agent must provide (exact names and signatures)

### Agent B

- `app.policy.answer.answer_requirement(requirement: Requirement, user_id: str, *, model, store: PolicyStore) -> Finding`
  - Retrieves the top chunks for `requirement.text` from `store` (filtered by `user_id`), asks `model` for JSON (`verdict`, `clause_ids`, `rationale`), and validates it.
  - Fails closed: a clause id that was not retrieved, or a `met` verdict with no valid citation, becomes `unknown`.
  - Citations come from the retrieved chunks only.
- `app.policy.store.PolicyStore` (a `typing.Protocol`) with `search(user_id: str, query: str, k: int) -> list[PolicyChunk]`, plus `InMemoryPolicyStore`.
  - `PolicyChunk` is defined in `app/policy/store.py`: `chunk_id: str`, `user_id: str`, `doc_id: str`, `section: str`, `text: str`.
- `app.matcher.rules.match_requirement(requirement: Requirement, answers: dict[str, str]) -> Finding`
  - Pure Python. `answers` maps a control keyword to `"yes"`, `"no"`, or is missing.
  - `met` if every control is `"yes"`. `not_met` if any control is `"no"`. Otherwise `unknown`.
- `app.questionnaire.draft.draft_questionnaire(findings: list[Finding], requirements: list[Requirement]) -> list[QuestionnaireItem]`
  - Deterministic, no LLM. `status = "drafted"` when the finding has at least one citation, otherwise `"needs_evidence"`.

### Agent C

- `app.research.search.SearchClient` (a `typing.Protocol`): `search(query: str, max_results: int) -> list[SearchHit]`.
  - Provides `StubSearchClient(hits_by_query: dict[str, list[SearchHit]])` for tests, and `TavilySearchClient` for production. Mark the Tavily shape "Verify on first install".
- `app.research.check.check_vendor(vendor: Vendor, client: SearchClient, *, as_of: date, budget: Budget) -> list[VendorCheck]`
  - Runs 3 or 4 fixed checks. The verdict is computed in code: `verified`, `contradicted`, or `unknown`.
  - A quote is kept only if it appears verbatim in the hit text.
  - Hits are dropped if undated, older than 24 months before `as_of`, or outside the trusted domain list in config.
  - Stops at the budget and reports it. Raises nothing.
- `app.research.check.run_checks(vendor: Vendor, client: SearchClient, *, as_of: date, budget: Budget) -> CheckRun` (`CheckRun` is a Pydantic model in `check.py`: `checks: list[VendorCheck]`, `stopped_reason: str | None`).
  - Agent A's graph calls `run_checks` (not `check_vendor`), so the stop reason reaches `RiskReview.stopped_reason`.
- `app.evaluation.report.score_reviews(expected: dict[str, str], reviews: list[RiskReview]) -> EvalSummary` (`EvalSummary` is a Pydantic model defined in that module)
  - `accuracy`: risk_level matches expected.
  - `false_approve_rate`: the share of cases whose expected level is `medium` or `high` but whose `risk_level` is `low`. A `low` result needs no human approval, so it counts as an approval. This matches the learner's P13 idea: count the cases that should not have been approved.
- `app.starter.run_offline.main()`: runs one review end to end offline. It uses `build_review_graph` from Agent A and fakes for the model and the search client.

### Agent A

- `app.core.llminfo.get_llm(max_tokens: int = 500)` returns a LangChain chat model. Raise `ValueError` when config is missing. Mirror `excersices/Lab-project/Practice/api/core/llminfo.py`.
- `app.core.llminfo.get_embeddings(dim: int)` returns a LangChain embeddings object. Raise `ValueError` when config is missing.
- `app.graph.orchestrate.build_review_graph(*, model, policy_store, search_client, budget: Budget, as_of: date, checkpointer) -> CompiledStateGraph`
  - `as_of` is a fixed date passed in. Never use `date.today()` inside the graph, because the 2026 fixtures would go stale.
  - Nodes, in order: intake → policy_answers (calls `answer_requirement` for each must-have requirement) → rule_match (calls `match_requirement` with answers from the request) → vendor_checks (calls `run_checks`, and copies `stopped_reason` into the review) → risk_level (plain Python) → questionnaire (calls `draft_questionnaire`) → approval (an `interrupt()` when `needs_human_approval` is true) → finish.
  - Policy citations from `answer_requirement` use `source_url = "policy://<chunk_id>"`. Only the chunk id matters. Do not check the URL's domain.
  - A must-have `not_met` finding without a valid citation is already `unknown` (see Agent B), so it counts as medium risk, not high.
- `app.graph.orchestrate.run_review(graph, *, user_id: str, thread_id: str, vendor: Vendor, requirements: list[Requirement], answers: dict[str, dict[str, str]]) -> RiskReview | dict` (returns the interrupt payload when paused)
- `app.gate.decide(review: RiskReview, *, reviewer_id: str, decision: Literal["approved", "rejected"], payload_hash: str) -> RiskReview`
  - Refuses when `reviewer_id == review.user_id` (the requester cannot approve their own review).
  - Refuses when `payload_hash` does not match `payload_hash_of(review)`. `payload_hash_of` is in `app/gate.py`.
- `app.api`: `POST /reviews` (reads `X-User-Id`), `POST /reviews/{review_id}/resume`, `GET /reviews/{review_id}`.

## Rules every agent follows

- LLM and embedding calls go through LangChain classes only (`get_llm`, `get_embeddings`). No raw HTTP calls to an LLM.
- Model replies are JSON text, parsed into Pydantic. Do not use `with_structured_output` or `bind_tools` on paths the tests cover, because `FakeListChatModel` cannot run them. Use `GenericFakeChatModel` in tests.
- Risk level, verdicts, dates, and money are computed in Python. The LLM writes rationale only.
- No side-effecting write above an `interrupt()`.
- Tests are offline. No network, no real keys. Fixtures are fictional and labelled as such.
- Modules stay under about 150 lines.
- Use `user_id` everywhere. Never `tenant_id`.
- Do not run anything.

## Fix pass addendum (27 Nov 2026)

- `app/schemas.py` gained `RiskReview.outcome` (`BLOCKED`, `CONDITIONAL`, `READY`, optional). `app/gate.py` refuses to approve a BLOCKED review.
- The site layer `code/app/site/` has its own models in `app/site/types.py` (`SiteVendor`, `SiteRequirement`, `Page`, `Fact`, `RequirementResult`, `Assessment`). It does not redefine the shared models above.
- Owner for `app/site/*`, `data/*` and `tests/site_helpers.py`, `tests/test_site_*`, `tests/test_red_team.py`: fix pass, 27 Nov 2026.
- Rules: no model writes a verdict in the site layer (ADR-007). The output guardrail forbids the word "approved" about a vendor (ADR-005).
