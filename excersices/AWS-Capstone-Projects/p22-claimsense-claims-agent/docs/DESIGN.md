# P22 ClaimSense: motor insurance claims agent (system design)

Status: design only, written 26 Nov 2026. Code is written but **not run**. All names, policy clauses, claims and amounts are **fictional**.
Review pass (26 Nov 2026): the owner self-review gap is fixed in code (section 12, item 5). Persistence, reviewer read access and header-based roles are still limits (section 12, items 7 to 9).

Fix pass (27 Nov 2026): claims and graph checkpoints now live in SQLite, so a restart keeps waiting claims (ADR-007, section 12 item 7). The site's motor rules, scored fraud, three queues, policy check, normalisation, template letter and scorecard metrics were added as reference code with offline tests. Section 0 lists every item on the site page and its status.

Open-items pass (27 Nov 2026, second pass): the motor modules are wired into the graph (`graph/nodes_motor.py`, `graph/nodes_motor_route.py`, `graph/build.py`), with fake-reader tests. The override note is checked in the resume route. `GET /api/claims` lists the caller's own claims. `core/prices.py` and `deploy/teardown.sh` are written. Still open: the LLM document reader, the 20-claim labelled pack and scorecard runner, the portal, signed tokens (section 12, items 9 and 15).

## 0. Scope from the site page

Source: `balajiraghuram92.github.io/AWS-Capstone/claimsense-problem/` and `claimsense-solution/` (27 Nov 2026). Status: **covered** = reference code and offline test in `code/`; **added** = designed here with a phase and stage, code not written (live infrastructure, PDFs or a UI); **out of scope** = UI work, a paid service we cannot fake, or a learner decision in AGENTS.md (each with an ADR).

| # | Site deliverable or item | Where we cover it | Status |
|---|---|---|---|
| 1 | Scenario: about 1,200 claims a month, cost per claim, regulator audit trail | Audit list per node in `graph/nodes_*.py`; cost in `evals/scorecard.py` (`avg_cost_inr`) | covered |
| 2 | Motor terms: comprehensive vs third-party, own damage | `domain/policy_check.py` (`NO_OWN_DAMAGE_COVER`, clause TP-1) | covered |
| 3 | IDV is the cap on every payout | `domain/motor.py` `assess_claim` (`min(..., idv)`) | covered |
| 4 | Depreciation line by line (plastic 50%, metal by car age) | `domain/motor.py` `assess_lines`, `metal_rate`; DEP-1 bands are a FICTIONAL test table | covered |
| 5 | Zero depreciation add-on (ADD-ZD) | `domain/motor.py` `line_rate` with `zero_dep` | covered |
| 6 | Compulsory deductible 1,000 or 2,000 (DED-1) | `domain/motor.py` `deductible_for` | covered |
| 7 | Total loss above 75% of IDV pays IDV minus deductible (OD-3) | `domain/motor.py` `assess_claim`, `TOTAL_LOSS_RATIO` | covered |
| 8 | Surveyor's report is the source of truth for amounts | Survey lines enter as `MotorFacts.survey_lines` (`schemas_motor.py`) through the `DocumentReader` interface (`domain/readers.py`); the fake reader is `tests/fakes.py`; the LLM PDF reader is not written | added (LLM reader, stage F7.1) |
| 9 | FIR: drunk-driving note, different accident date | `fir_date` is read through `DocumentReader`; `FIR_DATE_MISMATCH` is scored in `graph/nodes_motor_route.py`; no node reads the drunk-driving note | added (LLM reader, stage F7.1) |
| 10 | SIU queue for suspicious claims | `domain/motor_route.py` `SIU_INVESTIGATION` (score 50 and above) | covered (graph wiring open) |
| 11 | Auto-approve limit: payable at or under 50,000 | `domain/motor_route.py` `choose_queue`; limit in `policy.json` `auto_approve_limit` | covered |
| 12 | Fraud score 25 to 49 goes to the adjuster, 50 and above to SIU | `domain/motor_route.py` `ADJUSTER_FROM`, `SIU_FROM` | covered |
| 13 | Late reporting after 7 days is a fraud signal | `domain/motor_fraud.py` `late_intimation` | covered |
| 14 | New policy: accident within 30 days of start | Detector `domain/fraud.py` `is_new_policy_claim`; points `EARLY_CLAIM` in `motor_fraud.py` | covered |
| 15 | Inflated estimate above 140% of surveyor | `domain/motor_fraud.py` `estimate_inflated` | covered |
| 16 | Repeat claimant: 2 or more in 12 months | `domain/motor_fraud.py` `repeat_claimant` (needs prior claim dates from the claims table) | covered |
| 17 | Rejections are never made on the AI's own | `motor_route.py` sends any REJECT recommendation to ADJUSTER_REVIEW; existing `decision.py` | covered |
| 18 | Fraud points chosen and explained | `POINTS` in `motor_fraud.py` with ADR-006 | covered |
| 19 | Garage watchlist (2 of 13 garages) | `garage_watchlist` in `tests/fixtures/policy.json` (G07, fictional); `WATCHLIST_GARAGE` scores 25 in `graph/nodes_motor_route.py`; the 13-garage table is not in this repo | covered (fixture list only) |
| 20 | Explainable money: every rupee traceable to a line and a clause | Line breakdown in `assess_claim`; clause ids on the verdict | covered |
| 21 | Grounded citations: an exclusion cites a real clause | `domain/citations.py` (existing, ADR-003) | covered |
| 22 | Pause and resume across a server restart | SQLite checkpointer and repository (`main.py`, `store.py`, ADR-007); `tests/test_restart.py` | covered (same-machine simulation) |
| 23 | Audit trail: who, when, what result | `domain/audit.py` (existing) | covered |
| 24 | Cost under Rs. 2 per claim | `core/prices.py` `cost_inr` (USD rates and FX rate are unchecked assumptions); `avg_cost_inr` in the scorecard | covered (check rates before quoting) |
| 25 | Latency under 30 s per claim | Timeout 30 s in `core/llminfo.py`; measurement is live | added (live measurement, stage 7.1) |
| 26 | OpenAI key never in code, images or Terraform state | Key Vault reference in `deploy/main.bicep`; Dockerfile has no key (`tests/test_deploy_files.py`) | covered |
| 27 | REST API to submit claims and fetch decisions | `app/api/claims.py`: create, get, resume and `GET /api/claims` (the caller's own claims only; cross-user test in `tests/test_motor_api.py`) | covered |
| 28 | M1 Domain and data: policy by number, prior claims in 12 months | `domain/policy.py` `load_policy` (policy by number); the repeat count runs in `graph/nodes_motor_route.py` `make_motor_fraud`, which reads the user's own claims on the policy from the repository and applies `repeat_claimant` (12 months) | covered: `tests/test_repeat_claimant_repo.py` (3 items: two in window flags, one in window plus one older does not, another user's claims do not count). The CLM-1018 example claim is not in any data pack, so it is not tested |
| 29 | M2 Document intake: PDF to typed JSON with an LLM | `domain/normalise.py` (dates, 24-hour time, rupees); `DocumentReader` interface with a fake (`tests/fakes.py`); the LLM PDF call is not written | added (LLM reader, stage F7.1) |
| 30 | M3 Agent: policy check, coverage, amount, fraud, routing | Each step is code; the motor path is wired in `graph/build.py` (`nodes_motor.py`, `nodes_motor_route.py`) and tested in `tests/test_motor_graph.py` | covered |
| 31 | M3 Skip steps that are pointless after a failed policy check | `route_after_motor_policy` (`graph/nodes_motor.py`) sends a failed policy check straight to `motor_fraud`; test `test_failed_policy_check_skips_coverage_and_the_amount` | covered |
| 32 | M3 acceptance: CLM-1001 auto-approved for 12,050; CLM-1014 rejection citing EXC-4; CLM-1019 to SIU | 12,050 and 70 points are tested; CLM-1014 and the full 20-claim set need the data pack | covered (in part) |
| 33 | M4 Pause and resume; overriding the AI needs a written note | `override_needs_note` is checked in `resume_claim` before `begin_resume` (400, no state change); test `test_override_without_a_note_is_400_and_the_claim_keeps_waiting` | covered |
| 34 | M4 REST API and a four-view portal | REST covered; the portal is UI | out of scope (UI) |
| 35 | M4 Customer letter generated after approval | `domain/letter.py` template (ADR-008) attached to `finish` for motor claims; `GET /api/claims/{id}` returns it as `letter` | covered |
| 36 | M5 Eval scorecard: route, recommendation, fraud precision and recall, payable, straight-through, cost, latency | `evals/scorecard.py`, tested in `tests/test_letter_and_scorecard.py` | covered |
| 37 | M5 One command prints the scorecard over 20 labelled claims | Runner not written; needs the 20 labelled claims | added (stage 7.1) |
| 38 | M5 Explain every wrong answer | `wrong_answers` in `evals/scorecard.py` | covered |
| 39 | M6 Containerise the API | `deploy/Dockerfile`, checked statically by `tests/test_deploy_files.py`; not built | covered |
| 40 | M6 Deploy to AWS with infrastructure as code | Azure Container Apps with Bicep (`deploy/main.bicep`, ADR-001) | out of scope (AWS to Azure: AGENTS.md) |
| 41 | M6 Secrets from a secrets store | Key Vault secret reference (`deploy/main.bicep`, existing test) | covered |
| 42 | M6 One-command teardown | `deploy/teardown.sh` deletes the resource group; written, not run (live step) | covered |
| 43 | Rubric: correctness 30%, architecture 25%, safety 20%, production 15%, communication 10% | Scorecard, ADRs, tests and this table | covered (judged by the learner) |
| 44 | Stack: OpenAI gpt-4.1-mini with temperature 0 | Claude Haiku on Foundry with `temperature=0` (ADR-005) | out of scope (learner decision: Azure AI Foundry) |
| 45 | Stack: ECS Fargate with Terraform | Container Apps with Bicep (ADR-001) | out of scope (learner decision: Azure) |
| 46 | Stack: SQLite | `store.py`, `SqliteSaver` (ADR-007) | covered |
| 47 | Stack: Streamlit portal | Not built | out of scope (UI) |
| 48 | Solution: embeddings with numpy cosine over 19 clauses | Keyword retrieval (ADR-004); embedding retrieval is not written | out of scope (learner decision in ADR-004; recall is a live eval) |
| 49 | Solution: fraud consistency LLM prompt | Severity mapping in `motor_fraud.py`; the LLM prompt is not written | added (stage 5.2) |
| 50 | Solution: CLI scripts (process, review, evals) and docker compose | Not written; `pytest` and the API are the entry points | added (stage 7.1) |
| 51 | Solution: the 19 interview questions | Four of the problem page's questions and four more are in section 13; the rest are on the solution page | added (partial) |
| 52 | Stretch goals (pick one) | Design only; the learner picks | added (design only) |

Counts (52 rows, after the open-items pass): covered 37, added 9, out of scope 6.


## 1. Problem framing

An insurer's claims desk receives a motor claim (a claim form plus supporting documents such as an invoice, a repair estimate and a police report). An adjuster must decide whether the policy covers the loss, cite the clause that decides it, calculate the exact payable amount, and check for fraud. A rejection must be signed off by a human reviewer.

ClaimSense does the reading, citing and arithmetic in code and with an LLM, then routes every rejection to a human. It also refuses to auto-approve anything above a threshold.

A good result: each decision cites real policy clauses, the payable amount matches a hand-checked Decimal calculation, every rejection waits for a reviewer, and every step is in an audit trail that a reviewer can read.

Who asks: a claims operations lead (the business owner), and the adjuster who uses the reviewer screen.

## 2. Requirements

### Functional

1. **F1 Intake:** accept a claim as a Pydantic model (policy id, incident date and description, vehicle class and age, claimed amount, documents with id, kind and text). Reject malformed input with a 422.
2. **F2 Extract:** read the labelled lines of each document (`Parts (covered)`, `Labour`, `Accessories (excluded)`) with a deterministic parser and return money facts. This code does not extract dates, damage or police report references (section 12, item 10).
3. **F3 Retrieve clauses:** retrieve policy clauses relevant to the claim from the policy's numbered clauses.
4. **F4 Coverage check:** the LLM returns JSON that names the clause ids that decide coverage and a verdict (covered, not covered, unclear).
5. **F5 Citation validator:** any clause id the LLM returns that is not in the retrieved set is rejected. The step fails closed (routes to review).
6. **F6 Payable calculation:** plain Python with `Decimal`: deductible, co-pay, sum-insured cap, depreciation on parts.
7. **F7 Fraud rules:** three deterministic rules (claim within 30 days of policy start; amount above 3 times the fixture median for the vehicle class; duplicate claim with the same policy, incident date and amount). An incident before the policy start is also flagged.
8. **F8 Decision:** auto-approve only when the verdict is covered, no fraud rule fires, no accessory is excluded, and the payable is at or below the threshold. Otherwise the claim goes to a human.
9. **F9 Reviewer interrupt:** every rejection and every review decision (including every fraud flag) pauses the graph with `interrupt()` until a reviewer with the reviewer role resumes it with approve or reject.
10. **F10 Audit trail:** each node appends an audit entry (step, timestamp, output summary, user id, tokens). This code keeps no input hash.
11. **F11 Tenant isolation:** a user only sees claims they own (`user_id` from the authenticated request). Resume is a reviewer action: a reviewer with the reviewer role may resume a claim they do not own, and the claim owner may never resume their own claim.

### Non-functional (with numbers)

- **NF1 Latency:** p95 under 6 s for auto-approve claims (1 LLM call); reviewer resume p95 under 300 ms (no LLM call on resume).
  > Review pass (26 Nov 2026): changed from 2 LLM calls to 1. Extraction is a parser, not an LLM call (D3).
- **NF2 Cost:** under US$0.02 per claim at Haiku-class pricing (1 LLM call, or 2 with a retry; under 6k input tokens total). Track tokens per claim in the audit trail.
  > Review pass (26 Nov 2026): changed from 2 to 3 calls to 1 or 2 calls, to match the code (section 11).
- **NF3 Quality:** Clause citation validity 100% on the offline fixture set (no unknown ids pass). Payable amount exact to the paisa on all 4 fixture claims.
- **NF4 Safety:** zero rejections that finish without a reviewer resume (checked by test).
- **NF5 Data retention:** claims and audit rows kept 7 years in production (a policy target, not built here). Fixture data is deleted after tests.
- **NF6 Availability:** one replica with the SQLite file on a persistent volume survives a container restart. Scale-out needs PostgreSQL (section 12, item 7).

## 3. What we reuse from Trip Buddy

| Trip Buddy part | Status here | Note |
|---|---|---|
| LangGraph `StateGraph` with `interrupt()` and `Command(resume=...)` | reused | Same approval pattern. Here the interrupt is for rejections, not bookings. |
| Postgres checkpointer for resume | changed | Code uses `SqliteSaver` on the same file as the claims (ADR-007). PostgreSQL is the production path. |
| `user_id` from `X-User-Id` then `Depends(get_current_user)` into `RunnableConfig` | reused | Same invariant. |
| Payload hash bound to approval (`hmac.compare_digest`) | changed | Applied to the claim decision payload, not a booking. |
| `get_llm()` / `enquire_llm()` in `core/llminfo.py` | changed | Provider-agnostic helper; tests inject a fake model. |
| Hybrid RAG (pgvector + FTS, RRF) | changed | Policy has about 30 clauses, so a keyword plus simple vector check is enough. Full RRF is not needed for this corpus. Recorded in ADR-004. |
| Money maths in plain Python | reused | Stricter here: `Decimal` only, no floats. |
| Azure Container Apps, Key Vault, managed identity | reused | Bicep instead of Terraform (see ADR-001). |
| Streamlit reviewer page | new here | Optional. Not built in this code, so nothing is tested for a UI. |

## 4. Decisions and trade-offs

| # | Decision | Alternatives | Chosen | Why |
|---|---|---|---|---|
| D1 | Hosting | ECS Fargate (course), AKS, App Service | Azure Container Apps | Matches learner's Azure path; scale to zero; ADR-001 |
| D2 | IaC | Terraform (course), Bicep, azd | Bicep | Learner's IaC choice in `TRIP_BUDDY_HANDOFF.md` |
| D3 | Who decides payable | LLM computes amount, LLM with tool, LLM reads amounts from documents | Python `Decimal` only; amounts read by a labelled-line parser (no LLM) | Money is never LLM output; the LLM only picks clauses and a verdict |
| D4 | Citation check | Trust LLM text, regex on text | Validate returned clause ids against retrieved set | Ids are checkable; a hallucinated clause fails closed; ADR-003 |
| D5 | LLM output format | `with_structured_output`, JSON text parsed to Pydantic | JSON text parsed to Pydantic | The fake model runs the same code path offline; ADR-002 |
| D6 | Retrieval | pgvector with RRF, Azure AI Search, keyword only | Core payable clauses always retrieved, plus up to 3 keyword matches | A policy is a few dozen clauses; a search service is not justified (AZURE_REPLACEMENTS.md is guidance only); ADR-004 |
| D7 | Human gate | Auto-reject with appeal, interrupt on every claim | `interrupt()` on every rejection and fraud flag | A human signs off every rejection (course requirement). The sign-off needs the reviewer role, and the claim owner cannot give it. |
| D8 | Auto-approve | Approve everything under a limit, approve on LLM verdict | Approve only if verdict covered, no fraud flag, no excluded accessory, payable at or under threshold | Two independent checks: LLM verdict and deterministic rules |
| D9 | Approval binding | Resume with any payload | Resume must match the decision payload hash | Reviewer approves exactly what was shown; `hmac.compare_digest` |
| D10 | Tenant key | Claim id only | `user_id` from request; every query filters by it | Cross-user reads are the main risk |

## 5. Architecture

```mermaid
flowchart LR
  U[Claimant or reviewer] -->|X-User-Id, X-User-Roles| API[FastAPI /claims]
  API --> G[LangGraph claim graph]
  G --> I[intake]
  I --> E[extract_documents]
  E --> R[retrieve_clauses]
  R --> C[coverage_check LLM]
  C --> V[check_citations]
  V --> P[calculate_payable Decimal]
  P --> F[check_fraud]
  F --> D{decide}
  D -->|auto approve| A[audit and finish]
  D -->|reject or flag| H[reviewer_interrupt]
  H -->|Command resume| A
  G -. checkpoints .-> CP[(Postgres checkpointer)]
  G -. audit rows .-> DB[(Claims and audit tables)]
```

Components:

- `app/main.py`: `create_app()` factory; fails fast when config is missing; mounts the router.
- `app/api/claims.py`: `POST /claims`, `GET /claims/{id}`, `POST /claims/{id}/resume`.
- `app/auth.py`: `get_current_user` reads `X-User-Id` (dev stand-in) and returns a `UUID`. `require_reviewer` reads `X-User-Roles` and returns 403 without the `reviewer` role (dev stand-in).
- `app/graph/`: `state.py` (TypedDict), `deps.py`, `nodes_intake.py`, `nodes_decision.py`, `nodes_review.py`, `build.py` (wiring).
- `app/domain/`: pure logic with no LLM in the money path: `money.py`, `fraud.py`, `decision.py`, `citations.py`, `policy.py`, `extract.py`, `coverage.py` (prompt and parse), `audit.py`.
- `app/core/llminfo.py`: `get_llm()` (ChatAnthropic, env config) and `enquire_llm()`.
- `app/store.py`: claim repository on SQLite (`:memory:` in tests, a file in the restart test). Every call filters by `user_id` except `get_for_reviewer`, the reviewer-only lookup that resume uses after the role check.
- `app/domain/` also holds the site's motor rules (fix pass): `normalise.py`, `motor.py`, `policy_check.py`, `motor_fraud.py`, `motor_route.py`, `letter.py`. `evals/scorecard.py` holds the metrics.
- `app/schemas.py`: Pydantic contracts. `app/schemas_motor.py`: `MotorFacts` and `SurveyLine`, what a reader returns.
- `app/domain/readers.py`: `DocumentReader` protocol and `read_motor_facts` (merges partial reads; disagreement raises `ExtractionError`). The fake reader is in `tests/fakes.py`.
- `app/graph/nodes_motor.py`: `motor_extract`, `motor_policy_check` (skips coverage and the amount when it fails), `motor_assess` (Decimal, line by line). `app/graph/nodes_motor_route.py`: `motor_fraud` (scored points) and `motor_route` (three queues, decision, payload hash with the queue bound in).
- `app/core/prices.py`: `cost_inr` (rates are unchecked assumptions).

## 6. State and contracts

Graph state is a `TypedDict` (LangGraph requirement) holding plain values. Pydantic models are used at the edges.

```python
class ClaimState(TypedDict, total=False):
    claim_id: str
    owner_id: str          # claimant: user_id of the request that created the claim, set at intake
    claim: dict            # validated ClaimIn, dumped
    facts: dict[str, str]  # money facts read from documents, as strings
    clauses: list[dict]    # retrieved clauses: id, text
    verdict: dict         # CoverageVerdict dumped (clause_ids, verdict, reason)
    payable: str           # Decimal as string, never float
    fraud_flags: list[str]
    decision: str          # auto_approve | reject | review
    reviewer: dict         # ReviewerAction dumped
    breakdown: dict[str, str]  # payable steps as strings
    excluded_total: str
    payload_hash: str          # binds the reviewer approval to the decision shown
    status: str
    audit: list[dict]
```

Key Pydantic models (in `app/schemas.py`):

- `ClaimIn`: policy_id (`MP-` and 4 digits), incident_date (date), incident_description (str, max 500), vehicle_class (str), vehicle_age_years (0 to 40), claimed_amount (Decimal, > 0, 2 decimal places), documents (1 to 10 `DocumentIn`: doc_id, kind `invoice`, `estimate` or `police_report`, text). Extra fields are refused, so a body cannot set `user_id`.
- `CoverageVerdict`: verdict (`covered`, `not_covered`, `unclear`), clause_ids (list[str]), reason (str, max 400 chars).
- `ReviewerAction`: action (`approve`, `reject`), note (str, max 500 chars), payload_hash (exactly 64 characters, the hash of the decision shown).

API (all require `X-User-Id`; resume also requires `X-User-Roles: reviewer`):

| Method | Path | Body or result |
|---|---|---|
| POST | `/claims` | `ClaimIn` → `ClaimOut` (`claim_id`, `status`, `decision`, `payable`). Status is `auto_approved` or `awaiting_review`; 422 for bad input, 503 if the provider fails |
| GET | `/claims/{claim_id}` | own claim only; 404 for another user's id (no existence leak) |
| GET | `/claims` | the caller's own claims as a list of `ClaimOut`. Another user's claims never appear (`tests/test_motor_api.py`) |
| POST | `/claims/{claim_id}/resume` | `ReviewerAction` → final status. 403 without the reviewer role, or for the claim owner; 409 for a wrong payload hash or a second click; 400 when the reviewer's action differs from `ai_recommendation` and the note is blank (checked before any state change) |

Claim statuses: `processing`, `awaiting_review`, `resuming` (a reviewer's resume is in flight), `auto_approved`, `approved`, `rejected`, `failed`. `GET` shows the audit trail and, while the claim waits, a `review` block with the decision, payable, flags, clause ids, reason and `payload_hash` that the reviewer must echo back. A resume that is not waiting, or whose hash is wrong, returns 409. Without the reviewer role, or from the claim owner, it returns 403 before any state change.

## 7. Data and memory

| Table | Key columns | Read by | Filter |
|---|---|---|---|
| `claims` | `claim_id` UUID PK, `user_id` UUID, `policy_id`, `status`, `payable` NUMERIC(12,2), `decision` | `GET /claims/{id}`; resume (reviewer lookup) | `WHERE claim_id = :id AND user_id = :uid`. The reviewer lookup is `WHERE claim_id = :id`, run only after the role check, and it refuses the owner |
| `audit_events` | `event_id` PK, `claim_id` FK, `user_id`, `step`, `at` timestamptz, `summary` JSONB, `tokens` int | audit view (production design; the code keeps the list in graph state) | `WHERE claim_id = :id AND user_id = :uid` |
| LangGraph checkpoint tables | `SqliteSaver` tables in the same file as `claims` (PostgreSQL in production) | resume | `thread_id` = `claim_id`; role and owner checked before resume |
| Policy clauses | file `tests/fixtures/policy.json` (path from `POLICY_PATH`), loaded at startup | retrieval | no user data |

Money is `NUMERIC(12,2)` in SQL and `Decimal` in Python. No floats anywhere in the money path.

Clause retrieval: all core clauses (the payable maths needs them) plus up to 3 keyword matches among the rest. No embedding model is needed at this corpus size. Fewer moving parts means fewer things to fail offline.

## 8. Security and isolation

- `user_id` comes only from the authenticated request (`X-User-Id` in dev, Entra ID token claim `sub` mapped to `user_id` in production). It goes into `config["configurable"]["user_id"]`. It is never a tool argument and never an LLM output.
- Every per-user query filters by `user_id`. A claim that exists but belongs to another user returns 404 on read, so ids cannot be probed. The reviewer lookup on resume is the one query without an owner filter. It runs only after the role check, and the owner is refused.
- **Reviewer role (fixed in the review pass, identity from a signed token since 28 Nov).** Resume needs the `reviewer` role from a verified bearer token (ADR-009). The role check runs before any claim lookup, so a non-reviewer gets 403 for any id. The claim owner gets 403 even with the role, in the API and again in the graph (`OwnerReviewError`). The `X-User-Id` and `X-User-Roles` headers are not read (section 12, items 9 and 15).
- Reviewer resume must send the `payload_hash` of the decision the reviewer saw. The server recomputes the hash of the stored payload and compares with `hmac.compare_digest`. A mismatch returns 409 and no state change.
- The LLM returns clause ids and a verdict only. It never returns an amount, a deductible, a user id or a decision.
- Retrieved clause text and claim document text are treated as data. The prompt keeps system instructions separate from the claim text, and the model is told to ignore instructions inside documents.
- Secrets (LLM endpoint key) come from Key Vault through Container Apps secret references. The container gets variable names only.

## 9. Failure modes

| Failure | Handling | Test that proves it |
|---|---|---|
| Container restart while waiting for reviewer | Claims and checkpoints are in SQLite, so a restart keeps them (ADR-007). One replica only until PostgreSQL | `test_waiting_claim_survives_a_restart` (same-machine simulation; a real restart is a live step) |
| Double click on Approve | Second resume finds no pending interrupt; returns 409 | `test_double_resume_is_refused_with_409`; the gate: `test_rejection_cannot_finish_without_reviewer_resume` |
| Forged role or user id header | Identity comes only from the signed token; the headers are not read | `test_forged_role_header_is_ignored`; `test_forged_user_id_header_is_ignored` |
| Expired, tampered, wrong-secret or missing token | 401 before any route logic | `test_expired_token_is_401`; `test_tampered_payload_is_401_even_with_a_reviewer_role`; `test_token_signed_with_another_secret_is_401`; `test_missing_and_malformed_tokens_are_401` |
| Secret unset or short | `create_app` raises `ValueError` at startup | `test_secret_must_be_set_and_long_enough` |
| Cross-user access | Read: 404 for another user's claim. Resume: role checked first (403 for a non-reviewer), then the owner refused (403) | `test_user_a_cannot_read_user_b_claim`; `test_non_reviewer_gets_403_on_resume_for_any_claim_id`; `test_claim_owner_cannot_resume_own_claim_even_with_the_reviewer_role`; `test_claim_owner_cannot_resume_own_rejection_at_graph_level` |
| LLM returns clause id not retrieved | Validator raises `UnknownClauseError`; claim routes to review with reason | `test_citation_validator_rejects_unknown_clause_id` |
| LLM returns bad JSON | Pydantic parse fails; one retry with a stricter prompt, then routes to review | `test_bad_json_twice_routes_to_review` |
| LLM timeout or provider down | `get_llm` timeout 30 s, max_retries 2; then the claim is `failed`, 503, no decision; no audit entry is written on this path | `test_provider_timeout_returns_503_without_leaking_the_error` |
| Money maths drift | `Decimal` only; ROUND_HALF_UP to 2 dp at each step (depreciation, net loss, after deductible, co-pay, payable); fixed expected values | `test_clear_approve_payable_is_exact`, `test_partial_payable_is_exact`, `test_suspicious_claim_payable_is_exact`, `test_rounding_is_half_up_not_bankers` |
| Fraud rule missed | Each rule is a pure function with its own test | `test_suspicious_fixture_triggers_new_policy_and_amount_rules`, `test_duplicate_rule_triggers_on_same_policy_date_and_amount` |
| Approval payload changed after review | Hash mismatch returns 409 | `test_resume_with_wrong_payload_hash_is_refused`; API `test_resume_with_wrong_payload_hash_is_409_and_state_is_unchanged` |
| Documents disagree, or a labelled amount is missing | `ExtractionError`; API returns 422 and the claim is `failed` (no decision) | `test_extract_conflicting_documents_raise`, `test_extract_missing_fact_raises` |
| Empty or oversized input | Pydantic `max_length` and `gt=0`; 422 | `test_intake_rejects_a_negative_amount` |
| Motor claim with no reader configured | `motor_extract` raises `ValueError`; the API answers 422 and marks the claim failed | `test_motor_claim_without_a_configured_reader_is_refused_with_422`; `test_motor_claim_without_a_reader_fails_fast` |
| Two documents disagree on a motor fact | `read_motor_facts` raises `ExtractionError` (422); the FIR date is kept separate so it is a fraud signal, not an error | `test_documents_that_disagree_on_a_field_raise_and_do_not_overwrite`; `test_fir_date_is_its_own_field_so_a_mismatch_is_a_fraud_signal_not_an_error` |
| Reviewer overrides the AI with no note | 400 before `begin_resume`; the claim stays `awaiting_review` | `test_override_without_a_note_is_400_and_the_claim_keeps_waiting` |
| Reviewer approves a different queue's claim | The queue is inside `payload_hash`, so a hash for ADJUSTER_REVIEW does not match SIU_INVESTIGATION | `test_payload_hash_binds_the_queue` |
| Reviewer approves a motor claim that failed the policy check | 400 before `begin_resume` (the claim stays `awaiting_review`); the graph raises `PolicyFailedApprovalError` as a backstop; reject is still allowed | `test_api_refuses_approval_of_a_policy_failed_claim_and_leaves_it_waiting`; `test_graph_refuses_approval_of_a_policy_failed_claim`; `test_the_guard_blocks_approval_only_when_policy_issues_exist` |
| Owner resumes own motor claim (reviewer token) | 403 at the route; `OwnerReviewError` in the graph | `test_owner_id_with_the_reviewer_header_is_refused_on_a_motor_claim`; `test_owner_cannot_resume_own_motor_claim_in_the_graph` |

## 10. Evaluation plan

- **Offline pytest (required; not wired to CI in this code):** 4 fixture claims with expected decision, payable and fraud flags. Clause citation validity 100% on the fixture set. Each failure mode row above has a test.
- **Labelled pack (built 28 Nov, offline):** `python -m app.scorecard` runs the 20 labelled motor claims through the graph with fakes and prints route, recommendation, fraud precision and recall, payable accuracy, straight-through rate, cost (Rs. 0.30 per claim on the fixed 2,500 in / 300 out estimate) and accuracy per outcome. Current result: 20 of 20 right. This shows the rules agree with the hand labels, not that a live model does.
- **Live evals (later, not built):** 30 labelled claims written by a claims adjuster (fictional), measuring decision agreement with the human label (target 90% on auto-approve and 100% on rejection sign-off, since every rejection is human-checked), and clause recall@5 against the labelled clause ids (target 0.9).
- **Judge check (later):** faithfulness of the `reason` text to the cited clause, on 20 answers, target 95%.

Offline tests use `GenericFakeChatModel` (scripted JSON text) and no network. Live numbers are not claimed anywhere until they are measured.

## 11. Cost and latency budget

| Item | Calls per claim | Tokens (est.) | Price basis | Cost per claim |
|---|---|---|---|---|
| Document extraction (labelled-line parser) | 0 | 0 | none | US$0 |
| Coverage check (JSON out) | 1 | 2,500 in, 300 out | Haiku-class list price | about US$0.004 |
| Retry on bad JSON (rare) | 0 to 1 | 2,500 in, 300 out | Haiku-class list price | about US$0.004 max |
| Python maths and fraud rules | 0 | 0 | none | US$0 |

Total about US$0.004 typical (one coverage call) and about US$0.008 worst case (two calls). Both assume US$1 per million input and US$5 per million output tokens. Check the current price before quoting it, since prices change. The code keeps tokens per audit entry (`tokens` field).
  > Review pass (26 Nov 2026): the extraction row was 1 LLM call and is now 0, because the parser makes no LLM call (D3). The totals changed from under US$0.01 typical and US$0.02 worst case to the figures above.

Latency p95 target: under 6 s for auto-approve (1 LLM call). Reviewer resume has no LLM call and targets under 300 ms.

## 12. Open questions

1. Threshold for auto-approve (fixture uses 50,000 in fictional currency units). Who sets it: business, not code.
2. Should the fraud median come from claims history per vehicle class? Fixture uses a fixed median for now.
3. Multi-currency: out of scope; all fixture amounts are in one currency.
4. Is a reviewer screen (Streamlit) enough for the demo, or does the team need a real queue? The Streamlit page is not built in this code, so nothing is tested for a UI.
5. **Fixed in the review pass (was a known gap; identity now from a signed token, item 15):** the resume route accepted the claim's owner, so a claimant could approve their own rejection. Resume now needs the `reviewer` role, and the claim owner is refused with 403 in the API (`resume_claim`) and in the graph (`OwnerReviewError` in `reviewer_interrupt`). Tests: `test_claim_owner_cannot_resume_own_claim_even_with_the_reviewer_role`, `test_claim_owner_cannot_resume_own_rejection_at_graph_level`, `test_reviewer_can_resume_another_users_claim`. The fix covers the owner's own id only. A claimant can still send a second id with the reviewer header (item 9), so do not use the code for real decisions until roles come from a validated token.
6. The duplicate check is per user for now. Cross-user duplicates need a privileged internal query, which must not go through the per-user repository methods.
7. **Persistence (fixed in the fix pass, ADR-007):** claims and graph checkpoints are in SQLite, so a restart keeps them. Limits: one replica, and the restart test is a same-machine simulation. PostgreSQL is design only.
8. **Reviewer read access (open):** a reviewer cannot read a claim they do not own, so the reviewer screen cannot show the `payload_hash` yet. It needs a privileged read guarded by the reviewer role. Decide it in a new ADR before building it.
9. **Identity and roles (closed 28 Nov, ADR-009):** the reviewer check reads a verified bearer token, so a caller cannot choose another id or role. The earlier limit, kept for the record: `X-User-Id` and `X-User-Roles` were plain headers, so any caller could send any id and any role and the reviewer check was not authentication. Now: a forged role or id header is ignored, and a different id with the reviewer header gets 401 without a valid token. Tests: `test_forged_role_header_is_ignored`, `test_forged_user_id_header_is_ignored`, `test_tampered_payload_is_401_even_with_a_reviewer_role`. Still open: a stolen token is valid until it expires (no revocation), and the secret is the trust root (Key Vault in deploy).
10. **Extraction scope (limit):** extraction reads the three money lines only. Dates, damage and police report references are not extracted.
11. **Graph wiring (closed in the open-items pass):** the motor path runs `motor_extract`, `motor_policy_check`, `motor_assess`, `motor_fraud` and `motor_route` and routes on the queue (ADR-006). The general path is unchanged. Test: `tests/test_motor_graph.py`.
12. **Override note in the API (closed in the open-items pass):** `resume_claim` calls `override_needs_note` before `begin_resume`. Test: `tests/test_motor_api.py`.
13. **Partly closed 28 Nov:** the 20 labelled claims are in `data/claims_pack.json` and the scorecard runner is `app/scorecard.py` (offline, fakes; labels computed by hand). Still not written: the LLM PDF reader (the interface and a fake exist), the drunk-driving note reader, the 19-clause policy wording, the portal, and live rupee rates (the price function exists with assumed rates). The teardown script is written and not run. The site asks for motor claims only, so the pack has no health claims.
15. **Signed tokens (decided 27 Nov: reference default; learner may change):** roles and ids come from an HMAC-SHA256 bearer token signed with `CLAIMSENSE_TOKEN_SECRET` (ADR-009, `app/auth.py`). Production replaces it with Entra ID tokens; the learner may change this choice.
16. **Reviewer may approve a policy-failed motor claim (closed 28 Nov):** the route answers 400 before `begin_resume` when a reviewer approves a claim with `policy_issues`, and the graph refuses it too (`approval_blocked_by_policy`). Tests: `test_policy_failed_approval.py`. Rejection is still allowed.
14. **Replicas (limit):** one SQLite file means one replica (ADR-007). Scale-out needs PostgreSQL.

## 13. Senior interview questions

1. **Why does the LLM never compute the payable amount?** Hint: money must be deterministic and auditable; the LLM only picks clause ids; show the Decimal function and its tests.
2. **How does a rejection avoid being finished without a human?** Hint: `interrupt()` before the final write; nodes re-run on resume, so no side-effecting write sits above the interrupt.
3. **What happens if the model cites a clause that was never retrieved?** Hint: the citation validator fails closed to review; name the test; ask what a grader would do with an unknown id.
4. **How do you prove user A cannot read user B's claim?** Hint: filter by `user_id` in the query; return 404; name the test; ask what breaks if someone adds a join without the filter.
5. **What does one claim cost, and how do you know?** Hint: calls times tokens times the Foundry price; the scorecard prints `avg_cost_inr` from the audit tokens; the price table is a stage, not a guess.
6. **How do you know the fraud check works?** Hint: each signal is a pure rule with its own test; CLM-1019 scores 70 by hand; precision and recall come from the labelled scorecard, which has not been run.
7. **Why does the LLM not calculate the amount, and what if it invents a clause?** Hint: depreciation and total loss are code (`motor.py`, tested to 12,050 and 239,000); unknown clause ids fail closed (ADR-003).
8. **Why is a rejection never automatic?** Hint: `motor_route.py` sends every recommended rejection to an adjuster; an override needs a written note (`override_needs_note`).
