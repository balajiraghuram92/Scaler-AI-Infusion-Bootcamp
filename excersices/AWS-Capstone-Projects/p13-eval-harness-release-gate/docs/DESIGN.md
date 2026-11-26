# P13: Eval harness and release gate for a KYC agent

Status: design written, code written, **nothing run**. All applicants are FICTIONAL.

## 1. Problem framing

- A KYC (know-your-customer) agent screens applicants: it checks age, document validity, sanctions names and addresses, then approves, refers to a human, or rejects.
- The ask comes from a compliance lead (fictional framing): before any build of the agent ships, show evidence that it does not approve people it should refer or reject.
- A good result: a release gate that blocks a build which lets a sanctioned or underage applicant through, passes a build that matches the baseline, and produces numbers that anyone can reproduce offline.

## 2. Requirements

**Functional**

- F1. Intake validates applicant fields: `applicant_id`, name, date of birth, document number and expiry, declared address, document address.
- F2. Rule checks run in plain Python: age at least 18 on the as-of date; document not expired; sanctions match (exact after normalisation = fail, near match = review); declared address equals document address (= review if not).
- F3. The rationale comes from one LLM call through `get_llm()`. It returns JSON text: `rationale` and `suggested_decision`. We parse it into Pydantic.
- F4. Decision is `approve`, `refer` or `reject`, with reasons. A `reject` needs at least one rule finding with status `fail`. The LLM can never produce a reject on its own.
- F5. `refer` goes to a `human_review` node that calls `interrupt()`. A reviewer resumes the run with `Command(resume=...)`.
- F6. Eval dataset: 30 FICTIONAL cases with expected decisions (12 approve, 9 refer, 9 reject).
- F7. Scorecard: overall accuracy, accuracy by decision class, false-approve rate, schema validity rate.
- F8. LLM judge scores rationale quality. A calibration check runs the judge on 5 labelled rationales and must agree at least 80 percent of the time.
- F9. Drift check compares the current scorecard with a baseline JSON file, metric by metric, within a tolerance.
- F10. Retries with exponential backoff for transient errors only. Cost cap per run in plain Python (Decimal).
- F11. Tracer interface with a no-op default and an Application Insights adapter stub.
- F12. Applicant identifiers, emails and document numbers are masked in logs and traces.
- F13. Release gate: `python -m app.eval.gate`. Exit 0 = pass, 1 = gate failed, 2 = could not run. Thresholds live in `app/eval/gate_config.json`.

**Non-functional (with numbers)**

- N1. Offline suite: `pytest` makes no network calls (the conftest blocks sockets) and should finish in under 10 seconds (not yet timed).
- N2. Gate thresholds (PLACEHOLDERS, chosen by hand and not calibrated; open question 9): false-approve rate at most 0.0 on the 30-case set; schema validity at least 0.95; overall accuracy at least 0.90; drift tolerance 0.05 absolute on each drift metric.
- N3. Cost cap per run: USD 1.00 (config). Expected spend is about USD 0.045 per run at placeholder prices (section 11), so the cap is about 22 times the expected spend. If every case used all three attempts, the cost would be about USD 0.135, still under the cap. Failed attempts are not metered yet (open question 7).
  - *Review pass:* 0.05 changed to 0.045 to match section 11. The old "about 20 times headroom for retries" was wrong: the cap is about 22 times the expected spend and about 7 times the all-retries case.
- N4. Latency: offline p95 per case under 50 ms (not yet measured). Live p95 per case target under 3 s (one LLM call per case).
- N5. Retries: at most 3 attempts per case, base delay 0.5 s, cap 4 s.
- N6. Data: fictional data only. No applicant identifier in logs, spans or the LLM prompt. No state kept after the process ends (in-memory checkpointer).

## 3. What we reuse from Trip Buddy

| Trip Buddy part | Here | Status |
|---|---|---|
| `core/llminfo.py`: `ChatAnthropic` on the Azure endpoint, env variable names, `ValueError` on missing config | `app/core/llminfo.py` keeps the same env names, exposes only `get_llm(max_tokens)` | changed |
| LangGraph `StateGraph` with `interrupt()` and `Command(resume=...)` | `app/kyc/graph.py` with a refer-only interrupt | reused pattern, new graph |
| `eval_rag.py`: labelled cases and a hit-rate loop | `app/eval/runner.py` and `app/eval/scorecard.py` add class accuracy and false-approve rate | changed |
| Money maths in plain Python | `app/eval/cost.py` with `Decimal` | reused idea |
| Checkpointer per thread | `MemorySaver` per case in the harness | changed (Postgres in production) |
| FastAPI routers and SSE | not used; this project has no HTTP API | not used |
| Basic tracing (non-functional in Trip Buddy) | `app/observability/tracer.py` as an interface | new here |
| Hash and `compare_digest` for approval payloads | not used; no approval payloads here | not used |

## 4. Decisions and trade-offs

| Decision | Alternatives | Chosen | Why |
|---|---|---|---|
| Who decides approve, refer or reject | LLM decides; rules decide and LLM only adds rationale | Rules decide. The LLM can add a referral, never a reject or an approval it has no rule basis for | Auditable, testable offline, cannot be talked into a reject without evidence (ADR-001) |
| Rationale output format | `with_structured_output`; JSON text parsed by Pydantic | JSON text parsed by Pydantic | Same path offline and live, and a parse failure is a measurable metric (ADR-002) |
| Judge model | Separate judge model; same factory with a different prompt | Same `get_llm()` with a judge prompt, then calibrated | One provider config. A calibration check is what makes the judge trustworthy |
| False-approve denominator | Only expected-reject cases; reject and refer | Reject and refer (should-not-approve) | A refer case that gets approved is also a control failure |
| Drift direction | One-sided (worse only); two-sided | Two-sided, absolute tolerance | A jump up also needs an explanation, and the baseline is re-approved on purpose |
| Orchestration | Plain function with `if` statements; LangGraph | LangGraph | The refer path needs interrupt and resume, which the learner's Trip Buddy already uses |
| Checkpointer | Postgres (as in Trip Buddy); in-memory | In-memory for the harness | Cases are independent and the harness must run without a database |
| Thresholds | Constants in code; JSON config | JSON config | Thresholds change through reviewed config changes, not code edits |
| Retry | `tenacity` library; 15 lines of our own | Own function | Small, tested, and the retry-on set is explicit |
| Observability | Direct App Insights SDK; tracer interface | Tracer interface plus a stub | The harness stays offline. The adapter is added when a connection string exists |
| Evaluation platform | Azure AI Foundry managed evaluations; own harness | Own harness first, Foundry evaluations later as a second opinion | The metric maths must be visible and runnable offline. Foundry evaluations (very high priority in AZURE_REPLACEMENTS.md) become a cross-check once the numbers exist |

## 5. Architecture

```mermaid
flowchart LR
  subgraph Harness
    CASES[("kyc_cases.json")] --> RUN["runner.run_cases"]
    RUN --> RET["retry with backoff"]
    RUN --> COST["cost meter"]
    RUN --> TRACE["tracer"]
    RUN --> SC["scorecard"]
  end
  subgraph KYC_graph
    IN["intake"] --> RU["rules"]
    RU --> RA["rationale via get_llm"]
    RA --> DE["decide"]
    DE -->|refer| HR["human_review (interrupt)"]
  end
  RUN --> IN
  SC --> DR["drift vs baseline"]
  DR --> GATE["gate CLI: exit 0, 1 or 2"]
  CFG[("gate_config.json")] --> GATE
  JUDGE["LLM judge and calibration"] -.-> GATE
```

| Component | File | Responsibility |
|---|---|---|
| LLM factory | `app/core/llminfo.py` | `get_llm(max_tokens)`; fails fast on missing config |
| JSON parser | `app/core/structured.py` | Text to Pydantic model, or `None` |
| Contracts | `app/kyc/schemas.py` | `Applicant`, `RuleFinding`, `RationaleOut`, `KycDecision` with invariants |
| Rules | `app/kyc/rules.py` | Four pure rule checks and normalisation |
| Decision | `app/kyc/decision.py` | `decide()` and `resolve_human()` |
| Rationale | `app/kyc/rationale.py` | Prompt, text extraction, parsing |
| Nodes and graph | `app/kyc/nodes.py`, `app/kyc/graph.py`, `app/kyc/state.py` | LangGraph wiring with injected LLM, sanctions and as-of date |
| Eval models and data | `app/eval/models.py`, `app/eval/dataset.py` | Case and result contracts; fixture loaders |
| Runner | `app/eval/runner.py` | One loop for offline and live runs |
| Resilience and cost | `app/eval/resilience.py`, `app/eval/cost.py` | Backoff retries; spend cap |
| Scorecard | `app/eval/scorecard.py` | Accuracy, by class, false-approve, schema validity |
| Judge | `app/eval/judge.py`, `app/eval/calibration.py` | Rationale scoring; agreement with labels |
| Drift and gate | `app/eval/drift.py`, `app/eval/thresholds.py`, `app/eval/gate.py` | Baseline comparison; thresholds; exit codes |
| Observability | `app/observability/tracer.py`, `app/observability/masking.py` | Tracer interface and stub; masking filter |

## 6. State and contracts

**Graph state** (`KycState`, a TypedDict with plain dict values so checkpoints serialise cleanly):

| Key | Written by | Meaning |
|---|---|---|
| `applicant` | input, then `intake` | Validated applicant as JSON-safe dict |
| `case_ref` | `intake` | Masked reference (`case_` plus 10 hex characters of a hash) |
| `findings` | `rules` | List of `RuleFinding` dicts |
| `rationale`, `rationale_valid`, `llm_suggestion` | `rationale` | Advisory text; schema flag; suggested decision or `None` |
| `llm_usage` | `rationale` | Input and output token counts for the cost meter |
| `decision` | `decide`, then `human_review` | `KycDecision` dict |

**Pydantic contracts**

- `RationaleOut`: `rationale` (1 to 600 characters), `suggested_decision` (approve, refer or reject).
- `KycDecision` invariants: reject needs a `fail` finding; approve cannot exist with a `fail` finding; reasons are never empty.
- `JudgeVerdict`: `score` (1 to 5), `passes` (bool), `reason`.

**Scorecard JSON** (also the baseline format):

```json
{"cases": 30, "accuracy": 1.0, "accuracy_by_class": {"approve": 1.0, "refer": 1.0, "reject": 1.0},
 "false_approve_rate": 0.0, "schema_validity_rate": 1.0}
```

**CLI contract** for `python -m app.eval.gate`: `--config PATH` (default `app/eval/gate_config.json`) and `--scorecard PATH` (gate an existing scorecard instead of running the harness). Exit 0 on pass, 1 on gate failure, 2 when the gate cannot produce a verdict (missing file, bad config, missing LLM settings, cost cap exceeded, or any other error that stops the run). `main` catches every exception before printing, so an uncaught traceback can never exit 1 and be read as a gate failure.

## 7. Data and memory

| Data | Where | Read by | Notes |
|---|---|---|---|
| 30 eval cases | `code/tests/fixtures/kyc_cases.json` | `dataset.load_cases` | FICTIONAL. Expected decision per case |
| Sanctions list (4 entries) | `code/tests/fixtures/sanctions_fictional.json` | `dataset.load_sanctions` | FICTIONAL names; injected into the graph |
| Judge calibration (5 items) | `code/tests/fixtures/judge_calibration.json` | `dataset.load_labelled` | Human good or bad labels |
| Baseline scorecard | `code/app/eval/baseline_scorecard.json` | `drift.load_baseline` | Derived by hand, then re-derived statically in the review pass (see section 10) |
| Gate config | `code/app/eval/gate_config.json` | `thresholds.GateConfig` | Thresholds, as-of date, cost settings, paths |

- No database. No user memory. Each case uses its own `thread_id` (`eval-<case_id>`), and the in-memory checkpointer is dropped when the run ends.
- Per-user filtering does not apply, because no user data is stored. The equivalent rule here: a case reads only its own applicant record.

## 8. Security and isolation

- FICTIONAL data only. Fixtures are labelled as fictional.
- The decision is computed in Python. The LLM output can only add a referral.
- `applicant_id` comes from the case record, never from LLM output.
- Data minimisation: the rationale prompt contains rule findings only. It does not include the name, date of birth or document number.
- Logs and spans carry `case_ref` (a hash), not the applicant id. `MaskingFilter` is a second line of defence.
- The harness keeps no state after the run. A refer case waits in the checkpointer until a reviewer resumes it.
- Secrets: variable names only in `.env.example`. Real values stay in a local `.env` that is never committed.
- Known limit: an unkeyed SHA-256 of a six-digit id can be brute-forced. Production should use HMAC with a key held in Key Vault (open question 3).

## 9. Failure modes

| Failure | Handling | Test that proves it |
|---|---|---|
| LLM timeout or connection error | Retry with backoff, up to 3 attempts, for `TimeoutError` and `ConnectionError` only. Then the case is recorded with `error` and counted as wrong. Live SDK exceptions are not on this list yet (open question 8) | `tests/test_resilience.py::test_runner_records_an_error_row_after_retries_are_spent` |
| LLM returns invalid JSON or wrong schema | `rationale_valid=False`; the decision becomes `refer` (never auto-approve without a rationale on file) | `tests/test_graph.py::test_invalid_rationale_routes_to_refer` |
| LLM suggests reject with no rule evidence | Decision is `refer` with a reason | `tests/test_decision.py::test_llm_alone_cannot_reject` |
| Reject without a fail finding | `KycDecision` raises `ValidationError` | `tests/test_decision.py::test_reject_needs_rule_evidence` |
| Human approves over a fail finding | Validation error on resume | `tests/test_decision.py::test_human_cannot_approve_over_a_fail` |
| Refer case | `interrupt()` pauses the run; `__interrupt__` is returned | `tests/test_graph.py::test_refer_creates_an_interrupt_and_pauses_at_human_review` |
| Cost cap exceeded | `CostCapExceeded` stops the run; gate exits 2 | `tests/test_resilience.py::test_cost_cap_raises_once_exceeded`; `tests/test_gate.py::test_main_exits_2_when_the_cost_cap_is_exceeded` |
| Missing LLM settings | `get_llm` raises `ValueError`; gate exits 2 | `tests/test_config.py::test_get_llm_fails_fast_without_env` |
| Missing or corrupt baseline or config | `OSError` or `ValidationError`; gate exits 2 | `tests/test_gate.py::test_main_exits_2_when_the_config_is_missing`; `tests/test_gate.py::test_main_exits_2_when_the_baseline_is_missing`; `tests/test_gate.py::test_main_exits_2_on_a_scorecard_that_is_not_json` |
| Any other error that stops the run (for example a provider SDK error) | `main` prints the masked message and exits 2 | `tests/test_gate.py::test_main_exits_2_on_an_llm_error_that_is_not_retried` |
| Drift above tolerance | Gate exits 1 with the metric named | `tests/test_drift.py::test_metric_outside_tolerance_is_flagged` |
| Judge disagrees with labels | Calibration fails below 0.8 agreement | `tests/test_judge.py::test_calibration_passes_at_four_of_five` (and `..._fails_at_three_of_five`) |
| Applicant id or email in a log line | `MaskingFilter` rewrites the message | `tests/test_masking.py::test_log_masks_identifiers_before_they_are_written` |
| Raw id in a trace attribute | Runner passes only `case_id` and `case_ref` | `tests/test_masking.py::test_tracer_receives_only_the_masked_reference` |
| Restart mid-run | Cases are independent; rerun from the start. No partial state is persisted | Not tested live (manual) |
| Double run or double click | Gate and harness are read-only; the same inputs give the same scorecard | `tests/test_harness.py::test_harness_is_deterministic` |
| Provider down for every case (each call fails with a retried error) | Accuracy and schema validity fall; the gate fails (exit 1) | `tests/test_harness.py::test_invalid_llm_output_lowers_accuracy_and_schema_validity_but_not_false_approve` (the run); `tests/test_gate.py::test_schema_validity_below_minimum_fails` (the rule) |

## 10. Evaluation plan

- **Dataset:** 30 FICTIONAL cases. 12 approve, 9 refer, 9 reject. Boundary cases: age exactly 18 (approve), age 17 (reject), document expiring on the as-of day (approve), document expired the day before (refer), case and spacing variants of a sanctioned name (reject), name one letter off a sanctioned name (refer).
- **Metrics:**
  - Overall accuracy and accuracy by class (approve, refer, reject).
  - False-approve rate = approvals on expected refer or reject cases, divided by the count of those 18 cases.
  - Schema validity = valid rationales, divided by answered cases (errors excluded).
  - Judge agreement with 5 human labels.
  - Drift: each of accuracy, false-approve rate and schema validity against the baseline.
- **Targets (placeholders, see N2):** false-approve 0.0; schema validity at least 0.95; accuracy at least 0.90; drift tolerance 0.05.
- **Offline pytest (no network):** rules at boundaries; decision invariants; graph routes and interrupt; scorecard arithmetic; scripted gate scorecards; drift; retries; cost cap; masking; judge calibration with a scripted judge; and an end-to-end harness run with a fake LLM.
- **Live evals (not run yet):** `python -m app.eval.gate` against the real LLM; calibration with the real judge (command in the code README).
- **Honest note on the baseline:** the baseline (accuracy 1.0, false-approve 0.0, schema validity 1.0) was derived by hand. The review pass re-derived it statically: each of the 30 cases was run through the four rules in `app/kyc/rules.py` (age on 2026-11-26, document expiry, normalised exact sanctions match, `difflib` ratio at 0.88 for near matches, address comparison), then through `decide()`. Outcome: 12 approve, 9 refer and 9 reject, all matching the labels, so the numbers stand. Near-match ratios: "Vera Quorem" 0.91, "Ilan Vorski" 0.95, "Mireille Dunsani Okoro" 0.95 (all refer). The derivation assumes the scripted LLM returns valid JSON that suggests approve, as `CLEAN_RATIONALE` does. It has not been produced by a run. The first real run decides whether it stands.
- **Insight to state in interviews:** because rules decide, the false-approve rate measures rule coverage, not LLM behaviour. The LLM can only add referrals. Its risk shows up as schema failures, judge disagreement and extra referrals.

## 11. Cost and latency budget

- Per case: one rationale call. Estimate about 900 input tokens (system prompt plus findings) and about 120 output tokens. Retries add up to two more calls per case.
- Per run: 30 calls, about 27,000 input and 3,600 output tokens.
- Prices in `gate_config.json` are PLACEHOLDERS: USD 1.00 per million input tokens and USD 5.00 per million output tokens. Verify against the Azure AI Foundry price list before any real use. Not verified in this batch.
- Cost per run at placeholder prices: 27,000 times 1.00 plus 3,600 times 5.00, all divided by 1,000,000, which is about USD 0.045. The cap is USD 1.00.
- Latency: offline p95 under 50 ms per case. Live p95 target under 3 s per case. The run is sequential, so 30 cases take about 60 s live.
- Judge calibration uses 5 extra calls. A full judge pass over the dataset is not part of the gate in this version.

## 12. Open questions

1. Should a sanctions exact match with a different date of birth be a referral rather than a reject? The current rule rejects on name alone.
2. The fuzzy threshold (0.88) was chosen by hand. It needs a larger labelled set to calibrate.
3. Production hashing: switch from an unkeyed SHA-256 to HMAC with a Key Vault key. Who holds that key?
4. Production checkpointer: Postgres, as in Trip Buddy. Who is allowed to resume a refer case (auth on the resume endpoint)?
5. Should the judge run inside the gate? It would add cost and a second source of variance.
6. Pin the model version for both the rationale and the judge, so drift means a change in our code and not in the provider.
7. Failed attempts are not metered. `runner.py` records usage only from a finished graph run, so the spend of a failed attempt does not count against the cap. Fix before the first live run: meter each provider call, not each finished case.
8. Live provider errors are not retried. `RetryPolicy.retry_on` covers only `TimeoutError` and `ConnectionError`. The Anthropic SDK raises its own exception classes, so a live timeout stops the run (exit 2) instead of retrying. Add those classes once the first live run confirms their names.
9. Gate thresholds (0.0, 0.95, 0.90, 0.05) are placeholders chosen by hand. Who signs them off before a release, and with what labelled evidence?

## 13. Four senior interview questions

1. Why must the LLM be unable to reject, and what does that do to your false-approve risk? *Hint: rule coverage becomes the risk. Name the rules that could miss a case.*
2. How did you choose the false-approve denominator and the zero threshold? *Hint: refer cases count. Explain what a single false approve means in a 30-case set and when you would relax the threshold.*
3. Your drift check is two-sided. When is that the wrong choice? *Hint: a metric that is meant to improve should be one-sided, but then a silent regression on another metric can hide.*
4. How do you know the judge is right? *Hint: calibration against labelled rationales, the agreement threshold, the size of 5 samples, and how you would re-calibrate when the model changes.*
