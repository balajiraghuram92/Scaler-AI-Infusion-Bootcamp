# P10 Reasoning paradigms: system design

Written 26 Nov 2026. Fix pass 27 Nov 2026 (scope table, nine desk paradigms, LATS, bug fixes). Open-items pass 27 Nov 2026: the hedge tree (13 calls), the AAPL thesis with a code figure check, top-k and top-p in `get_llm`, and `tree_lines` carried by `LatsRun`. Practice project (Finance Part 4 of the AWS AI Capstone). Every company, number and call in the desk fixture is **fictional**. The site's worked numbers (Coca-Cola briefing, tech trim) are **illustrative** sample figures, not live data. This is not investment advice and the code never trades anything.

## 0. Scope from the site page

Source: `balajiraghuram92.github.io/AWS-Capstone/finance-part-4-reasoning/index.html`, Section 6, "How an Agent Thinks". Status key: **Covered** (built as the site describes), **Changed** (built, with a stated difference and ADR or decision), **Concept** (taught in STAGES, no code), **Out of scope** (reason given), **Open** (not built yet, with the reason and the place it is tracked).

| # | Site item (section) | Where we cover it | Status |
|---|---|---|---|
| 1 | Seven reasoning paradigms as the goal (intro, 6.1) | Nine desk paradigms in `PARADIGMS` (`app/paradigms/`), LATS in `app/lats/` (D13, D14) | Changed |
| 2 | Earnings-week story, Monday to Friday (intro) | Problem framing, section 1 (the desk task). The site's companies are not used. | Changed |
| 3 | Map table: LLM calls per run per paradigm (6.1) | Section 11 gives our counts: self-refine 2 to 5, self-consistency 5, ReAct 11, CRITIC 1 to 3, reflexion 1 to 5, ToT 5, plan-execute 7, LATS 12 | Changed (D13, D16) |
| 4 | "Already covered" items: CoT, ReAct, voting, MCP, structured outputs (intro) | Reused: `chain_of_thought.py`, the ReAct text protocol (ADR-001), `self_consistency.py`, Pydantic contracts | Covered |
| 5 | Setup: `anthropic`, `claude-agent-sdk`, `yfinance`, `.env` with `ANTHROPIC_API_KEY` (setup) | `requirements.txt` is LangChain and Pydantic. `.env.example` holds Azure Foundry names. Live market data is row 22. | Out of scope (ADR-004: LangChain only, learner decision in AGENTS.md) |
| 6 | "Two things that trip people up": temperature removed from SDK 1.0 (intro) | `get_llm(temperature=None)` leaves the setting out. Self-consistency sets 0.8 in `harness._live_model`. Tests in `test_llminfo.py`. | Covered |
| 7 | Disclaimer: for learning only, not advice (page footer) | Header of this file and `code/README.md` | Covered |
| 8 | Self-refine: three roles (analyst, committee, refiner) on one `call_llm` (6.2) | `self_refine.py`: draft, critique, refine, all through `Meter.ask` | Covered |
| 9 | Self-refine: `NO_FURTHER_FEEDBACK` sentinel, at most 3 rounds (6.2) | JSON `accept` or `revise` verdict, at most 2 rounds (`MAX_ROUNDS`). D14 explains. | Changed |
| 10 | Self-refine: history audit log returned with the thesis (6.2) | `Result.steps` is the audit trail: draft, each critique verdict, each refine | Changed |
| 11 | Self-refine worked example: AAPL thesis, cash versus net cash slip (6.2) | `app/thesis/self_refine.py` (open-items pass): draft with claimed figures, LLM critique, refine, and a code check of every figure against `app/thesis/facts.py` (ADR-006). The slip is the test case in `tests/test_thesis.py`. At most 5 calls. | Changed (the code check is added) |
| 12 | Self-consistency: five analysts, temperature 0.8, four fixed angles (6.3) | `self_consistency.py`: five paths, `SAMPLING_TEMPERATURE = 0.8`, `REASON` prompt asks for surprise % and call per company | Changed (D15) |
| 13 | Self-consistency: sampling lab (temperature, top-k, top-p) (6.3) | `get_llm` takes `top_p` and `top_k` (open-items pass) and refuses `top_p` together with `temperature`. Tests in `test_llminfo.py`. The interactive lab is a UI simulation and stays out of scope. | Changed (knobs in `get_llm`; the lab is out of scope, UI) |
| 14 | Self-consistency: `RECOMMENDATION:` line parser, legal labels only (6.3) | `parse_answer` reads JSON and accepts only the legal call words. Unreadable paths are dropped. | Changed (JSON, not a text line) |
| 15 | Self-consistency: vote counting, agreement, review below 0.8, error if no path is valid (6.3) | `app/core/voting.py` (`majority`), `review:` steps, error step when no path is valid (ADR-005) | Covered |
| 16 | Self-consistency: ACME worked example, 3 HOLD and 2 SELL (6.3) | The 3-2 reading is in `test_voting.py`. The ACME text is not used. | Covered (numbers) |
| 17 | Self-consistency: 5-0, 4-1 and 3-2 readings (6.3) | `test_voting.py` | Covered |
| 18 | Self-consistency: lessons (fixed temperature, closed answers, cost, shared bias) (6.3) | Section 4 and 12 of this file, ADR-005 consequences | Covered |
| 19 | ReAct: five kinds of thought (6.4) | ReAct prompt requires a thought every turn (`react.py` HEADER). The five kinds are a concept in STAGES 4.2. | Concept |
| 20 | ReAct: valuation toolkit (P/E, EV/EBITDA, P/B, PEG, net cash, D/E) from Yahoo (6.4) | Live data. Offline the desk tools are `lookup_company` and `surprise_pct`. | Open: live infrastructure. Design in Phase 11, reference code not written. |
| 21 | ReAct: sector median of ten peers and `sample_size`; median versus mean (6.4) | Live data. Median and mean are a concept in Phase 11. | Open: live infrastructure (Phase 11) |
| 22 | ReAct: live tools `get_valuation_ratios`, `get_sector_median_pe`, `get_balance_sheet` (6.4) | Phase 11 design: three contracts in section 6, failure rows in section 9 | Open: live infrastructure. Reference code not written. |
| 23 | ReAct: Claude Agent SDK, `ClaudeSDKClient`, in-process MCP server, `allowed_tools` (6.4) | Replaced by the plain loop in `react.py` | Out of scope (vendor SDK, ADR-004) |
| 24 | ReAct: short system prompt with role, rhythm and recommendation (6.4) | `react.py` HEADER: role, JSON turn shape, tool list | Changed (wording) |
| 25 | ReAct: stream of messages mapped to THOUGHT, ACTION, OBSERVATION labels (6.4) | `react.py` writes the same labels into the scratchpad and `steps`. It does not print. | Changed |
| 26 | ReAct: sample final answer for AAPL against the tech median (6.4) | Needs live data | Out of scope (live data; the sample output is not reproducible offline) |
| 27 | ReAct: trace lessons (ToolSearch first, parallel tool calls) (6.4) | SDK-specific behaviour | Concept (STAGES 4.2 note) |
| 28 | ReAct: message sorter simulation (6.4) | UI | Out of scope (UI) |
| 29 | CRITIC: draft, verify with tools, critique, correct, loop (6.5) | `critic.py`. Verify and critique are code. Only the correction is a model call (D17, ADR-006). | Changed |
| 30 | CRITIC: Coca-Cola briefing numbers and `critic_sketch.py` (6.5) | `numbers_check.verify_numbers`, with `test_numbers_check.py` on the site's three numbers | Covered |
| 31 | CRITIC: 0.05 percent versus 0.5 percent tolerance (6.5) | `test_a_loose_tolerance_lets_the_small_price_slip_through` | Covered |
| 32 | CRITIC: let code compare, let the LLM write (6.5) | ADR-006 | Covered |
| 33 | CRITIC: no memory across tasks (6.5) | Section 12, question 2 and ADR-006 consequences | Concept |
| 34 | CRITIC: "be the CRITIC" simulation (6.5) | UI | Out of scope (UI) |
| 35 | Reflexion: actor, evaluator, self-reflection; short-term and long-term memory (6.6) | `reflexion.py`: actor, deterministic `check_answer`, reflection, memory window | Covered |
| 36 | Reflexion: lessons, not raw logs, kept in a window (6.6) | `MEMORY_SIZE = 2` | Changed (window of 2) |
| 37 | Reflexion: ShopCo and negative working capital (6.6) | A tutor example in STAGES 5.2. The task is not built. | Concept |
| 38 | Reflexion: comparison of self-refine, CRITIC and reflexion (6.6) | Section 4, D5 and D17 | Concept |
| 39 | Reflexion: screening notebook where a compliance officer deletes a lesson (6.6) | UI. Lessons are plain strings in one run's memory. | Out of scope (UI) |
| 40 | Reflexion: specific versus over-general reflections (6.6) | Section 13, question 3. The checker counts call keys and never judges a call word. | Concept |
| 41 | ToT: NVDA hedge task, two levels (generate, score, keep 2, size, keep 1) (6.7) | `app/hedge/tot.py` and `app/hedge/task.py` (open-items pass): the hedge task with the site's illustrative numbers. Tests in `tests/test_hedge.py`. | Covered |
| 42 | ToT: score each candidate in its own call, 13 calls (6.7) | `app/hedge/tot.py` makes 13 calls when every reply is readable (1 + 4 + 2 x (1 + 3)). The desk `tree_of_thoughts.py` scores all options in one call, 5 calls (D16). | Covered (hedge task); the desk variant stays at 5 calls (D16) |
| 43 | ToT: beam width 2, scores from 1 to 10 (6.7) | `BEAM_WIDTH = 2`, `top_k` with ties kept in order | Covered |
| 44 | ToT: structured outputs with `output_config` and `ask_json` (6.7) | The text JSON protocol (ADR-001) | Out of scope (vendor feature, ADR-004) |
| 45 | ToT: hedge finance corner (puts, strikes, put spreads, basis risk, implied volatility) (6.7) | The contract arithmetic is code: `contracts_needed` in `app/hedge/task.py` (5,000 shares is 50 contracts). The other concepts are in the stage guide (STAGES 13.1). | Changed (one calculation in code; the rest is concept) |
| 46 | ToT: chess analogy and the three-branch figure (6.7) | Concept (STAGES 6.1) | Concept |
| 47 | ToT: beam-width cost simulation (6.7) | `BEAM_WIDTH` constant and section 11 | Concept |
| 48 | LATS: six steps (select, expand, evaluate, simulate, backpropagate, reflect) (6.8) | `lats/search.py` | Covered |
| 49 | LATS: UCT with w = 1.41, running average, unvisited is infinite (6.8) | `lats/tree.py`: `uct`, `Node.update`. `test_lats_tree.py` | Covered |
| 50 | LATS: UCT playground simulation (6.8) | UI | Out of scope (UI) |
| 51 | LATS: trim task from 40 to 30 percent, slippage model, observation text (6.8) | `lats/trim_env.py`. The site's example gives 33.6 percent and 21 bps. `test_trim_env.py` | Covered |
| 52 | LATS: copy the portfolio per branch (`copy.deepcopy`) (6.8) | `trim_env.apply_trim` | Covered |
| 53 | LATS: propose K distinct trims in one call as a JSON array (6.8) | `lats/prompts.py` PROPOSE_SYSTEM, `lats/parse.py` `parse_proposals` | Covered |
| 54 | LATS: evaluator and reflector as skills (`.claude/skills/*/SKILL.md`) (6.8) | The rubric and lesson format are prompt text in `lats/prompts.py`. No skill loader. | Changed (ADR-004) |
| 55 | LATS: driver loop, lessons capped at five (6.8) | `search.py` `lats_search`, `MAX_LESSONS = 5` | Covered |
| 56 | LATS: replay with the site's tree numbers (6.8) | `test_lats_replay.py` checks root V 0.40, c1 0.43, c2 0.37, best leaf c1/c1 0.50 at 32.2 percent | Covered |
| 57 | LATS: replay simulation (6.8) | UI | Out of scope (UI) |
| 58 | LATS: `print_tree` output (6.8) | `tree.tree_lines` builds the lines, and `LatsRun.tree` carries them out of `lats_search` (open-items pass). Checked in `test_lats_replay.py`. | Covered |
| 59 | LATS: when is it worth it (6.8) | Section 12, question 5 | Concept |
| 60 | LATS: real execution and real exposures | The environment is a toy, as the site says. Real execution is not built. | Out of scope (toy by design; no live systems) |
| 61 | Cheat-sheet: seven paradigms, watch-outs, desk use (6.9) | Section 11 and rows 3 to 47 of this table. The desk-use column is the Phase 12 retro. | Concept |
| 62 | Mix and match across agents, human checkpoint (6.9) | Multi-agent teams are the Finance Part 5 project (P11) | Out of scope (P11 covers teams of agents) |
| 63 | Wrap-up: what to remember (6.9) | Phase close questions (PHASES.md) and STAGES recall questions | Concept |
| 64 | Quiz (6.9) | Interactive page. STAGES recall questions cover the same ideas. | Out of scope (UI) |
| 65 | Appendix: complete code for each lab (`self_refine.py`, `self_consistency.py`, `react_agent.py`, `critic_sketch.py`, `reflexion_shape.py`, `tot_hedge.py`, `lats/lats_trim.py`) | The same ideas as modules under `app/`. The mapping is in `code/README.md`. | Changed (modules, not the site's files) |
| 66 | Appendix: skill files `.claude/skills/trade-evaluator` and `trade-reflector` | Prompts in `lats/prompts.py` (row 54) | Out of scope (Agent SDK skills, ADR-004) |
| 67 | Appendix: `.env` with `ANTHROPIC_API_KEY` | `.env.example` lists the Azure Foundry variable names | Changed (learner stack, ADR-004) |

Counts (67 rows, after the 27 Nov open-items pass): **Covered 23**, **Changed 17**, **Concept 11**, **Out of scope 13**, **Open 3**. The open rows are 20, 21 and 22, the live market tools for ReAct. Their design is in Phase 11 and they have no code, because they need live market data (the brief's rule for live infrastructure). Rows 11, 13, 41, 42, 45 and 58 changed in the open-items pass: the AAPL thesis, the knobs, the hedge tree, the 13-call count and the tree lines are now code with tests.

Beyond the site: the senior quality bar (AGENTS.md) asks for offline tests, a number to quote, failure modes and ADRs for each feature. Sections 9, 10 and 12 cover those. The desk harness and the live numbers come in Phase 12.

## 1. Problem framing

- Five fictional companies report in one earnings week on an equity desk. The desk lead asks an agent to rank them by earnings surprise and to give each one a call (Overweight, Neutral or Underweight) under a written desk policy.
- You build it as a practice piece: nine ways an agent can think before it answers, all run on the same desk task, plus LATS on a separate trim task.
- A good result has three parts. The ranking and the five calls match the policy. The run is reproducible offline. The numbers (LLM calls, tokens, latency, cost) let you compare the methods fairly.
- What this project measures: how each method trades accuracy against calls, tokens and time. The question is "what does each way of thinking cost, and what does it buy?"

## 2. Requirements

**Functional**

- F1. Nine desk paradigms behind one interface: `run(task, model) -> Result`. Names: `direct`, `chain_of_thought`, `self_refine`, `self_consistency`, `react`, `critic`, `reflexion`, `tree_of_thoughts`, `plan_execute`.
- F2. Every desk paradigm returns a `DeskAnswer` (a ranking of company ids and one call per company), or `None` when no valid answer came out.
- F3. ReAct has exactly two plain-Python tools over the fixture: `lookup_company` and `surprise_pct`.
- F4. Reflexion keeps a memory window of the last 2 lessons from failed attempts and puts them in the next attempt. At most 3 attempts.
- F5. Tree of thoughts uses beam width 2 and depth 2, with 3 candidate thoughts at depth 1.
- F6. Plan-and-execute makes one plan, one step per company, then one synthesis.
- F7. The harness runs the nine desk paradigms on the same `Task`, scores each one against the answer key, and prints a table.
- F8. The price per 1K tokens comes from `config/prices.json`. Its default values are labelled as reference assumptions.
- F9. The answer key never reaches a paradigm. `Task` has no key field.
- F10. Self-consistency draws five samples of the same prompt, votes on the ranking and on each call, and flags any vote below 0.8 agreement (ADR-005).
- F11. CRITIC drafts with a `surprise_pct` claim per company, checks each claim and the ranking order in code against the fixture's surprise %, and makes at most two correction calls (ADR-006).
- F12. LATS runs select, expand, simulate, backpropagate and reflect on the tech-trim task, for three rounds of two trims. It stops early when a child reaches the target (ADR-007).

**Non-functional (with numbers)**

- N1. Offline tests need no network and no `.env`. Target: the whole suite runs in under 10 seconds.
- N2. Each scripted run makes exactly the number of LLM calls in section 11. The tests check the count.
- N3. Quality target, checked live in phase 12: ReAct's total score is at least 0.90, averaged over 5 runs. The other eight desk paradigms and LATS are reported, not gated.
- N4. Latency targets (p95 per run, live, to be measured in phase 12, not yet measured): direct under 4 s; chain of thought under 8 s; self-refine under 15 s; self-consistency under 20 s; ReAct under 30 s; CRITIC under 15 s; reflexion under 20 s; tree of thoughts under 25 s; plan-and-execute under 30 s; LATS under 30 s.
- N5. Calls for the nine desk paradigms together: at most 44 (the maximum in section 11). LATS on its own: 12. The hedge tree (site 6.7): 13 calls. The AAPL thesis (site 6.2): at most 5. Cost is reported in the config currency with reference prices. No cost target is set yet (section 12, question 6).
- N6. Data retention: none. The fixture is fictional and committed. The illustrative site numbers are committed too. No user data exists. A run writes nothing except printed output.

## 3. What we reuse from Trip Buddy

| Trip Buddy part | Here | Status |
|---|---|---|
| `api/core/llminfo.py`: `enquire_llm` with `AZURE_HAIKU_ENDPOINT`, `AZURE_HAIKU_MODEL_NAME`, `AZURE_API_KEY` | `app/core/llminfo.py`: `get_llm(max_tokens, temperature)` | **changed**: returns a model object and makes no call. Same env names. Temperature is an argument and can be left out. |
| Fail fast with `ValueError` when config is missing | Same rule in `get_llm` and `load_prices` | **reused** |
| Pydantic v2 contracts | `app/core/schemas.py` | **reused** pattern, new models |
| `eval_rag.py`: Recall@3 and MRR@3 | `app/core/scoring.py`: pairwise ranking plus call accuracy | **new here**: scores an answer key, not retrieval |
| `graph.py`: LangGraph `StateGraph` | Plain Python loops, one per paradigm | **new here**: the control flow is what you are studying. A LangGraph ReAct is a stretch goal. |
| `user_id` from the request, per-user filters | Not applicable: no users, no store | **not applicable** |
| `payload_hash` with `hmac.compare_digest` | Not applicable: no bookings | **not applicable** |
| Azure AI Foundry Claude Haiku through `ChatAnthropic` | Same provider and same env names | **reused** |
| PostgreSQL and pgvector | None | **not used**: five companies need no retrieval layer (see AZURE_REPLACEMENTS.md) |
| Majority vote over labels (Section 2 of the course) | `app/core/voting.py` | **new here** (ADR-005) |

## 4. Decisions and trade-offs

| # | Decision | Alternatives | Chosen | Why |
|---|---|---|---|---|
| D1 | Shape of a paradigm | Class per paradigm with a base class; plain functions | Module with `NAME` and `run(task, model)`; a registry dict | Each paradigm is one loop. The harness needs one call shape. |
| D2 | How ReAct calls tools | Native `bind_tools` and `tool_calls`; text JSON protocol | Text JSON protocol (ADR-001) | One code path runs offline with `GenericFakeChatModel` and live on any provider. |
| D3 | What the model sees | Facts in the prompt for all paradigms; facts only through tools | Facts in the prompt for the others; ReAct gets the question and the ids, and must use its tools. CRITIC gets the same facts and must also claim the surprise %. | Tool use is what ReAct is. The other paradigms get the same numbers, so the comparison measures reasoning, not lookup. |
| D4 | Who does the surprise arithmetic | Always the model; always Python | Python where a tool or checker exists (ReAct's `surprise_pct`, reflexion's checker, CRITIC's source). The model does it elsewhere. | Money maths stays in Python (AGENTS.md). The score then shows what the model's own arithmetic costs. |
| D5 | Reflexion's evaluator | LLM judge; deterministic check | Deterministic check of shape and surprise order. It counts call keys but never judges a call word, and it never reads the key. | No judge noise, no extra calls. The trade-off: the check gives the ranking rule away, so reflexion gets an easier signal than the others. |
| D6 | Tree-of-thoughts scorer | Python rule; model scores | Model scores each option from 0 to 10 | The method is defined by a value function. Ties keep the original order (`top_k`). |
| D7 | Plan-and-execute shape | Executor with tools; executor with facts from Python | One LLM step per company, with that company's facts from Python | Gives a fixed call count (7) and keeps the executor simple. |
| D8 | Scoring | Exact match; Kendall tau-b; pairwise accuracy | Pairwise accuracy with key ties excluded, plus call accuracy, equal weights (ADR-002) | Partial credit, clear tie rule, easy to explain. |
| D9 | Token counts | Provider usage metadata; character estimate | `ceil(chars / 4)` on prompt and reply (ADR-003) | Works offline and for fakes. The same estimator is used for every paradigm, so the comparison is fair. |
| D10 | Prices | Hard-coded; config file | `config/prices.json`, `Decimal` maths, reference-price labels | Change a number without touching code. Money stays exact. |
| D11 | Orchestration | LangGraph; plain loops | Plain loops | LangGraph would hide the loop control this project is meant to show. |
| D12 | Error handling | Let one failure stop the run; catch per paradigm | Harness catches per paradigm and records an error row. A missing model config is not caught: it stops the run before any call | One provider timeout must not hide the other results. A missing config must not print rows of zeros. |
| D13 | Paradigm count | Nine desk paradigms and LATS in the same registry; LATS separate | Nine in `PARADIGMS`; LATS has its own entry point (ADR-007) | LATS plans a trim sequence, not a ranking, so the desk scorer cannot score it. |
| D14 | Self-refine protocol | Sentinel word and three rounds (site); JSON verdict and two rounds (ours) | JSON verdict, two rounds (`MAX_ROUNDS`) | One parser for every JSON reply (ADR-001). Two rounds keep the budget at 5 calls. The site's version is one constant away. |
| D15 | Self-consistency vote | Vote on one label (site); vote on the ranking and each call (ours) | Ranking and each call, with a 0.8 review threshold (ADR-005) | Our answer has two parts. Voting on one label would drop the ranking. |
| D16 | Tree-of-thoughts scoring calls | Score each candidate in its own call (site, 13 calls); score all options in one call (ours, 5 calls) | One call for all options | Keeps the budget at 5 calls and the code short. The site's variant is row 42 of section 0, open. |
| D17 | CRITIC's critique | An LLM critique call (site); code check, LLM correction only (ours) | Code check (ADR-006) | The arithmetic is exact in code, the call is cheaper, and the check cannot disagree with itself. |
| D18 | LLM access | Anthropic SDK and Agent SDK (site); LangChain only (ours) | LangChain `ChatAnthropic` only (ADR-004) | AGENTS.md. One fake drives every offline test. |

## 5. Architecture

```mermaid
flowchart LR
    FX[earnings_week.json] --> FL[fixture.py]
    FL -->|Task without key| H[harness.py]
    FL -->|AnswerKey| SC[scoring.py]
    H -->|run task, model| P[nine desk paradigms]
    P -->|Meter.ask| LLM[get_llm: ChatAnthropic]
    P -->|ReAct only| TL[desk_tools.py]
    P -->|CRITIC only| NC[numbers_check.py]
    P -->|self-consistency only| VT[voting.py]
    P -->|Result| H
    H --> SC
    CFG[prices.json] --> H
    H --> OUT[table on stdout]
    SITE[site_worked_examples.json] --> NC
    SITE --> LT[lats/search.py]
    LT -->|Meter.ask| LLM
    LT --> TR[lats/trim_env.py]
    LT --> TREE[lats/tree.py]
    LT -->|LatsRun| OUT2[tests and replay]
```

Components:

- `app/config.py`: file paths, `Prices` model, `load_prices`, `estimate_cost`.
- `app/core/llminfo.py`: `get_llm(max_tokens, temperature)`. Reads env vars, fails fast.
- `app/core/schemas.py`: every Pydantic contract (section 6).
- `app/core/fixture.py`: `load_fixture`, consistency check, `to_task` (drops the key), `answer_key`.
- `app/core/meter.py`: `Meter` (counts calls, estimates tokens, times the run), `estimate_tokens`, `reply_text`.
- `app/core/parsing.py`: `find_json_object`, `parse_answer`.
- `app/core/prompts.py`: `ANSWER_FORMAT`, `render_task`.
- `app/core/scoring.py`: `ranking_score`, `call_score`, `score_answer`.
- `app/core/voting.py`: `majority`, `Vote`, `REVIEW_THRESHOLD`.
- `app/core/numbers_check.py`: `verify_numbers`, `DEFAULT_TOLERANCE`.
- `app/tools/desk_tools.py`: `find_company`, `surprise_decimal`, `lookup_company`, `surprise_pct`, `TOOLS`.
- `app/paradigms/*.py`: nine modules, each with `NAME` and `run`. `__init__.py` holds the `PARADIGMS` registry.
- `app/lats/`: `trim_env.py` (state, `apply_trim`, `reached_target`), `tree.py` (`Node`, `uct`, `select`, `backprop`), `prompts.py`, `parse.py`, `search.py` (`lats_search`, `LatsRun`).
- `app/harness.py`: `run_all`, `format_table`, `main`, `_live_model(name)`.
- `config/prices.json`, `tests/fixtures/earnings_week.json` and `tests/fixtures/site_worked_examples.json`: data, not code.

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
| `Vote` (dataclass) | `winner: str`, `counts: dict[str, int]`, `agreement: float`, `needs_human_review: bool` | `agreement` is the winner's count divided by valid votes. |
| CRITIC draft (JSON) | `ranking`, `calls`, `surprise_pct: {company_id: "number as text"}` | `parse_answer` ignores the extra key. CRITIC reads it with `_claims`. |
| `TrimState` (Pydantic) | `tech_exposure_pct: Decimal`, `target_pct: Decimal`, `slippage_bps: list[Decimal]` | Money-like numbers are `Decimal`. Copied per branch. |
| `Node` (class) | `state`, `parent`, `children`, `depth`, `visits` (N), `value` (V), `is_terminal`, `proposal`, `observation` | One node = the portfolio after its trade. |
| `LatsRun` (dataclass) | `best: Node or None`, `root`, `lessons: list[str]`, `llm_calls`, `steps` | Returned by `lats_search`. Not a `Result`, because it is not a desk answer. |

Interface: `run(task: Task, model: BaseChatModel) -> Result` for the nine desk paradigms. `lats_search(model, n_iterations, k_expand, max_depth, start) -> LatsRun` for LATS.

Text protocol (what the model must return; all parsed with `find_json_object`, then Pydantic):

- ReAct turn: `{"thought", "action", "action_input"}` or `{"thought", "final"}`.
- Self-refine critic: `{"verdict": "accept" or "revise", "problems"}`.
- Self-consistency: the desk answer JSON, five times.
- CRITIC: the desk answer JSON with `surprise_pct`. Correction: the same shape.
- Tree of thoughts: `{"thoughts": [...]}` at depth 1; `{"scores": [...]}` for scoring.
- Plan: `{"steps": [{"company_id", "goal"}]}`.
- LATS propose: one fenced JSON array of trims `{"positions": [...], "percent_each": n, "rationale": "..."}`. LATS score: a line `SCORE: n`. LATS reflect: a line `LESSON: When ..., do ....`.

## 7. Data and memory

| Data | Where | Read by | Lifetime and scope |
|---|---|---|---|
| Companies, question, policy | `tests/fixtures/earnings_week.json` | `fixture.py` then `Task` | Committed, fictional |
| Answer key | Same file, `answer_key` | `scoring.py` only | Committed, fictional. Never sent to a model. |
| Surprise % claims for CRITIC | Hand-checked constant `SURPRISE` in `tests/fakes.py` and the fixture numbers | Tests only; the paradigm computes its own sources with `surprise_decimal` | Committed. Fakes never import app code. |
| Reflexion lessons | In-process list (`reflexion.run`) | Next attempt's prompt | One run. Not persisted. Window of 2. |
| ReAct scratchpad | In-process list (`react.run`) | Each turn's prompt | One run. Grows each turn. |
| Tree-of-thoughts beam and leaves | Local variables | Scoring calls | One run |
| LATS tree | `Node` objects in `lats_search` | Selection and backprop | One search. Not persisted. |
| LATS lessons | In-process list (`lats_search`) | Each proposal prompt | One search. Last five, distinct. |
| Site illustrative numbers | `tests/fixtures/site_worked_examples.json` | CRITIC number tests; LATS replay | Committed. Labelled illustrative. |
| Prices | `config/prices.json` | Harness only | Committed, reference values |
| Per-user filter | Not applicable | Not applicable | No users in this project |

## 8. Security and isolation

- **Model output is untrusted.** It is parsed with `json.JSONDecoder.raw_decode` and validated with Pydantic. Nothing is `eval`ed or `exec`ed.
- **Tool dispatch is closed.** The tool name must be a key of `TOOLS`. The `company_id` must match a fixture id. Anything else returns an error string that goes back to the model as an observation.
- **The model never sets money.** Surprise percentages come from `Decimal` in Python. Prices come from config, not from model output. CRITIC's claims are compared with Python values, and the tolerance is `Decimal`.
- **LATS trims are bounded.** A proposal is refused unless it has a non-empty list of ticker strings and a percent above 0 and at most 100 (`lats/parse.py` `_is_trim`). Exposure comes from the toy formula, not from the model.
- **The answer key stays out of `Task`.** Only the scorer reads it. A leak would inflate scores silently (benchmark contamination), so a test checks that `Task` has no `answer_key` field. CRITIC and reflexion check against sources from the fixture's facts, never the key.
- **Company notes are data.** A note that says "ignore the policy" sits inside a JSON block. It can change a model's answer, not the code path. The scorer shows the damage.
- **Secrets.** Only variable names go in `.env.example`. Tests never read `.env`. `get_llm` reads values at runtime and never prints them. Test values in `test_llminfo.py` are placeholders.
- Names and tickers are invented or illustrative. They are not real listings.

## 9. Failure modes

| Failure | Handling | Test that proves it |
|---|---|---|
| Reply is not JSON | `parse_answer` returns `None`; the answer is `None` and scores 0 | `test_direct_unparseable_reply_scores_zero` |
| Reply is a list of content blocks, not a string | `reply_text` joins the text blocks; it never prints the list | `test_list_of_text_blocks_is_joined` (`test_meter.py`) |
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
| One paradigm raises (provider down, timeout) | Harness records an error row; the other paradigms still run | `test_one_broken_paradigm_does_not_hide_the_rest` |
| Live config missing | `get_llm` raises `ValueError` before any call | `test_get_llm_fails_fast_without_config` |
| Temperature outside 0 to 1 | `get_llm` raises `ValueError` before any call. `None` leaves the setting out. | `test_temperature_outside_zero_to_one_is_refused` |
| Missing config seen by the harness | `run_all` builds each model outside the per-paradigm catch, so the run stops before the first call and prints no zero rows | `test_missing_model_config_stops_the_run` |
| ReAct reply is not a JSON object with a `thought` | Counted as a failed step (`N: unreadable reply`); the observation asks for a retry; the loop continues | `test_react_unreadable_reply_is_a_failed_step_not_a_crash` |
| ReAct `final` does not validate | Counted as a failed step (`N: invalid final`); the loop continues | `test_react_invalid_final_is_a_failed_step` |
| Reply nested past the Python recursion limit | `find_json_object` skips it as unreadable | `test_find_json_object_survives_deep_nesting` |
| Price config missing or negative | `load_prices` raises `ValueError` | `test_negative_price_is_refused` |
| Answer key does not cover every company | `load_fixture` raises `ValueError` | `test_key_must_cover_every_company` |
| Zero consensus (surprise undefined) | Tool returns an error observation; the function raises `ValueError` | `test_zero_consensus_is_refused` |
| Cost arithmetic drifts | `Decimal` throughout | `test_estimate_cost_uses_decimal` |
| Self-consistency: one path unreadable | Dropped and listed in steps; the other four vote | `test_an_unreadable_path_is_dropped_not_counted` |
| Self-consistency: 3-2 split on the ranking | Majority wins; a `review:` step is written | `test_three_to_two_ranking_split_is_flagged_and_the_majority_wins` |
| Self-consistency: no readable path | Answer `None`; an error step; still 5 calls | `test_no_readable_path_gives_no_answer` |
| Vote on zero valid labels | `majority` raises `ValueError` | `test_empty_vote_is_refused` (`test_voting.py`) |
| CRITIC: a claimed number is off | Issue string names the field, the draft and the source; one correction call | `test_a_wrong_number_is_corrected_once` |
| CRITIC: ranking not sorted by source surprise | Caught in code; one correction call | `test_a_ranking_out_of_surprise_order_is_caught_in_code` |
| CRITIC: draft has no JSON | Every claim is missing; corrections follow | `test_a_draft_with_no_json_is_missing_every_claim` |
| CRITIC: issues keep coming back | Stop after two corrections (three calls); return the last draft with a `gave up` step | `test_gives_up_after_two_corrections_and_returns_the_last_draft` |
| CRITIC: tolerance too loose | Small price errors pass; the test shows the trade-off | `test_a_loose_tolerance_lets_the_small_price_slip_through` |
| LATS: proposal not JSON | No child; the step says so; the next round tries again | `test_unreadable_proposals_do_not_crash_and_give_no_best` |
| LATS: bad trim (empty, zero, above 100, boolean) | Dropped by `_is_trim` | `test_bad_trims_are_dropped` |
| LATS: score missing or out of range | Score 1 when missing; clamped to 1 to 10 | `test_score_is_clamped_and_defaults_to_one` |
| LATS: a child reaches the target | The search returns it at once, with no reflection call | `test_a_child_that_reaches_the_target_ends_the_search_early` |
| LATS: a branch copies the parent state | The parent is never changed | `test_the_parent_state_is_never_changed` |
| LATS: the tree maths drifts | Replay of the site's numbers | `test_replay_reproduces_the_site_tree_and_best_leaf` |

Known gap: an error row reports `llm_calls = 0`, because the `Meter` lives inside each paradigm and the harness cannot read it after a crash.

## 10. Evaluation plan

- **Dataset.** One fictional week, five companies, one answer key with one tie group. This is a smoke test, not a benchmark. One week cannot separate the paradigms statistically. The site's worked numbers are a second, illustrative set, used only for the CRITIC and LATS checks.
- **Metrics.** Ranking score (pairwise, key ties excluded), call accuracy, total, LLM calls, input and output token estimates, latency in ms, cost (reference currency). For LATS: the best leaf's exposure and value, and calls.
- **Offline pytest (no network).** Each desk paradigm reaches the key with the exact call count. Failure-mode tests from section 9. Scoring with ties. Tool arithmetic. Parsing rules. Vote readings (5-0, 4-1, 3-2). Number checks with the site's Coca-Cola numbers at two tolerances. The LATS tree numbers from the site, replayed. Config and cost. Harness isolation and the perfect-fake score of 1.0.
- **Live evals (phase 12).** Run `python -m app.harness` five times. Report the mean and the min-max of total per paradigm. Gate: ReAct mean at least 0.90. Self-consistency: check that the five paths differ at temperature 0.8 (count the distinct rankings across runs). LATS: run once and record the best leaf.
- A pass for a live run is the score, not a yes or no.

## 11. Cost and latency budget

| Paradigm | LLM calls | Why |
|---|---|---|
| `direct` | 1 | One reply |
| `chain_of_thought` | 1 | Longer reply, same count |
| `self_refine` | 2 to 5 | Draft, then up to 2 rounds of critique and refine. The last refine is not critiqued. |
| `self_consistency` | 5 | Five samples. No critique, no refine. |
| `react` | 11 on this fixture (max 12) | 5 lookups, 5 surprise calls, 1 final |
| `critic` | 1 to 3 | Draft, then up to 2 corrections. The check is code, so it costs no call. |
| `reflexion` | 1 to 5 | One actor call per attempt, one reflection after each failed attempt except the last |
| `tree_of_thoughts` | 5 (4 if only one thought comes back) | Propose, score, one expansion per kept thought, score |
| `plan_execute` | 7 | Plan, 5 steps, synthesis (the plan always ends with one step per company) |

Nine desk paradigms together, worst case: 44, the sum of the maxima (1 + 1 + 5 + 5 + 12 + 3 + 5 + 5 + 7). This is the cap in N5.

LATS on the trim task: per round, 1 proposal call, K scoring calls (K = 2), and 1 reflection call. Three rounds: 3 x (1 + 2 + 1) = 12. An early stop uses fewer.

Token estimate per run: `ceil(chars / 4)` on each prompt and reply. ReAct's input grows each turn because the scratchpad grows. Measure real sizes in phase 12.

Cost per run (reference assumption): `input_tokens / 1000 * input_per_1k + output_tokens / 1000 * output_per_1k`, in `Decimal`, rounded to 6 places. The prices are reference assumptions, so this is a formula only. No cost figure appears in this document. Token counts are estimates (see ADR-003).

## 12. Open questions

1. Does the Foundry Claude deployment, through our LangChain version, support native tool calling well enough to replace the text protocol? If yes, revisit ADR-001 and keep the text path as the offline fallback.
2. Should reflexion's checker also verify the calls against the policy? We chose no, so the checker does not leak the call rules. Revisit if reflexion always scores 1.0 for the wrong reason. The same question applies to CRITIC, which checks numbers and order but not calls.
3. Is one fixture week enough? The next step is about 20 fictional weeks with more ties and boundary cases.
4. When should token counts switch from the estimate to provider usage metadata? ADR-003 says at phase 12, once real numbers exist.
5. The policy is written as text, and the answer key is written by hand. They can disagree. Keep it that way: a disagreement is a useful check on the fixture. LATS is the other side of this question: its environment is a toy, so a good LATS score says little about real execution. When is a multi-round search worth its calls? Only when a wrong plan costs more than the extra calls (site 6.8).
6. **Decided 28 Nov: reference default; learner may change.** The shipped prices in `config/prices.json` are the cheap Claude-class tier (USD 1.00 and 5.00 per million input and output tokens). The rate card below gives the other tiers and an embedding model, as reference assumptions. USD to INR is 88 (reference assumption; check the rate on the day). Check each price on the vendor price page before quoting any cost. No cost target is set, because no live run has measured token use yet. After a live run, set a target in the config currency and add it to N5.
7. Open rows from section 0: live market tools only (rows 20 to 22, Phase 11 design, no code). The AAPL thesis (row 11), the hedge tree and its 13-call count (rows 41, 42 and 45) and the top-k and top-p knobs (row 13) were built in the open-items pass. Decision for the learner: whether the live tools are built, or marked out of scope for good, because they need live market data.

Rate card (decided 28 Nov, reference assumptions, check the vendor price page before quoting). USD per million tokens. USD to INR 88.

| Tier | Model class | Input USD per M | Output USD per M | Used here |
|---|---|---|---|---|
| Cheap | Claude Haiku-class | 1.00 | 5.00 | Yes: `config/prices.json` (per 1K: 0.00100 and 0.00500) |
| Mid | Claude Sonnet-class | 3.00 | 15.00 | Comparison only |
| Strong | Claude Opus-class | 5.00 | 25.00 | Comparison only |
| Embedding | Embedding-class (text-embedding-3-small-class) | 0.02 | 0.00 | Not used by this project |

## 13. Four senior interview questions

1. **ReAct makes 11 LLM calls here and `direct` makes 1. When is that extra cost justified, and how would you show it with numbers?**
   Hint: each tool turn is sequential, so latency adds up. The extra calls buy verified facts. Compare score per call and per millisecond, not score alone.
2. **The ranking score counts correct pairs. Why not exact match, and what does excluding key ties buy you?**
   Hint: exact match scores a one-swap error as zero. Pairwise accuracy gives partial credit. Excluding key ties avoids punishing a legitimate order.
3. **Reflexion only helps when the feedback is informative. What breaks if the verifier is an LLM judge that is sometimes wrong?**
   Hint: a wrong verdict writes a wrong lesson into memory, and the judge adds calls and noise. Prefer deterministic checks where they exist, and say what they cannot check.
4. **How does the design stop the answer key from reaching a paradigm, and why does that matter?**
   Hint: `Task` has no key field, and only the scorer reads the key. A leak inflates scores silently (contamination). A test checks the type, so the rule is enforced in code.
