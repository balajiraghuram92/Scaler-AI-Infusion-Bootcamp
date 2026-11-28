# P13: eval harness and release gate for a KYC agent

A KYC agent (FICTIONAL applicants only) plus the harness that decides whether a build may ship. Status: code and tests written. The offline suite last ran on 28 Nov (158 passed, see the notes at the end). No live model, Application Insights or gate run has been done yet.

## What is in here

- `app/kyc/`: the LangGraph agent. Intake, then Python rule checks (age, document expiry, sanctions, address), then one LLM rationale call, then a deterministic decision. A `refer` pauses at `interrupt()` for a human.
- `app/eval/`: the harness. Runner with retries, a cost cap and per-case latency; scorecard with Wilson intervals, fairness on twins, sanctions recall and injection resistance; judge with calibration; drift check; severity verdict; release manifest; the gate CLI. Statistics live in `stats.py` and `drift_stats.py`.
- `app/observability/`: a tracer interface (no-op default, Application Insights stub) and PII masking.
- `app/core/llminfo.py`: `get_llm()`. Reads env names only, raises `ValueError` when config is missing, sets a 30 s request timeout.
- `tests/`: offline pytest. A conftest refuses real socket connections. Fixtures in `tests/fixtures/` are labelled FICTIONAL.
- `docs/` (one level up): DESIGN (with the scope table from the site), PHASES, STAGES and three ADRs for this pass.

## Setup

```bash
cd code
python -m venv .venv && source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

For live runs only: copy `.env.example` to a local `.env` and fill in the values. Never commit `.env`.

Variables (names only): `AZURE_HAIKU_ENDPOINT`, `AZURE_API_KEY`, `AZURE_HAIKU_MODEL_NAME` (needed by `get_llm()` and the live gate); `APPLICATIONINSIGHTS_CONNECTION_STRING` (only for `AppInsightsTracer`).

## Offline tests (no keys, no network)

```bash
pytest
```

Test files and what they prove:
- `test_rules.py`: age at 17 and 18, expiry on the as-of day, exact versus near sanctions match, address normalisation, accented names (typed with and without accents).
- `test_decision.py`: the LLM alone cannot reject, a reject needs a fail finding, a human cannot approve over a fail.
- `test_graph.py`: approve ends without an interrupt, refer creates an interrupt, resume completes the case, invalid JSON routes to refer.
- `test_red_team.py`: customer notes never reach the prompt; a model that obeys an injection cannot lower a reject or lift a referral; model claims never enter the reasons.
- `test_dataset.py`: class counts in each file, six identical twin pairs, every case has a label basis, duplicate ids refused across files, empty sanctions list refused.
- `test_harness.py`: the 49-case run with a scripted LLM reproduces the baseline numbers, fills every gated metric, and is deterministic (latency excluded).
- `test_scorecard.py`: false-approve, class accuracy, sanctions recall, injection resistance, disparate impact, Wilson interval, p99, cost.
- `test_stats.py`: Wilson, chi-square, p99, kappa, bootstrap, worked by hand.
- `test_drift_stats.py`: PSI, noise floor, KS (including the D = 0 case), Mann-Whitney.
- `test_severity.py`, `test_gate.py`: verdicts and exit codes 0, 1, 2, 3 with scripted scorecards.
- `test_manifest.py`: fingerprints change only when their part changes.
- `test_resilience.py`, `test_judge.py`, `test_masking.py`, `test_drift.py`, `test_config.py`: as before, with calibration kappa added. `test_config.py` now also checks the timeout reaches the client.
- `test_checkpoint.py`: unknown checkpointer refused; a refer paused at `interrupt()` survives a restart with the sqlite checkpointer (needs `langgraph-checkpoint-sqlite`).
- `test_labeller.py`: second-labeller kappa worked by hand on 10 cases; a blank or unknown label is refused; 50 cases is the gate-ready line.

## Release gate

Gate an existing scorecard without any LLM (useful in CI):

```bash
python -m app.eval.gate --scorecard /path/to/scorecard.json
```

Run the full harness against the live model (needs the three `AZURE_*` variables):

```bash
python -m app.eval.gate
```

Exit codes (ADR-003): `0` SHIP. `1` CONDITIONAL (a severe metric failed; sign-off needed). `3` BLOCK (a catastrophic metric failed). `2` could not run (missing config or baseline, bad JSON, missing LLM settings, cost cap exceeded, or any other error). Error text is masked before printing. A verdict line `GATE SHIP|CONDITIONAL|BLOCK` and a `MANIFEST <version>` line are printed.

Live calibration of the judge on the 5 labelled rationales:

```bash
python -c "from pathlib import Path; from app.core.llminfo import get_llm; from app.eval.calibration import calibrate; from app.eval.dataset import load_labelled; print(calibrate(get_llm(), load_labelled(Path('tests/fixtures/judge_calibration.json'))).model_dump_json(indent=2))"
```

## Config and baseline

- `app/eval/gate_config.json`: thresholds with their severities (in `severity.py`), `dataset_version` (`kyc-eval-v2.0`), the three dataset paths, the cost cap and prices, retry settings, and paths. Thresholds change through reviewed PRs.
- Prices and thresholds are **reference defaults** (decided 28 Nov). Verify prices against the Azure AI Foundry price list before any real run.
- `app/eval/baseline_scorecard.json`: derived by hand, from the 49 cases and the written policy (DESIGN 10a). It has not been produced by a run, and the labels are not yet blind-checked. Drift uses three fields.
- The as-of date (`2026-11-26`) drives the age and expiry rules. Change it only together with the fixtures and the baseline.

## Verify on first install

Live checks not run yet. After `pip install -r requirements.txt`, check these names:
- `langgraph.types` exports `interrupt` and `Command`, and `langgraph.checkpoint.memory` exports `MemorySaver`.
- `ChatAnthropic` in `app/core/llminfo.py` accepts `model`, `api_key`, `base_url`, `max_tokens`, `temperature` and `default_request_timeout` in the installed `langchain-anthropic` version. If `default_request_timeout` is rejected, use the version's timeout name and update ADR-005.
- `unicodedata.normalize("NFKD", ...)` folds `Ángel Gutiérrez Ñúñez` to `Angel Gutierrez Nunez`. Run `pytest tests/test_rules.py -q`.
- `langgraph.checkpoint.sqlite.SqliteSaver` exists in the installed `langgraph-checkpoint-sqlite`, and `SqliteSaver(sqlite3.connect(path, check_same_thread=False))` is accepted. Run `pytest tests/test_checkpoint.py -q`.
- `anthropic` exception class names (`RateLimitError`, `APITimeoutError`, `APIConnectionError`, `InternalServerError`) match `SDK_TRANSIENT_NAMES` in `app/eval/resilience.py`.
- `ChatAnthropic(default_request_timeout=...)` is accepted by the installed `langchain-anthropic`. Run `pytest tests/test_config.py -q` (the test uses a fake client, so it does not prove the real class accepts the kwarg).

## Fix pass (27 Nov 2026, static only, nothing run)

- `rules.py`: `normalize_text` folds accents with NFKD before the regex. The old regex turned each accent into a space, so an accented sanctioned name scored about 0.84 against its unaccented spelling and passed. Tests added in `test_rules.py`.
- `schemas.py`: `Applicant.customer_notes` (stored, never sent to the model).
- `llminfo.py`: 30 s request timeout (verify the kwarg).
- `stats.py` (new): Wilson, chi-square, disparate impact, nearest-rank p99, Cohen's kappa, bootstrap CI.
- `drift_stats.py` (new): PSI, noise floor, KS, Mann-Whitney. KS now returns p = 1 at D = 0. The site's single-series formula returned p = 0 there.
- `scorecard.py`: accuracy CI, sanctions recall, injection resistance, disparate impact and p, p99 latency, cost per case. New fields default to None.
- `runner.py`: segment, group, sanctions label and latency per case.
- `dataset.py`: `load_all_cases` (ids unique across files); an empty sanctions list is refused (fail closed).
- `severity.py` (new), `gate.py`, `thresholds.py`: severity verdict; exit 3 for BLOCK; missing catastrophic metrics fail; `dataset_paths` replaces `dataset_path`.
- `manifest.py` (new): fingerprints of model, prompts and config, printed on each run.
- `calibration.py`: reports kappa beside agreement; agreement still decides.
- Fixtures: sanctions gains SL-1005 (accented); `kyc_cases.json` gains `label_basis` and `sanctions_match`; new `kyc_extra_cases.json` (7) and `kyc_twins.json` (12).
- Tests: helpers import later-phase modules inside functions (a Phase 1 test collects with Phase 0 and 1 files only). `test_config`, `test_drift`, `test_judge`, `test_resilience`, `test_masking`, `test_harness` import later-phase modules inside the test that needs them. New: `test_stats`, `test_drift_stats`, `test_severity`, `test_manifest`, `test_red_team`.
- Docs: DESIGN scope table (136 rows), written labelling policy (10a), new sections 12 to 14; PHASES rows for 1, 3, 6, 8 and new phases 9 and 10; ADR-003 to ADR-005; STAGES rewritten to match.

**Reference code not written (design rows only):** shadow mode and canary; durable Postgres checkpointer; production drift on traffic; App Insights exporter; CI workflow; markdown report file; circuit breaker and jitter (no concurrency yet); a UI of any kind.

## Known limits

- Applicant references use an unkeyed SHA-256 of a six-digit id. Production should use HMAC with a key from Key Vault.
- The default checkpointer is in-memory. The `sqlite` option survives a restart on one machine. Production still needs a Postgres checkpointer and an authenticated resume.
- The sanctions list is a five-entry FICTIONAL fixture.
- Failed attempts are not metered (DESIGN open question 7). SDK errors are retried by class name, so a renamed class stops being retried silently until the names are checked on install.
- Labels were written by the same author who read the rules. The blind second-labeller sample is a template with no labels yet (DESIGN open question 1).
- Kappa is reported, not gated: five judge samples, and the labeller sample needs 50 cases.
- No UI and no deployment.

## Closed in the 27 Nov open-items pass

Static edits only. Nothing was run.

- SDK exceptions retried by class name: `resilience.py` `is_transient` and `SDK_TRANSIENT_NAMES`; `runner.py` now re-raises anything that is not transient. Tests: `test_sdk_rate_limit_is_retried_by_class_name`, `test_sdk_auth_error_is_not_retried`.
- Request timeout is wired and configurable: `llminfo.py` `get_llm(timeout_s)`; `thresholds.py` `request_timeout_s` (30.0); `gate.py` passes it. A zero timeout is refused. Test: `test_config.py::test_request_timeout_reaches_the_client`.
- Durable checkpointer option: `app/eval/checkpoint.py` (`memory` or `sqlite`), config keys `checkpointer` and `checkpoint_path`, `helpers.build_test_graph(checkpointer=...)`. Test: `test_checkpoint.py`. Added `langgraph-checkpoint-sqlite` to `requirements.txt`.
- Cohen's kappa on a second-labeller sample: `app/eval/labeller.py` (`load_second_labels`, `compare_labels`, `MIN_GATE_SAMPLE = 50`). Blind 10-case template: `tests/fixtures/second_labeller_sample.json`. Test: `test_labeller.py`.
- Sign-off table for every threshold and price: DESIGN section 12a.
- DESIGN scope totals corrected (102 rows, not 136). Failure-mode rows added for each change above.

**Still open after this pass:** the second labeller has not labelled anything; the SDK class names and the `default_request_timeout` kwarg are unverified against the installed packages; Postgres checkpointer and authenticated resume; failed attempts not metered; thresholds and prices are placeholders until signed off.

**Exit codes for the README row (27 Nov):** `0` SHIP, `1` CONDITIONAL, `3` BLOCK, `2` could not run. The site lists BLOCK as `2`; this project keeps `3` (DESIGN section 12).
Test run 27 Nov: 158 passed. Fixed: wilson_ci returns exactly 0.0 or 1.0 at 0 or n successes (float rounding gave 0.9999999999999999 in app/eval/stats.py).

## Closed in the 28 Nov build pass

- **Closed.** The 28 Nov decisions (gate thresholds, cost cap, cheap-tier prices, the rate card with USD to INR 88, the sign-off table in DESIGN 12a) are recorded as reference defaults. Values are unchanged; only their labels and the rate card changed. The first attempt was refused by the automatic permission check and was applied afterwards by the coordinator on the owner's direct instruction.
- No code or test was changed in this pass. Test run 28 Nov: 158 passed (`python -m pytest -q -p no:cacheprovider .` from `code/`).


- Gate p cut-off moved out of `gate.py` into `gate_config.json` and `GateThresholds.min_parity_p` (default 0.05). Test: `tests/test_gate_parity.py` (changing it changes the verdict). Test run: 162 passed (`pytest -q -p no:cacheprovider .`).
