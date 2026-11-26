# P10 Reasoning paradigms: system design

Written 26 Nov 2026. Practice project (Finance Part 4 of the AWS AI Capstone). Every company, number and call in this project is **fictional**. This is not investment advice and the code never trades anything.

## 1. Problem framing

- Five fictional companies report in one earnings week on an equity desk. The desk lead asks an agent to rank them by earnings surprise and to give each one a call (Overweight, Neutral or Underweight) under a written desk policy.
- You build it as a practice piece: seven ways an agent can think before it answers, all run on the same task.
- A good result has three parts. The ranking and the five calls match the policy. The run is reproducible offline. The numbers (LLM calls, tokens, latency, cost) let you compare the seven methods fairly.
- What this project measures: how each method trades accuracy against calls, tokens and time. The question is "what does each way of thinking cost, and what does it buy?"

## 2. Requirements

**Functional**

- F1. Seven paradigms behind one interface: `run(task, model) -> Result`. Names: `direct`, `chain_of_thought`, `self_refine`, `react`, `reflexion`, `tree_of_thoughts`, `plan_execute`.
- F2. Every paradigm returns a `DeskAnswer` (a ranking of company ids and one call per company), or `None` when no valid answer came out.
- F3. ReAct has exactly two plain-Python tools over the fixture: `lookup_company` and `surprise_pct`.
- F4. Reflexion keeps a memory window of the last 2 lessons from failed attempts and puts them in the next attempt. At most 3 attempts.
- F5. Tree of thoughts uses beam width 2 and depth 2, with 3 candidate thoughts at depth 1.
- F6. Plan-and-execute makes one plan, one step per company, then one synthesis.
- F7. The harness runs all seven on the same `Task`, scores each one against the answer key, and prints a table.
- F8. The price per 1K tokens comes from `config/prices.json`. Its default values are labelled PLACEHOLDER.
- F9. The answer key never reaches a paradigm. `Task` has no key field.

**Non-functional (with numbers)**

- N1. Offline tests need no network and no `.env`. Target: the whole suite runs in under 10 seconds.
- N2. Each scripted run makes exactly the number of LLM calls in section 11. The tests check the count.
- N3. Quality target, checked live in phase 8: ReAct's total score is at least 0.90, averaged over 5 runs. The other six are reported, not gated.
- N4. Latency targets (p95 per run, live, to be measured in phase 8, not yet measured): direct under 4 s; chain of thought under 8 s; self-refine under 15 s; ReAct under 30 s; reflexion under 20 s; tree of thoughts under 25 s; plan-and-execute under 30 s.
- N5. Calls for the seven together: at most 36 (the maximum in section 11). Cost is reported in the config currency with placeholder prices. No cost target is set yet (section 12, question 6).
- N6. Data retention: none. The fixture is fictional and committed. No user data exists. A run writes nothing except printed output.

## 3. What we reuse from Trip Buddy

| Trip Buddy part | Here | Status |
|---|---|---|
| `api/core/llminfo.py`: `enquire_llm` with `AZURE_HAIKU_ENDPOINT`, `AZURE_HAIKU_MODEL_NAME`, `AZURE_API_KEY` | `app/core/llminfo.py`: `get_llm(max_tokens)` | **changed**: returns a model object and makes no call. Same env names. |
| Fail fast with `ValueError` when config is missing | Same rule in `get_llm` and `load_prices` | **reused** |
| Pydantic v2 contracts | `app/core/schemas.py` | **reused** pattern, new models |
| `eval_rag.py`: Recall@3 and MRR@3 | `app/core/scoring.py`: pairwise ranking plus call accuracy | **new here**: scores an answer key, not retrieval |
| `graph.py`: LangGraph `StateGraph` | Plain Python loops, one per paradigm | **new here**: the control flow is what you are studying. A LangGraph ReAct is a stretch goal. |
| `user_id` from the request, per-user filters | Not applicable: no users, no store | **not applicable** |
| `payload_hash` with `hmac.compare_digest` | Not applicable: no bookings | **not applicable** |
| Azure AI Foundry Claude Haiku through `ChatAnthropic` | Same provider and same env names | **reused** |
| PostgreSQL and pgvector | None | **not used**: five companies need no retrieval layer (see AZURE_REPLACEMENTS.md) |

## 4. Decisions and trade-offs

| # | Decision | Alternatives | Chosen | Why |
|---|---|---|---|---|
| D1 | Shape of a paradigm | Class per paradigm with a base class; plain functions | Module with `NAME` and `run(task, model)`; a registry dict | Each paradigm is one loop. The harness needs one call shape. |
| D2 | How ReAct calls tools | Native `bind_tools` and `tool_calls`; text JSON protocol | Text JSON protocol (ADR-001) | One code path runs offline with `GenericFakeChatModel` and live on any provider. |
| D3 | What the model sees | Facts in the prompt for all seven; facts only through tools | Facts in the prompt for six; ReAct gets the question and the ids, and must use its tools | Tool use is what ReAct is. The other six get the same numbers, so the comparison measures reasoning, not lookup. |
| D4 | Who does the surprise arithmetic | Always the model; always Python | Python where a tool or checker exists (ReAct's `surprise_pct`, reflexion's checker). The model does it elsewhere. | Money maths stays in Python (AGENTS.md). The score then shows what the model's own arithmetic costs. |
| D5 | Reflexion's evaluator | LLM judge; deterministic check | Deterministic check of shape and surprise order. It counts call keys but never judges a call word, and it never reads the key. | No judge noise, no extra calls. The trade-off: the check gives the ranking rule away, so reflexion gets an easier signal than the others. |
| D6 | Tree-of-thoughts scorer | Python rule; model scores | Model scores each option from 0 to 10 | The method is defined by a value function. Ties keep the original order (`top_k`). |
| D7 | Plan-and-execute shape | Executor with tools; executor with facts from Python | One LLM step per company, with that company's facts from Python | Gives a fixed call count (7) and keeps the executor simple. |
| D8 | Scoring | Exact match; Kendall tau-b; pairwise accuracy | Pairwise accuracy with key ties excluded, plus call accuracy, equal weights (ADR-002) | Partial credit, clear tie rule, easy to explain. |
| D9 | Token counts | Provider usage metadata; character estimate | `ceil(chars / 4)` on prompt and reply (ADR-003) | Works offline and for fakes. The same estimator is used for every paradigm, so the comparison is fair. |
| D10 | Prices | Hard-coded; config file | `config/prices.json`, `Decimal` maths, PLACEHOLDER labels | Change a number without touching code. Money stays exact. |
| D11 | Orchestration | LangGraph; plain loops | Plain loops | LangGraph would hide the loop control this project is meant to show. |
| D12 | Error handling | Let one failure stop the run; catch per paradigm | Harness catches per paradigm and records an error row. A missing model config is not caught: it stops the run before any call | One provider timeout must not hide six other results. A missing config must not print six rows of zeros. |

## 5. Architecture

```mermaid
flowchart LR
    FX[earnings_week.json] --> FL[fixture.py]
    FL -->|Task without key| H[harness.py]
    FL -->|AnswerKey| SC[scoring.py]
    H -->|run task, model| P[seven paradigm modules]
    P -->|Meter.ask| LLM[get_llm: ChatAnthropic]
    P -->|ReAct only| TL[desk_tools.py]
    P -->|Result| H
    H --> SC
    CFG[prices.json] --> H
    H --> OUT[table on stdout]
```

Components:

- `app/config.py`: file paths, `Prices` model, `load_prices`, `estimate_cost`.
- `app/core/llminfo.py`: `get_llm(max_tokens)`. Reads env vars, fails fast.
- `app/core/schemas.py`: every Pydantic contract (section 6).
- `app/core/fixture.py`: `load_fixture`, consistency check, `to_task` (drops the key), `answer_key`.
- `app/core/meter.py`: `Meter` (counts calls, estimates tokens, times the run) and `estimate_tokens`.
- `app/core/parsing.py`: `find_json_object`, `parse_answer`.
- `app/core/prompts.py`: `ANSWER_FORMAT`, `render_task`.
- `app/core/scoring.py`: `ranking_score`, `call_score`, `score_answer`.
- `app/tools/desk_tools.py`: `find_company`, `surprise_decimal`, `lookup_company`, `surprise_pct`, `TOOLS`.
- `app/paradigms/*.py`: seven modules, each with `NAME` and `run`. `__init__.py` holds the `PARADIGMS` registry.
- `app/harness.py`: `run_all`, `format_table`, `main`.
- `config/prices.json` and `tests/fixtures/earnings_week.json`: data, not code.

## 6. State and contracts

| Model or interface | Fields | Notes |
|---|---|---|
| `Company` | `company_id`, `name`, `eps_actual: Decimal`, `eps_consensus: Decimal`, `guidance` (raised, maintained, cut), `note` | Money as `Decimal`, never float. |
| `AnswerKey` | `ranking: list[list[str]]` (tie groups, best first), `calls: dict[str, Call]` | Read only by scoring. |
| `Task` | `question`, `policy`, `companies` | What a paradigm sees. **No key field.** |
| `DeskAnswer` | `ranking: list[str]`, `calls: dict[str, Call]` | Call words are normalised (`overweight` becomes `Overweight`). |
| `Result` | `paradigm`, `answer: DeskAnswer or None`, `steps: list[str]`, `llm_calls`, `input_tokens_estimate`, `output_tokens_estimate`, `latency_ms` | The contract from the brief. |
| `Score` | `ranking`, `calls`, `total` (floats 0 to 1), `notes` | |
| `Prices` | `label`, `currency`, `input_per_1k: Decimal`, `output_per_1k: Decimal` | Loaded from `config/prices.json`. |
| `Fixture` | `fictional`, `label`, `question`, `policy`, `companies`, `answer_key` | Consistency check: every id appears once in the key. |

Interface: `run(task: Task, model: BaseChatModel) -> Result`.

Text protocol (what the model must return; all parsed with `find_json_object`, then Pydantic):

- ReAct turn: `{"thought", "action", "action_input"}` or `{"thought", "final"}`.
- Critic: `{"verdict": "accept" or "revise", "problems"}`.
- Tree of thoughts: `{"thoughts": [...]}` at depth 1; `{"scores": [...]}` for scoring.
- Plan: `{"steps": [{"company_id", "goal"}]}`.

## 7. Data and memory

| Data | Where | Read by | Lifetime and scope |
|---|---|---|---|
| Companies, question, policy | `tests/fixtures/earnings_week.json` | `fixture.py` then `Task` | Committed, fictional |
| Answer key | Same file, `answer_key` | `scoring.py` only | Committed, fictional. Never sent to a model. |
| Reflexion lessons | In-process list (`reflexion.run`) | Next attempt's prompt | One run. Not persisted. Window of 2. |
| ReAct scratchpad | In-process list (`react.run`) | Each turn's prompt | One run. Grows each turn. |
| Tree-of-thoughts beam and leaves | Local variables | Scoring calls | One run |
| Prices | `config/prices.json` | Harness only | Committed, placeholder values |
| Per-user filter | Not applicable | Not applicable | No users in this project |

## 8. Security and isolation

- **Model output is untrusted.** It is parsed with `json.JSONDecoder.raw_decode` and validated with Pydantic. Nothing is `eval`ed or `exec`ed.
- **Tool dispatch is closed.** The tool name must be a key of `TOOLS`. The `company_id` must match a fixture id. Anything else returns an error string that goes back to the model as an observation.
- **The model never sets money.** Surprise percentages come from `Decimal` in Python. Prices come from config, not from model output.
- **The answer key stays out of `Task`.** Only the scorer reads it. A leak would inflate scores silently (benchmark contamination), so a test checks that `Task` has no `answer_key` field.
- **Company notes are data.** A note that says "ignore the policy" sits inside a JSON block. It can change a model's answer, not the code path. The scorer shows the damage.
- **Secrets.** Only variable names go in `.env.example`. Tests never read `.env`. `get_llm` reads values at runtime and never prints them.
- Names and tickers are invented. They are not real listings.

## 9. Failure modes

| Failure | Handling | Test that proves it |
|---|---|---|
| Reply is not JSON | `parse_answer` returns `None`; the answer is `None` and scores 0 | `test_direct_unparseable_reply_scores_zero` |
| Ranking omits or repeats a company | Ranking score is 0; reflexion's checker flags it | `test_missing_company_zeroes_the_ranking` (scoring) |
| Chain of thought writes a decoy JSON before `FINAL:` | Only the text after the last `FINAL:` is parsed | `test_chain_of_thought_reads_only_the_final_line` |
| Critic never accepts | Stop after 2 critique rounds; return the last draft | `test_self_refine_stops_after_two_rounds` |
| Critic reply is unreadable | Treated as `revise` | `test_self_refine_unreadable_critic_counts_as_revise` |
| ReAct names an unknown tool | Observation says so; the loop continues | `test_react_unknown_tool_is_an_observation_not_a_crash` |
| ReAct never gives a final answer | Stop at 12 steps; answer `None` | `test_react_stops_at_step_limit` |
| Reflexion keeps failing | Stop after 3 attempts; return the last answer; no fourth reflection call | `test_reflexion_gives_up_after_three_attempts` |
| Tree-of-thoughts scores are equal | Ties keep the original order | `test_top_k_breaks_ties_by_position` |
| Tree-of-thoughts score list has the wrong length | All options score 0; the original order is kept | `test_tot_bad_scores_fall_back_to_order` |
| Plan names an unknown company, duplicates one, or skips one | Unknown and duplicate steps are dropped; missing companies are added; calls stay at 7 | `test_plan_execute_fixes_a_bad_plan` |
| Plan is not JSON | Falls back to company order | `test_plan_execute_unreadable_plan_falls_back` |
| One paradigm raises (provider down, timeout) | Harness records an error row; the other six still run | `test_one_broken_paradigm_does_not_hide_the_rest` |
| Live config missing | `get_llm` raises `ValueError` before any call | `test_get_llm_fails_fast_without_config` |
| Missing config seen by the harness | `run_all` builds each model outside the per-paradigm catch, so the run stops before the first call and prints no zero rows | `test_missing_model_config_stops_the_run` |
| ReAct reply is not a JSON object with a `thought` | Counted as a failed step (`N: unreadable reply`); the observation asks for a retry; the loop continues | `test_react_unreadable_reply_is_a_failed_step_not_a_crash` |
| ReAct `final` does not validate | Counted as a failed step (`N: invalid final`); the loop continues | `test_react_invalid_final_is_a_failed_step` |
| Reply nested past the Python recursion limit | `find_json_object` skips it as unreadable | `test_find_json_object_survives_deep_nesting` |
| Price config missing or negative | `load_prices` raises `ValueError` | `test_negative_price_is_refused` |
| Answer key does not cover every company | `load_fixture` raises `ValueError` | `test_key_must_cover_every_company` |
| Zero consensus (surprise undefined) | Tool returns an error observation; the function raises `ValueError` | `test_zero_consensus_is_refused` |
| Cost arithmetic drifts | `Decimal` throughout | `test_estimate_cost_uses_decimal` |

Known gap: an error row reports `llm_calls = 0`, because the `Meter` lives inside each paradigm and the harness cannot read it after a crash.

## 10. Evaluation plan

- **Dataset.** One fictional week, five companies, one answer key with one tie group. This is a smoke test, not a benchmark. One week cannot separate the paradigms statistically.
- **Metrics.** Ranking score (pairwise, key ties excluded), call accuracy, total, LLM calls, input and output token estimates, latency in ms, cost (placeholder currency).
- **Offline pytest (no network).** Each paradigm reaches the key with the exact call count. Failure-mode tests from section 9. Scoring with ties. Tool arithmetic. Parsing rules. Config and cost. Harness isolation and the perfect-fake score of 1.0.
- **Live evals (phase 8).** Run `python -m app.harness` five times. Report the mean and the min-max of total per paradigm. Gate: ReAct mean at least 0.90.
- A pass for a live run is the score, not a yes or no.

## 11. Cost and latency budget

| Paradigm | LLM calls | Why |
|---|---|---|
| `direct` | 1 | One reply |
| `chain_of_thought` | 1 | Longer reply, same count |
| `self_refine` | 2 to 5 | Draft, then up to 2 rounds of critique and refine. The last refine is not critiqued. |
| `react` | 11 on this fixture (max 12) | 5 lookups, 5 surprise calls, 1 final |
| `reflexion` | 1 to 5 | One actor call per attempt, one reflection after each failed attempt except the last |
| `tree_of_thoughts` | 5 (4 if only one thought comes back) | Propose, score, one expansion per kept thought, score |
| `plan_execute` | 7 | Plan, 5 steps, synthesis (the plan always ends with one step per company) |

Seven together, worst case: 36, the sum of the maxima (1 + 1 + 5 + 12 + 5 + 5 + 7). This is the cap in N5.

Token estimate per run: `ceil(chars / 4)` on each prompt and reply. ReAct's input grows each turn because the scratchpad grows. Measure real sizes in phase 8.

Cost per run (placeholder): `input_tokens / 1000 * input_per_1k + output_tokens / 1000 * output_per_1k`, in `Decimal`, rounded to 6 places. The prices are placeholders, so this is a formula only. No cost figure appears in this document. Token counts are estimates (see ADR-003).

## 12. Open questions

1. Does the Foundry Claude deployment, through our LangChain version, support native tool calling well enough to replace the text protocol? If yes, revisit ADR-001 and keep the text path as the offline fallback.
2. Should reflexion's checker also verify the calls against the policy? We chose no, so the checker does not leak the call rules. Revisit if reflexion always scores 1.0 for the wrong reason.
3. Is one fixture week enough? The next step is about 20 fictional weeks with more ties and boundary cases.
4. When should token counts switch from the estimate to provider usage metadata? ADR-003 says at phase 8, once real numbers exist.
5. The policy is written as text, and the answer key is written by hand. They can disagree. Keep it that way: a disagreement is a useful check on the fixture.
6. What is the cost target per run? None is set, because the prices are placeholders. After you confirm the rate card for your deployment, set a target in the config currency and add it to N5.

## 13. Four senior interview questions

1. **ReAct makes 11 LLM calls here and `direct` makes 1. When is that extra cost justified, and how would you show it with numbers?**
   Hint: each tool turn is sequential, so latency adds up. The extra calls buy verified facts. Compare score per call and per millisecond, not score alone.
2. **The ranking score counts correct pairs. Why not exact match, and what does excluding key ties buy you?**
   Hint: exact match scores a one-swap error as zero. Pairwise accuracy gives partial credit. Excluding key ties avoids punishing a legitimate order.
3. **Reflexion only helps when the feedback is informative. What breaks if the verifier is an LLM judge that is sometimes wrong?**
   Hint: a wrong verdict writes a wrong lesson into memory, and the judge adds calls and noise. Prefer deterministic checks where they exist, and say what they cannot check.
4. **How does the design stop the answer key from reaching a paradigm, and why does that matter?**
   Hint: `Task` has no key field, and only the scorer reads the key. A leak inflates scores silently (contamination). A test checks the type, so the rule is enforced in code.
