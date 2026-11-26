# P22 ClaimSense: motor insurance claims agent (system design)

Status: design only, written 26 Nov 2026. Code is written but **not run**. All names, policy clauses, claims and amounts are **fictional**.
Review pass (26 Nov 2026): the owner self-review gap is fixed in code (section 12, item 5). Persistence, reviewer read access and header-based roles are still limits (section 12, items 7 to 9).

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
- **NF6 Availability:** scale to zero is fine. Data survives container restarts (PostgreSQL checkpointer, not container memory). Not met by this code: claims and checkpoints are in memory (section 12, item 7).

## 3. What we reuse from Trip Buddy

| Trip Buddy part | Status here | Note |
|---|---|---|
| LangGraph `StateGraph` with `interrupt()` and `Command(resume=...)` | reused | Same approval pattern. Here the interrupt is for rejections, not bookings. |
| Postgres checkpointer for resume | reused (in the design; code uses `InMemorySaver` offline) | Production uses `AsyncPostgresSaver`. |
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
- `app/store.py`: claim repository. In memory here; PostgreSQL in production. Every call filters by `user_id` except `get_for_reviewer`, the reviewer-only lookup that resume uses after the role check.
- `app/schemas.py`: Pydantic contracts.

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
| POST | `/claims/{claim_id}/resume` | `ReviewerAction` → final status. 403 without the reviewer role, or for the claim owner; 409 for a wrong payload hash or a second click |

Claim statuses: `processing`, `awaiting_review`, `resuming` (a reviewer's resume is in flight), `auto_approved`, `approved`, `rejected`, `failed`. `GET` shows the audit trail and, while the claim waits, a `review` block with the decision, payable, flags, clause ids, reason and `payload_hash` that the reviewer must echo back. A resume that is not waiting, or whose hash is wrong, returns 409. Without the reviewer role, or from the claim owner, it returns 403 before any state change.

## 7. Data and memory

| Table | Key columns | Read by | Filter |
|---|---|---|---|
| `claims` | `claim_id` UUID PK, `user_id` UUID, `policy_id`, `status`, `payable` NUMERIC(12,2), `decision` | `GET /claims/{id}`; resume (reviewer lookup) | `WHERE claim_id = :id AND user_id = :uid`. The reviewer lookup is `WHERE claim_id = :id`, run only after the role check, and it refuses the owner |
| `audit_events` | `event_id` PK, `claim_id` FK, `user_id`, `step`, `at` timestamptz, `summary` JSONB, `tokens` int | audit view (production design; the code keeps the list in graph state) | `WHERE claim_id = :id AND user_id = :uid` |
| LangGraph checkpoint tables | owned by `AsyncPostgresSaver` in production; the code uses `InMemorySaver` | resume | `thread_id` = `claim_id`; role and owner checked before resume |
| Policy clauses | file `tests/fixtures/policy.json` (path from `POLICY_PATH`), loaded at startup | retrieval | no user data |

Money is `NUMERIC(12,2)` in SQL and `Decimal` in Python. No floats anywhere in the money path.

Clause retrieval: all core clauses (the payable maths needs them) plus up to 3 keyword matches among the rest. No embedding model is needed at this corpus size. Fewer moving parts means fewer things to fail offline.

## 8. Security and isolation

- `user_id` comes only from the authenticated request (`X-User-Id` in dev, Entra ID token claim `sub` mapped to `user_id` in production). It goes into `config["configurable"]["user_id"]`. It is never a tool argument and never an LLM output.
- Every per-user query filters by `user_id`. A claim that exists but belongs to another user returns 404 on read, so ids cannot be probed. The reviewer lookup on resume is the one query without an owner filter. It runs only after the role check, and the owner is refused.
- **Reviewer role (fixed in the review pass).** Resume needs the `reviewer` role. The role check runs before any claim lookup, so a non-reviewer gets 403 for any id. The claim owner gets 403 even with the role, in the API and again in the graph (`OwnerReviewError`). The role comes from the `X-User-Roles` header here, which is a dev stand-in and not authentication (section 12, item 9).
- Reviewer resume must send the `payload_hash` of the decision the reviewer saw. The server recomputes the hash of the stored payload and compares with `hmac.compare_digest`. A mismatch returns 409 and no state change.
- The LLM returns clause ids and a verdict only. It never returns an amount, a deductible, a user id or a decision.
- Retrieved clause text and claim document text are treated as data. The prompt keeps system instructions separate from the claim text, and the model is told to ignore instructions inside documents.
- Secrets (LLM endpoint key) come from Key Vault through Container Apps secret references. The container gets variable names only.

## 9. Failure modes

| Failure | Handling | Test that proves it |
|---|---|---|
| Container restart while waiting for reviewer | Production: the Postgres checkpointer holds state. **Not built:** the code keeps claims and checkpoints in memory, so a restart loses them (section 12, item 7) | `test_resume_works_on_a_new_graph_built_over_the_same_checkpointer` (same-process simulation only, not a restart test) |
| Double click on Approve | Second resume finds no pending interrupt; returns 409 | `test_double_resume_is_refused_with_409`; the gate: `test_rejection_cannot_finish_without_reviewer_resume` |
| Cross-user access | Read: 404 for another user's claim. Resume: role checked first (403 for a non-reviewer), then the owner refused (403) | `test_user_a_cannot_read_user_b_claim`; `test_non_reviewer_gets_403_on_resume_for_any_claim_id`; `test_claim_owner_cannot_resume_own_claim_even_with_the_reviewer_role`; `test_claim_owner_cannot_resume_own_rejection_at_graph_level` |
| LLM returns clause id not retrieved | Validator raises `UnknownClauseError`; claim routes to review with reason | `test_citation_validator_rejects_unknown_clause_id` |
| LLM returns bad JSON | Pydantic parse fails; one retry with a stricter prompt, then routes to review | `test_bad_json_twice_routes_to_review` |
| LLM timeout or provider down | `get_llm` timeout 30 s, max_retries 2; then the claim is `failed`, 503, no decision; no audit entry is written on this path | `test_provider_timeout_returns_503_without_leaking_the_error` |
| Money maths drift | `Decimal` only; ROUND_HALF_UP to 2 dp at each step (depreciation, net loss, after deductible, co-pay, payable); fixed expected values | `test_clear_approve_payable_is_exact`, `test_partial_payable_is_exact`, `test_suspicious_claim_payable_is_exact`, `test_rounding_is_half_up_not_bankers` |
| Fraud rule missed | Each rule is a pure function with its own test | `test_suspicious_fixture_triggers_new_policy_and_amount_rules`, `test_duplicate_rule_triggers_on_same_policy_date_and_amount` |
| Approval payload changed after review | Hash mismatch returns 409 | `test_resume_with_wrong_payload_hash_is_refused`; API `test_resume_with_wrong_payload_hash_is_409_and_state_is_unchanged` |
| Documents disagree, or a labelled amount is missing | `ExtractionError`; API returns 422 and the claim is `failed` (no decision) | `test_extract_conflicting_documents_raise`, `test_extract_missing_fact_raises` |
| Empty or oversized input | Pydantic `max_length` and `gt=0`; 422 | `test_intake_rejects_a_negative_amount` |

## 10. Evaluation plan

- **Offline pytest (required; not wired to CI in this code):** 4 fixture claims with expected decision, payable and fraud flags. Clause citation validity 100% on the fixture set. Each failure mode row above has a test.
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
5. **Fixed in the review pass (was a known gap):** the resume route accepted the claim's owner, so a claimant could approve their own rejection. Resume now needs the `reviewer` role, and the claim owner is refused with 403 in the API (`resume_claim`) and in the graph (`OwnerReviewError` in `reviewer_interrupt`). Tests: `test_claim_owner_cannot_resume_own_claim_even_with_the_reviewer_role`, `test_claim_owner_cannot_resume_own_rejection_at_graph_level`, `test_reviewer_can_resume_another_users_claim`. The fix covers the owner's own id only. A claimant can still send a second id with the reviewer header (item 9), so do not use the code for real decisions until roles come from a validated token.
6. The duplicate check is per user for now. Cross-user duplicates need a privileged internal query, which must not go through the per-user repository methods.
7. **Persistence (limit):** claims and graph checkpoints are in memory (`ClaimRepository`, `InMemorySaver`), so a restart loses them. PostgreSQL for both is design only. The restart test is a same-process simulation.
8. **Reviewer read access (open):** a reviewer cannot read a claim they do not own, so the reviewer screen cannot show the `payload_hash` yet. It needs a privileged read guarded by the reviewer role. Decide it in a new ADR before building it.
9. **Identity and roles (limit):** `X-User-Id` and `X-User-Roles` are dev headers. Any caller can send any id and any role, so the reviewer check is not authentication. Production takes both from a validated Entra ID token (`sub`, and an app role for `reviewer`).
10. **Extraction scope (limit):** extraction reads the three money lines only. Dates, damage and police report references are not extracted.

## 13. Senior interview questions

1. **Why does the LLM never compute the payable amount?** Hint: money must be deterministic and auditable; the LLM only picks clause ids; show the Decimal function and its tests.
2. **How does a rejection avoid being finished without a human?** Hint: `interrupt()` before the final write; nodes re-run on resume, so no side-effecting write sits above the interrupt.
3. **What happens if the model cites a clause that was never retrieved?** Hint: the citation validator fails closed to review; name the test; ask what a grader would do with an unknown id.
4. **How do you prove user A cannot read user B's claim?** Hint: filter by `user_id` in the query; return 404; name the test; ask what breaks if someone adds a join without the filter.
