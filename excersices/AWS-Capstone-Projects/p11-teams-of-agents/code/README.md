# p11 Teams of agents: code

**Status: written and read, not run.** Nothing here has been executed yet. The offline tests are the first thing to run. Scope against the site page is in `docs/DESIGN.md` section 0.

Four packages on one LangGraph base:

- `app/committee/`: bull and bear analysts (max 2 debate rounds), a Python risk officer, and a portfolio chair who decides. Each run writes one JSON decision record. `seats.py` (technical seat) is not wired into the graph yet.
- `app/claims/`: seven agents (intake, extractor, policy matcher, coverage checker, payable calculator, fraud flagger, human approval) plus settle and escalate. Only rejections and gated approvals pause for a human. Settle runs a compliance check first. The fraud debate (`fraud_debate.py`) is standalone.
- `app/health/`: financial health analyzer (site Section 7.5): bands in code, one scoring step, an evaluator with one revision, and a portfolio run.
- `app/backtest/`: walk-forward backtest with weekly metrics, a dry run, and a committee mapping.
- `app/core/`: shared helpers, plus `limits.py` (token bucket, circuit breaker) and `trace.py` (call budget and cost).

All company, policy, claim and price data is **fictional** and lives in `tests/fixtures/`.

## Layout

```
code/
  app/
    core/        llminfo.py, llm_json.py, audit.py, context.py, citations.py, resilience.py, limits.py, trace.py
    committee/   schemas, data, risk, debate, chair, record, state, graph, seats
    baseline/    single_prompt.py (ADR-001 arm A)
    claims/      schemas, data, money, citations, fraud_rules, prompts, state, store,
                 nodes_intake, nodes_policy, nodes_money, nodes_final, graph,
                 access, compliance, gates, fraud_debate, enrichment, auto_example
    health/      bands, scoring, data, prompts, graph, portfolio
    backtest/    metrics, harness
    cli.py       live runs (needs .env)
  tests/         offline pytest; helpers.py has the scripted fake LLM
    fixtures/    policy.json, claims.json, companies.json, committee_cases.json,
                 health_companies.json, gates.json, auto_claim.json, backtest_prices.json (all FICTIONAL)
  requirements.txt, pytest.ini, .env.example
```

## Setup

```bash
cd code
python -m venv .venv
source .venv/bin/activate            # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

## Offline tests (no network, no keys)

```bash
cd code
pytest
```

What the tests prove:

| Test file | Claim it checks |
|---|---|
| `test_llm_settings.py` | Missing LLM settings fail fast (Phase 0 only) |
| `test_fixtures.py` | Fixtures load into their models; 20 committee cases (Phase 0 only) |
| `test_payable.py` | Payable maths is exact Decimal; sub-paise, negative and out-of-range inputs are rejected |
| `test_citations.py` | A finding without a real clause id is rejected; so is a committee point without a fact id |
| `test_approval.py` | A rejection pauses and cannot settle without the resume; a wrong payload hash escalates; a double settle writes one record |
| `test_audit_trail.py` | One `node_done` event per node, no sequence gaps, the actor on every event |
| `test_failure_escalation.py` | Two retries, then the human queue; recovery on the second retry |
| `test_debate.py` | Debate stops at 2 rounds; a risk breach turns BUY into PASS; uncited arguments end in `no_decision` |
| `test_single_prompt.py` | The single-prompt arm makes one LLM call per case and uses the same risk gate |
| `test_access.py` | A node cannot write another node's key; scoped views hide unread keys; only `proposal` has two writers |
| `test_compliance_and_gates.py` | Compliance blocks a missing stage, a fraud-flagged approval, an overturn on an approval; gates hold high-value approvals; deadlines |
| `test_fraud_debate.py` | Three calls; no prompt holds the policyholder's name or policy number; a wrong side or a label outside the list escalates |
| `test_enrichment.py` | Checks run together; a slow check becomes a manual-review note; credit follows the state rule |
| `test_auto_example.py` | The site's worked example pays 3800.00; the suspicious variant scores 60 |
| `test_limits_and_trace.py` | Token bucket and circuit breaker behave with a fake clock; the call budget stops the model and escalates; cost is exact |
| `test_health_bands.py` | Band boundaries match the site; a scoring reply must cover exactly the present metrics |
| `test_health_graph.py` | Consistent score: one call. Mismatch: one revision, then `complete` or `needs_review`. Unknown ticker: no call. Portfolio keeps one failure as one row |
| `test_backtest.py` | Quiet weeks are zero; costs on both sides; vetoes open nothing; decisions see only past dates; dry run repeatable |
| `test_seats.py` | SMA, RSI and volatility match their formulas; the tilt rule; short history is neutral |

The fake LLM is `RecordingFakeChat` (a `FakeListChatModel` subclass) in `tests/helpers.py`. It fails the test if the code asks for more replies than the script has.

## Live run (needs your Azure AI Foundry settings)

1. `cp .env.example .env`, then fill in the three values yourself. Do not paste keys into chat or commit `.env`.
2. Committee case: `python -m app.cli committee --case IC-04 --actor analyst-01`
3. Claim: `python -m app.cli claim --claim C-1002 --actor adjuster-07 --review uphold`
   (`--review` answers the approval pause in the same process; without it the run stops at the pause.)

Output goes to `code/runs/` (records, ledger, queue). Add `runs/` to `.gitignore` before the first live run.

## Verify on first install (import paths and behaviour not checked by a run)

- `from langgraph.checkpoint.memory import InMemorySaver` (`app/claims/graph.py`). If your `langgraph-checkpoint` lacks it, use `MemorySaver` from the same module.
- `from langgraph.types import Command, interrupt` needs langgraph 0.2.57 or later. `requirements.txt` asks for 0.2.60.
- LangChain callbacks reaching model calls made inside a node (`app/core/trace.py`). `test_limits_and_trace.py::test_a_call_budget...` is the first check. If the budget does not stop the model, pass the callbacks explicitly from the node.
- `BaseCallbackHandler.raise_error = True` must let `BudgetExceeded` reach the node on your LangChain version.
- `asyncio.TimeoutError` is `TimeoutError` on Python 3.11 and later; `enrichment.py` catches `Exception`, so either works.
- Node names must not equal state keys (LangGraph refuses the graph). The health and fraud-debate graphs follow this; check on first compile.

## Not built (on purpose or open)

- No HTTP API, no UI. The `--actor` flag stands in for the authenticated `user_id`.
- No Postgres checkpointer yet. Pauses live in memory, so a restart loses a waiting rejection (Phase 8 extra).
- **Reference code not written (needs live infrastructure):** yfinance and other live market, news and macro data (ADR-006); the live credit, driving-record and valuation adapters in `enrichment.py`; the live OpenTelemetry or Langfuse exporter (the span hook is in `app/core/otel_hook.py`); a retrieval index over the insurer's rulebook (site 9.5).
- **Open (not built, no infrastructure needed):**
  - Reads are not filtered by node; `enforce_writes` checks writes only (`access.py`).
  - The fraud debate is wired behind `debate_llm` (27 Nov); off by default.
  - The technical seat is not wired into the committee's research step; the sentiment and macro seats need live data.
  - The PM sizing and the devil and judge are built offline (27 Nov) but not called by the committee graph; the risk officer has no LLM judgment layer.
  - Bull and bear use one provider (ADR-008). Fallback agents, prompt caching, model tiering and agent pruning are not built.
  - The information ratio (site 8.3) needs a benchmark series.
  - `CircuitBreaker` and `TokenBucket` are not wired into a graph; they are tested standalone.
  - A gated approval uses the rejection interrupt whose payload kind is still `rejection_review` (ADR-007).
  - Retention purge (site 9.5) needs a policy decision (DESIGN section 12, item 10).
- Not tested: live model quality, latency and cost. These are measured in Phases 6 and 7.

## Closed in the 27 Nov open-items pass

Nothing here has been run. Each item names its test; the test would fail on the pre-27 Nov code.

- **Per-user reads (security, AGENTS invariant).** Pauses use the thread `"<user_id>:<claim_id>"` (`claim_config`, `app/claims/graph.py`). `resume_claim` raises `LookupError` for another user's pause. The ledger and queue are `root/<user_id>/<claim_id>.json`, read only by `get(owner, claim_id)` (`app/claims/store.py`). `read_record` returns a committee record only to its requester (`app/committee/record.py`). The owner is validated as a path part. Test: `tests/test_user_scoping.py` (six tests). Older tests were moved to the owner folders: `test_approval.py`, `test_failure_escalation.py`.
- **Fraud debate wired.** `build_claims_graph(debate_llm=...)` runs `fraud_debate` for flagged claims before the human gate. It writes `fraud["debate"]` only and never changes the proposal (`app/claims/fraud_wiring.py`, `graph.py:35-44`, `107-115`). Off by default. `access.py` gives `fraud_debate` one key. Test: `tests/test_fraud_wiring.py`.
- **Devil and judge (site 8.4).** `review_debate` in `app/committee/devil_judge.py`: devil names the weakest bull claim, judge returns BUY, HOLD or SELL, both cite fact ids, HOLD and SELL map to PASS, and a failed risk gate keeps PASS. Standalone. Test: `tests/test_devil_judge.py`.
- **Contract-net.** `app/committee/contract_net.py`: award by confidence, then cost, then seat name; a seat may bid only for itself. Standalone with fake seats. Test: `tests/test_sizing_and_contract_net.py`.
- **Negotiation.** `app/committee/negotiation.py`: half-gap concessions, cap in code, no agreement gives the risk number and `needs_review`. Test: `tests/test_negotiation.py`.
- **PM sizing.** `app/committee/sizing.py`: Decimal sizing from conviction, halved above the volatility limit, capped, rounded down. Limits are arguments (section 12, item 15 of DESIGN). Test: `tests/test_sizing_and_contract_net.py`.
- **Retention.** `app/core/retention.py`: one owner's files older than a window; dry run by default; the owner is validated. The window is an argument (policy decision). Test: `tests/test_retention_and_otel.py`.
- **OTel export hook.** `app/core/otel_hook.py`: audit events become span-shaped dicts with ids and sequence numbers only, sent to a `SpanSink`. No OpenTelemetry import. Test: `tests/test_retention_and_otel.py`.
- **Scope and docs.** DESIGN section 0 rows for 7.2, 7.3, 7.4, 8.1, 8.4, 9.4, 9.5 and the per-user invariant; section 12 items 13 to 15. STAGES Phase 14 (two stages, banner on the older stages whose line numbers moved).

**Still open after this pass:** the graph still gives every node the full state, so `scoped_view` documents but does not enforce field reads. Callback propagation into the nested debate is unverified. The devil, judge, contract-net, negotiation and sizing are not called by the committee graph. The live seats, the live OTLP exporter and the retention period need the learner. The site's PM caps (3%, 60%) differ from `RiskLimits` (5%, 45%). Nothing has been run, and the older STAGES line numbers for `store.py` and `graph.py` are stale until a re-read.

## Fix pass (27 Nov 2026, read and edit only, nothing run)

- Import order: `tests/conftest.py` imports later-phase loaders inside fixtures; `tests/test_citations.py` imports the committee module inside its one test; the settings test moved to `tests/test_llm_settings.py`; the 20-case test moved to `tests/test_fixtures.py`; the `test_debate.py` 20-case test is gone from it; `tests/test_failure_escalation.py` lost its unused imports and the settings test.
- Compliance: `app/claims/compliance.py` `validate_record`, called by `make_settle` (`nodes_final.py:57-61`) before any ledger write. Test: `test_compliance_and_gates.py`.
- Least privilege: `app/claims/access.py`, enforced on writes by `enforce_writes` in `build_claims_graph` (`graph.py:56-57`). Tests: `test_access.py`.
- Config-driven gates: `app/claims/gates.py`; `build_claims_graph(gates=...)`; `make_route_after_fraud` (`graph.py:22-30`); `tests/fixtures/gates.json`. Deadlines in `gates.py`.
- Fraud as a debate: `app/claims/fraud_debate.py`. Tests: `test_fraud_debate.py`.
- Underwriting enrichment: `app/claims/enrichment.py`. Tests: `test_enrichment.py`.
- Auto worked example: `app/claims/auto_example.py`, `tests/fixtures/auto_claim.json`. Tests: `test_auto_example.py`.
- Health analyzer and portfolio: `app/health/`, `tests/fixtures/health_companies.json`. Tests: `test_health_bands.py`, `test_health_graph.py`.
- Backtest and metrics: `app/backtest/`, `tests/fixtures/backtest_prices.json`. Tests: `test_backtest.py`.
- Technical seat: `app/committee/seats.py`. Tests: `test_seats.py`.
- Call budget and tracing: `app/core/trace.py`. Limits: `app/core/limits.py`. Tests: `test_limits_and_trace.py`.
- Docs: DESIGN section 0 (scope table), section 3 and 4 rows, section 8 bullets, section 9 rows, section 12 items 9 to 14, section 14 (interview question map); PHASES P9 to P13; STAGES fixes and Phases 9 to 13; ADR-005 to ADR-008.

**Open issues (not changed)**
- Retries repeat deterministic errors (unknown company, sub-paise policy value) with no LLM cost. Every attempt is audited.
- (Closed 27 Nov, see above: ledger and queue are now per user.)
- Arm A writes no record, so its result lacks `record` and `record_path` (DESIGN section 12 item 8).
- Pauses are in memory, and JSON writes are not atomic (DESIGN section 12 items 3 and 4).
- No import path, test, or money result has been run. See "Verify on first install".

## Review pass (26 Nov 2026, read and edit only, nothing run)

- `app/baseline/single_prompt.py` (new, under 100 lines): ADR-001 arm A, `answer_case`. One prompt, the committee's schema, the same risk gate and guard. Test: `tests/test_single_prompt.py::test_single_arm_makes_one_call`.
- `app/committee/risk.py`: `apply_risk_gate()` is the one BUY-to-PASS rule. `chair.py` now calls it, so the chair and arm A cannot drift apart.
- `app/claims/money.py` `compute_payable`: deductible, remaining deductible and cap must be whole paise, or `ValueError`. The co-pay is the only value rounded in the function, and the cap is compared on paise. Test: `test_payable.py::test_sub_paise_policy_or_claim_value_is_rejected`.
- `tests/test_audit_trail.py`: counts all events, not only `node_done`. Approve path is 7 events and rejection path is 8, one per node.
- `tests/test_debate.py`: asserts the committee audit list. Bull and bear each appear once per round.
- `tests/helpers.py`: `RecordingFakeChat` raises `ScriptOverrun`, a `BaseException`. The node guard catches `Exception`, so an overrun can no longer become a retry or an escalation that passes by accident.
- Docs: DESIGN NFR-4 wording, §5 components, §9 money row, §11 fraud row split (3 by rule, 4 by LLM), §12 item 8; PHASES P2 test location; ADR-001 status and offline-check note.
- Test run 27 Nov: 169 passed (was 20 failed, 149 passed). Fixed: node functions annotated `config: Any` (app/claims, app/committee, app/health, app/baseline), so LangGraph never passed the run config; now `RunnableConfig`. Default `Gates.review_partial_coverage` changed True to False in app/claims/gates.py, so default approvals settle and only config (gates.json) pauses partial cover. No test changed.

## Closed in the 28 Nov build pass

- PM caps (DESIGN 12b, decided 28 Nov; learner may change): single-name cap 5% to 3% (`risk.py` `RiskLimits.max_position_pct`), volatility ceiling 45% to 60% (site 8.1), new total-exposure cap 60% (`max_total_exposure_pct`, the owner's decision) with `assess_risk(current_exposure_pct=...)` and sizing headroom in `sizing.py` `cap_for`.
- Tests updated because they hardcoded the old values: `test_sizing_and_contract_net.py` (sizes 3.0 cap, halving at 70%, 2.37 rounds to 2.3); `test_debate.py` and `test_single_prompt.py` (LDG at 3%, not 4% or 5%); the PRM volatility breach moved to a new `test_volatility_above_the_ceiling_breaches` (PRM at 47% is now inside 60%).
- Flags wired into the committee graph, default off (`app/committee/flags.py`, `nodes_extra.py`, `graph.py`): sizing, negotiation (needs sizing), contract-net `allocate`, devil and judge `review` (judge can only downgrade), retention dry run, span export. One test per path in `tests/test_committee_wiring.py`.
- Field-level read scoping: `READS` and `scope` in `graph.py`; `scoped_view` test. `user_id` still comes from the run config only.
- Decision records stored per requester: `records/<user_id>/<decision_id>.json` (`record.py`), with the `SAFE_OWNER` check on write and read.
- `gates.review_partial_coverage` default is False; test added (`test_compliance_and_gates.py`).
- Confidence floor (site 8.1, 50): the chair states a 0-100 `confidence`; below 50 the verdict becomes PASS with `needs_review` (`risk.py` `apply_confidence_floor`, `chair.py`). On by default via `CommitteeFlags.confidence_floor` (0 is off); tests in `tests/test_confidence_gate.py`. The scripted `chair()` helper now sends confidence 80 by default.
- Owner filtering through the claims graph: `tests/test_owner_filter_graph.py` checks `Ledger.get` after a settle and `HumanQueue.get` after an escalation, from two users.
- Test run 28 Nov: 196 passed (`python -m pytest -q -p no:cacheprovider .` from `code/`).

**Still open:** no live run; the offline seats are rules, not LLM bids; the total-exposure cap needs a real book feed; the devil and judge add two calls per run when on; the 60% total-exposure figure is the owner's, not the site's, pending confirmation.

