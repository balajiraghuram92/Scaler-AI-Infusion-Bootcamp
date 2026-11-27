# P7 vendor risk assessor: phases

Written 26 Nov 2026. Each phase ends with something runnable and covered by offline tests. A phase is done only when its "Done when" check passes and the evidence (what you ran) is written in the phase's notes. Items marked **(learner writes)** are tests the learner adds; they are not in this batch.

**(extra)** marks a phase Trip Buddy does not already have: the rules-first matcher, graders, the research budget, the risk rule, the approval gate's self-approval and owner checks, the eval harness and container deploy.

| Phase | Build | Done when (testable) | Concepts | Time |
|---|---|---|---|---|
| P0 Scaffold | `config.py`, `core/llminfo.py`, `graph/state.py`, `graph/offline.py`, test fakes | `run_mode()` rejects an unknown value; `get_llm()` raises `ValueError` with no env set **(learner writes `tests/test_config.py`)** | fail-fast config, env names only, `Budget` validation | 0.5 day |
| P1 Requirement match, rules first **(extra)** | `rule_match`, `combine_findings`, `route_research` | `test_nodes_run_in_contract_order` passes; a review with only `logging` and `data_location` categories skips `vendor_checks` | rules-first merge (ADR-003), router as a conditional edge | 1 day |
| P2 Graders **(extra)** | `grade_policy_finding`, `grade_check`, `parse_grade` | `test_met_policy_answer_becomes_unknown_when_grader_refuses` passes; a bad JSON reply from the grader gives unknown **(learner writes the bad-JSON case in `tests/test_graders.py`)** | LLM-as-judge, fail-closed parsing, grader only downgrades | 1 day |
| P3 Vendor research budget **(extra)** | `vendor_checks` node around `run_checks`, `_SafeSearch` | `stopped_reason` reaches the review when the search cap is set to 1 **(learner writes `tests/test_budget.py`)**; a raising search client still gives a review | budget as data, a stop reason that reaches the output, one failed call does not fail the run | 0.5 day |
| P4 Risk and the approval pause **(extra)** | `compute_risk`, `approval` with `interrupt()` | `test_high_risk_review_pauses_at_approval_and_does_not_finish` and `test_low_risk_review_runs_in_order_and_finishes` pass | interrupt and resume, nodes re-run from the top, no writes above the interrupt | 1 day |
| P5 Gate: self-approval and payload hash **(extra)** | `gate.decide`, `payload_hash_of` | `tests/test_gate.py` passes (six cases); `test_refusals_keep_review_paused_until_a_valid_reviewer` passes | `hmac.compare_digest`, canonical JSON, a decision recorded once | 0.5 day |
| P6 HTTP API with owner checks **(extra)** | `api.py`: header identity, owner 404, reviewer list, resume | learner's `TestClient` test: another user gets 404, a requester's own approval gets 403, a missing header gets 401 **(learner writes `tests/test_api.py`)** | FastAPI `Depends`, identity from the header, extra fields forbidden | 1 day |
| P7 Evals and live measurement **(extra)** | `score_reviews` on 20 labelled fictional reviews; one live run with token and latency logging | `false_approve_rate` is 0 on the set (expected medium or high, got low); one live run recorded in DESIGN section 11 with tokens, cost and latency | eval as a release gate, false approval as the metric that matters, cost per run | 1 day |
| P8 Ship and retro **(extra)** | `deploy/Dockerfile` built and run; Azure Container Apps path; retro | the image builds, `GET /health` returns `ok`, the retro is written, and the four interview questions in DESIGN section 13 are answered in your own words | immutable image, secrets from Key Vault, health probe | 1 day |

Nine phases. The estimates add to about 7.5 working days, plus live runs.

## Site brief phases (fix pass, 27 Nov 2026)

Added to match the site page. Each row names the site milestone it serves. Items that need a live model, a live web, a UI or a queue are marked **out of scope** and listed in DESIGN's scope table.

| Phase | Site milestone | Build | Done when (testable) | Concepts | Time |
|---|---|---|---|---|---|
| 9.1 Data pack and rules **(extra)** | M0 | `code/data/*` (8 policies, 11 requirements, 23 pages, gold sets); `app/site/types.py`, `data.py`, `rules.py` | `tests/test_site_data.py` and `tests/test_site_rules.py` pass; every claim quote is verbatim | YAML rules as data, the eight rule types, evidence levels | 1 day |
| 9.2 Outcome, report and CLI **(extra)** | M0 | `app/site/assess.py`, `report.py`, `run_assessor.py`, `scorecard.py` | `test_site_rules.py` gold cases match every verdict; `test_site_report.py` passes | BLOCKED / CONDITIONAL / READY rule, no sign-off on BLOCKED | 1 day |
| 10.1 Policy library **(extra)** | M1 | `app/site/policy_lib.py` (ACL, status, trust, flag before ranking, refusal) | `tests/test_site_policy.py` passes: archived, untrusted, restricted and flagged chunks never cited | filter before rank, BM25 offline | 1 day |
| 10.2 Identity, quarantine, facts **(extra)** | M2 (offline), M4 | `app/site/gates.py`, `app/site/facts.py` | `tests/test_site_gates.py` passes: UK look-alike rejected, copies counted once, stale loses | identity gate, evidence rank before date | 1 day |
| 11.1 Guardrails and red team **(extra)** | M4 | `app/site/guardrails.py`, `data/red_team.json`, `tests/test_red_team.py` | 15 of 15 attacks caught at the asserted point; no false positive on clean pages | intent check, output guardrail, defence in layers | 1 day |
| 11.2 Restart-safe decisions **(extra)** | M5 | `app/site/decisions.py` (SQLite) | `tests/test_site_decisions.py` passes; a decision survives a new store object; BLOCKED refused | payload hash, conditional update, requester never approves | 0.5 day |
| 12 Scorecard and demo **(extra)** | M6 | `scorecard.py` run over the gold set; DEMO_CHECKLIST 12-minute script | `tests/test_site_scorecard.py` meets targets (not yet measured) | guess rate, safety, known failure reported | 1 day |

Not built (scope table, DESIGN): LangGraph wiring for the site pipeline, LLM router, LLM graders for the site, live search, reranker, queue, UI, CI.
