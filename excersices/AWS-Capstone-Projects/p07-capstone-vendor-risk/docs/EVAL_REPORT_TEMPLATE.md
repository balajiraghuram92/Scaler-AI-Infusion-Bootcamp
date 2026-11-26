# Eval report: <run name>

Fill every `<placeholder>` from a real run. Do not copy numbers from another run. Report the offline fixture
run and any live run separately. Nothing in this template is a result.

## 1. Run details

| Field | Value |
|---|---|
| Date run | `<YYYY-MM-DD>` |
| Git commit | `<short sha>` |
| Command | `<exact command>` |
| Chat model | `<deployment name from config, never the key>` |
| Search provider and plan | `<Tavily plan or version>` |
| As-of date | `<YYYY-MM-DD>` |
| Budget | `max_searches=<n>`, `timeout_s=<n>` |
| Dataset | `<n> cases, <FICTIONAL or real>, labelled by <who>` |

## 2. Scorecard (risk level)

Definitions (CONTRACT.md, lead decision):
- **Accuracy** uses all reviews: a review is correct when its `risk_level` equals the expected level.
- **False approve**: a case expected at **medium or high** whose `risk_level` is **low**. A low result needs no
  human approval, so it counts as an approval.
- **False-approve rate** uses the cases expected at medium or high as its denominator. `n/a` when no case is
  expected at medium or high.

| Metric | Value | Definition | Count and denominator |
|---|---|---|---|
| Cases | `<n>` | Reviews scored | `<n>` |
| Correct risk level | `<n>` | risk_level equals the expected level | `<n>` |
| Accuracy | `<x.xxx>` | correct / cases | `<correct>` / `<cases>` |
| Expected medium or high | `<n>` | Cases whose expected level is medium or high | `<n>` |
| False approves | `<n>` | Expected medium or high, risk_level low | `<n>` |
| False-approve rate | `<x.xxx or n/a>` | false approves / expected medium or high | `<false approves>` / `<expected medium or high>` |
| Runs stopped at a budget | `<n>` | A search cap or the wall-clock limit ended the run early | `<n>` / `<cases>` |

Label rule for the fixtures (set by hand, not by the code): **low** means every check verified.
**medium** means no check contradicted and at least one unknown. **high** means at least one check contradicted.

## 3. Results by case

| case_id | Expected | Got | Correct | Stopped early | Notes |
|---|---|---|---|---|---|
| `<case_id>` | `<level>` | `<level>` | `<yes/no>` | `<reason or none>` | `<what went wrong, if anything>` |

## 4. Check-level verdicts

| Check | Verified | Contradicted | Unknown | Hits dropped: stale | Hits dropped: undated | Hits dropped: not trusted |
|---|---|---|---|---|---|---|
| security_report | `<n>` | `<n>` | `<n>` | `<n>` | `<n>` | `<n>` |
| no_recent_breach | `<n>` | `<n>` | `<n>` | `<n>` | `<n>` | `<n>` |
| data_region | `<n>` | `<n>` | `<n>` | `<n>` | `<n>` | `<n>` |
| subprocessors | `<n>` | `<n>` | `<n>` | `<n>` | `<n>` | `<n>` |

Counting the dropped hits needs the run's output or a debug log. The current code does not record drops.
Say so if the column is empty.

## 5. Failure modes seen

| Failure | Count in this run | How it was handled | Test that covers it |
|---|---|---|---|
| Budget stop: search cap | `<n>` | Checks after the cap are unknown, and the stop is recorded | `tests/test_research.py::test_search_budget_stops_the_run_and_says_so` |
| Budget stop: wall-clock limit | `<n>` | Checks after the limit are unknown | `tests/test_research.py::test_wall_clock_limit_stops_the_run_and_says_so` |
| Quote not verbatim | `<n>` | Dropped: no citation | `tests/test_research.py::test_quote_that_is_not_verbatim_in_the_text_is_dropped` |
| Search call raised an error | `<n>` | Caught by `_SafeSearch` (`graph/research.py`): no hits, the exception type name goes to `research_errors`, and the check is `unknown` | Not tested in this batch |

## 6. Cost and latency (live runs only)

| Measure | Value |
|---|---|
| Model input tokens per run (mean) | `<n>` |
| Model output tokens per run (mean) | `<n>` |
| Searches per run (mean) | `<n>` |
| Cost per run, USD | `<n>`, from `<price sheet and date>` |
| Latency per run, p50 / p95 | `<s>` / `<s>` |

Offline runs make no model or search calls, so this table stays empty for them.

## 7. Limits of this evidence

- The labels are hand-written. The case count is `<n>`, which is too small to quote a rate with confidence.
- Phrase matching is literal and does not read negation. Check each contradiction citation by hand.
- Search gives snippets, not full pages.
- The trusted-domain list is test data unless `<run>` used a list the team approved.
- Offline runs use a scripted model for policy verdicts and grader replies, so they show the wiring, not a judgement.

## 8. Decision

- Gate: `<pass / fail / hold>`
- Reason: `<one or two sentences that cite the rows above>`
- Next action: `<one action with an owner>`
