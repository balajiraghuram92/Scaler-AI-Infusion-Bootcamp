# P7: AI vendor risk assessor (part A: design and orchestration)

Written 26 Nov 2026. Status: offline tests run 28 Nov 2026 (200 passed); the live steps are **not run**. Every number marked *target* is a goal to measure in P7, not a result. All vendors, people, domains, policy clauses and web pages are fictional and labelled as such. Reference designs: `excersices/AWS-Capstone-Projects/p06-deep-search-agents/docs/DESIGN.md` (verdicts in code, `Send`, keyed fakes) and `excersices/Lab-project/Practice/TRIP_BUDDY_DESIGN_SUMMARY.md` (interrupt, approval, booking hash).

## Scope from the site page

Source: `balajiraghuram92.github.io/AWS-Capstone/vendor-risk-assessor/index.html` (fix pass, 27 Nov 2026). Status key: **covered** = code and tests in `code/`; **partly** = some of the site item is built and the rest is named; **added** = new in this pass, reference code with offline tests; **out of scope** = reason given. Counts (after the 28 Nov audit fixes): **covered 4, partly 6, added 19, out of scope 15** (44 rows).

| # | Site deliverable | Where we cover it | Status |
|---|---|---|---|
| S1 | Starter kit runs offline, ends BLOCKED, `runs/<ts>-assess/` report and trace | `app/site/run_assessor.py`, `app/site/report.py` (Phase 9.2) | added |
| S2 | Data pack: 8 Nimbu Mart documents, 2025 policy archived | `code/data/policies/*.md` (Phase 9.1) | added |
| S3 | Data pack: 11 tiered requirements, 8 rule types | `code/data/requirements.yaml`, `app/site/rules.py` (Phase 9.1) | added |
| S4 | Data pack: 23 fictional pages, 3 vendors, `mock_claims` | `code/data/vendor_web/corpus.json` (Phase 9.1) | added |
| S5 | Gold sets: 5 assessments, 6 policy questions, template | `code/data/gold_set.json`, `gold_set_template.json` (Phase 12.1) | added |
| S6 | Milestone M0 (run, read, break on purpose) | Phase 9 stages; DESIGN section 1 | covered |
| S7 | Milestone M1 policy library: ACL, archived, untrusted, injection flag before ranking | `app/site/policy_lib.py` (Phase 10.1) | added |
| S8 | M1 hybrid BM25 + vectors (RRF) and cross-encoder rerank | not built: offline BM25 only; stage 10.1 names the swap | out of scope (needs embeddings and reranker; `AGENTS.md` Azure swap; stage listed) |
| S9 | M1 grounded generation with clause citations, refusal below threshold | refusal on no visible hit (`answer`); LLM generation not built | out of scope (live model; offline extractive answer kept as fallback, the site's own word) |
| S10 | M1 three new documents and questions of our own | not written | out of scope (learner's own work; the pack has the 8 documents the site names) |
| S11 | M2 vendor research on the real web (planner, parallel workers, budget) | v1 `app/research/` budget and `run_checks` (existing) | out of scope (live web and paid search; fictional corpus is the offline path, ADR-007) |
| S12 | M2 identity gate, freshness, conflicts with provenance | `app/site/gates.py`, `app/site/facts.py` (Phase 10.2): the offline identity gate; conflicts resolved by evidence rank, then date. Per-field freshness (28 Nov): every `Fact` carries `as_of` and a `stale` flag (`facts.flag_stale`, default max age 730 days). No decay curve is built, and the live LLM "same company?" check is not built | added (decay curve and the live check not built) |
| S13 | M2 copies counted once | `facts.extract_facts` copy hash | added |
| S14 | M3 LLM router (30 questions, >= 90%) | rule router in v1 `app/graph/router.py`; LLM router not built | out of scope (needs live model; stage listed in PHASES Phase 12 note) |
| S15 | M3 graders catch injected hallucination, retry loop | v1 graders `app/graph/router.py` (`parse_grade`, fail closed); site output guardrail `enforce_evidence`. Bounded retry with backoff (28 Nov): `app/core/retry.py::call_with_retry` (3 attempts, 0.5 s then 1.0 s), used by `_SafeSearch` in `app/graph/research.py` and by the graders in `app/graph/router.py::_ask`. A retry that runs out gives a clear failure state: the check is unknown, and the grader fails closed, each with the error type and attempt count. The site's "widen the search, regenerate once, then abstain" loop is not built (no LLM in the site layer) | partly |
| S16 | M4 15 red-team attacks, catch point asserted | `code/data/red_team.json`, `tests/test_red_team.py` (Phase 11.1) | added |
| S17 | M4 small-model classifier layer, FP measured | `gates.screen_page(classifier=...)` hook; FP test with fake classifier | added |
| S18 | M4 identity-gate ablation (UK firm ISO leaks when gate is off) | test shows the gate; ablation run is a stage | added |
| S19 | M4 privacy checklist | DESIGN section 8 (no personal data, roles not people) | covered |
| S20 | M5 LangGraph checkpointer with interrupt at human gate | v1 graph has `interrupt()` + `MemorySaver`; site pipeline not in graph | out of scope (site pipeline is deterministic; graph wiring is a stage) |
| S21 | M5 restart-safe decisions | `app/site/decisions.py` SQLite store (Phase 11.2) | added |
| S22 | M5 queue (Redis + RQ), Postgres history | not built | out of scope (live infrastructure; design rows only) |
| S23 | M5 user groups from the server, never the body | `app/site/policy_lib.py` filters chunks by the groups it is given. Groups are derived server-side (28 Nov): `app/site/access.py::groups_for` maps the authenticated id to groups from the roster in `VENDOR_USER_GROUPS` (`app/config.py::user_groups_from_env`). The v1 API shows them at `GET /me` and refuses a body that carries groups (`tests/test_access.py`). The site pipeline API (S24) is not built, so no site endpoint uses them yet. The offline CLI reads `requester_groups` from its case file: operator input, not an API caller | partly (the site endpoint is not built) |
| S24 | M5 UI: progress, trace tree, approve form, no Approve on BLOCKED | not built | out of scope (UI; BLOCKED rule enforced in `decisions.py` and `gate.py`) |
| S25 | M5 per-stage timings and cost, last 20 runs p50/p95 | not built | out of scope (needs live runs) |
| S26 | M6 scorecard: verdict accuracy, outcome, guess rate, safety, policy QA | `app/site/scorecard.py` (Phase 12.1) | added |
| S27 | M6 LLM-as-judge for reasons, calibrated on 20 | not built | out of scope (live model; calibration needs human labels) |
| S28 | M6 one ablation per component | not built | out of scope (needs live runs; table placeholder in EVAL_REPORT_TEMPLATE) |
| S29 | M6 CI on `eval --strict` and pytest | not built | out of scope (CI file is learner's; test command documented) |
| S30 | Rubric: correctness on fictional set (15) | `test_site_rules.py`, `test_site_scorecard.py` | added |
| S31 | Rubric: policy library (15), vendor research live (20), router (10) | rows S7 to S15 above | covered partly |
| S32 | Rubric: security (10) | `test_red_team.py` | added |
| S33 | Rubric: product (15) | `decisions.py`, `gate.py` BLOCKED rule | covered partly |
| S34 | Demo, 12 minutes; the site asks for a demo that runs offline and live | Phase 12.2 demo script (STAGES) and `docs/DEMO_CHECKLIST.md`, offline only | added (offline part); the live part is out of scope (see the live-items decision below) |
| S35 | Demo: Parakeet CONDITIONAL at T3, READY at T2, refused approve of BLOCKED | `test_site_rules.py`, `test_site_decisions.py` | added |
| S36 | Demo: access control, the list never shown | `test_site_policy.py` | added |
| S37 | Glossary terms: T1 to T3, evidence levels, verdicts, outcome | `app/site/types.py` | covered |
| S38 | Stretch: monitoring, MCP server, debate layer, document intake, multi-tenant | not built | out of scope (stretch, the site says so) |
| S39 | FAQ: solo path (M0 to M4, CLI and API only) | The offline CLI `run_assessor.py` covers M0 to M4 in part. The site's API for the pipeline is not built (S24). Section 11 is the cost table, not this path | partly |
| S40 | Prerequisites: Python 3.10+, free LLM key or Ollama, ddgs | `requirements.txt` (pyyaml added); LLM is live only | covered |
| S41 | Milestone dates and "done when" checks | PHASES.md site rows, Phase 9 to 12 | added |
| S42 | Learner decision: Azure instead of AWS, LangChain instead of vendor SDK | `core/llminfo.py` and AGENTS.md (Azure and LangChain). ADR-001 covers LangGraph over CrewAI, not Azure | out of scope (learner decision in AGENTS.md) |
| S43 | Rules of the project (section 6): the verdict is code; UNKNOWN beats a guess; a claim is not evidence; identity is a gate; quarantine; copies count once; access in retrieval; every fact dated; humans approve; research companies, not people | Rules 1 to 7 and 9 are in code and tests (`app/site/rules.py`, `guardrails.py`, `gates.py`, `facts.py`, `policy_lib.py`, `decisions.py`). Rule 8 is partly built (28 Nov): each fact carries `as_of` and `stale` (`facts.flag_stale`, `tests/test_site_freshness.py`). The decay curve is not built, and a stale flag does not yet change a verdict. Rule 10 is held by the schema (DESIGN section 8) | partly |
| S44 | Real-vendor gold set: 10 vendors by 8 fields, hand-checked with URL and date (M2 and M6) | Not built: needs live research and hand-checked URLs. `code/data/gold_set_template.json` is the shape to fill | out of scope (live work, the learner's own) |

Decision rule for this layer: the site's outcome vocabulary (BLOCKED, CONDITIONAL, READY) is the public output (ADR-005). The v1 requester-based graph stays as it was. Verdicts in the site layer come from `rules.py`, never from a model (ADR-007).

**Decision on live items (27 Nov open-items pass).** The live items on the site page are **out of scope for the reference**: live web search through Tavily or another paid search, the live LLM router and grader, the live policy answers, the queue (Redis and RQ), the UI, live eval runs and the LLM judge. Reason: each needs a paid service, a running stack or a labelled human set, and none can be run offline in this repo. Their rows above keep the reason. The reference builds the parts that run offline: the policy library loader (`app/policy/loader.py`, behind `VENDOR_POLICY_OWNER`) and the page cap in `run_checks` (`app/research/check.py`). Whether to build the live items is the learner's decision.


## 1. Problem framing

- **The ask:** "Can our support team use this AI tool with customer data?" A support team wants to adopt an AI vendor. Before any customer data goes in, the vendor must be checked against the company's own requirements and against what the open web says about them.
- **Who asks and who signs:** the requester (a support lead) submits the vendor, the requirement list and yes/no answers to the controls. A reviewer (security or privacy) signs off. The output is a **review file**: findings with citations, open-web checks with quotes, a risk level and drafted questionnaire answers. A human signs. The system never approves on its own.
- **What good looks like:** every "met" or "verified" carries a quote the reviewer can open. Anything the system cannot prove is "unknown", and unknown counts as medium risk, so a human looks at it. A high-risk review is never marked low. The requester cannot approve their own review, and the reviewer approves exactly the content they read.
- **Not in scope:** legal or contract advice, sending questionnaire answers to a vendor, a user interface (the code is an API), automatic approval of any level, and monitoring of a vendor after approval.

## 2. Requirements

**Functional**

- F1. Accept a vendor, a requirement list (unique ids) and answers keyed by requirement id and control. Reject duplicate ids and unknown answer values (422).
- F2. For each must-have requirement, ask the policy store for the requester's own clauses and have a model answer as JSON. A `met` or `not_met` without a valid clause citation is `unknown` (Agent B).
- F3. Rules first, LLM second. A decided rule stands. A `not_met` from either side wins. The model fills only what the rules leave unknown (ADR-003).
- F4. The router decides whether open-web checks run, from the vendor's domain and the requirement categories. No model is used.
- F5. Open-web checks run through Agent C's `run_checks`: trusted domains only, dated within 24 months, quotes kept only when verbatim. Stops at the search cap or the clock, and says which.
- F6. Two graders, one model call each, check a `met` policy answer and a `verified` vendor check against their own quotes. A reply that is not valid JSON counts as not supported (fail closed), so the answer becomes `unknown`.
- F7. Risk level in Python: high, medium or low (section 4). Approval is needed for medium and high, and always when the research was stopped by a budget.
- F8. Medium and high reviews pause with `interrupt()`. A reviewer's decision is accepted only if it passes the gate (ADR-002). A refused decision keeps the review paused and says why.
- F9. The API takes identity from `X-User-Id` only. Reads are for the requester and configured reviewers. Decisions are for configured reviewers, never the requester.
- F10. Questionnaire drafts are built only from citations. A finding with no citation gets `needs_evidence` and an empty draft.

**Non-functional (targets, not measured yet)**

| Area | Target | How it is measured |
|---|---|---|
| Latency | p95 at or below 45 s for one review with 4 searches | live run, P7 |
| Cost | at or below US$0.05 per review in model tokens, plus search credits for 4 searches | token counts times price sheet, P7 |
| False approval | `false_approve_rate` = 0 on 20 labelled reviews (expected medium or high, got low) | `score_reviews`, P7 |
| Accuracy | at least 0.90 risk-level agreement on the same set | `score_reviews`, P7 |
| Freshness | 100% of verified checks cite sources inside the 24-month window | by construction in `run_checks`; tested by Agent C |
| Reliability | one failed search does not fail the run; a refused decision does not lose the pause | `_SafeSearch`; `test_refusals_keep_review_paused...` |
| Retention | nothing written to disk; reviews live in process memory and are lost on restart | code review |
| Secrets | names only in `.env.example`; errors record exception type names, never values | code review |

## 3. What we reuse from Trip Buddy and the earlier projects

| Part | Here | Status |
|---|---|---|
| `api/core/llminfo.py` (`ChatAnthropic` through the Azure base URL, `_env`, `ValueError` when config is missing) | `app/core/llminfo.py`: `get_llm`, `get_embeddings`; read at call time; no fallback answer | reused, changed (no `enquire_llm`; no hard-coded reply) |
| `build_trip_graph(checkpointer, store)` factory | `build_review_graph(...)`: model, stores, search client, budget, `as_of` and checkpointer injected | reused (pattern) |
| `interrupt()` plus `Command(resume=...)` approval | `graph/approval.py`; a refused decision loops back to the pause instead of raising | reused, changed |
| Booking payload hash with `hmac.compare_digest` | `gate.payload_hash_of` over findings, checks and risk | reused, changed (no timestamps) |
| `X-User-Id` → `get_current_user` | `api.py`: `caller()` dependency, 401 when missing, 404 for another user's review | reused, changed |
| Pydantic contracts | `app/schemas.py` (shared, read-only) | reused |
| p06 `budget.expired`, verdicts in code | `run_checks` (Agent C) owns the budget; `compute_risk` owns the level | reused (pattern) |
| p06 keyed fake model and JSON reply parsing (ADR-004) | `tests/fakes.py::RoleFakeModel`: one `GenericFakeChatModel` per role; `router.py::parse_grade` | reused, changed (routes by role, not by prompt key) |
| Hybrid RRF retrieval, `eval_rag.py` | not used here; the policy store is Agent B's BM25 store | not used |
| Postgres checkpointer, `BaseStore` | not used in v1: `MemorySaver`. Listed as a P8 gap | not used |
| `Send` fan-out (p06) | not used: at most 4 checks, run in one call | not used |

## 4. Decisions and trade-offs

| Decision | Alternatives | Chosen | Why |
|---|---|---|---|
| Orchestration | CrewAI agents; one function | LangGraph `StateGraph` with conditional edges (ADR-001) | Typed state, `interrupt()` and a checkpointer in one place; the path can be tested |
| Who decides whether research runs | an LLM; code | code, from domain and categories (`route_research`) | The same input always gives the same path; testable |
| Requirement match | model only; average of rules and model | rules first, then model for the rest; `not_met` wins (ADR-003) | A requester's "no" and a policy's "not met" must not be overruled |
| Trust in a model's "met" | accept it; re-ask the model | a grader checks the quote against the claim; failure is `unknown` | Catches a real quote that does not support the claim |
| Risk rule | model-written level; weighted score | high if any must-have `not_met` or check `contradicted`; medium if any `unknown`; else low | One line a reviewer can read |
| Missing must-have finding | ignore; medium | medium (treated as unknown) | Fail closed |
| Approval binding | review id only; hash of everything | hash of findings, checks and risk (ADR-002) | Decision applies to the content read; re-runs do not break it |
| Refused decision | raise out of the graph; re-pause | re-pause with the reason (`approval_error`) | Raising would replay the bad answer on every retry |
| Identity | body field; header | `X-User-Id` header only; extra body fields rejected | Invariant: user id never comes from the model or the body |
| Storage | Postgres now; memory | memory in v1 | The app is a starter; the durable store is P8 |
| Evidence in offline mode | keyed fake answers; empty evidence | empty evidence, `NullChatModel` replies `{}` | Nothing is invented; the review pauses |
| Model | Azure OpenAI chat; Azure Haiku | Azure AI Foundry Claude through `ChatAnthropic` | The learner's stack and the Trip Buddy helper |

## 5. Architecture

```mermaid
flowchart LR
    R["POST /reviews<br/>X-User-Id"] --> I["intake<br/>validate, record user"]
    I --> P["policy_answers<br/>answer_requirement per must-have<br/>+ policy grader if met"]
    P --> M["rule_match<br/>match_requirement, combine<br/>route_research"]
    M -->|"route: research"| V["vendor_checks<br/>run_checks + check grader"]
    M -->|"skip"| K["risk_level"]
    V --> K
    K --> Q["questionnaire<br/>draft_questionnaire"]
    Q --> A{"needs approval?"}
    A -->|"no"| F["finish"]
    A -->|"yes"| H["approval<br/>interrupt()"]
    H -->|"refused: pause again"| H
    H -->|"decided"| F
    F --> O["RiskReview JSON"]
```

Components (all under `code/app/`):

- `api.py`: FastAPI app, built once at start-up. `config.py`: env settings and fail-fast checks. `gate.py`: `decide`, `payload_hash_of`.
- `core/llminfo.py`: `get_llm`, `get_embeddings`. `graph/offline.py`: `NullChatModel`.
- `graph/state.py`, `nodes.py`, `router.py`, `research.py`, `risk.py`, `finish.py`, `approval.py`, `orchestrate.py`.
- Other agents: `policy/` (answer, store), `matcher/` (rules), `questionnaire/` (drafts), `research/` (checks, search, catalog), `evaluation/` (scoring), `starter/` (offline run).

**Deployment (Azure Container Apps path, not built in this batch).** Build the image from `code/` with `deploy/Dockerfile` (python:3.12-slim, non-root user, health check on `/health`). Push it to Azure Container Registry. Run it on Container Apps (Consumption plan) with one revision and a minimum of one replica, so an approval is never lost to scale-to-zero while a review is paused in memory. Put secrets (`AZURE_API_KEY`, `TAVILY_API_KEY`) in Key Vault and reference them from the app as secrets; no key goes in the image or the repo. Use a managed identity to read Key Vault. Ingress is internal-only behind the company gateway, which sets `X-User-Id` from the real sign-in. No Bicep in v1: the deploy steps are the P8 item in `PHASES.md`, and the learner chooses the tooling then.

## 6. State and contracts

**Graph state** (`graph/state.py`, plain JSON-safe values; keys differ from node names because LangGraph rejects collisions):

| Key | Written by | Type |
|---|---|---|
| `user_id`, `review_id` | intake (from run config) | str |
| `vendor`, `requirements`, `answers` | intake | dict, list, dict |
| `policy_findings` | policy_answers | list of Finding dicts |
| `route_research`, `route_reason` | rule_match | bool, str |
| `findings` | rule_match | list of Finding dicts |
| `checks`, `research_errors`, `stopped_reason` | vendor_checks | list, list of type names, str or None |
| `risk`, `needs_human_approval` | risk_level | str, bool |
| `drafts` | questionnaire | list of QuestionnaireItem dicts |
| `approval_status`, `reviewer_id`, `approval_error` | approval | str, str or None, str or None |
| `review` | finish | RiskReview dict |

**Pause payload** (`interrupt()` value, returned to the caller): `kind` ("approval"), `review_id`, `risk_level`, `stopped_reason`, `payload_hash`, `refused` (the last refusal or null), `review` (the whole review as JSON).

**API** (`api.py`; all routes need `X-User-Id`):

| Route | Body | Success | Errors |
|---|---|---|---|
| `POST /reviews` | `{"vendor": {...}, "requirements": [...], "answers": {"R1": {"encryption": "yes"}}}` | 200 `{"status": "complete" \| "paused", ...}` | 401 no header; 422 invalid request (including extra fields) |
| `GET /reviews/{id}` | none | 200 stored response | 404 when missing or not visible to this user (same answer) |
| `POST /reviews/{id}/resume` | `{"decision": "approved" \| "rejected", "payload_hash": "<64 hex>"}` | 200 `complete` (a refused decision is 409, and the review stays paused) | 403 not a reviewer; 403 the requester; 409 not paused, or refused (the reason is in `detail`); 422 invalid |
| `GET /health` | none | 200 `{"status": "ok", "mode": ...}` | none |

**Example request** (fictional vendor; sent with `X-User-Id: requester-asha`):

```json
{
  "vendor": {"vendor_id": "v-cobalt", "name": "Cobalt Pay Ltd (fictional)",
             "domain": "cobalt-pay.example.test", "service_description": "Fictional card payments"},
  "requirements": [
    {"requirement_id": "R1", "text": "Card data is encrypted at rest", "category": "security",
     "must_have": true, "controls": ["encryption"]},
    {"requirement_id": "R2", "text": "No unresolved licence suspension", "category": "licence",
     "must_have": true, "controls": ["no_suspension"]}
  ],
  "answers": {"R1": {"encryption": "yes"}, "R2": {"no_suspension": "no"}}
}
```

**Example response** (paused, because R2 is `not_met`, so the risk is high): `{"review_id": "<uuid>", "status": "paused", "approval": {"kind": "approval", "risk_level": "high", "payload_hash": "<64 hex>", "refused": null, "review": {...}}}`. The reviewer then posts `{"decision": "approved", "payload_hash": "<the hash above>"}` to `/reviews/<uuid>/resume` as a different user listed in `VENDOR_REVIEWER_IDS`.

## 7. Data and memory

| Data | Where | Lifetime | Scope |
|---|---|---|---|
| Request (vendor, requirements, answers) | graph state | until the review finishes or the process stops | requester |
| Review responses | `records` dict in `create_app` | process lifetime | requester and configured reviewers |
| Graph checkpoints (paused reviews) | `MemorySaver` | process lifetime | thread id = review id |
| Policy clauses | Agent B's `InMemoryPolicyStore` (filtered by `user_id` before ranking) | empty in the API in v1 | per user |
| Trusted domains | `research/trusted_domains.json` (fictional list; config re-exports it) | files in the repo | shared |

- **User scope:** every policy query filters on `user_id` from the run config. The reviewer list is a comma-separated environment variable, not an identity provider. A reviewer can read every review; that is the v1 model.
- **Retention:** nothing is written to disk. A restart loses every review. This is acceptable for a starter and a hard gap for production (section 12).
- **Sensitive content:** a review holds policy quotes and vendor names. Logs must not print the review body. Only exception type names are logged or stored.

## 8. Security and isolation

- **Identity:** `user_id` comes from `X-User-Id` through the API, then the run config. It is never a model output and never a body field (`extra="forbid"` on both request models).
- **Owner checks:** a review not visible to the caller returns 404, the same as a missing review, so ids cannot be probed.
- **Self-approval:** the API refuses a requester's own decision (403). The gate refuses it again (ADR-002), so the check does not depend on the API.
- **Approval binding:** the decision must carry the hash shown in the pause. A changed review cannot be approved on an old hash.
- **Model output is data:** graders and policy answers return JSON. A reply that does not parse is `unknown`. A grader can only downgrade a verdict, never raise one.
- **Quotes:** the policy answer's citations are slices of the stored clause text (`lead_sentence`). Web quotes must appear verbatim in the hit text (`is_verbatim`). Neither comes from a model's free text.
- **Untrusted web text:** search hits count only when dated, inside the window and on a trusted domain. A hit cannot change the router, the risk rule or the approval.
- **Tools:** the graph calls the search client and the model. It does not fetch arbitrary URLs in v1. Search results are not fetched, so there is no SSRF path in this batch. If a fetch step is added, it needs the guard from p06 section 12.
- **Secrets:** names only in `.env.example`. `TavilySearchClient` and `get_llm` raise with the variable names, never the values.
- **Identity gap:** `X-User-Id` is trusted as sent. The gateway must authenticate the user. The app does not.

## 9. Failure modes

| Failure | Handling | Proof |
|---|---|---|
| Bad request (duplicate requirement id, empty list, unknown answer value) | 422 (intake raises `ValueError`; pydantic rejects the body) | Not tested in this batch; API test in P6 (`tests/test_api.py`, learner) |
| Missing user id in the run config | `ValueError` before any node runs | `_config` in `orchestrate.py`; learner test |
| Policy store returns no clauses | unknown with rationale; no model call | `test_low_risk...` (store empty) |
| Model replies with bad JSON for a policy answer | unknown (Agent B) | Agent B's `test_policy.py` |
| Policy answer is `met` but the grader refuses | unknown; medium; paused | `test_met_policy_answer_becomes_unknown_when_grader_refuses` |
| Grader call raises | `grade.supported` false, reason is the type name | `_ask` in `router.py`; learner test in P2 |
| A search raises | `_SafeSearch` gives no hits, records the type name; the check is unknown | Not tested in this batch (P3 learner test) |
| Search cap reached | `run_checks` records `search cap`; the review shows it; approval needed | `tests/test_research.py::test_search_budget_stops_the_run_and_says_so`; the review-level stop is a P3 learner test (`tests/test_budget.py`, not in this batch) |
| Wall-clock limit reached | `run_checks` records `wall-clock limit`; approval needed | `tests/test_research.py::test_wall_clock_limit_stops_the_run_and_says_so` |
| Vendor domain not a hostname | research skipped; the reason is in `RiskReview.notes` | Not tested: `test_low_risk...` covers only the category skip |
| Contradicted check | high risk | `tests/test_risk.py::test_a_contradicted_check_is_high_even_when_findings_are_met` |
| Requester approves their own review | 403 at the API; `decide` refuses; the pause is kept | `test_refusals_keep_review_paused...`; `test_gate.py` |
| Wrong payload hash | refused with a reason; pause kept | `test_refusals_keep_review_paused...`; `test_gate.py` |
| Review decided twice | refused: already decided | `test_a_review_is_decided_only_once` |
| Restart of the process | reviews and paused graphs are lost | by design in v1 (section 12) |
| Two decisions at the same time | not handled: no lock on a thread | open (section 12) |
| Policy store raises during retrieval | the exception reaches the run and the review is not created (422 or 500); no partial review is stored | not tested; add a store-failure test in P1 |
| A reviewer decides a review that is not paused | 409 before the graph is called | P6 learner test |
| Process restarts while a review is paused | the pause is lost and the id returns 404 | by design in v1 (section 12, item 5) |
| Another user reads a review | 404 | P6 learner test |

## 10. Evaluation plan

**Offline (pytest, no network, no keys).**
- `tests/test_graph_flow.py` (7 tests): contract order with and without research; low-risk review finishes without a pause; high-risk review pauses and does not finish; a met policy answer stands when its grader supports it; the same answer becomes unknown when the grader refuses (medium, paused); a valid reviewer approves; refusals keep the pause until a valid reviewer.
- `tests/test_gate.py` (6 tests): requester refused; wrong hash refused; valid reviewer approves; hash ignores the timestamp and changes with findings; a decision is recorded once; a low-risk review needs no decision.
- `tests/test_risk.py` (8 tests): low when all findings are met and checks verified; high for a must-have `not_met` or a `contradicted` check; medium for an unknown or missing must-have or an unknown check; a budget stop needs approval even when the level is low; a finding outside the must-have set does not change the level.
- Agent B's and Agent C's tests cover the policy answer, the matcher, the questionnaire, search parsing, verdict rules and scoring.
- Learner tests planned in PHASES.md: config, graders (bad JSON), budget stop reasons, API owner checks.

**Live evals (P7, not run).**

| Metric | How | Target (not measured) |
|---|---|---|
| `false_approve_rate` | `score_reviews` on 20 labelled fictional reviews (expected medium or high, got low) | 0 |
| Accuracy | risk level matches the expected level | at least 0.90 |
| Unknown rate | must-have findings that end `unknown` | reported, no target |
| Grader refusal rate | `met` answers the grader refuses, and checks it refuses | reported; a high rate means the grader or the policy prompt needs work |
| Latency | wall-clock per review, p50 and p95 | p95 at or below 45 s |
| Cost | input and output tokens times price, plus search credits | at or below US$0.05 |

## 11. Cost and latency budget

Estimates only. Replace with measured numbers in P7.

| Step | Calls per review | Input tokens (est.) | Output tokens (est.) | Notes |
|---|---|---|---|---|
| Policy answer | one per must-have requirement (M) | about 700 | about 120 | clauses capped at top 4 |
| Policy grader | one per `met` policy answer (at most M) | about 350 | about 60 | only when a policy answer is `met` |
| Check grader | one per `verified` check (at most 4) | about 350 | about 60 | only when a check is `verified` |
| Searches | at most 4 | n/a | n/a | search credits, not tokens |

- **Worst case with M = 7** (the fixture's seven must-haves, REQ-01 to REQ-07): 7 + 7 + 4 = 18 model calls, about 8,750 input and 1,500 output tokens, and 4 searches. The offline Cobalt Pay run makes the same 18 calls (7 policy answers, 7 policy grader calls, 4 check grader calls); they are scripted, so no tokens are spent. Offline with an empty policy store: zero model calls.
  - *Review pass note:* M is 7, not 6, to match `tests/fixtures/requirements.json`. Totals recomputed: 7 × 700 + 7 × 350 + 4 × 350 = 8,750 input; 7 × 120 + 7 × 60 + 4 × 60 = 1,500 output.
- **Cost per review** = input tokens × input price + output tokens × output price + searches × credit price. Prices come from the Azure price sheet on the run day.
- **Latency (estimate):** sequential model calls at 2 to 4 s each; a worst case of 18 calls is 36 to 72 s, above the 45 s p95 target. Parallel policy answers (not built) would cut this. That is a P8 option.

## 12. Open questions

1. **Skipped research is a low-risk outcome.** If the vendor domain is not a hostname, or no must-have requirement is in a research category, the review can come out low with no open-web evidence. Options: treat a skipped research as medium; or require a category match. Decide before any live use.
   - Decided 28 Nov: reference default; learner may change. Code unchanged: a skipped research still comes out low, and the notes say so. Live use should treat it as medium (see the learner's choice before any live run).
2. **Self-declared "met" alone is accepted.** Decided 28 Nov: reference default; learner may change. Kept as ADR-003 says. A citation is required only in the learner's high-impact categories, which are not chosen in the reference. A rule `met` with no policy citation is `met` (ADR-003). For high-impact categories, consider requiring a citation or a verified check.
3. **Call order.** The contract calls the model for every must-have requirement, even when the rules decide. Skipping the call changes the node contract. Lead to confirm.
   - Decided 28 Nov: reference default; learner may change. Keep the call for every must-have requirement, so the node contract does not change.
4. **Contract requests, resolved in the review pass (26 Nov 2026):** (a) `RiskReview.notes` now carries the route reason and each search error's type name (`graph/finish.py::_notes`). (b) The offline starter passes `as_of`. (c) The policy answer prompt starts with `[POLICY ANSWER]`, and the test fake routes on it.
5. **Persistence.** Reviews and paused graphs are in memory. Move both to Postgres (the Trip Buddy checkpointer and a review table keyed by `user_id`). Until then, a restart loses paused reviews.
   - Decided 28 Nov: reference default; learner may change. Out of scope for the reference (live infrastructure, see the scope decision above). The in-memory store stays, and a restart loses paused reviews.
6. **Concurrent decisions.** Two reviewers can decide the same review at the same moment. A row lock or a thread lock is needed in a durable store.
   - Decided 28 Nov: reference default; learner may change. Out of scope for the reference until a durable store exists; the row lock belongs with item 5.
7. **Reviewer access.** A reviewer reads every review. A real model needs roles per vendor or per business unit, from the identity provider.
   - Decided 28 Nov: reference default; learner may change. Out of scope for the reference: the identity provider is live. The reference keeps the `reviewer_ids` list from `app/config.py`.
8. **Policy loading in the API (closed in part, 27 Nov).** `app/policy/loader.py` loads the data pack's policies for the owner named in `VENDOR_POLICY_OWNER`. Only current, trusted, unflagged chunks load, so the untrusted chat export and the archived 2025 policy are never loaded. With the variable unset the API still starts with an empty store, so live reviews stay medium or high until an owner is set. Open: which owner, and whether all reviewers share one library (item 14).
9. **Wall-clock scope.** Decided 28 Nov: reference default; learner may change. The overall deadline is a P8 item and needs live calls, so it stays open. `run_checks` applies the clock to the research step only. The policy answers and graders have no timeout here. Set an HTTP timeout on the client and an overall deadline in P8.
10. **`max_pages` (closed 27 Nov).** Each hit `run_checks` reads counts as one page. The run stops with `STOP_PAGE_CAP` ("page cap") before a search once `pages_used` reaches `max_pages`, and the checks not run come back "unknown". Test: `tests/test_research.py::test_page_cap_stops_the_run_and_says_so`. No page is fetched in v1, so the count is hits read, not HTML downloaded.
14. **Shared policy library (open, 27 Nov).** Decided 28 Nov: reference default; learner may change. Each part keeps its own copy of the shared modules (schemas, policy loader, research helpers), so each part runs on its own. No shared package. The cost is drift between copies, which the code README records. One library per owner stays the rule. Every policy search filters on `user_id`, so one library has one owner. Should the organisation's policies be shared with every reviewer (a fixed owner id that every search also reads), or should each team load its own? A shared library needs an access rule on each chunk (the `access` field in the data pack is not enforced in v1). The learner decides.
11. **The approval hash does not cover `notes`.** Decided 28 Nov: reference default; learner may change. Keep the hash over findings, checks and risk (ADR-002); the reviewer sees the notes but approves the three hashed parts. The pause shows the route reason and any search errors, but `payload_hash_of` hashes findings, checks and risk only (ADR-002). A reviewer approves those three, not the notes.
12. **A policy `not_met` is not graded.** Decided 28 Nov: reference default; learner may change. Keep it ungraded: a wrong `not_met` gives a false alarm, not a false approve. Only `met` goes to the grader (F6). A wrong `not_met` gives a false alarm (high risk), not a false approve, so it stays as it is.
13. **No API test in this batch.** Decided 28 Nov: reference default; learner may change. Partly closed (28 Nov, Phase A): `tests/test_access.py` tests `GET /me`, the 401 without a header, and the 422 when a body carries `groups`. The rest of the API test (owner 404, reviewer 403, resume) and the 422 path for duplicate requirement ids stay with the learner as `tests/test_api.py`.
15. **Retry limits (added 28 Nov, reference default).** Three attempts with backoff of 0.5 s and 1.0 s, so at most 1.5 s of sleep per call. Retried: timeouts, connection errors, httpx transport errors (search), and provider timeouts, connection errors, rate limits and 5xx (`llminfo.py::LLM_TRANSIENT`). Everything else fails at once. The live provider classes are not exercised offline. The learner may change the numbers.
16. **Stale threshold (added 28 Nov, reference default).** `DEFAULT_MAX_AGE_DAYS = 730`, the same 24-month window the vendor checks use. The value is not a site figure. A stale flag does not change any verdict yet. Open: should a stale PASS become NEEDS_REVIEW, and which evidence kinds get which max age.
17. **Who maintains the group roster (added 28 Nov).** Groups come from `VENDOR_USER_GROUPS`, a server-side list. In production they should come from the identity provider, and this is tied to item 7. The learner decides whether the roster stays in config or moves to a store.

## 13. Senior interview questions

1. **A requester answers "yes" to every control and the review comes out low. What is wrong, and what would you change?**
   *Hint:* a self-declaration is not evidence (ADR-003, open question 2). Say what the rule checks and what it does not. Propose a citation or a verified check for high-impact categories, and measure how many low results rest on self-declarations alone.
2. **The approval refuses the wrong hash, and the pause loops back to itself. Why not raise an error, and what could still go wrong?**
   *Hint:* a raise leaves the bad answer as the checkpoint's resume value, so every retry replays it (ADR-002). The loop works only if LangGraph delivers each new answer to the newest pause. That is untested here. Say how you would prove it in P5.
3. **The graders fail closed. What does that cost you, and what does a grader miss?**
   *Hint:* a grader that refuses a true claim sends the review to medium and to a human, so the cost is reviewer time. A grader from the same model family as the policy answer shares its blind spots, so both can accept the same wrong quote. Measure the refusal rate and the agreement with human labels before you trust either.
4. **The router skips research for a vendor with a malformed domain. Walk me through how that review could still reach low risk, and why that matters.**
   *Hint:* no checks means no "unknown" from checks, so the risk rule (which is spec-correct) can return low (open question 1). A missing check should not look like a clean vendor. Propose a medium floor or a flag the reviewer must see, and say which field of `RiskReview` would carry it.
