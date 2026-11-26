# P13: eval harness and release gate for a KYC agent

A KYC agent (FICTIONAL applicants only) plus the harness that decides whether a build may ship. Status: code and tests written, **not run yet**.

## What is in here

- `app/kyc/`: the LangGraph agent. Intake, then Python rule checks (age, document expiry, sanctions, address), then one LLM rationale call, then a deterministic decision. A `refer` pauses at `interrupt()` for a human.
- `app/eval/`: the harness. Runner with retries and a cost cap, scorecard, LLM judge with calibration, drift check against a baseline, and the gate CLI.
- `app/observability/`: a tracer interface (no-op default, Application Insights stub) and PII masking for logs and spans.
- `app/core/llminfo.py`: `get_llm()`. Reads env names only and raises `ValueError` when config is missing.
- `tests/`: offline pytest. A conftest refuses real socket connections. Fixtures live in `tests/fixtures/` and are labelled FICTIONAL.
- `docs/` (one level up): DESIGN, PHASES and two ADRs.

## Setup

```bash
cd code
python -m venv .venv && source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

For live runs only: copy `.env.example` to a local `.env` and fill in the values. Never commit `.env`.

Variables (names only, see `.env.example`):
- `AZURE_HAIKU_ENDPOINT`, `AZURE_API_KEY`, `AZURE_HAIKU_MODEL_NAME`: needed by `get_llm()` and the live gate.
- `APPLICATIONINSIGHTS_CONNECTION_STRING`: needed only if you construct `AppInsightsTracer`.

## Offline tests (no keys, no network)

```bash
pytest
```

Test files and what they prove:
- `test_rules.py`: age at 17 and 18, expiry on the as-of day, exact versus near sanctions match, address normalisation.
- `test_decision.py`: the LLM alone cannot reject, a reject needs a fail finding, a human cannot approve over a fail.
- `test_graph.py`: approve ends without an interrupt, refer creates an interrupt, resume completes the case, invalid JSON routes to refer.
- `test_harness.py`: the full 30-case run with a scripted LLM reproduces the baseline numbers.
- `test_gate.py`, `test_drift.py`: gate exit codes 0, 1 and 2 (scripted scorecards, plus `main` on the offline harness, a missing baseline, the cost cap and an unexpected LLM error); drift boundaries.
- `test_resilience.py`: backoff schedule, transient-only retry, cost cap.
- `test_judge.py`: calibration at 4 of 5 passes and at 3 of 5 fails.
- `test_masking.py`: identifiers are masked in logs; tracer attributes carry only the masked reference.

## Release gate

Gate an existing scorecard without any LLM (useful in CI):

```bash
python -m app.eval.gate --scorecard /path/to/scorecard.json
```

Run the full harness against the live model (needs the three `AZURE_*` variables):

```bash
python -m app.eval.gate
```

Exit codes: `0` gate passed. `1` gate failed (false-approve rate above threshold, schema validity or accuracy below minimum, or drift above tolerance). `2` gate could not run (missing config or baseline, bad JSON, missing LLM settings, cost cap exceeded, or any other error that stops the run). Error text is masked before printing.

Live calibration of the judge on the 5 labelled rationales:

```bash
python -c "from pathlib import Path; from app.core.llminfo import get_llm; from app.eval.calibration import calibrate; from app.eval.dataset import load_labelled; print(calibrate(get_llm(), load_labelled(Path('tests/fixtures/judge_calibration.json'))).model_dump_json(indent=2))"
```

## Config and baseline

- `app/eval/gate_config.json`: thresholds, the as-of date, the cost cap and prices, retry settings, and paths. Thresholds change through reviewed PRs, not code edits.
- Prices and thresholds in that file are **placeholders**. Verify prices against the Azure AI Foundry price list before any real run. The thresholds were chosen by hand and are not calibrated; set them in a reviewed PR after the first real run.
- `app/eval/baseline_scorecard.json`: the baseline. It was **derived by hand**, then re-derived statically in the review pass (DESIGN.md section 10). It has not been produced by a run. After the first real run, review the numbers and update the file in a PR, with the run's evidence.
- The as-of date (`2026-11-26`) drives the age and expiry rules. The fixtures are built for it, so change the date only together with the fixtures and the baseline.

## Verify on first install

Not run yet. After `pip install -r requirements.txt`, check these names:
- `langgraph.types` exports `interrupt` and `Command`, and `langgraph.checkpoint.memory` exports `MemorySaver`. Used in `app/kyc/nodes.py`, `app/kyc/graph.py` and `app/eval/gate.py`.
- `ChatAnthropic` in `app/core/llminfo.py` accepts `model`, `api_key`, `base_url`, `max_tokens` and `temperature` in the installed `langchain-anthropic` version.

## Known limits (see DESIGN.md open questions)

- Applicant references use an unkeyed SHA-256 of a six-digit id. That can be brute-forced. Production should use HMAC with a key from Key Vault.
- The checkpointer is in-memory (`MemorySaver`). Production needs a Postgres checkpointer, as in Trip Buddy, and an authenticated way to resume refer cases.
- The sanctions list is a four-entry FICTIONAL fixture. A real list needs its own loader and refresh process.
- Failed attempts are not metered, and live SDK exceptions are not on the retry list (DESIGN.md open questions 7 and 8).
- No UI and no deployment. Those are out of scope for this project and are not tested.

## Review pass (26 Nov 2026, static only, nothing run)

- Baseline re-derived by hand from the 30 fixture cases, `rules.py` and `decision.py`. Numbers unchanged: accuracy 1.0, false-approve 0.0, schema validity 1.0; 12 approve, 9 refer, 9 reject. The note in `baseline_scorecard.json` is updated.
- Placeholders: the `_note` in `gate_config.json` and this README now flag the thresholds as placeholders as well as the prices. DESIGN N2 and section 10 say the same.
- Exit codes: `gate.py` caught only `OSError`, `ValueError` and `CostCapExceeded`, so any other error exited 1, which reads as "gate failed". `main` now returns 2 for any error that stops the run, and the message names the exception type.
- Tests added in `tests/test_gate.py`: exit 0 on the offline harness, exit 2 for a missing baseline, the cost cap, and an unexpected LLM error. Exit 2 for missing config, bad scorecard JSON and missing LLM settings, and exit 1 for false-approve and drift, were already covered.
- DESIGN: test name corrected in section 9. Failure rows point to the gate tests. N3 spend corrected from 0.05 to 0.045, and the retry headroom sentence fixed. Section 12 gained open questions 7 to 9.
- PHASES: row 4 says which attempt count gives 0.5, 1.0, 2.0. Row 6 lists the exit-2 cases.

**Open issues (not fixed):**
- Failed attempts are not metered (DESIGN open question 7). Reason: the usage needs a per-call hook, which is a design change for the first live run.
- Live SDK exceptions are not retried (open question 8). Reason: the exception class names must be confirmed on a live install first.
- Gate thresholds are placeholders (open question 9). Reason: they need labelled evidence and a sign-off, not a static review.
- N1 (suite time) and N4 (latency) are not measured. Reason: nothing was run.
- Restart mid-run stays a manual check (DESIGN section 9).
