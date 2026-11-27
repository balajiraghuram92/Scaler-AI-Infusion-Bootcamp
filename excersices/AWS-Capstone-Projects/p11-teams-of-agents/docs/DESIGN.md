# p11 Teams of agents: system design

Course: AWS AI Capstone, Project 11 (Finance Part 5), "Teams of agents". Written 26 Nov 2026.
Status: code written and read, **not run**. Every number marked "target" is unmeasured.

---

## 0. Scope from the site page

Source: the site's Sections 7 to 9 (`AWS-Capstone/finance-part-5-teams/index.html`). Status: **covered** = code and offline test; **doc** = design only; **out** = out of scope with the reason; **open** = not built, named so the learner can decide.

| Site item | Where we cover it | Status |
|---|---|---|
| 7.1 when a team is worth it (coupling test, four walls, evidence) | section 4 and ADR-001 | doc |
| 7.2 sequential pipeline | claims chain, `app/claims/graph.py` (P2 to P4) | covered |
| 7.2 orchestrator–worker | portfolio coordinator, `app/health/portfolio.py` (P9) | covered |
| 7.2 hierarchical | committee risk officer and chair over debate, `app/committee/` (P5) | covered |
| 7.2 peer-to-peer debate | committee debate (P5); fraud debate `app/claims/fraud_debate.py` (P11) | covered |
| 7.2 parallelization | portfolio run (P9); enrichment checks (P12) | covered |
| 7.2 evaluator–optimizer | health evaluator, one revision (P9) | covered |
| 7.2 contract-net bidding | `app/committee/contract_net.py` (P14): bids, award, and a seat may bid only for itself; offline with fake seats; not wired into the graph (live seats open) | covered (offline) |
| 7.2 real systems are hybrids; five-phase growth | this section and section 5 | doc |
| 7.2 architecture drill, style gallery, bidding simulations | interactive UI | out (UI) |
| 7.3 message passing vs shared state | state keys and audit trail in `ClaimState`, `HealthState` | covered |
| 7.3 handoffs carry a reason | fixed edges (ADR-005); each step is an audit event | covered |
| 7.3 settle a disagreement: hierarchy and policy | compliance before settle (P12); risk limits (P5) | covered |
| 7.3 negotiation and scoring (game-theoretic) | `app/committee/negotiation.py` (P14): half-gap concessions, cap in code, no agreement goes to review; scoring is `contract_net.award` | covered (offline) |
| 7.3 static vs dynamic control | static backbone; LLM picks only labels (`fraud_debate.py`) | doc |
| 7.3 mechanical problems get mechanical answers (rate limit) | `TokenBucket` (P13) | covered |
| 7.4 one correlation id, structured JSON events | `CallTrace` correlation id and `dump_events` (P13); audit events (P3) | covered |
| 7.4 OpenTelemetry export (Langfuse, Phoenix) | `app/core/otel_hook.py` (P14): audit events to span-shaped dicts, ids only; the live OTLP exporter needs a collector | covered (hook); live exporter open |
| 7.4 retry with backoff, fallback agent, graceful degradation | guard (P3); portfolio and enrichment degrade per row (P9, P12) | covered |
| 7.4 circuit breaker | `CircuitBreaker` (P13) | covered |
| 7.4 fallback agent (smaller model) | none | open |
| 7.4 retry only read-only; idempotency; checkpoint | write-once ledger and payload hash (P4) | covered |
| 7.4 compliance and risk fail closed | compliance check in settle (P12); risk gate (P5) | covered |
| 7.4 summarize first, sub-agent isolation | per-company pipelines (P9) and scoring prompt gets bands only | covered |
| 7.4 prompt caching | none; depends on provider caching | open |
| 7.4 model tiering, agent pruning, tool caching | one model per `get_llm()` (ADR-004) | open |
| 7.4 token budgets | `CallTrace(max_calls)` raises before the call (P13) | covered |
| 7.4 four test levels and invariant tests | unit, graph, adversarial and invariant tests in `code/tests/` | covered |
| 7.4 anti-patterns | section 9 failure rows | doc |
| 7.5 health analyzer: four agents, bands, rubric warning | `app/health/` (P9); site thresholds in `bands.py` | covered |
| 7.5 five companies in parallel with return_exceptions | `analyze_portfolio` (P9) | covered |
| 7.5 extension B evaluator with consistency check | `evaluate_scores` node (P9) | covered |
| 7.5 live yfinance data | fixtures instead (ADR-006); live adapter not written | open (live network) |
| 8.1 four lenses: fundamentals | `app/health/bands.py` reused as the fundamentals seat | covered |
| 8.1 technical seat (SMA, RSI, volatility, tilt) | `app/committee/seats.py` (P10) | covered |
| 8.1 sentiment seat (news filter) | none; needs a news feed | open (live data) |
| 8.1 macro seat (VIX, 10-year, S&P) | none; needs market data | open (live data) |
| 8.1 seats fan out in parallel into the PM | seats are functions only; not wired into the graph | open |
| 8.1 PM sizes the position (ACTION, CONFIDENCE, SIZE_PCT) | `app/committee/sizing.py` (P14): conviction times request, halved above the volatility limit, capped, rounded down; runs only when `CommitteeFlags.sizing` is on (`graph.py:98`), so the default chair path does not size; caps differ from the site (section 12, item 15) | covered (offline, flag off by default) |
| 8.1 risk officer: rules then LLM judgment | rules in `risk.py` (P5); LLM layer not built | open |
| 8.1 single-name cap 3%, volatility 60%, confidence 50 | 3% and 60% are `RiskLimits` in `app/committee/risk.py:19-20` (ADR-008). Confidence 50: the chair states `confidence` (`CommitteeChairVerdict`), and `apply_confidence_floor` in `risk.py` makes anything below 50 a PASS with `needs_review` (`chair.py`); on by default via `CommitteeFlags.confidence_floor` (28 Nov build pass, `tests/test_confidence_gate.py`) | covered |
| 8.2 committee lab in LangGraph | existing committee graph (P5) | covered |
| 8.3 walk-forward backtest, as-of dates, 0% weeks | `app/backtest/` (P10) | covered |
| 8.3 metrics: return, Sharpe, drawdown, hit rate, turnover | `app/backtest/metrics.py` (P10) | covered |
| 8.3 information ratio vs benchmark | none; no benchmark series in fixtures | open |
| 8.3 costs per trade | `cost_per_side` in metrics (P10) | covered |
| 8.3 dry run with random committee | `random_decide` (P10) | covered |
| 8.3 point-in-time data for every fetcher | harness passes `as_of`; live committee data is not point-in-time | open (live data) |
| 8.4 bull and bear on different model families | none; one provider (ADR-008) | out (AGENTS: Azure via ChatAnthropic) |
| 8.4 devil's advocate and neutral judge | `app/committee/devil_judge.py` (P14): devil names the weakest bull claim, judge returns BUY, HOLD or SELL, risk gate wins; standalone, not in the committee graph | covered (offline) |
| 8.4 bull and bear run in parallel | committee debate is sequential (P5) | doc |
| 8.4 loop: calibration, role attribution, threshold tuning | trade log in `app/backtest/` supports it; analysis not written | open |
| 9.1 why insurance differs; numbers and vocabulary | section 1 and DESIGN doc | doc |
| 9.2 seven agents, side doors, compliance has last word | claims chain (P2 to P4), settle compliance (P12), fraud debate (P11) | covered |
| 9.2 least privilege table | `app/claims/access.py` (P12) | covered |
| 9.2 guardrail at each handoff (classify, extract, validate) | intake, extract with sum check, citation gate (P2) | covered |
| 9.2 validate police-report date against claim | none; auto document types not in fixtures | open |
| 9.3 deterministic rules, invariant tests | claims rules and tests (P1 to P4, P12) | covered |
| 9.3 Sarah Chen worked example: payout 3800, fraud 60 | `app/claims/auto_example.py` and fixture (P12) | covered |
| 9.3 auto coverage keyword rules and full auto pipeline | none; health coverage rules are used | open |
| 9.3 claim record contract | `ClaimState` and schemas (P0, P2) | covered |
| 9.3 privacy trap: state pasted into prompt | nodes receive only what they read; redaction in debate (P11) | covered |
| 9.4 fraud as debate: two advocates, decision, referral labels | `app/claims/fraud_debate.py` (P11) | covered |
| 9.4 debate wired into the claims graph for flagged claims | `app/claims/fraud_wiring.py` and the `debate_llm` argument (P14): runs for flagged claims before the human gate, referral only; off unless a debate model is passed | covered (flag) |
| 9.4 three evidence gatherers before the debate | none (production note) | open |
| 9.5 regulation patchwork (US states, EU AI Act) | section 12 and doc | doc |
| 9.5 explainability and timeliness deadlines | reasoning in records; `deadline_status` (P12) | covered |
| 9.5 non-discrimination testing (disparate impact) | none; needs outcome data | open |
| 9.5 ground agents in the rulebook with RAG | none; needs an index | open (live infra) |
| 9.5 append-only audit trail | audit events and write-once ledger (P3, P4) | covered |
| 9.5 human gates in configuration | `app/claims/gates.py` and `gates.json` (P12) | covered |
| 9.5 ephemeral agents for one-offs | none | open |
| 9.5 data protection: access, redaction, retention | access (P12), redaction (P11); per-user reads filter on `user_id` (P14); `app/core/retention.py` purge is dry-run by default; the period is a policy decision | covered (mechanism); period open (open question 1) |
| 9 (AGENTS invariant) every per-user read filters on `user_id` | pauses namespaced by user, ledger, queue and record reads filtered (`store.py`, `graph.py`, `record.py`, P14) | covered (offline tests) |
| 9.5 underwriting enrichment with jurisdiction rule and timeouts | `app/claims/enrichment.py` (P12) | covered |
| Interview prep: 15 questions | section 14 maps each to where it is answered | doc |
| Quiz, complete-code appendix, disclaimers | UI and our own package layout (AGENTS.md) | out |

Totals: covered and doc rows are the ones the code or this doc answers; open rows are listed in section 12 and in `code/README.md`.

## 1. Problem framing

Two asks in one repo, each rebuilt as a work assignment.

- **(a) Investment committee.** Given a fictional company and a proposed position size, produce BUY or PASS. The decision must cite company facts, must respect risk limits that no model output can argue away, and must leave a JSON record an auditor can replay.
- **(b) Claims pipeline.** Given a fictional health-insurance claim and its invoice, produce approve or reject with an exact payable amount. The model reads and classifies. Python does the money. A human signs every rejection.

Who asks: a portfolio chair (a) and a claims operations lead (b).

A good result: every decision traces to a cited fact or clause id; money is exact to the paisa; no rejection settles without a named reviewer and a hash-bound approval; each step leaves an audit event; and a failing step ends in a human queue, not a silent drop.

## 2. Requirements

**Functional**

| ID | Requirement |
|---|---|
| FR-1 | Committee research loads the facts for one company from fixtures. |
| FR-2 | Bull and bear each produce points; every point cites at least one fact id that exists. |
| FR-3 | Debate runs at most 2 rounds (one round = bull then bear). |
| FR-4 | The risk officer checks position size, volatility and liquidity in Python. |
| FR-5 | The chair decides BUY or PASS. A BUY on a risk breach becomes PASS. |
| FR-6 | Every committee run writes one JSON decision record, including `NO_DECISION` runs. |
| FR-7 | Intake classifies a claim into a fixed category. |
| FR-8 | The extractor reads invoice line items; Python checks they sum to the printed total. |
| FR-9 | The policy matcher cites a clause id for every finding; unknown or missing ids are rejected. |
| FR-10 | Coverage applies clause effects (exclusions, category cover, policy period). |
| FR-11 | The payable calculator applies deductible, co-pay % and per-claim cap in Decimal. |
| FR-12 | The fraud flagger runs rules first; the LLM gives a second opinion only on claims that would be paid. |
| FR-13 | Every rejection (coverage or fraud) pauses at a human approval interrupt. |
| FR-14 | Every node run writes one audit event; failed attempts write their own events. |
| FR-15 | A node failure retries twice, then the claim goes to a write-once human queue. |
| FR-16 | Settlement is write-once per claim id. |

**Non-functional**

| ID | Requirement | Target | Checked by |
|---|---|---|---|
| NFR-1 | Money exact | 0 float in the money path; 6 exact payable cases pass | `test_payable.py` |
| NFR-2 | Citations | 100% of findings and debate points cite an existing id | `test_citations.py` |
| NFR-3 | Human sign-off | 0 rejections settle without a resume | `test_approval.py` |
| NFR-4 | Audit | on a claim's success path, exactly one event per node and one `node_done` per node; sequence numbers with no gaps. Committee bull and bear repeat once per debate round | `test_audit_trail.py`, `test_debate.py` |
| NFR-5 | Failure bound | at most 2 retries (3 attempts) per node, then the queue | `test_failure_escalation.py` |
| NFR-6 | Debate bound | at most 2 rounds, at most 5 LLM calls per committee decision | `test_debate.py` |
| NFR-7 | Claim LLM calls | at most 4 per claim on the approve path, 3 on a coverage rejection | `test_audit_trail.py` |
| NFR-8 | Latency | committee p95 at most 15 s; claim p95 at most 12 s, excluding the human wait | Phase 6 and 7 live runs (not measured) |
| NFR-9 | Cost | committee at most Rs 2.00 per decision; claim at most Rs 1.00, at the deployed model's price on the day | Phase 6 usage x price sheet (not measured) |
| NFR-10 | Quality, live | committee agreement with rubric gold at least 16/20; claim outcomes 4/4 on fixtures | Phase 6 and 7 (not run) |
| NFR-11 | Offline suite | full `pytest` under 10 s, no network, no keys | timed in Phase 8 |
| NFR-12 | Retention | records, ledger and queue are JSON under `runs/`; period not decided | open question 1 |

The rupee figures are design targets. Token prices change by model and date; take the price from the Azure pricing page on the day you measure.

## 3. What we reuse from Trip Buddy

| Trip Buddy part | Here | Status |
|---|---|---|
| `core/llminfo.py`: `ChatAnthropic` behind an Azure base URL, same env names | `app/core/llminfo.py` | changed: adds `get_llm(max_tokens)`; `enquire_llm` takes an injected model; no embeddings |
| LangGraph `StateGraph` with `interrupt()` and `Command(resume=...)` | `human_approval` node | reused |
| Postgres checkpointer for resume | `InMemorySaver` in v1 | changed: Postgres saver deferred (Phase 8 extra) |
| Payload hash with `hmac.compare_digest` on approval | proposal hash in `nodes_money.py`, check in `nodes_final.py` | reused |
| `user_id` from config, never from the LLM | `actor_from(config)` in `core/context.py` | reused |
| Pydantic v2 contracts | `schemas.py` in both packages | reused |
| FastAPI router with SSE | not built; CLI only | not reused yet |
| `BaseStore` per-user memory | not needed: no per-user memory here | not reused |
| Hybrid RRF retrieval | not needed: clauses are few and cited by id | not reused |
| Site Section 7 to 9 labs (LlamaIndex `AgentWorkflow`, yfinance, OpenAI) | `app/health/`, `app/claims/fraud_debate.py`, `app/backtest/` on LangGraph with fixtures | new here (ADR-005, ADR-006) |
| Site's claim and rule thresholds (3% cap, 60% vol, 40 fraud, 100k gate) | `app/claims/auto_example.py`, `app/claims/gates.py`, `app/committee/risk.py` | changed: config for gates; rubric kept for committee (ADR-007, ADR-008) |

## 4. Decisions and trade-offs

| Decision | Alternatives | Chosen | Why |
|---|---|---|---|
| Committee shape | single prompt; four-role team | team of bull, bear and chair, with a single-prompt arm as baseline (ADR-001) | the team must earn its extra calls by measurement |
| Claims shape | seven autonomous agents with tool loops | seven fixed nodes; LLM in four of them | the order is always known; each LLM step has a schema and a validator |
| Who decides in the committee | LLM alone; rules alone | LLM chair decides; Python risk gate can turn a BUY into a PASS | judgement stays with the model; limits stay in code |
| Money type | float; integer paise | Decimal, quantized to paise with ROUND_HALF_UP (ADR-003) | exact and reviewable |
| Who does the arithmetic | LLM computes the payable | Python computes; the LLM only copies amounts as text | model arithmetic is not repeatable enough for money |
| Retry mechanism | LangGraph `RetryPolicy` | own guard wrapper (ADR-002) | `RetryPolicy` re-raises and ends the run; we need a route to the queue |
| Fraud order | LLM first; rules only | rules first; LLM second on paid claims only (ADR-003) | cheaper, explainable, and the LLM can refer but never clear |
| Approval | separate review service; `interrupt()` | `interrupt()` with a hash-bound resume | the pause state already lives in the checkpointer |
| Structured output | tool calls or `with_structured_output`; JSON text parsed by Pydantic | JSON text parsed by Pydantic (ADR-004) | the same path runs offline and live |
| Model provider | OpenAI or AWS (course); Azure AI Foundry (learner's stack) | Azure AI Foundry through `ChatAnthropic` | learner's stack per `AGENTS.md`; swap recorded in ADR-004 |
| Storage | Postgres from day one; JSON files | JSON files named by id, written once | enough for v1; a Postgres upsert can replace it later |
| Agent framework for site labs | LlamaIndex `AgentWorkflow` (site); LangGraph (AGENTS.md) | LangGraph with fixed edges; no LLM picks the next node | ADR-005: one framework, audit trail per edge |
| Market data | live yfinance (site); committed fixtures | fixtures for every test; live adapters not written | ADR-006: reproducible, point-in-time by construction |
| Product thresholds | constants in code | JSON config for gates; constants per product | ADR-007: thresholds change without a code edit |
| Adversarial bear model | a second model family (site) | the same provider for every seat | ADR-008: AGENTS.md fixes Azure via `ChatAnthropic` |

## 5. Architecture

Committee:

```mermaid
flowchart LR
  R["research: fixtures"] --> B["bull: LLM"]
  B --> E["bear: LLM"]
  E -->|"rounds < 2"| B
  E -->|"rounds = 2"| K["risk_officer: Python limits"]
  K --> C["chair: LLM decides"]
  C --> W["write_record: JSON file"]
  R -.->|"retries exhausted"| W
  B -.->|"retries exhausted"| W
  E -.->|"retries exhausted"| W
  K -.->|"retries exhausted"| W
  C -.->|"retries exhausted"| W
```

Claims:

```mermaid
flowchart LR
  I["1 intake: LLM"] --> X["2 extractor: LLM + sum check"]
  X --> M["3 policy matcher: LLM + citation check"]
  M --> V["4 coverage: rules"]
  V --> P["5 payable: Decimal"]
  P --> F["6 fraud: rules, then LLM"]
  F -->|"approve, no flag"| S["settle: write-once ledger"]
  F -->|"reject or flagged"| H["7 human approval: interrupt"]
  H -->|"hash matches"| S
  H -->|"hash or action wrong"| Q["escalate: human queue"]
  X -.->|"any agent: retries exhausted"| Q
  S --> END1(["end"])
  Q --> END2(["end"])
```

Components:
- `app/committee/`: `research` (inside `graph.py`), `debate.py` (bull and bear share one function), `risk.py` (limits and `apply_risk_gate`), `chair.py`, `record.py`, `graph.py`, plus `schemas.py`, `data.py`, `state.py`.
- `app/baseline/single_prompt.py`: ADR-001 arm A (`answer_case`). One prompt, the committee's reply schema, and the same risk gate. Written in the review pass; not measured yet.
- `app/claims/`: `nodes_intake.py` (intake, extractor), `nodes_policy.py` (matcher, coverage), `nodes_money.py` (payable, fraud), `nodes_final.py` (approval, settle, escalate), `fraud_rules.py`, `money.py`, `citations.py`, `store.py`, `prompts.py`, `graph.py`.
- `app/core/`: `llminfo.py`, `llm_json.py`, `audit.py`, `context.py`, `citations.py`, `resilience.py` (the guard).
- `app/cli.py`: live runs only. Offline tests never import it.

## 6. State and contracts

`ClaimState` keys: `claim_id`, `claim`, `category`, `doc`, `findings`, `coverage`, `payable`, `fraud`, `proposal`, `approval`, `outcome`, `status`, `escalation`, `audit` (appended with a reducer). Values are JSON-safe; amounts are strings.

`CommitteeState` keys: `case_id`, `company_id`, `position_pct`, `company`, `rounds`, `transcript` (reducer), `risk`, `verdict`, `record`, `record_path`, `status`, `escalation`, `audit` (reducer).

Approval pause (what the reviewer sees):

```json
{"kind": "rejection_review", "claim_id": "C-1002",
 "proposal": {"outcome": "reject", "amount": "0.00", "reasons": ["L1: excluded by clause"], "hash": "<sha256>"},
 "allowed_actions": ["uphold", "overturn"]}
```

Resume (what the reviewer sends back):

```json
{"action": "uphold", "payload_hash": "<the same sha256>", "note": "agreed"}
```

The reviewer identity comes from the run config (`user_id`), never from the resume body.

Audit event:

```json
{"seq": 3, "node": "check_coverage", "kind": "node_done", "run_key": "C-1002",
 "actor": "adjuster-07", "at": "2026-11-26T10:00:00+00:00", "detail": {"attempt": 1}}
```

Committee decision record (abbreviated):

```json
{"decision_id": "<hex>", "case_id": "IC-04", "status": "decided", "final_decision": "BUY",
 "risk": {"passed": true, "breaches": []}, "transcript": [], "verdict": {"llm_decision": "BUY", "final_decision": "BUY", "overridden_by_risk": false},
 "inputs_sha256": "<sha256>", "model": "<deployment>", "prompt_version": "committee-v1",
 "requested_by": "analyst-01", "audit": []}
```

## 7. Data and memory

| Data | Where | Key | Read by |
|---|---|---|---|
| Policy and clauses | `tests/fixtures/policy.json` | `policy_id` | matcher, coverage, payable, fraud rules |
| Demo claims | `tests/fixtures/claims.json` | `claim_id` | CLI |
| Companies and facts | `tests/fixtures/companies.json` | `company_id` | research, risk |
| Committee cases (20) | `tests/fixtures/committee_cases.json` | `case_id` | Phase 6 measurement |
| Decision records | `runs/records/<decision_id>.json` | `decision_id` | auditors |
| Settlement ledger | `runs/ledger/<claim_id>.json`, written once | `claim_id` | settle |
| Human queue | `runs/queue/<claim_id>.json`, written once | `claim_id` | reviewers |
| Pauses (graph state) | checkpointer; in memory in v1 | `thread_id` = `claim_id` | approval resume |

There is no vector store and no long-term memory. The per-user rule still applies: the actor from the run config is written on every event, and approvals record the reviewer.

## 8. Security and isolation

- `user_id` comes from the run config, set by the caller. The LLM never chooses an id, an amount, a clause id outside the catalogue, or the reviewer.
- Prompt injection: claim text and fact text are wrapped and labelled as data. Outputs must match a schema, and every cited id must exist. The fraud LLM can add a referral, never clear a rule hit. A claim cannot pay out by persuasion: the decision is a Python function of cited clauses and Python checks.
- Approval binds to the exact proposal: the reviewer must echo the SHA-256 of the proposal, and the comparison uses `hmac.compare_digest`. A mismatch escalates instead of settling.
- File stores use only ids matching `^[A-Za-z0-9_-]{1,40}$`, so an id cannot become a path such as `../x`.
- Write-once stores make a double click or a retry harmless.
- Committee: the risk limits are Python constants. A chair BUY on a breach becomes PASS, and the record shows `overridden_by_risk`.
- Least privilege for claim nodes: `app/claims/access.py` refuses any node update that writes another node's key (`enforce_writes`, wired in `build_claims_graph`). Reads are not filtered yet (open).
- Compliance before money: `validate_record` in settle checks the audit trail, the reasons, the fraud flag, and that an approval never exceeds the payer share. A failed check escalates (P12).
- Fraud debate: the debaters see a redacted case file (`redact`), never the name or policy number. The referral label is routed by code (P11).
- Call budget: `CallTrace` raises `BudgetExceeded` before the model is reached, so a budget cannot be exceeded by a retry (P13).
- Not in v1: real authentication. `--actor` in the CLI stands in for the authenticated user. Entra ID is a later phase.

## 9. Failure modes

| Failure | Handling | Test |
|---|---|---|
| LLM returns invalid JSON or the wrong schema | `LLMOutputError`; retry twice; then queue | `test_extractor_escalates_after_two_retries` |
| Line items do not sum to the printed total | `ValueError`; retry; then queue | `test_sum_mismatch_is_retried_then_escalated` |
| Finding without a clause id, or a clause not in the policy | `CitationError`; retry; then queue | `test_citations.py` |
| Provider down or timeout | any exception is a node failure; same path as bad JSON | covered by the same guard; live drill in Phase 7 |
| Node fails once, then works | retry succeeds; audit shows `attempt: 2` or `3` | `test_node_recovers_on_second_retry_and_the_claim_completes` |
| Rejection tries to settle without a reviewer | the graph pauses; settle raises if reached without approval | `test_rejection_pauses_and_cannot_settle_without_resume` |
| Approval echoes a different hash | escalate to queue; no settlement | `test_wrong_payload_hash_escalates_instead_of_settling` |
| Double click on approve or a retried settle | write-once ledger returns the first record | `test_double_settle_writes_one_record` |
| Money drift from float | Decimal everywhere; sub-paise amounts, deductibles and caps rejected | `test_payable.py` |
| Debate loops forever | round counter in state; bear advances it; cap at 2 | `test_debate_stops_after_two_rounds` |
| Chair says BUY on a risk breach | Python override to PASS | `test_risk_breach_turns_a_buy_into_a_pass` |
| Cross-user access | actor comes only from config; no per-user reads in v1 | not tested beyond the audit actor check (Phase 8) |
| Process restart while a rejection waits | pause lost with `InMemorySaver` | **untested**; Postgres saver in Phase 8 |
| Missing LLM settings | `ValueError` at the first call | `test_missing_llm_settings_fail_fast` |
| Partial write to a JSON store | a crash can leave a partial file | **untested**; open question 4 |
| Health: unknown ticker | load node raises; guard retries; run escalates with no model call | `test_health_graph.py::test_an_unknown_ticker_escalates_before_any_model_call` |
| Health: LLM overall score disagrees with the metrics | one revision; a second mismatch ends `needs_review`, never `complete` | `test_health_graph.py` revision tests |
| Health: a metric has no value | band is `missing`; the scorer must not score it | `test_health_bands.py::test_a_reply_must_score_exactly_the_present_metrics` |
| Health: one company fails in a portfolio run | `return_exceptions` plus guard; that row says `escalated`, others finish | `test_health_graph.py::test_the_portfolio_runs_every_company...` |
| Claims: node writes another node's field | `PermissionError` through `enforce_writes`; guard retries then escalates | `test_access.py` |
| Claims: settle with a failed compliance check | `validate_record` issues; settle escalates; no ledger write | `test_compliance_and_gates.py` |
| Claims: approval above a configured gate | pauses at `human_approval`; resume settles with hash check | `test_compliance_and_gates.py::test_a_gated_approval...` |
| Fraud debate: name in a prompt | redaction before any prompt is built | `test_fraud_debate.py::test_no_prompt_contains...` |
| Fraud debate: referral outside the four labels | Pydantic rejects; retries; escalates at `decide` | `test_fraud_debate.py::test_a_referral_outside...` |
| Enrichment: slow provider | `wait_for` timeout becomes a manual-review note | `test_enrichment.py` |
| Model-call budget used up | `BudgetExceeded` raised before the call; node escalates; model not reached | `test_limits_and_trace.py::test_a_call_budget...` |
| Provider failing repeatedly | `CircuitBreaker` opens; trial call after cooldown; failed trial reopens | `test_limits_and_trace.py::test_circuit...` |
| Backtest look-ahead | `decide` receives only the decision date; exits on the next date | `test_backtest.py::test_decisions_only_see...` |
| Backtest quiet weeks dropped | returns list has one entry per period, zeros included | `test_backtest.py::test_quiet_weeks...` |

## 10. Evaluation plan

Offline (pytest, runs without a network): the six areas the brief names, plus the sum check, the cap case, the risk limits and the missing-config check. About 40 test cases. All use scripted replies.

Live (not run yet):
- Committee: 20 fictional cases from `committee_cases.json`, gold from the rubric in that file. Metric: agreement. Target: 16/20 or more.
- Claims: the four fixture claims in `claims.json`, each with an `expected` block. Metric: outcome and amount agreement. Target: 4/4.
- Extraction: items match the invoice on the fixtures, and the sum check passes.
- ADR-001 decides whether the team stays, using the same 20 cases.

The gold labels are the authors' rubric, not market truth. The committee metric measures agreement with the rubric, not investment performance.

## 11. Cost and latency budget

| Path | LLM calls | Input tokens (est.) | Output tokens (est.) |
|---|---|---|---|
| Committee, team | 5 | about 6,000 | about 1,250 |
| Committee, single-prompt baseline | 1 | about 3,500 | about 600 |
| Claim, approve | 4 | about 4,000 | about 600 |
| Claim, coverage rejection | 3 | about 3,000 | about 450 |
| Claim, fraud referral by rule | 3 | about 3,000 | about 450 |
| Claim, fraud referral by LLM | 4 | about 4,000 | about 600 |

The token figures are estimates from prompt size, not measurements. Phase 6 replaces them with `usage_metadata` totals.
Review pass: the fraud row is split. A rule hit skips the fraud LLM call (3 calls). An LLM referral comes after that call (4 calls). The old row said 3 for both.

Cost = input tokens x input price + output tokens x output price, using the price sheet on the day.

Latency: calls run one after another, so p95 is about the sum of per-call p95 times. The assumption is 2 to 3 s per call, which gives about 12 to 15 s for five calls. Phase 6 measures it.

## 12. Open questions

1. Retention period for decision records, the ledger and the queue. This needs a policy decision, not a code change.
2. Reviewer identity in production: Entra ID claims, not a CLI flag.
3. Pauses across restarts: the Postgres checkpointer is needed before any real use (Phase 8).
4. Crash-safe writes: write to a temp file and rename, so no partial JSON appears.
5. Who signs off the committee rubric? Today only the authors' rubric exists.
6. Should the committee gain a HOLD decision? v1 is BUY or PASS only.
7. Is an LLM fraud opinion acceptable for claims, given fairness and explainability? Rules-first limits the exposure but does not settle the question.
8. Arm A writes no decision record, so the single-prompt result lacks `record` and `record_path` that the committee returns. Should the Phase 6 harness write records for both arms? Read the decision from `verdict` until then.
9. Who sets the gate thresholds for health claims (`tests/fixtures/gates.json` is an example, not a policy)? ADR-007 says the business owns them.
10. Retention period for claim and debate records (site 9.5: 5 to 7 years). Same decision as item 1.
11. Live data: which feed for prices, news and macro, and who checks it is point-in-time? Blocks the live adapters and the sentiment and macro seats (ADR-006).
12. Adversarial judge: is a single-provider judge enough, given ADR-008? Measure with the trade log before deciding.
13. Fraud debate wiring: the debate runs for flagged claims before the human gate, behind the `debate_llm` argument (27 Nov pass). It informs the reviewer only. Confirm that it stays off in the default build until the learner signs off the cost.
14. Decided 28 Nov (reference default; learner may change): contract-net, negotiation, sizing, the devil and judge, retention and the span export are wired into the committee graph behind `CommitteeFlags` (`app/committee/flags.py`, all off by default). Still open: whether a live decision justifies the extra calls and bid cost (the devil and judge add two calls per run).
15. Decided 28 Nov (reference default; learner may change): the single-name cap is 3% and the volatility ceiling is 60% (site 8.1, `RiskLimits` in `app/committee/risk.py`). A 60% total-exposure cap on the sum of open positions is also set; it is the owner's decision, not a site number (the site's 60% is a volatility ceiling, and the site has no total-exposure cap). The learner may confirm or change it. Tests and docs were updated to the new values (see `code/README.md`, 'Closed in the 28 Nov build pass').

## 12b. Decisions recorded 28 Nov

Decided 28 Nov: reference default; learner may change.

- PM caps: 3% single-name, 60% volatility ceiling (site 8.1), 60% total exposure (owner decision). Sizing uses the lower of the single-name cap and the book headroom.
- `gates.review_partial_coverage` (claims) keeps its code default of False; `tests/fixtures/gates.json` turns it on.
- The devil and judge can only downgrade: a judge BUY never upgrades a chair PASS (`make_review` in `app/committee/nodes_extra.py`).
- Decision records are stored per requester: `records/<user_id>/<decision_id>.json`, so retention and reads use the same folder.
- Every flag in `CommitteeFlags` is off by default, so the default graph is the 27 Nov graph (`tests/test_committee_wiring.py::test_default_flags_add_no_nodes`).

## 13. Four senior interview questions

1. **Why is the committee a team but the claims pipeline not an agent team?**
   Hint: the debate buys adversarial disagreement, which you can measure. The claims steps have a fixed order, so extra agents would only add routing and failure surface. Show the measurement, not the diagram.
2. **The model returns 9000.00 for a line, but the invoice total says 9900.00. Walk me through it.**
   Hint: the extractor sums amounts in Decimal and compares them with the printed total. A mismatch raises. The guard retries, then the claim goes to the human queue. The model never computes the payable.
3. **A reviewer approves a rejection, but the proposal changed before the resume arrives. What happens, and why?**
   Hint: the resume must echo the proposal hash. `hmac.compare_digest` fails, the run escalates, and nothing settles. Also say what the in-memory checkpointer does on restart, and why that is a known gap.
4. **How would you prove the committee beats a single prompt?**
   Hint: a pre-registered rule (accuracy gain of at least 10 points, cost at most 3x, p95 at most 2x), the same 20 cases, three repeats, and a list of the disagreeing cases. Twenty cases is small, so a gap of one or two cases is noise.

## 14. The site's 15 interview questions: where each is answered

| # | Site question (short) | Answer in this repo |
|---|---|---|
| 1 | When would you choose a multi-agent system? | section 4 and ADR-001; section 0 |
| 2 | What goes wrong in multi-agent systems? | section 9 failure rows; section 0 (7.4 anti-patterns) |
| 3 | Orchestrator–worker vs hierarchical | section 0 (7.2 rows); `portfolio.py` vs committee |
| 4 | Handoff or agent-as-tool? | section 0 (7.3 handoffs); ADR-005 |
| 5 | Message passing or shared state? | section 6 state contracts; section 0 (7.3) |
| 6 | Two agents disagree on a trade size | section 0 (7.3 hierarchy and policy); `risk.py` |
| 7 | An agent fails mid-pipeline | section 0 (7.4 failures); guard in `resilience.py`; section 9 |
| 8 | Keeping multi-agent cost under control | section 11; `trace.py` budget (P13) |
| 9 | Testing output that changes every run | section 10; `code/tests/` invariant files |
| 10 | Why compute indicators in code? | `app/committee/seats.py`; section 0 (8.1) |
| 11 | Explain LangGraph supersteps | `app/committee/graph.py` fan-out and join; section 0 (8.2, committee lab) |
| 12 | Backtesting an LLM trading agent honestly | section 0 (8.3); `app/backtest/`; section 12 item 11 |
| 13 | Why different model families for bull and bear? | ADR-008; section 0 (8.4) |
| 14 | Keeping personal data out of prompts | `access.py`, `fraud_debate.py` redaction; section 8 |
| 15 | Why a referral and not a verdict on fraud? | `fraud_debate.py` `ROUTING`; ADR-003 |
