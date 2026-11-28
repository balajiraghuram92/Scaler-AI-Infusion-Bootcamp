# p03 NPS analyst: tutoring stages

How to use: one stage per tutoring turn group. Do the stages in order. Never skip "Learner writes" or "Review checklist". Keep answer keys hidden until the learner has answered.
Learner folder: `excersices/Capstone-Practice/p03-nps-analyst/` (the learner creates it; it does not exist yet).
Reference: `excersices/AWS-Capstone-Projects/p03-nps-analyst/`. Every `code/...` path below is under that folder, and every line range was read from the real file. The reference was never run, so treat it as an answer key that can be wrong.
Tests referenced as `tests/...` are in the reference unless the stage says the learner writes them.

## Module warm-up (once, before Phase 1)

Ask these four, let the learner answer, then reveal the keys.

<details><summary>Q1: Why does the LLM never set a number in this project?</summary>

Answer key (tutor only): Code computes every figure with pandas and Decimal. The LLM writes a short JSON narrative only (ADR-001, DESIGN C1). Numbers copied by a model cannot be tested offline, and the fact check can only catch a copy error after the writer runs.
</details>

<details><summary>Q2: Why does a tool return an error dict instead of raising?</summary>

Answer key (tutor only): Requirement F7. A bad input (wrong column, bad month, bad rate) returns `{"error": ...}`, so the graph does not crash mid-run. The `never_raise` decorator turns any exception into that dict (`code/app/tools/guard.py:17-27`). Nodes then call `require_ok`, which raises on purpose if a tool returned an error (`code/app/tools/guard.py:10-14`).
</details>

<details><summary>Q3: What is the difference between add_edge([a, b, c], d) and three separate add_edge calls?</summary>

Answer key (tutor only): A list is a join: `d` runs once, after all three finish (fan-in). Three separate edges run `d` three times, once per branch. The reference uses the list form at `code/app/graph.py:48`.
</details>

<details><summary>Q4: Why must a LangGraph node do no writes above an interrupt()?</summary>

Answer key (tutor only): On resume, LangGraph runs the node again from its first line. Any write above the `interrupt()` call happens twice. This is DESIGN section 8 ("No side effect above an interrupt"). The reference's `settings` node does read-only preflight before its interrupt (`code/app/nodes/analysts.py:50-54`).
</details>

---

## Phase 0: Scaffold

Delivers: an `app` package, a `create_app` factory, `GET /health`, and a one-node graph that replies "NPS analyst ready". Done when: `pytest` collects, and `GET /health` returns `{"status": "ok"}` (reference check `code/tests/test_api.py:15-16`).

**Reference gap for this phase:** the reference has no one-node graph. Its `create_app` (`code/app/main.py:13-17`) needs a model or the Azure config, and its test passes a fake model and SQLite. In P0 the learner writes a no-argument factory and a hello graph. Do not copy the reference signatures.

### Stage 0.1: Package, config and health route

1. **Goal:** `from app.main import create_app` works, and `create_app()` returns a FastAPI app with `GET /health`.
2. **Files the learner creates or edits:** `app/__init__.py`, `app/config.py`, `app/main.py`.
3. **Reference:** `code/app/__init__.py:1`; `code/app/config.py:5-7` (thresholds) and `:45-58` (`survey_path`, `database_url`, env read inside functions only); `code/app/main.py:1-29` (factory, health at `:25-27`).
4. **Concepts to look up:** `FastAPI(title=..., version=...)`, `@app.get`, app factory pattern, `os.getenv`, `str.strip`, `raise ValueError`.
5. **Concept questions before coding:**
   - Q: Why a factory function instead of a module-level `app = FastAPI()`?
     <details><summary>Answer key (tutor only)</summary>Tests and uvicorn need to build the app with different inputs (fake model, temp DB). A factory allows that. uvicorn calls it with `--factory`.</details>
   - Q: Why must config not read env vars at import time?
     <details><summary>Answer key (tutor only)</summary>An import must not crash when a variable is unset. Read inside a function, so the error appears only when the value is needed (`code/app/config.py:1` docstring, "No env access at import time").</details>
6. **Pseudocode:**
   1. In `config.py`, define threshold constants (`PROMOTER_MIN`, `PASSIVE_MIN`, `LOW_SAMPLE`, `Z_95`). No env reads here.
   2. Write `survey_path()`: read `NPS_SURVEY_PATH`, strip it, raise `ValueError` if empty. The message names the variable and never prints a value.
   3. Write `database_url()` the same way for `DATABASE_URL`.
   4. In `main.py`, write `create_app()`: build `FastAPI`, add a `/health` route that returns a dict, return the app.
7. **Learner writes:**
   - `app/__init__.py` with one docstring.
   - `app/config.py` with `PROMOTER_MIN = 9`, `PASSIVE_MIN = 7`, `LOW_SAMPLE = 30`, `Z_95 = 1.96`, plus `survey_path()` and `database_url()`.
   - `app/main.py` with `create_app()` (no required arguments) and `/health`.
8. **Review checklist (tutor):**
   - `config.py` has no `os.getenv` outside a function body.
   - `survey_path` strips whitespace and its error message names `NPS_SURVEY_PATH` without printing the value.
   - `create_app()` takes no required arguments in P0.
   - `/health` returns exactly `{"status": "ok"}`.
   - PROMOTER_MIN is 9 and PASSIVE_MIN is 7 (9-10 promoter, 7-8 passive, 0-6 detractor).
   - No LLM or database import appears in P0.
9. **Common mistakes:**
   - Calling `os.getenv` at module level, so `import app.config` fails when the variable is unset. Spot it by looking for `getenv` outside a `def`.
   - Writing `app = create_app()` at module bottom, which runs config at import. Spot it at the end of `main.py`.
   - Returning `{"ok": true}` from `/health`. Spot it by comparing with the exact key `status`.
10. **Verify:** from the learner folder, run `python -c "from fastapi.testclient import TestClient; from app.main import create_app; print(TestClient(create_app()).get('/health').json())"`. Pass: prints `{'status': 'ok'}`.
11. **Known reference issues:** none in these files. The reference factory cannot be used in P0 (see the phase note above).
12. **Recall questions after the stage:**
    <details><summary>Answer key (tutor only)</summary>
    1. Why keep env reads inside functions? Points: import must not fail; error appears when used.
    2. What does `uvicorn app.main:create_app --factory` do? Points: calls the function to get the app object.
    3. Why is `/health` useful and what does it not prove? Points: process is up and routes respond; says nothing about env, DB, or LLM.
    </details>
13. **Done when:** the verify command prints `{'status': 'ok'}`.

### Stage 0.2: One-node graph

1. **Goal:** `build_graph()` compiles a graph with START, one node, and END. Invoking it returns reply "NPS analyst ready", and `create_app` stores it on `app.state.graph`.
2. **Files the learner creates or edits:** `app/state.py`, `app/graph.py`, `app/main.py` (edit), `tests/test_p0.py` (learner's own test).
3. **Reference:** `code/app/state.py:6-22` (TypedDict with `total=False`; P0 needs only `message` and `reply`); `code/app/graph.py:1-14` (imports); `code/app/graph.py:34-44` (`StateGraph` and node registration); `code/app/graph.py:46` (START edge); `code/app/graph.py:55-57` (END edge and `compile`); `code/app/main.py:21-22` (`app.state.graph`).
4. **Concepts to look up:** `langgraph.graph.StateGraph`, `START`, `END`, `add_node`, `add_edge`, `compile`, `langgraph.checkpoint.memory.MemorySaver`, `graph.invoke(payload, config)`, `typing.TypedDict(total=False)`.
5. **Concept questions before coding:**
   - Q: Why must a node name differ from every state key?
     <details><summary>Answer key (tutor only)</summary>LangGraph rejects the graph at build time. The reference renamed `settings` to `ask_settings` and `fact_check` to `check_facts` for this reason (`code/app/graph.py:32-33`).</details>
   - Q: What does a node return?
     <details><summary>Answer key (tutor only)</summary>A dict with only the keys it changes. LangGraph merges that update into the state.</details>
6. **Pseudocode:**
   1. In `state.py`, define `NPSState` as a `TypedDict` with `total=False`, keys `message` and `reply`.
   2. Define one node function `hello(state)` that returns `{"reply": "NPS analyst ready"}`.
   3. In `build_graph()`, create `StateGraph(NPSState)`, add the node, add an edge from START to it, add an edge from it to END.
   4. Compile the builder with a `MemorySaver` passed as the checkpointer argument, and return the compiled graph.
   5. In `create_app()`, set `app.state.graph = build_graph()`.
7. **Learner writes:**
   - `app/state.py` with `NPSState`.
   - `app/graph.py` with `build_graph()`.
   - `app/main.py` changed to attach the graph.
   - `tests/test_p0.py` with one test that invokes the graph and asserts the reply text.
8. **Review checklist (tutor):**
   - The node name is not a state key (`hello` is fine; `reply` is not).
   - The node returns only `reply`.
   - START and END are both wired.
   - The graph is compiled once in `build_graph`, not inside the node.
   - `create_app` stores the graph on `app.state`, not as a module global.
   - `MemorySaver` is acceptable here (DESIGN C4 keeps it in v1).
9. **Common mistakes:**
   - Missing `add_edge(START, ...)`: LangGraph reports no entry point. Spot it by checking the builder lines.
   - Returning the whole state instead of the update. Spot it in the node's `return`.
   - Naming the node `reply`, which clashes with the state key. Spot it in `add_node`.
10. **Verify:** from the learner folder, run `python -c "from app.graph import build_graph; print(build_graph().invoke({'message': 'hi'})['reply'])"`, then `python -m pytest -q tests/test_p0.py`. Pass: prints `NPS analyst ready`, and the test passes.
11. **Known reference issues:** the reference `build_graph` signature (`code/app/graph.py:26-28`) needs a model and sessions. Do not copy it in P0.
12. **Recall questions after the stage:**
    <details><summary>Answer key (tutor only)</summary>
    1. Why does a node name clash with a state key fail? Points: LangGraph uses both names as channels; it rejects the graph.
    2. What does `compile()` return and when does work happen? Points: a runnable graph; nothing runs until `invoke`.
    3. Why do nodes return partial updates? Points: LangGraph merges them; nodes stay small and testable.
    </details>
13. **Done when:** the verify command prints `NPS analyst ready` and the P0 test passes.

**Phase 0 end**
- **Evidence Ledger prompt:** ask the learner for *Ran & Passed* (the `/health` check, the graph check), *Read statically* (the factory and config), and *Untested* (nothing else yet).
<details><summary>Senior interview questions (tutor only; ask four)</summary>

1. Why does the reference factory take a model and a database URL as arguments? Hint: tests inject doubles through the same path (DESIGN section 3).
2. What breaks if config reads env at import time? Hint: any import, including tests and tooling, fails before the app starts.
3. How would you swap the in-memory checkpointer for a durable one? Hint: `compile(checkpointer=...)`; DESIGN C4 and open question 1 (restart loses open approvals).
4. What does `/health` prove and what does it not? Hint: process and routing only; no check of config, DB, or the LLM.
</details>

---

## Phase 1: Data by hand (extra)

Delivers: `load_survey`, `nps_stats`, and `get_nps_overview` on the fixture. Done when: overall +7.5 from 17 / 9 / 14, monthly +40.0, +8.3, -30.8, MOE 27.5 (`tests/test_nps_maths.py::test_overall_counts_and_nps_match_hand_count` and `test_monthly_nps_matches_hand_values`).

**Reference note (fix pass, 27 Nov):** `code/tests/test_nps_maths.py` now holds only the P1 tests and imports only `app.tools.survey`. The P2 tests moved to `code/tests/test_hands.py`, so no temporary file is needed. In Stage 1.2 the learner writes `tests/test_nps_maths.py` with the P1 tests.

### Stage 1.1: Guard decorator and survey loader

1. **Goal:** `load_survey()` returns a cached frame of 40 rows with a `group` column. A bad file raises `ValueError` with a message that names the problem.
2. **Files the learner creates or edits:** `app/tools/__init__.py`, `app/tools/guard.py` (the `never_raise` decorator only), `app/tools/survey.py` (loader part), `app/config.py` (add `survey_path` if not there from 0.1).
3. **Reference:** `code/app/tools/survey.py:1-13` (imports and `REQUIRED_COLUMNS`), `:16-30` (`_bucket`, `_signed`), `:33-51` (`_read` with `@lru_cache` at `:33`, `load_survey`); `code/app/tools/guard.py:17-27` (`never_raise`); `code/app/config.py:45-50` (`survey_path`); `code/tests/conftest.py:16-22` (env fixture and cache clear).
4. **Concepts to look up:** `pandas.read_csv`, `pd.to_numeric(..., errors="raise")`, `Series.between`, `Series.map`, `Series.fillna`, `functools.lru_cache`, `functools.wraps`, `typing.Any`, `Callable`.
5. **Concept questions before coding:**
   - Q: Why does `_read` use `lru_cache`, and what must callers avoid?
     <details><summary>Answer key (tutor only)</summary>It avoids re-reading the CSV on every tool call. Callers must not mutate the frame (`code/app/tools/survey.py:50` docstring says so).</details>
   - Q: What does `never_raise` return when a function fails?
     <details><summary>Answer key (tutor only)</summary>`{"error": "<function name> failed: <message>"}`, with `functools.wraps` so the name is kept (`code/app/tools/guard.py:20-25`).</details>
6. **Pseudocode:**
   1. `never_raise(fn)`: return a wrapper that calls `fn` inside try, returns the result, and on `Exception` returns the error dict. Use `functools.wraps`.
   2. `_bucket(score)` returns `"promoter"`, `"passive"` or `"detractor"` using the config thresholds, checked from the top.
   3. `_read(path)`, cached with `lru_cache(maxsize=4)`: read the CSV; list missing `REQUIRED_COLUMNS` and raise `ValueError` if any; convert `score` with `errors="raise"`; reject scores outside 0..10 and report how many; convert `annual_revenue_inr`; fill `comment` NaN with `""`; add `group` with `_bucket`.
   4. `load_survey(path=None)`: call `_read(path or survey_path())`.
7. **Learner writes:**
   - `app/tools/guard.py` with `never_raise` only (`require_ok` comes in Stage 2.3).
   - `app/tools/survey.py` with `REQUIRED_COLUMNS`, `_bucket`, `_signed`, `_read`, `load_survey`.
   - `app/tools/__init__.py` with a docstring.
8. **Review checklist (tutor):**
   - `REQUIRED_COLUMNS` lists all nine columns from DESIGN section 1.
   - Score conversion uses `errors="raise"`, and the 0..10 check reports a count, not the values.
   - `comment` is filled before any `.lower()` call can run.
   - `group` is added once, inside `_read`.
   - `_read` has `@lru_cache`, and `load_survey` does not cache anything itself.
   - `wraps` is used in `never_raise`.
9. **Common mistakes:**
   - `pd.to_numeric(errors="coerce")`, which turns bad scores into NaN and hides them. Spot it on the score line.
   - A `between(0, 10)` mask negated the wrong way. Spot it at the `bad_scores` line.
   - Forgetting `functools.wraps`, so every error reports as `wrapper failed`. Spot it on the decorator.
10. **Verify:** from the learner folder, run `python -c "from app.tools.survey import load_survey; print(len(load_survey('tests/fixtures/nps_survey_fictional.csv')))"`. Pass: prints `40`. (The learner copies the fixture from the reference `code/tests/fixtures/` into the learner `tests/fixtures/` folder first.)
11. **Known reference issues:** `code/app/tools/survey.py` imports `never_raise` in P1, but PHASES lists `guard.py` under P2. Write the decorator now. The P1 test file imports only `survey` (fixed 27 Nov).
12. **Recall questions after the stage:**
    <details><summary>Answer key (tutor only)</summary>
    1. What does `lru_cache` key on, and what is the risk? Points: the path string; a replaced file is not re-read until the cache clears (the conftest clears it).
    2. Why reject scores outside 0..10 instead of clipping? Points: a bad score is a data error that must be visible; clipping hides it.
    3. What does `never_raise` change for the graph? Points: tools return dicts, so nodes decide what to do with errors (`require_ok`).
    </details>
13. **Done when:** the verify command prints `40`.

### Stage 1.2: NPS stats, overview, and the P1 hand-count tests

1. **Goal:** `nps_stats(scores)` and `get_nps_overview(path)` return counts, NPS, MOE, the monthly list and the first-to-last change, matching the hand counts.
2. **Files the learner creates or edits:** `app/tools/survey.py` (add `nps_stats`, `get_nps_overview`), `tests/test_nps_maths.py` (the four P1 tests from the reference).
3. **Reference:** `code/app/tools/survey.py:24-30` (`_signed`), `:54-72` (`nps_stats`), `:75-85` (`get_nps_overview`, decorator at `:75`); `code/tests/test_nps_maths.py:14-41` (hand counts, MOE working in comments at `:25-27`, monthly values) and `:43-57` (error dicts).
4. **Concepts to look up:** `Series.map`, `Series.mean`, `Series.std(ddof=1)`, `math.sqrt`, boolean masks such as `(values == 1).sum()`, `groupby`, `round`, `str()` on a month value.
5. **Concept questions before coding:**
   - Q: How is NPS computed from the signed values?
     <details><summary>Answer key (tutor only)</summary>Promoter +1, passive 0, detractor -1. NPS is the mean of those times 100. For 17, 9, 14 out of 40 that is (17 - 14) / 40 x 100 = +7.5.</details>
   - Q: Why `ddof=1`?
     <details><summary>Answer key (tutor only)</summary>It gives the sample standard deviation. The survey is a sample of customers, so the MOE uses n - 1 (`code/tests/test_nps_maths.py:25-27`).</details>
6. **Pseudocode:**
   1. `_signed(score)` returns +1, 0 or -1 using the thresholds.
   2. `nps_stats(scores)`: if the series is empty, return `nps` None, `moe_95` None, `low_sample` True.
   3. Otherwise map to signed values; count promoters, passives, detractors; compute the percentages rounded to 1 decimal.
   4. `nps` = mean of signed values x 100, rounded at the return only.
   5. MOE = `Z_95` x `std(ddof=1)` / sqrt(n) x 100, only when n > 1.
   6. `low_sample = n < LOW_SAMPLE`.
   7. `get_nps_overview(path)`: stats for all scores; group by `month` in order; build the monthly list with `str(month)`; `change_first_to_last` = last nps minus first nps, rounded to 1 decimal, only when both exist.
7. **Learner writes:**
   - `_signed`, `nps_stats`, and `get_nps_overview` in `app/tools/survey.py`.
   - `tests/test_nps_maths.py`: the four P1 tests from the reference (`test_overall_counts_and_nps_match_hand_count`, `test_overall_margin_of_error_matches_hand_calculation`, `test_monthly_nps_matches_hand_values`, `test_missing_env_and_bad_scores_return_error_dicts`). Its only app import is `from app.tools.survey import get_nps_overview`.
8. **Review checklist (tutor):**
   - Rounding happens only in the returned values, not inside the MOE calculation.
   - MOE is skipped when n is 1 or less.
   - `low_sample` uses `<`, so n = 30 is not low sample.
   - `change_first_to_last` uses the first and last months, not the max and min.
   - The monthly `month` value is a string.
   - An empty series returns None fields and does not divide by zero.
9. **Common mistakes:**
   - Population std (`ddof=0`). Spot it in the `std` call; the MOE then comes out near 27.2, not 27.5.
   - Dividing by `len(df)` instead of the group size in monthly stats. Spot it when the monthly NPS is not -30.8 for September.
   - Returning NPS as a string with `%`. The writer then copies it with the wrong format. Spot it in the return dict.
10. **Verify:** from the learner folder, run `python -m pytest -q tests/test_nps_maths.py`. Pass: four tests pass. Expected values: n 40; 17 / 9 / 14; nps 7.5; MOE 27.5 within 0.05; monthly [40.0, 8.3, -30.8]; counts [15, 12, 13]; change -70.8.
11. **Known reference issues:** none for P1 (fixed 27 Nov: the module imports only `app.tools.survey`). Do not copy the P2 tests into this file; they belong in `tests/test_hands.py` (Stages 2.1 to 2.3).
12. **Recall questions after the stage:**
    <details><summary>Answer key (tutor only)</summary>
    1. Why is NPS the mean of signed values and not promoter % minus detractor %? Points: they are equal; the signed form is a single mean that the MOE can use.
    2. Why is a monthly NPS of -30.8 on 13 answers not enough to call a month "worst"? Points: low_sample flag; DESIGN F4 forbids calling it best or worst.
    3. Why round at the return? Points: intermediate rounding moves the last digit of the MOE and the fact check.
    </details>
13. **Done when:** `python -m pytest -q tests/test_nps_maths.py` passes all four tests.

**Phase 1 end**
- **Evidence Ledger prompt:** ask for *Ran & Passed* (the four P1 tests), *Read statically* (`_read` and the cache), and *Untested* (the P2 tests in `test_hands.py`, which come in Stages 2.1 to 2.3).
<details><summary>Senior interview questions (tutor only; ask four)</summary>

1. Why compute an MOE on a 40-row survey, and what does a reviewer conclude from it? Hint: +7.5 with MOE 27.5 means the overall sign is not settled; say so in the brief.
2. If a column is renamed in the CSV, where does the first failure show, and what does the user see? Hint: `_read` raises, the tool returns an error dict, the preflight ends the run with a plain message (`code/app/nodes/analysts.py:50-53`).
3. The frame is cached in a long-running server. What goes wrong if the file is replaced? Hint: stale numbers until the cache clears; this is why the approval hash (P6) is the only protection against changed data, and the card does not show a file version (ADR-003 gap).
4. Why does `score` use `errors="raise"`? Hint: a bad score changes NPS silently with coercion; raising stops the run before any number is shown.
</details>

---

## Phase 2: Hands (tools that never raise, extra)

Delivers: segments, themes, revenue at risk, mismatches, the callback list, what-if ranking, and the error contract. Done when: Sept worst channel Mobile App at -57.1, house at risk 29.25 lakh, login fix +15.0 points, top 10 callbacks 84.9 lakh, bad inputs return error dicts (`tests/test_hands.py`, all of it).

### Stage 2.1: Segments and keyword themes

1. **Goal:** `get_nps_by_segment` returns segments sorted worst first with a `low_sample` flag, and `get_comment_themes` returns the top themes for a group with counts, shares and short quotes.
2. **Files the learner creates or edits:** `app/tools/survey.py` (add `get_nps_by_segment`), `app/tools/themes.py`, `app/config.py` (add `SEGMENT_COLUMNS`, `THEMES`).
3. **Reference:** `code/app/tools/survey.py:88-102` (`get_nps_by_segment`); `code/app/tools/themes.py:10-13` (`tag_themes`), `:16-43` (`get_comment_themes`); `code/app/config.py:18` (`SEGMENT_COLUMNS`), `:28-33` (`THEMES`).
4. **Concepts to look up:** `DataFrame.groupby`, `list.sort(key=...)`, `sorted` with a tuple key, `str.lower`, `dict.setdefault`, substring membership with `in`.
5. **Concept questions before coding:**
   - Q: Why does `tag_themes` use substring matching, and what false positive does it allow?
     <details><summary>Answer key (tutor only)</summary>Substring matching catches "login", "log in", "otp" in free text. It also matches inside words (for example "wait" in "await"). That is a known trade-off; DESIGN open question 7 proposes an LLM tagger as a comparison.</details>
   - Q: Why are low-sample segments returned at all?
     <details><summary>Answer key (tutor only)</summary>The tool reports them with `low_sample: true`; the prompt and the writer must not call them best or worst (DESIGN F4, `code/app/tools/survey.py:101-102` note).</details>
6. **Pseudocode:**
   1. `get_nps_by_segment(column, month=None, path=None)`: if the column is not in `SEGMENT_COLUMNS`, return an error dict listing the allowed columns.
   2. If `month` is given, filter the frame; if empty, return an error dict.
   3. Group by the column; for each group build `{column: str(key), **nps_stats}`; sort ascending by `nps`; return with the note.
   4. `tag_themes(comment)`: lowercase, return the theme names whose keyword appears in the text.
   5. `get_comment_themes(group, top_n, path)`: validate group and `top_n`; keep only that group, sorted by `response_id`; for each comment, tag once per theme; count per theme; keep up to two quotes of 120 characters.
   6. Build theme rows with `share_pct` = count / group total x 100, rounded to 1 decimal; sort by (-count, theme); return the first `top_n`.
7. **Learner writes:**
   - `get_nps_by_segment` in `survey.py`.
   - `tag_themes` and `get_comment_themes` in `themes.py`.
   - `SEGMENT_COLUMNS` and `THEMES` in `config.py`.
8. **Review checklist (tutor):**
   - The column check runs before the file is read.
   - The month filter runs before `groupby`.
   - Segment rows are sorted ascending by nps, so the worst comes first.
   - A comment that matches two keywords of one theme is counted once for that theme.
   - The share denominator is the group total, not all answers.
   - Quotes are capped at two and at 120 characters.
9. **Common mistakes:**
   - Counting each keyword hit instead of each comment. Spot it in the inner loop: the count must increment once per theme per comment.
   - Missing `.lower()`, so "Login" does not match. Spot it in `tag_themes`.
   - Using all answers as the share denominator. Spot it in the `share_pct` line.
10. **Verify:** `python -m pytest -q tests/test_nps_maths.py` still passes (from Stage 1.2). Then write `tests/test_hands.py` with the two tests `test_september_worst_channel_is_mobile_app` (reference `code/tests/test_hands.py:14-21`) and `test_detractor_theme_counts_match_hand_count` (`:59-64`), with imports from `app.tools.survey` and `app.tools.themes`. Run `python -m pytest -q tests/test_hands.py -k "september or detractor"`. Pass: Mobile App first with n 7 and nps -57.1; themes in order login_otp, fees, queue_wait, callback with login_otp count 6 and share 42.9.
11. **Known reference issues:** none. The P2 tests are in `code/tests/test_hands.py`, which imports only P1 and P2 modules (fix pass, 27 Nov).
12. **Recall questions after the stage:**
    <details><summary>Answer key (tutor only)</summary>
    1. Why is the theme count per comment and not per keyword? Points: one complaint mentioning two keywords is one complaint.
    2. Why sort themes by (-count, theme)? Points: deterministic order for ties, so tests and the brief do not change run to run.
    3. What does a low-sample segment mean for the brief? Points: report it with the flag; never rank it best or worst.
    </details>
13. **Done when:** `python -m pytest -q tests/test_hands.py -k "september or detractor"` passes both tests.

### Stage 2.2: Money in Decimal and the risk tools

1. **Goal:** `get_revenue_at_risk`, `find_score_comment_mismatches` and `get_callback_list` return lakh figures. All rupee sums are `Decimal`, and floats appear only at the return.
2. **Files the learner creates or edits:** `app/tools/risk.py`.
3. **Reference:** `code/app/tools/risk.py:14-20` (`LAKH`, `CENT`, `to_lakh`), `:23-33` (`_breakdown`), `:36-51` (`validate_rates`, `resolve_rates`), `:55-73` (`get_revenue_at_risk`; the revenue line is `:66`), `:76-100` (`find_score_comment_mismatches`; the rescore line is `:94`), `:103-123` (`get_callback_list`; the total is `:121-123`).
4. **Concepts to look up:** `decimal.Decimal`, `Decimal(str(x))` versus `Decimal(x)`, `Decimal.quantize`, `decimal.ROUND_HALF_UP`, `DataFrame.itertuples`, `sum(..., Decimal(0))`, `re.findall`, set intersection `&`, `Series.where`.
5. **Concept questions before coding:**
   - Q: Why `Decimal(str(0.03))` and not `Decimal(0.03)`?
     <details><summary>Answer key (tutor only)</summary>A float such as 0.03 is stored in binary and carries a long tail of digits. `str` gives the decimal text "0.03", which `Decimal` keeps exactly.</details>
   - Q: In `find_score_comment_mismatches`, what does `df["score"].where(~mask, 10)` keep and replace?
     <details><summary>Answer key (tutor only)</summary>It keeps values where the condition is True and replaces where False with 10. The condition is `~isin(fixed_ids)`, so the fixed rows are replaced with 10 (`code/app/tools/risk.py:94`). The learner must see that the sign of the mask decides which rows change.</details>
6. **Pseudocode:**
   1. `to_lakh(inr)`: divide the Decimal by 100000, quantize to 0.01 with half-up rounding, return a float.
   2. `validate_rates(rates)`: each of promoter, passive, detractor must be present and a number between 0 and 1; return a message or None.
   3. `resolve_rates(churn_rates)`: use the house scenario when None; return the rates copy or the problem.
   4. `get_revenue_at_risk(churn_rates, group_by, path)`: validate `group_by`; resolve rates; convert rates to Decimal with `str`; sum revenue x rate per row in Decimal; return the total and two breakdowns sorted by at-risk, largest first.
   5. `find_score_comment_mismatches(path)`: per row, take word tokens (`[a-z']+`) from the lowercased comment; flag a low score (3 or less) with a positive word and no negative word; flag a high score (9 or more) with a negative word and no positive word; keep a snippet of `SNIPPET_CHARS`; compute the NPS as if the flagged low-score rows were 10.
   6. `get_callback_list(limit, path)`: check `limit` is 1..50; take detractors sorted by revenue descending then `response_id` ascending; head(limit); tag each row's reason (first theme or `untagged`); total in lakh.
7. **Learner writes:** `LAKH`, `CENT`, `to_lakh`, `_breakdown`, `validate_rates`, `resolve_rates`, and the three public tools, in `app/tools/risk.py`.
8. **Review checklist (tutor):**
   - Every rupee sum starts from `Decimal(0)` and adds Decimal values.
   - Rates go through `Decimal(str(value))`.
   - `to_lakh` rounds half-up to 2 places and returns a float only at the end.
   - `validate_rates` rejects 1.5 and a missing key with a message, not an exception.
   - The mismatch rules match the words in `config.POSITIVE_WORDS` and `config.NEGATIVE_WORDS`.
   - The callback sort is revenue descending, then response id ascending.
9. **Common mistakes:**
   - `Decimal(0.03)`, which gives long digits and can move the total in the last place. Spot it in `resolve_rates` or the rate conversion.
   - Sorting the callback list ascending by revenue, which picks the smallest customers. Spot it in the `sort_values` call.
   - Inverting the `where` mask, which rescores the wrong rows and changes the what-if NPS. Spot it at the `where` line.
10. **Verify:** add to `tests/test_hands.py` the reference tests `test_revenue_at_risk_house_and_pessimistic_match_hand_sums`, `test_zero_churn_means_zero_money_at_risk` and `test_wealth_is_the_largest_product_at_risk` (reference `code/tests/test_hands.py:23-41`), `test_callback_list_is_top_ten_detractors_by_revenue` (`:66-74`) and `test_mismatch_finds_the_one_positive_comment_with_score_two` (`:76-82`). Run `python -m pytest -q tests/test_hands.py -k "revenue or zero or wealth or callback or mismatch"`. Pass: house 29.25, pessimistic 42.08, zero 0.0, Wealth 13.4, callback total 84.9 with first ids R034, R035, R038, mismatch R040 with NPS 12.5.
11. **Known reference issues:** the what-if NPS (`nps_if_low_scores_meant_10`) is printed in the churn facts. The fact check (P5) does not cover it, so the writer can print it unchecked. Keep that in mind when you reach P5. The import note at the top of Phase 1 is resolved (fix pass, 27 Nov).
12. **Recall questions after the stage:**
    <details><summary>Answer key (tutor only)</summary>
    1. Where does the float appear in the money path, and why there? Points: `to_lakh` return only; floats are fine at the boundary for display, never inside sums.
    2. Why is the callback list a read in P2 but an approval in P6? Points: P2 only lists candidates; nothing is queued until a human approves (F5).
    3. What is a mismatch, and why is it flagged rather than corrected? Points: DESIGN F4; the data may be wrong or the customer may be sarcastic; the human decides.
    </details>
13. **Done when:** `python -m pytest -q tests/test_hands.py -k "revenue or zero or wealth or callback or mismatch"` passes all five tests.

### Stage 2.3: What-if ranking, the error contract, and the full P2 module

1. **Goal:** `estimate_fix_impact` and `rank_fixes` rank themes by NPS points and by lakh saved. `require_ok` raises on error results. The whole `test_hands.py` module imports and passes.
2. **Files the learner creates or edits:** `app/tools/whatif.py`, `app/tools/guard.py` (add `require_ok`).
3. **Reference:** `code/app/tools/whatif.py:13-32` (`estimate_fix_impact`), `:35-45` (`rank_fixes`); `code/app/tools/guard.py:10-14` (`require_ok`); `code/tests/test_hands.py:43-50` (login fix), `:84-92` (error dicts).
4. **Concepts to look up:** `sorted(..., key=lambda r: (-r[...], r["theme"]))`, `Decimal` subtraction, `round`, `functools` (already used), `RuntimeError`.
5. **Concept questions before coding:**
   - Q: What does the NPS gain for a theme assume?
     <details><summary>Answer key (tutor only)</summary>Each tagged detractor moves to passive. That changes the signed sum by +1 each, so the gain is k / n x 100. The assumption is the move itself, not the amount of effort.</details>
   - Q: Why does `require_ok` raise instead of returning the dict?
     <details><summary>Answer key (tutor only)</summary>A node that gets an error must stop, not continue with missing data. Raising makes the failure loud (`code/app/tools/guard.py:11`).</details>
6. **Pseudocode:**
   1. `estimate_fix_impact(theme, churn_rates, path)`: if the theme is not in `THEMES`, return an error listing the allowed themes; resolve rates or return the error.
   2. Build a mask: comment mentions the theme AND group is detractor. k = matches; n = all answers; `nps_points` = round(k / n x 100, 1).
   3. `churn_gap` = detractor rate minus passive rate, in Decimal.
   4. Revenue of the k matches summed in Decimal; `lakh_saved` = `to_lakh(revenue x gap)`.
   5. `rank_fixes`: loop over `THEMES`; if an impact has an error, return that error at once; sort two lists, by NPS points and by lakh, each tie-broken by theme name.
   6. `require_ok(result)`: if the dict has `error`, raise `RuntimeError` with the message; else return the dict.
7. **Learner writes:** `estimate_fix_impact` and `rank_fixes` in `whatif.py`; `require_ok` in `guard.py`.
8. **Review checklist (tutor):**
   - k counts detractors only; n counts all answers.
   - The gap is detractor minus passive (a positive number), not the reverse.
   - `rank_fixes` returns the first error it meets, never a partial list.
   - Both sorts tie-break by theme.
   - The unknown-theme error lists the allowed themes.
   - `require_ok` raises `RuntimeError` with the original message.
9. **Common mistakes:**
   - n counts detractors only, which makes NPS points far too large. Spot it in the `n` line.
   - Passive minus detractor, which gives a negative saving. Spot it in `churn_gap`.
   - Appending errors to a list and continuing. Spot it in the loop in `rank_fixes`.
10. **Verify:** `python -m pytest -q tests/test_hands.py`. Pass: the whole file passes, including the login fix (k 6, n 40, NPS +15.0, lakh 8.33 or within 0.01 of 8.325), the error dicts (`test_invalid_inputs_return_error_dicts_and_never_raise`) and `test_rank_fixes_puts_login_first_by_nps_points`. This is the P2 done-when check. Then run `python -m pytest -q tests/test_nps_maths.py tests/test_hands.py` together.
11. **Known reference issues:** `code/README.md` "Review pass" says the login fix's lakh saved is now 8.33 for 8.325 (half-up rounding). The test tolerance accepts either. The learner should use half-up and say so.
12. **Recall questions after the stage:**
    <details><summary>Answer key (tutor only)</summary>
    1. Why does a what-if estimate need its assumptions printed beside it? Points: `assumptions` is returned with each result; DESIGN D8.
    2. Why do both rankings tie-break by theme? Points: a stable order for tests and for the brief.
    3. What is the difference between a tool error and a node error? Points: tool returns a dict; node raises through `require_ok`; the graph ends the run or fails.
    </details>
13. **Done when:** `python -m pytest -q tests/test_hands.py` passes all tests.

**Phase 2 end**
- **Evidence Ledger prompt:** ask for *Ran & Passed* (`test_hands.py`), *Read statically* (the rates and the error contract), and *Untested* (live CSV, which is not in the repo).
<details><summary>Senior interview questions (tutor only; ask four)</summary>

1. Why do tools return error dicts instead of raising, and where does the graph turn them back into failures? Hint: F7; `require_ok` in the node.
2. Why Decimal for rupees when pandas could sum them? Hint: exact sums and a predictable half-up rounding point; floats only at the return.
3. A what-if says login fixes add +15.0 NPS points. What must the reader know before believing it? Hint: the move assumption, the sample of 40, and the MOE of 27.5.
4. Why flag a score/comment mismatch and not correct it? Hint: DESIGN F4; the data may be wrong and the decision belongs to a person.
</details>

---

## Phase 3: One analyst (facts in code, words from the LLM, extra)

Delivers: schemas, `core/llminfo.py` (`get_llm`, `enquire_text`, `enquire_llm`, `parse_model`), `prompts.py`, and the `score_analyst` node. Done when: the node output equals the tool output, and a non-JSON reply raises `ValueError`. **Reference note (fix pass, 27 Nov):** `code/tests/test_analysts.py` has the node-level tests. The whole-graph test `test_graph_flow.py::test_unusable_model_output_raises_and_saves_nothing` runs P4 to P6, so in P3 the learner tests the node directly (Stage 3.2).

### Stage 3.1: Schemas and the LLM helpers

1. **Goal:** the narrative and report models exist. `get_llm` fails fast on missing config. `parse_model` turns a JSON reply into a Pydantic model or raises `ValueError`.
2. **Files the learner creates or edits:** `app/schemas.py` (narratives and `ScoreReport`), `app/core/__init__.py`, `app/core/llminfo.py`.
3. **Reference:** `code/app/schemas.py:15-16` (`ScoreNarrative`), `:35-44` (`ScoreReport`); `code/app/core/llminfo.py:12` (`TypeVar`), `:15-16` (`_env`), `:19-20` (`DEFAULT_TIMEOUT_SECONDS`, `DEFAULT_MAX_RETRIES`), `:23-33` (`_timeout_seconds`), `:36-47` (`get_llm`), `:50-59` (`_as_text`), `:62-71` (`parse_model`), `:74-77` (`enquire_text`), `:80-82` (`enquire_llm`); `code/app/core/__init__.py:1`.
4. **Concepts to look up:** `typing.TypeVar(bound=BaseModel)`, `pydantic.BaseModel`, `Field(description=...)`, `Model.model_validate`, `json.loads`, `json.JSONDecodeError`, `str.removesuffix`, `langchain_anthropic.ChatAnthropic` (`timeout` is an alias of `default_request_timeout`; `max_retries`), `langchain_core.messages.SystemMessage`, `HumanMessage`, `model.invoke`, `raise ... from exc`.
5. **Concept questions before coding:**
   - Q: Why does the code use `ChatAnthropic` and not `httpx`?
     <details><summary>Answer key (tutor only)</summary>AGENTS.md rule: LLM calls go through LangChain integrations. Plain HTTP is allowed only for non-LLM services.</details>
   - Q: Why does `parse_model` raise instead of returning a default?
     <details><summary>Answer key (tutor only)</summary>No canned fallback is allowed (AGENTS.md; DESIGN section 9). The API turns the `ValueError` into a 502 with nothing saved (`code/app/api.py:45-46`).</details>
6. **Pseudocode:**
   1. In `schemas.py`, write `ScoreNarrative(summary: str)` with a `Field(description=...)` that tells the model what to write. Write `ScoreReport` with the number and list fields from the reference.
   2. `_env(name)`: return the env value stripped, or an empty string.
   3. `_timeout_seconds()`: read `LLM_TIMEOUT_SECONDS`; if empty, return the default 60.0; otherwise `float(...)`, and raise `ValueError` on a bad number or a value of zero or less.
   4. `get_llm(max_tokens=500)`: read endpoint, key and model name; strip the trailing slash, then remove `/v1/messages`; if any of the three is empty, raise one `ValueError` that names all three variables and never prints values; return a `ChatAnthropic` built from the three values, the `max_tokens` argument, the timeout from `_timeout_seconds()`, and `max_retries` set to 2 (look up the `ChatAnthropic` keyword names).
   5. `parse_model(text, schema)`: find the first `{` and the last `}`; if missing, raise `ValueError` naming the schema; `json.loads` the slice and `schema.model_validate` it; catch `JSONDecodeError` and `ValueError` and re-raise as `ValueError` with `from exc`.
   6. `enquire_text(model, system, user)`: invoke with a SystemMessage and a HumanMessage; return the text, handling a string or a list of blocks.
   7. `enquire_llm(model, system, user, schema)`: `parse_model(enquire_text(...), schema)`.
7. **Learner writes:** `ScoreNarrative` and `ScoreReport` in `schemas.py`; `_env`, `_timeout_seconds`, `get_llm`, `_as_text`, `parse_model`, `enquire_text`, `enquire_llm` in `core/llminfo.py`; the two `DEFAULT_` constants; an empty `core/__init__.py` docstring.
8. **Review checklist (tutor):**
   - `get_llm`'s error names the three variables and never prints a value.
   - `_timeout_seconds` rejects a non-number and a value of zero or less, and its message names `LLM_TIMEOUT_SECONDS` only.
   - One check covers all three variables.
   - `removesuffix("/v1/messages")` runs after `rstrip("/")`.
   - `parse_model` uses `rfind("}")`, not `find`.
   - Both `JSONDecodeError` and `ValueError` are caught; `from exc` is used.
   - `app/` contains no `httpx` or `requests` import.
9. **Common mistakes:**
   - `text.find("}")` instead of `rfind`, which cuts a nested object short. Spot it in the slice.
   - Returning `schema()` on a bad reply. Spot it in the except branch.
   - Missing `from exc`, which hides the cause. Spot it on the raise.
10. **Verify:** from the learner folder, run `python -c "from app.core.llminfo import parse_model; from app.schemas import ScoreNarrative; print(parse_model('x {\"summary\": \"ok\"} y', ScoreNarrative))"`. Pass: prints `summary='ok'`. Then run `python -c "from app.core.llminfo import parse_model; from app.schemas import ScoreNarrative; parse_model('no json', ScoreNarrative)"`. Pass: `ValueError` mentioning "no JSON object". Then with the env cleared, `python -c "from app.core.llminfo import get_llm; get_llm()"` raises `ValueError`. Then run `python -m pytest -q tests/test_llminfo.py`. Pass: 6 test cases (missing config; default timeout 60 and 2 retries; env override 12.5; and the bad timeouts `abc`, `0` and `-3` each rejected).
11. **Known reference issues:** the `ChatAnthropic` keyword names (`api_key`, `base_url`, `max_tokens`, `timeout`, `max_retries`) and the `langchain_anthropic` import path are listed in `code/README.md` "Verify on first install". The test reads `llm.default_request_timeout`; if the installed version names it differently, fix the test and the README together. Check them against the installed version before you trust a live call.
12. **Recall questions after the stage:**
    <details><summary>Answer key (tutor only)</summary>
    1. What does `Field(description=...)` do in a narrative model? Points: it is a hint for the model's output; validation still checks the shape.
    2. Why is `parse_model` one function for every provider? Points: DESIGN D3 and ADR-002; the same validation runs live and offline.
    3. What must the error message never contain? Points: env values and secrets; names only.
    </details>
13. **Done when:** the three verify commands behave as described.

### Stage 3.2: Prompts and the score analyst on a routed fake

1. **Goal:** `score_analyst(state)` builds its facts from code, calls the LLM with a ROLE-marked prompt, and returns `score_report`. A fake model drives the test.
2. **Files the learner creates or edits:** `app/prompts.py` (`GROUNDING`, `SCORE_SYSTEM`, `facts_block`), `app/nodes/__init__.py`, `app/nodes/analysts.py` (class `AnalystNodes` with `score_analyst` only), `tests/fakes.py` (`RoutedFakeChat` and `SCORE_JSON`), `tests/test_p3.py` (learner's own).
3. **Reference:** `code/app/prompts.py:6-10` (`GROUNDING`, `SCORE_SYSTEM`), `:28-29` (`facts_block`); `code/app/nodes/analysts.py:45-47` (class init), `:61-82` (`score_analyst`); `code/tests/fakes.py:10` (`SCORE_JSON`), `:28-43` (`RoutedFakeChat`); `code/tests/test_analysts.py:15-31` (the two node tests this stage asks for); `code/docs/adr/ADR-002-json-text-into-pydantic-and-routed-fake.md` (why markers).
4. **Concepts to look up:** `langchain_core.language_models.chat_models.BaseChatModel`, `_generate`, `ChatResult`, `ChatGeneration`, `AIMessage`, `pydantic.Field(default_factory=list)`, `json.dumps(..., ensure_ascii=False, indent=2, default=str)`.
5. **Concept questions before coding:**
   - Q: Why does every system prompt start with `ROLE:<node>`?
     <details><summary>Answer key (tutor only)</summary>The fake picks a reply by the marker in the prompt, so parallel calls always get the right reply (ADR-002). A FIFO fake would race.</details>
   - Q: Why are the facts built before the LLM call?
     <details><summary>Answer key (tutor only)</summary>ADR-001: the code owns every number, and the LLM receives the numbers as read-only input.</details>
6. **Pseudocode:**
   1. `prompts.py`: `GROUNDING` says numbers come from code and signs are copied exactly; `SCORE_SYSTEM` begins with `ROLE:score_analyst.` and asks for one JSON object with `summary`.
   2. `facts_block(label, payload)`: a label line plus pretty JSON.
   3. `RoutedFakeChat._generate`: join the message texts; for each (marker, reply) rule in order, if the marker is in the text, record the marker and return the reply; if none match, raise `AssertionError`.
   4. `score_analyst(state)`: call `get_nps_overview()` through `require_ok`; choose the worst month among months with a non-None nps; for that month, drill down by `channel` and `product`; build the facts dict.
   5. Call `enquire_llm` with `SCORE_SYSTEM`, the facts block and `ScoreNarrative`.
   6. Build `ScoreReport` from the overview numbers and the narrative summary; return `{"score_report": report.model_dump()}`.
7. **Learner writes:** the prompt constants and `facts_block`; `RoutedFakeChat` and `SCORE_JSON` in `tests/fakes.py`; `score_analyst` in `analysts.py`; `tests/test_p3.py` with two tests.
8. **Review checklist (tutor):**
   - `SCORE_SYSTEM` contains the exact text `ROLE:score_analyst`.
   - `overall_nps`, `monthly` and `worst_month` come from the tool, not from the narrative.
   - The worst month is chosen only among months with a number.
   - The tool result goes through `require_ok`.
   - The node returns only `score_report`.
   - The fake records the marker in `calls`.
9. **Common mistakes:**
   - Writing `ROLE: score_analyst` with a space, which breaks the match. Spot it in the prompt constant.
   - Calling `min` over months that include None. Spot it in the worst-month line.
   - Letting the narrative set a number. Spot it in the `ScoreReport(...)` call.
10. **Verify:** `python -m pytest -q tests/test_p3.py`. Pass: `overall_nps == 7.5`, `worst_month == "2026-09"`, last monthly nps -30.8. Second test: a reply `not json at all` raises `ValueError` with "no JSON object for ScoreNarrative".
11. **Known reference issues:** none. `code/tests/test_analysts.py:15-31` holds the node tests (fix pass, 27 Nov); the whole-graph test belongs to P4 to P6.
12. **Recall questions after the stage:**
    <details><summary>Answer key (tutor only)</summary>
    1. Why does the test prove more than the production path shows? Points: it proves routing and parsing offline; it does not prove the model's prose quality.
    2. What happens if the marker in the prompt changes? Points: the fake raises `AssertionError`; a missing rule fails loudly.
    3. Where does a bad model reply stop? Points: `parse_model` raises; the node stops; nothing is saved (P6).
    </details>
13. **Done when:** `python -m pytest -q tests/test_p3.py` passes both tests.

**Phase 3 end**
- **Evidence Ledger prompt:** ask for *Ran & Passed* (`test_p3.py`, the parse and env checks), *Read statically* (`get_llm`, `ChatAnthropic` kwargs), and *Untested* (any live model call).
<details><summary>Senior interview questions (tutor only; ask four)</summary>

1. Why must the LLM not do arithmetic in this design? Hint: ADR-001; numbers copied by a model cannot be unit-tested or checked after the fact.
2. What does a test with a fake model prove, and what does it not prove? Hint: routing, parsing and wiring; not prompt quality or provider behaviour.
3. If the provider changes, which function changes? Hint: only `get_llm` (the nodes take a `BaseChatModel`).
4. How do you prevent the LLM from inventing a sign or a rank? Hint: the figure is copied from code into the prompt, and the fact check (P5) compares the brief with the code's expected strings.
</details>

---

## Phase 4: The team (extra for parallel and alert)

Delivers: `ask_settings` input interrupt with preflight, three analysts in parallel, a fan-in `action_planner`, `alert_level` in Python, and `report_writer`. Done when: the graph pauses on the input card, and the state shows three analyst keys, a RED alert with reasons, and a brief. Invalid settings fall back to house with a warning (`tests/test_graph_flow.py:107-115`).

**Reference gap for this phase:** PHASES P4 says the graph pauses on "the approval card". The approval node is built in P6, so in P4 the learner checks the input card and the brief, and leaves the approval check to Stage 6.2.

### Stage 4.1: Settings card and the parallel analysts

1. **Goal:** `ask_settings` pauses on an input card and parses the answer. `voice_of_customer` and `churn_risk` run, and the three analysts fan out from one router.
2. **Files the learner creates or edits:** `app/nodes/analysts.py` (add `settings_card`, `parse_settings`, `settings`, `voice_of_customer`, `churn_risk`), `app/prompts.py` (add `VOC_SYSTEM`, `CHURN_SYSTEM`), `app/schemas.py` (add `RunSettings`, `VocNarrative`, `ChurnNarrative`, `VocReport`, `ChurnReport`), `app/graph.py` (start the graph).
3. **Reference:** `code/app/schemas.py:8-10` (`RunSettings`), `:19-26` (`VocNarrative`, `ChurnNarrative`), `:47-65` (`VocReport`, `ChurnReport`; `nps_by_product` and `risk_verdict` at `:62-63`); `code/app/nodes/analysts.py:20-42` (`settings_card`, `parse_settings`), `:49-59` (`settings`), `:84-112` (`voice_of_customer`, `churn_risk`); `code/app/graph.py:18-26` (`ANALYSTS` at 18, `route_after_settings` at 21-26), `:28-30` (`build_graph` signature), `:32-34` (the analysts and team objects), `:46-48`; `code/app/prompts.py:12-17`.
4. **Concepts to look up:** `langgraph.types.interrupt`, `langgraph.types.Command(resume=...)`, `StateGraph.add_conditional_edges(source, router, path_map)`, a router that returns a list of nodes for parallel fan-out, `add_edge(list, node)`, `typing.Literal`, `pydantic.ValidationError.errors()`.
5. **Concept questions before coding:**
   - Q: What does `interrupt()` return on resume, and why does the node re-run?
     <details><summary>Answer key (tutor only)</summary>It returns the value from `Command(resume=...)`. The node re-runs from its first line, so everything above the interrupt must be read-only (see the Module warm-up Q4).</details>
   - Q: Why does an invalid scenario fall back to house with a warning and not stop the run?
     <details><summary>Answer key (tutor only)</summary>DESIGN D8: the run continues with visible assumptions. The warning reaches the brief (`code/app/nodes/team.py:49-56`), so a reader sees that the defaults were used.</details>
6. **Pseudocode:**
   1. `settings_card()`: return a dict with `kind: "input"`, a title, a prompt, two fields (scenario select from `CHURN_SCENARIOS`, focus text), and `allow_skip: True`.
   2. `parse_settings(answer)`: if the answer is not a dict or its action is "skip", return default `RunSettings` and no warning. Else `RunSettings.model_validate`; on `ValidationError` return defaults and a warning starting "invalid settings, house defaults used:" plus the first error message.
   3. `settings(state)`: run `get_nps_overview()` as preflight; if it has an error, return `run_error` and a `reply` that starts "I cannot run the NPS analysis:". Else `answer = interrupt(settings_card())`; parse; return `settings` with scenario, focus, rates copied from `CHURN_SCENARIOS`, and warning.
   4. `voice_of_customer(state)`: `get_comment_themes(group="detractor", top_n=5)` through `require_ok`; `enquire_llm` with `VOC_SYSTEM`; build `VocReport`; return `voc_report`.
   5. `churn_risk(state)`: read rates from `state["settings"]["rates"]`; `get_revenue_at_risk(rates)`, `find_score_comment_mismatches()` and `get_nps_by_segment("product")` through `require_ok`; the verdict is `churn_verdict(total_at_risk_lakh, total_revenue_lakh)` from `app/alert.py` (written in Stage 4.2; until then pass `risk_verdict` as an empty string); `enquire_llm` with `CHURN_SYSTEM`; build `ChurnReport` with `nps_by_product` and `risk_verdict`; return `churn_report`.
   6. `graph.py`: `ANALYSTS = [score, voc, churn]`; `route_after_settings` returns END if `run_error`, else the list. Add the three analyst nodes and `ask_settings`; add edge START to `ask_settings`; add the conditional edge with path map `[*ANALYSTS, END]`. Until Stage 4.2, point the join `add_edge(ANALYSTS, ...)` at END.
7. **Learner writes:** the settings and analyst functions in `analysts.py`; the two prompts; the schemas listed in the reference; the router and node wiring in `graph.py`.
8. **Review checklist (tutor):**
   - Preflight runs before `interrupt`, and the only write above the interrupt is the returned update.
   - Skip gives house defaults with no warning.
   - An invalid scenario gives a warning that starts "invalid settings".
   - `churn_risk` takes rates from state, never from the LLM output.
   - The router returns the `ANALYSTS` list when there is no `run_error`.
   - The join uses a list argument, not three separate edges.
   - The node is named `ask_settings`, not `settings`.
9. **Common mistakes:**
   - Writing to the DB above the interrupt. Spot it in the lines before `interrupt(...)`.
   - Naming a node `settings`, which clashes with the state key. Spot it in `add_node`.
   - Forgetting that `churn_risk` needs `settings` to exist, so it runs before the input card. Spot it by checking the edges from START.
10. **Verify:** write `tests/test_p4a.py` (learner's own). Build the graph with a `RoutedFakeChat` that has rules for score, VOC and churn (the reference `code/tests/fakes.py:46-55` shows the rule shape, with the planner and writer rules left out). Invoke with `{"message": "Why?"}`; the result has `__interrupt__` with `kind == "input"`. Resume with `Command(resume={"scenario": "bogus"})`; the state settings have scenario house and a warning starting "invalid settings". `fake.calls` contains the three analyst markers. Run `python -m pytest -q tests/test_p4a.py`.
11. **Known reference issues:** `code/app/graph.py:32-33` explains the renamed nodes. The `interrupt` import needs langgraph 0.2.60 or later (`code/README.md` "Verify on first install"). The reference's full test is `code/tests/test_graph_flow.py:107-115`, which only passes once Stage 4.2 and Phase 6 exist.
12. **Recall questions after the stage:**
    <details><summary>Answer key (tutor only)</summary>
    1. What does a router that returns a list do? Points: runs the listed nodes in parallel in the same step.
    2. Why does preflight run before the question? Points: a missing survey ends the run before the learner answers a question for nothing (F7).
    3. Why is `churn_risk` the place where rates are applied? Points: D8; assumptions come from config and the input card, not from the LLM.
    </details>
13. **Done when:** `python -m pytest -q tests/test_p4a.py` passes, and the three analysts all appear in `fake.calls`.

### Stage 4.2: Planner, alert and writer

1. **Goal:** `action_planner` ranks fixes and writes the `why` line, `alert_level` computes RED, AMBER or GREEN in Python, and `report_writer` writes Markdown with the figures copied.
2. **Files the learner creates or edits:** `app/alert.py`, `app/nodes/team.py` (class `TeamNodes` with `action_planner`, `alert_level`, `report_writer`), `app/prompts.py` (add `PLAN_SYSTEM`, `WRITER_SYSTEM`, `writer_user`), `app/schemas.py` (add `PlanNarrative`, `ActionPlan`, `Alert`), `app/graph.py` (planner, alert and writer edges).
3. **Reference:** `code/app/schemas.py:29-30` (`PlanNarrative`), `:68-78` (`ActionPlan`, `Alert`); `code/app/nodes/team.py:63-68` (`TeamNodes` init), `:70-84` (`action_planner`; `first_fix` at `:79`), `:85-91` (`alert_level`), `:92-100` (`report_writer`); `code/app/alert.py:7-29` (`compute_alert`) and `:32-41` (`churn_verdict`, used by Stage 4.1); `code/app/prompts.py:19-20` (`PLAN_SYSTEM`), `:22-25` (`WRITER_SYSTEM`), `:32-43` (`writer_user`); `code/app/graph.py:43-45` (the three nodes), `:53-54` (the chain into the checks).
4. **Concepts to look up:** `list` comprehensions with `is not None`, `model_dump()`, `Literal["RED", "AMBER", "GREEN"]`, f-string format `:+.1f`, `enquire_text` (plain Markdown, not JSON).
5. **Concept questions before coding:**
   - Q: Why is `first_fix` taken from the ranking, not from the LLM?
     <details><summary>Answer key (tutor only)</summary>D4 and the planner's rule: the ranking decides, the model only explains (`code/app/nodes/team.py:75`).</details>
   - Q: Why do RED reasons come before AMBER reasons in the output?
     <details><summary>Answer key (tutor only)</summary>`compute_alert` returns RED with the red reasons followed by the amber ones (`code/app/alert.py:26`), so the reader sees the cause of the alert first.</details>
6. **Pseudocode:**
   1. `action_planner(state)`: `rank_fixes(rates)` and `get_callback_list()` through `require_ok`; facts = both rankings and the VOC themes; `enquire_llm` with `PLAN_SYSTEM` and `PlanNarrative`; `ActionPlan` with `first_fix` = `fixes_by_nps[0]["theme"]`, `why`, and the callback ids; return `action_plan`.
   2. `alert_level(state)`: latest month = last scored monthly nps; `compute_alert(overall, change, latest)`; return `alert`.
   3. `compute_alert`: if overall or latest is None, return RED with "no survey answers to score". Else change defaults to 0. Red list: latest below 0; change at or below -20. Amber list: change above -20 and at or below -10; overall below 20. Return RED with reds plus ambers if any red; AMBER if any amber; else GREEN with "no alert rule fired".
   4. `report_writer(state)`: attempts = previous + 1; failures from `fact_check` (empty for now); reports dict; user prompt from `writer_user(...)` with `expected_numbers(state)`; `enquire_text` with `writer_model`; return `brief` and `writer_attempts`.
   5. `churn_verdict(at_risk_lakh, revenue_lakh)` in `alert.py`: if revenue is 0 or less, return LOW; else share = at risk divided by revenue; HIGH when share is at or above `config.RISK_SHARE_HIGH`, MEDIUM when at or above `config.RISK_SHARE_MEDIUM`, otherwise LOW.
7. **Learner writes:** `alert.py` (`compute_alert` and `churn_verdict`); the three schemas; the three prompt pieces; the `TeamNodes` class with the three nodes; the planner, alert and writer edges in `graph.py`.
8. **Review checklist (tutor):**
   - Thresholds: latest below 0 is RED (exactly 0 is not); change at or below -20 is RED; at or below -10 is AMBER; overall below 20 is AMBER.
   - Missing data gives RED with the exact reason string.
   - `first_fix` comes from `fixes_by_nps[0]`.
   - The writer uses `enquire_text`, not `enquire_llm`.
   - `writer_attempts` increments on every writer call.
   - `PLAN_SYSTEM` and `WRITER_SYSTEM` start with their ROLE markers.
9. **Common mistakes:**
   - `<` where the rule says "at or below". Spot it at the -10 and -20 lines (the tests at `code/tests/test_alert.py:16-27` check the boundary).
   - Writer and analyst swapped on `max_tokens` (C6). Spot it in `main.py` later.
   - Attempts not incremented, so the retry loop never stops. Spot it in `report_writer`.
10. **Verify:** `alert.py` is pure, so the learner's `tests/test_p4b.py` copies the boundary cases from the reference (`code/tests/test_alert.py:7-46`, which also covers the missing-data case) and adds the churn verdict checks at `code/tests/test_alert.py:49-54` (10% is HIGH, 5% is MEDIUM, 4.99% is LOW, zero revenue is LOW). Expected: `compute_alert(30, -5, -1)` is RED; `(30, -5, 0)` is GREEN; `(30, -20, 10)` is RED; `(30, -10, 20)` is AMBER; `(19.9, 0, 19.9)` is AMBER; `(20, 0, 20)` is GREEN; `(None, None, None)` is RED. Run `python -m pytest -q tests/test_p4b.py`. Note: `team.py` imports `fact_check` at the top (reference `code/app/nodes/team.py:16`), so `team.py` cannot be imported until Stage 5.1 exists.
11. **Known reference issues:** `code/app/nodes/team.py:16` imports `expected_numbers` and `route_after_fact_check` from `fact_check.py`, which is built in P5. Either write Stage 5.1 before importing `team.py`, or write `team.py` without `report_writer` until then. The reference's `⚠️` banner (`code/app/nodes/team.py:105`) is a P5 item.
12. **Recall questions after the stage:**
    <details><summary>Answer key (tutor only)</summary>
    1. Why does the alert come before the writer? Points: the writer phrases the verdict; it does not set it (D4).
    2. What does the writer receive as FIGURES and why? Points: a fixed list it must copy; the fact check (P5) compares against the same strings.
    3. Why is a missing-data state RED and not GREEN? Points: no answers means the run cannot vouch for the numbers.
    </details>
13. **Done when:** the alert boundary cases and the churn verdict checks pass in `tests/test_p4b.py`.

### Stage 4.3: Wire the team and check the pause

1. **Goal:** the graph runs from START through the settings card, the three analysts, the planner, the alert and the writer to END. The state holds the reports, the alert and a brief.
2. **Files the learner creates or edits:** `app/graph.py` (`build_graph` takes `model`, `session_factory`, `writer_model`, `checkpointer`), `tests/test_p4c.py` (learner's own).
3. **Reference:** `code/app/graph.py:28-30` (`build_graph` signature), `:43-45` (planner, alert, writer nodes), `:52-55` (fan-in and the chain); `code/tests/test_graph_flow.py:129-138` (role order, planner waits for all three).
4. **Concepts to look up:** `StateGraph.compile(checkpointer=...)`, `MemorySaver`, `graph.get_state(config).values`, `graph.invoke` with `Command(resume=...)`, `config={"configurable": {"thread_id": ...}}`.
5. **Concept questions before coding:**
   - Q: What does the planner wait for, and what breaks if it starts early?
     <details><summary>Answer key (tutor only)</summary>It needs `score_report`, `voc_report` and `churn_report` from the three analysts. Starting early means a KeyError on the first missing key, or a partial plan.</details>
   - Q: What is `graph.get_state(config).values` for?
     <details><summary>Answer key (tutor only)</summary>It reads the checkpointed state for one thread, which the test uses to check the reply and the attempts.</details>
6. **Pseudocode:**
   1. In `build_graph`, create one `TeamNodes` object from the analyst model, the writer model (the analyst model when no writer model is passed) and the session factory.
   2. Add `action_planner`, `alert_level`, `report_writer` as nodes.
   3. Add `add_edge(ANALYSTS, "action_planner")`, then `action_planner` to `alert_level` to `report_writer`, then `report_writer` to END (temporary; P5 and P6 replace the last edge).
   4. Compile with `checkpointer or MemorySaver()`.
7. **Learner writes:** the updated `build_graph` in `graph.py`; `tests/test_p4c.py` with one test for the pause and one for the state after a run.
8. **Review checklist (tutor):**
   - The writer model defaults to the analyst model when none is passed (the `writer_model or model` line, `code/app/graph.py:30`).
   - The join is a list argument.
   - The compile uses the checkpointer argument or `MemorySaver()`.
   - There is no approval node yet, and the learner does not expect one.
   - The `reply` key is not checked in P4, since nothing sets it until P5.
9. **Common mistakes:**
   - Adding the planner edge three times. Spot it in the edge list.
   - Forgetting the writer edge, so the graph ends after the alert. Spot it: `alert_level` must lead to `report_writer`.
   - Testing `reply` before P5, which fails with a KeyError. Spot it in the test assertions.
10. **Verify:** `python -m pytest -q tests/test_p4c.py`. Pass: the first invoke returns an input card; after the resume the state has `score_report`, `voc_report`, `churn_report`, `action_plan`, `alert` with level RED and non-empty reasons, and a non-empty `brief`. Also `fake.calls` shows the three analysts before `ROLE:action_planner`.
11. **Known reference issues:** PHASES P4's done-when mentions "the approval card". That node is built in P6 (see the phase note). Only the input card and the state are checked here.
12. **Recall questions after the stage:**
    <details><summary>Answer key (tutor only)</summary>
    1. Why is the approval node not here yet? Points: P6 builds it on top of the trust layer; the graph currently ends after the writer.
    2. What does a test of state after a run prove? Points: that the nodes wrote their keys in the right order; not that the prose is good.
    3. Why keep a checkpointer parameter? Points: tests use MemorySaver, production may use a durable one (C4).
    </details>
13. **Done when:** `python -m pytest -q tests/test_p4c.py` passes both tests.

**Phase 4 end**
- **Evidence Ledger prompt:** ask for *Ran & Passed* (`test_p4a.py`, `test_p4b.py`, `test_p4c.py`), *Read statically* (the parallel join and the router), and *Untested* (the approval card, which is P6).
<details><summary>Senior interview questions (tutor only; ask four)</summary>

1. Why do the three analysts run in parallel, and what does the planner wait for? Hint: DESIGN section 13 Q1. Fan-out and fan-in edges; latency is the slowest branch plus the sequential tail. Ask what breaks if two analysts write the same key.
2. Why is the alert set in Python rather than by the writer, and what does that cost? Hint: DESIGN section 13 Q4. Reproducible and testable at the boundaries; the cost is that a new rule needs a code change and a test.
3. What does LangGraph do if two parallel nodes write the same state key with no reducer? Hint: it raises an error for concurrent updates; the design avoids this by giving each analyst its own key (`code/app/state.py:1`).
4. If the writer fails halfway through a retry, what state is left? Hint: the checkpoint keeps the last completed node; the API returns 502 and nothing is saved (P6, P7).
</details>

---

## Phase 5: Trust (fact check and retry, extra)

Delivers: `fact_check.py` (`expected_numbers`, `fact_check`, `route_after_fact_check`), the `check_facts` node, the retry edge (at most 2 writer attempts), the banner, and the assumptions line above every brief. Done when: a brief with `+7.5` changed to `7.5` fails with `overall NPS: expected +7.5`, a retry fixes it, and two failures ship with the banner (`tests/test_fact_check.py`, `tests/test_alert.py` and the retry tests in `tests/test_graph_flow.py`). Stage 5.3 adds the label-aware check: a right figure on another line does not pass.

### Stage 5.1: Expected figures and the pure fact check

1. **Goal:** `expected_numbers(state)` returns the strings the writer must print. `fact_check(brief, expected)` returns a `FactCheckResult`. `route_after_fact_check` chooses retry or ok.
2. **Files the learner creates or edits:** `app/fact_check.py`, `app/schemas.py` (add `FactCheckResult`).
3. **Reference:** `code/app/fact_check.py:13` (`_NUM`), `:25-41` (`expected_numbers`), `:44-53` (`fact_check`; the Unicode minus is `:45`; the labelled-line loop at `:48-52` is the Stage 5.3 version), `:56-62` (`route_after_fact_check`); `code/app/schemas.py:81-84` (`FactCheckResult`); `code/app/config.py:16` (`MAX_WRITER_ATTEMPTS`). In this stage write the whole-brief check from pseudocode step 2; Stage 5.3 replaces it.
4. **Concepts to look up:** `re.compile`, `re.findall`, `str.replace` with the Unicode minus `"−"`, format spec `:+.1f` and `:.2f`, `set` membership, `Literal["retry", "ok"]`.
5. **Concept questions before coding:**
   - Q: Why must the sign be part of the expected string?
     <details><summary>Answer key (tutor only)</summary>A brief that says "7.5" for a signed NPS is wrong. The check must fail it (`code/tests/test_fact_check.py:21-25`).</details>
   - Q: Why is the check set membership and not a substring search?
     <details><summary>Answer key (tutor only)</summary>A substring "7.5" matches inside "17.5", which would pass a wrong number. The regex tokenizes the numbers first, then the check tests whole tokens.</details>
6. **Pseudocode:**
   1. `expected_numbers(state)`: overall NPS as `+.1f` when present; latest scored month as `+.1f`; total at risk as `.2f` with no sign; top fix NPS points as `+.1f`. Use labels exactly: "overall NPS", "latest month NPS", "total at risk (lakh)", "top fix NPS points".
   2. `fact_check(brief, expected)`: replace the Unicode minus with "-"; find all numbers with the regex; for each expected (label, value) whose value is not in the found set, add `"label: expected value"`; return `FactCheckResult(passed=no failures, failures, checked=len(expected))`.
   3. `route_after_fact_check(state)`: if passed, return "ok"; if `writer_attempts` is below `MAX_WRITER_ATTEMPTS`, return "retry"; else return "ok" (the brief ships with the banner in Stage 5.2).
7. **Learner writes:** `FactCheckResult` in `schemas.py`; `_NUM`, `expected_numbers`, `fact_check`, `route_after_fact_check` in `fact_check.py`.
8. **Review checklist (tutor):**
   - Overall and top-fix values use `+.1f`, so the sign always shows.
   - Total at risk uses `.2f`, so the reader sees "29.25".
   - The Unicode minus is replaced before the regex runs.
   - `checked` equals the number of expected entries.
   - The route reads `config.MAX_WRITER_ATTEMPTS`, not a literal 2.
   - The failure string is `label: expected value` exactly (the test compares the string).
9. **Common mistakes:**
   - Missing the Unicode minus, so a brief with "−30.8" fails when it should pass. Spot it at the replace line (`code/tests/test_fact_check.py:35-37`).
   - Formatting the total with a sign, so the check looks for "+29.25". Spot it in `expected_numbers`.
   - Hard-coding 2 in the route. Spot it in the `if`.
10. **Verify:** `python -m pytest -q tests/test_fact_check.py`, with the seven tests that do not use the labelled-line rule copied from the reference (`code/tests/test_fact_check.py:14-37` and `:56-72`). Pass: all seven pass, including the wrong-sign failure message, the Unicode minus acceptance and the retry route. The file imports only P5 modules and `tests/fakes.py`, so it runs now.
11. **Known reference issues:** the regex does not accept "+7.50" or "29.250". The writer prompt must ask for the exact figure, and the learner should say so in the brief rules. The what-if NPS in the churn facts is not in `expected_numbers`, so the writer can print it unchecked (Stage 2.2). The reference's `fact_check` is the Stage 5.3 version.
12. **Recall questions after the stage:**
    <details><summary>Answer key (tutor only)</summary>
    1. Why does the check run on text the writer produced, not on the analysts' output? Points: the writer copies the figures; that copy is the risk (ADR-001).
    2. What does a pass prove? Points: each expected string appears as a whole number token in the brief (Stage 5.3 makes the line the label's line); it does not prove the sentence is correct.
    3. Why does the route ship at the limit? Points: the brief still goes out with a visible warning; the banner is in Stage 5.2.
    </details>
13. **Done when:** `python -m pytest -q tests/test_fact_check.py` passes the seven tests of this stage.

### Stage 5.2: Check node, retry edge, banner and assumptions line

1. **Goal:** `check_facts` runs the check after each writer draft. A failing draft goes back to the writer once with the failures in the prompt. After two failures the brief goes out with a banner. Every final reply starts with the assumptions line.
2. **Files the learner creates or edits:** `app/nodes/team.py` (add `_assumptions_note` and `fact_check_node`; check `report_writer` passes failures), `app/graph.py` (add the `check_facts` node and the conditional edge).
3. **Reference:** `code/app/nodes/team.py:52-59` (`_assumptions_note`), `:92-100` (`report_writer`, attempts and failures), `:102-111` (`fact_check_node`); `code/app/graph.py:46` (node), `:56-57` (conditional edge and path map); `code/app/prompts.py:41-42` (failures block); `code/tests/test_graph_flow.py:78-95` and `:135-138`.
4. **Concepts to look up:** `StateGraph.add_conditional_edges(source, router, {"retry": ..., "ok": ...})`, `dict.get`, `"; ".join`, f-strings with `:.0%`.
5. **Concept questions before coding:**
   - Q: Why must `reply` stay unset on a retry?
     <details><summary>Answer key (tutor only)</summary>The chat stream shows the reply. Setting it on a failed draft would show a bad draft to the user before the retry (`code/app/nodes/team.py:107` comment).</details>
   - Q: Why is a banner not a fix?
     <details><summary>Answer key (tutor only)</summary>DESIGN section 13 Q2: the banner tells the reader the brief has a wrong figure; it does not correct the figure. Be blunt about that in review.</details>
6. **Pseudocode:**
   1. `_assumptions_note(settings)`: "Assumptions: churn scenario <scenario> (promoter x%, passive y%, detractor z%)." with whole percentages; append "Warning: <warning>." when the settings have a warning.
   2. `fact_check_node(state)`: result = `fact_check(brief, expected_numbers(state))`; update holds `fact_check`; if passed, `reply` = note, blank line, brief; elif the route says "ok" (limit reached), `reply` = banner "Fact check failed: " plus the failures joined with "; ", then note, then brief; return the update (on retry, no `reply` key).
   3. `graph.py`: add the `check_facts` node; edge from `report_writer` to `check_facts`; conditional edge from `check_facts` with `{"retry": "report_writer", "ok": END}` for now (P6 replaces "ok" with `callback_approval`).
   4. `report_writer` already increments attempts; confirm it reads failures from `fact_check`.
7. **Learner writes:** `_assumptions_note` and `fact_check_node` in `team.py`; the `check_facts` node and the conditional edge in `graph.py`.
8. **Review checklist (tutor):**
   - On the retry branch the update has no `reply` key.
   - The banner starts "⚠️ Fact check failed: " and joins failures with "; ".
   - The assumptions line appears on both the passed path and the banner path.
   - Rates print as whole percentages (3%, 10%, 25%).
   - The path map has exactly the keys "retry" and "ok".
   - `writer_attempts` stops at 2 on the fixture.
9. **Common mistakes:**
   - Setting `reply` on the retry branch, which shows a draft twice. Spot it in the update dict.
   - Not passing `failures` into the writer prompt, so the retry repeats the error. Spot it in `writer_user`'s failures block (`code/app/prompts.py:41-42`).
   - A route name that does not match a path-map key, which fails at build time. Spot it in the mapping.
10. **Verify:** write `tests/test_p5.py` (learner's own). Build the graph with `standard_rules(first=BAD_BRIEF, retry=GOOD_BRIEF)` from `tests/fakes.py`, invoke to END (not the approval card, which P6 adds), and assert `writer_attempts == 2`, `fact_check.passed` is True and the reply does not start with the warning. Then with `retry=BAD_BRIEF` assert `passed` is False and the reply starts "⚠️ Fact check failed: overall NPS: expected +7.5". Run `python -m pytest -q tests/test_p5.py`.
11. **Known reference issues:** the reference routes "ok" to `callback_approval` (`code/app/graph.py:53`). The reference tests `test_graph_flow.py:78-95` call `start_to_approval` and cannot pass until Phase 6.
12. **Recall questions after the stage:**
    <details><summary>Answer key (tutor only)</summary>
    1. What does one retry cost in latency and tokens? Points: a second writer call, about 3,000 input and 900 output tokens (DESIGN section 11); the writer is the slowest sequential step.
    2. Why is the failure list in the retry prompt? Points: the writer can only correct what it is told is wrong.
    3. Why show the assumptions line on every brief? Points: D8; the reader sees the rates and any settings warning.
    </details>
13. **Done when:** `python -m pytest -q tests/test_p5.py` passes both cases.

### Stage 5.3: Label-aware fact check (fix pass, 27 Nov)

1. **Goal:** a figure counts only on the line that carries its label. A right figure on another line no longer rescues a wrong labelled figure. This is the site's stretch "label-aware fact check" (one of the two picks) and the audit's P3 bug.
2. **Files the learner creates or edits:** `app/fact_check.py` (`LABEL_ANCHORS`, the loop in `fact_check`), `tests/test_fact_check.py` (two new tests).
3. **Reference:** `code/app/fact_check.py:15-22` (`LABEL_ANCHORS`), `:44-53` (`fact_check`; the labelled-line loop is `:48-52`); `code/tests/test_fact_check.py:40-53` (the two new tests). Before the fix, the check was a set test over every number in the brief: `value not in found`, so a right figure on any line passed.
4. **Concepts to look up:** `str.splitlines`, list comprehension with a condition, `dict.get(key, default)`, `str.lower`, a substring test on a line combined with a token test (`in _NUM.findall(line)`).
5. **Concept questions before coding:**
   - Q: Why is a set of numbers from the whole brief not enough?
     <details><summary>Answer key (tutor only)</summary>A set forgets where a number appeared. A wrong overall figure passes when the right figure appears on any other line. That is the audit's P3 bug. The fix keeps the line, so a figure is checked where the reader finds its label.</details>
   - Q: What is the weakness of an anchor word such as "fix" or "at risk"?
     <details><summary>Answer key (tutor only)</summary>An anchor is a heuristic. Any line with the word counts, so a wrong figure on one anchored line passes if another anchored line holds the right figure. Keep anchors specific, and name this limit in review.</details>
6. **Pseudocode:**
   1. `LABEL_ANCHORS`: a dict from each label to a lower-case word the labelled line must contain. The four labels are "overall nps", "latest month nps", "at risk" and "fix".
   2. In `fact_check`, replace the Unicode minus, then split the brief into lines.
   3. For each (label, value): anchor = `LABEL_ANCHORS.get(label, label.lower())`; collect the lines whose lower-case text contains the anchor.
   4. The label passes if any collected line has the value among its `_NUM` tokens. Otherwise add `"label: expected value"` to failures.
   5. Return `FactCheckResult` as before.
7. **Learner writes:** the `LABEL_ANCHORS` dict and the replacement loop in `fact_check.py`; the two tests in `tests/test_fact_check.py`.
8. **Review checklist (tutor):**
   - The anchor is compared on lower-case text (`line.lower()`), and the dict keys are the exact labels from `expected_numbers`.
   - The value is tested with `in _NUM.findall(line)`, a token test, not a substring test.
   - A label with no anchor falls back to `label.lower()` and does not crash.
   - The failure string is still `label: expected value`.
   - The loop never returns early, so every failure is listed.
   - `expected_numbers` is unchanged.
9. **Common mistakes:**
   - Searching the whole brief again (`value in text`). Spot it in the loop: `labelled` must be a list of lines.
   - Testing `value in line` as a substring, so "7.5" passes on "17.5". Spot it in the `any(...)` line.
   - Forgetting the Unicode minus replacement before splitting lines. Spot it in the first line of `fact_check`.
10. **Verify:** `python -m pytest -q tests/test_fact_check.py`. Pass: all nine tests pass, including `test_same_figure_on_another_line_does_not_rescue_a_wrong_overall_nps` (failures list only the overall line) and `test_a_missing_labelled_line_fails_even_if_the_number_is_in_the_brief`. To see the bug, change the loop back to a whole-brief set test and run it again: the first new test should fail.
11. **Known reference issues:** the anchor words are a heuristic (see the second concept question). The two stretch picks are this stage and the guardrail in Stage 5.2. DESIGN section 9, row "Right figure on the wrong line", names the tests.
12. **Recall questions after the stage:**
    <details><summary>Answer key (tutor only)</summary>
    1. Why keep the line when you check a figure? Points: the label says what the figure means; a figure on the wrong line is a wrong claim even when the number exists in the brief.
    2. What does a label-aware check still miss? Points: a sentence can be wrong with the right number; a label with no anchor falls back to its own text, so it can match on another line.
    3. Why is this a stretch pick and not a rule for every label? Points: the anchors are chosen by hand; each new figure needs an anchor, which is a review item.
    </details>
13. **Done when:** `python -m pytest -q tests/test_fact_check.py` passes all nine tests, and the learner has seen the first new test fail on the old whole-brief loop.

**Phase 5 end**
- **Evidence Ledger prompt:** ask for *Ran & Passed* (`test_alert.py`, `test_fact_check.py`, `test_p5.py`), *Read statically* (the retry route and the banner), and *Untested* (live writer behaviour, which needs a real model).
<details><summary>Senior interview questions (tutor only; ask four)</summary>

1. If the LLM writes "+7.5" but the code computed "7.5", what catches it and what happens next? Hint: DESIGN section 13 Q2. The check compares expected strings with the sign; one retry with the failures listed; then a banner. A banner is a warning, not a fix.
2. Why does the fact check build its expected strings from state, not from the brief? Hint: the check then cannot be edited by the writer; the expected values come from code.
3. The fact check passes, but a sentence is still false. What does the design miss? Hint: the check only tests listed numbers; the what-if NPS and words are not covered (Stage 2.2 note).
4. Why cap retries at two? Hint: latency and cost are bounded (DESIGN section 11); a loop without a cap can run forever on a model that never fixes the figure.
</details>

---

## Phase 6: Human gate and save (extra for the run and callback tables)

Delivers: `callback_approval` (interrupt bound to `payload_hash`), `save_run`, and `store.py` (`NpsRun`, `NpsCallback`, `persist_run`, `list_runs`). Done when: approve writes 10 `nps_callbacks` rows equal to the card ids and one `nps_runs` row. Reject or a changed hash writes zero rows (`tests/test_graph_flow.py`).

### Stage 6.1: Store models, persist and list

1. **Goal:** the two tables exist. `persist_run` writes the run and its callbacks in one transaction. `list_runs` returns only one user's runs.
2. **Files the learner creates or edits:** `app/store.py`.
3. **Reference:** `code/app/store.py:1-17` (imports, `Base`, `_now`), `:19-31` (`NpsRun`), `:34-45` (`NpsCallback`), `:48-58` (engine, schema, session factory), `:61-69` (`persist_run`), `:72-77` (`list_runs`).
4. **Concepts to look up:** SQLAlchemy 2.0 `DeclarativeBase`, `Mapped[...]`, `mapped_column`, `JSON`, `ForeignKey`, `sessionmaker(engine, expire_on_commit=False)`, `session.begin()`, `session.scalars(select(...).where(...))`, `connect_args={"check_same_thread": False}`.
5. **Concept questions before coding:**
   - Q: Why one transaction for the run and its callbacks?
     <details><summary>Answer key (tutor only)</summary>All or nothing: a crash cannot leave a run with half its callback rows.</details>
   - Q: Why filter `list_runs` by `user_id` inside the query?
     <details><summary>Answer key (tutor only)</summary>Isolation is a data rule, not a UI rule (DESIGN section 7). A filter in the query cannot be bypassed by a caller.</details>
6. **Pseudocode:**
   1. `Base(DeclarativeBase)`.
   2. `NpsRun`: `run_id` string primary key; `user_id` indexed; `thread_id`; `settings` and `metrics` as JSON; `alert_level`; `brief` as Text; `fact_check_passed`; `approval_hash`; `created_at` defaulting to `_now`.
   3. `NpsCallback`: integer id; `run_id` foreign key indexed; `response_id`, `product`, `annual_revenue_inr`, `reason`, `status` defaulting to "queued", `approved_by` indexed, `created_at`.
   4. `make_engine(url)`: `check_same_thread` only for SQLite URLs.
   5. `persist_run(session_factory, user_id, thread_id, run, callbacks)`: make a uuid4 string; inside one `session.begin()`, add the run and each callback with `approved_by=user_id`; return the run id.
   6. `list_runs(session_factory, user_id)`: select runs where `user_id` matches; return small dicts with run id, alert level and the fact-check flag.
7. **Learner writes:** the module in `store.py` with the models, engine helpers, `persist_run` and `list_runs`.
8. **Review checklist (tutor):**
   - One `session.begin()` block covers the run and all callbacks.
   - The run id is a uuid4 string.
   - `list_runs` filters with `where(NpsRun.user_id == user_id)`.
   - Each callback row gets `approved_by=user_id`.
   - `check_same_thread` appears only for SQLite.
   - Callback rows store no comment text (DESIGN section 7).
9. **Common mistakes:**
   - Committing the run before the callbacks, so a crash leaves a partial save. Spot it: there must be one `begin` block.
   - Missing `approved_by`, which breaks the approver audit. Spot it in the callback constructor.
   - Hard-coding a SQLite URL. Spot it in `make_engine`.
10. **Verify:** write a short script in the scratchpad folder (not the repo). It creates the schema in a temporary SQLite file, calls `persist_run` for user-a with one callback, then `list_runs` for user-a (expect 1 row) and user-b (expect 0). Run it from the learner folder.
11. **Known reference issues:** `NpsRun.user_id` is `String(64)` (`code/app/store.py:23`), but the header value is unbounded (`code/app/api.py:22-26`). The thread key `user:thread` can reach 129 characters (`code/app/api.py:31`), and `thread_id` is `String(128)` (`code/app/store.py:24`). SQLite does not enforce lengths, so the tests pass; Postgres would reject long values. Limit the header length in the API or widen the columns.
12. **Recall questions after the stage:**
    <details><summary>Answer key (tutor only)</summary>
    1. What does a rollback do to the run row if a callback insert fails? Points: the whole block rolls back; no run row is left.
    2. Why is `approved_by` stored as well as `user_id` on the run? Points: the audit names who approved the callbacks; the run may be re-read by other tools.
    3. What does `expire_on_commit=False` change? Points: attributes stay readable after commit, so the caller can read the saved values.
    </details>
13. **Done when:** the scratchpad check prints 1 for user-a and 0 for user-b.

### Stage 6.2: Approval gate, payload hash and save

1. **Goal:** the graph pauses on the approval card with a payload hash. Approve saves exactly the card's rows. Reject and a stale hash save nothing.
2. **Files the learner creates or edits:** `app/nodes/team.py` (add `payload_hash`, `_user_id`, `_approval_card`, `callback_approval`, `save_run`), `app/graph.py` (edges from `check_facts` ok to `callback_approval` to `save_run` to END).
3. **Reference:** `code/app/nodes/team.py:1-22` (imports), `:28-30` (`payload_hash`), `:33-38` (`_user_id`), `:40-50` (`_approval_card`), `:113-123` (`callback_approval`), `:125-147` (`save_run`); `code/app/graph.py:58-59` (the approval and save edges); `code/docs/adr/ADR-003-approval-binds-to-payload-hash.md`; `code/tests/test_graph_flow.py:34-75`.
4. **Concepts to look up:** `hashlib.sha256`, `json.dumps(sorted(ids))`, `hmac.compare_digest`, `langgraph.types.interrupt`, `langchain_core.runnables.RunnableConfig` (a node that takes `config` gets it injected), `config["configurable"]["user_id"]`.
5. **Concept questions before coding:**
   - Q: Why is the id list sorted before hashing?
     <details><summary>Answer key (tutor only)</summary>So the hash depends on the set of ids, not their order (ADR-003 consequences).</details>
   - Q: Why recompute the list on resume instead of trusting the card?
     <details><summary>Answer key (tutor only)</summary>ADR-003: trusting the resume body lets a client queue customers no human saw. Storing the list in the checkpoint drifts from the file. Recomputing and comparing the hash makes a change visible as "stale".</details>
6. **Pseudocode:**
   1. `payload_hash(ids)`: JSON-dump the sorted list; SHA-256 hex digest.
   2. `_user_id(config)`: read `configurable.user_id`; raise `RuntimeError` if missing.
   3. `_approval_card(cards, digest)`: kind "approval"; title; one detail line per row with id, product, rupees, reason and the 60-character snippet; a total line; `payload` with `response_ids` and `payload_hash`.
   4. `callback_approval(state)`: `get_callback_list()` through `require_ok`; digest of the ids; `answer = interrupt(card)`; if the answer is not a dict, use `{}`; if decision is not "approve", return rejected with empty callbacks; if `hmac.compare_digest` of the resume hash and the digest is False, return stale; else return approved with the callback rows.
   5. `save_run(state, config)`: if not approved, return a reply noting that nothing was sent or saved (rejected and stale have different notes); else take user and thread from config; build the run dict (settings, metrics, alert level, brief, fact-check flag, approval hash) and the callback rows with status "queued"; call `persist_run`; return a reply with the count and the run id.
   6. `graph.py`: "ok" from `check_facts` now goes to `callback_approval`; `callback_approval` to `save_run`; `save_run` to END.
7. **Learner writes:** the five functions in `team.py`; the edge changes in `graph.py`.
8. **Review checklist (tutor):**
   - Nothing above `interrupt` writes to the database.
   - The hash check uses `hmac.compare_digest`, not `==`.
   - A decision other than "approve" gives rejected; a hash mismatch gives stale; neither writes.
   - `save_run` reads the user from `config`, not from state.
   - Saved callbacks come from `state["callbacks"]` (the list recomputed on resume), not the resume body.
   - The reject reply contains "nothing was sent or saved"; the stale reply contains "changed after review".
9. **Common mistakes:**
   - Comparing hashes with `==`. Spot it in the approval check.
   - Persisting before the interrupt. Spot it in `callback_approval` (the write belongs in `save_run`).
   - Reading the callback list from the resume body. Spot it in `save_run`'s callback comprehension.
10. **Verify:** `python -m pytest -q tests/test_graph_flow.py`. Expected: all tests in the file pass (10 tests, reference `code/tests/test_graph_flow.py`). This is the Phase 6 done-when check. Then `python -m pytest -q tests/test_provider_failure.py` (reference, 27 Nov): a `TimeoutError` from the analyst model reaches the caller and `nps_runs` stays at 0 rows. Note that these are the expected results; the reference has not been run.
11. **Known reference issues:** a double click on approve is not idempotent. The second resume has no open interrupt and fails (DESIGN section 9; open question 5). The approval card does not show a survey version or checksum (ADR-003 gap). The saved brief can quote up to 120 characters of comment text (DESIGN open question 9).
12. **Recall questions after the stage:**
    <details><summary>Answer key (tutor only)</summary>
    1. Why is the saved list not the card list copied at interrupt time? Points: the resume recomputes it; a change in data gives stale and nothing is saved.
    2. What exactly does a stale result protect against? Points: a changed file or a tampered payload; the human approved a different list.
    3. Why does a rejected run still show the brief? Points: the reader sees the analysis; nothing is queued (F5, DESIGN section 9 "Reject").
    </details>
13. **Done when:** `python -m pytest -q tests/test_graph_flow.py` passes all tests in the file.

**Phase 6 end**
- **Evidence Ledger prompt:** ask for *Ran & Passed* (`test_graph_flow.py`, the store check), *Read statically* (hash binding and config user), and *Untested* (double click, a survey-version check).
<details><summary>Senior interview questions (tutor only; ask four)</summary>

1. A user approves a callback list, then the survey file is replaced. What is saved? Hint: DESIGN section 13 Q3. The hash is recomputed on resume; a mismatch gives stale and nothing is written. The gap: the card does not show a file version.
2. What happens on a double click on approve? Hint: the first resume ends the thread; the second has no open interrupt and fails. Fix: a run-id idempotency key (open question 5).
3. Why compare hashes with `hmac.compare_digest`? Hint: a constant-time compare avoids a timing side channel; the same rule as Trip Buddy's booking check.
4. Why are the callback rows written from the recomputed list and not the resume body? Hint: ADR-003 alternative 1; a client could queue customers the human never saw.
</details>

---

## Phase 7: Failure-mode suite and API gate (extra)

Delivers: `api.py` (`X-User-Id` dependency, thread key namespaced by user, 502 on bad model output) and `main.py`. Done when: 401 without the header; a full chat, resume and approve round trip saves; `list_runs` for another user is empty; and `python -m pytest` passes offline (`tests/test_api.py`).

### Stage 7.1: HTTP routes and the identity gate

1. **Goal:** `/nps/chat` returns an interrupted card or a done reply. `/nps/resume` answers a card. A missing `X-User-Id` gives 401. Unusable model output gives 502.
2. **Files the learner creates or edits:** `app/api.py`.
3. **Reference:** `code/app/api.py:12-19` (`ChatIn`, `ResumeIn`), `:22-26` (`get_current_user`), `:29-31` (`_config`), `:34-39` (`_present`), `:42-47` (`_run`; the 502 mapping is `:45-46`), `:50-52` (`chat`), `:55-57` (`resume`).
4. **Concepts to look up:** `APIRouter(prefix=...)`, `Depends`, `Header(default=None)`, `HTTPException(status_code=...)`, `Request.app.state`, `Command(resume=...)`, `result["__interrupt__"]`, `pending[0].value`.
5. **Concept questions before coding:**
   - Q: Why is the user id part of the thread key?
     <details><summary>Answer key (tutor only)</summary>C5: a second user cannot resume another user's run by guessing a thread id, because the stored key is `user:thread`.</details>
   - Q: Is `X-User-Id` authentication?
     <details><summary>Answer key (tutor only)</summary>No. DESIGN section 8 calls it a v1 shortcut; anyone can send any value. The replacement is a verified token (Entra ID), open question 3.</details>
6. **Pseudocode:**
   1. Define `ChatIn` (message 1 to 500 characters, thread id 1 to 64) and `ResumeIn` (thread id, `value` dict).
   2. `get_current_user(x_user_id)`: strip the header; if empty, raise `HTTPException(401)`.
   3. `_config(user_id, thread_id)`: `thread_id` = `user:thread`; `configurable` holds the thread id and the user id.
   4. `_present(result)`: if `__interrupt__` is present, return status "interrupted" and the first card's value; else status "done" with the reply, alert and fact check.
   5. `_run(request, payload, config)`: `request.app.state.graph.invoke(payload, config)`; on `ValueError`, raise 502 with a detail that does not repeat the raw reply; return `_present`.
   6. `chat` invokes with `{"message": ...}`; `resume` invokes with `Command(resume=body.value)`; both use `Depends(get_current_user)` and `_config`.
7. **Learner writes:** `app/api.py` with the models, the dependency, the helpers and the two routes on an `APIRouter` with prefix `/nps`.
8. **Review checklist (tutor):**
   - Both routes depend on `get_current_user`.
   - Both routes build config with `_config`, so the thread key is namespaced.
   - `user_id` comes from the header dependency, never from the body.
   - The 502 detail does not echo the model's text.
   - `_present` returns the card from `pending[0].value`.
   - `ResumeIn.value` is a dict, so a list body is rejected by Pydantic with 422.
9. **Common mistakes:**
   - Reading the user from the request body. Spot it in the models: there is no user field.
   - Passing a plain dict instead of `Command(resume=...)` on resume. Spot it in `resume`.
   - Using `request.app.state.graph` before `main.py` sets it, which raises AttributeError. Spot it in `_run`; fix in Stage 7.2.
10. **Verify:** no test runs until the app factory exists. Check by hand that the file imports (`python -c "import app.api"` from the learner folder, which should print nothing and not fail). The 401 and 502 checks run after Stage 7.2.
11. **Known reference issues:** `X-User-Id` is trusted as given (DESIGN section 8; open question 3). `_run` maps only `ValueError` to 502. A `RuntimeError` from `require_ok` becomes a 500, which is acceptable only because tools are checked before the model step.
12. **Recall questions after the stage:**
    <details><summary>Answer key (tutor only)</summary>
    1. What does a 502 promise to the caller? Points: the model output was unusable and nothing was saved.
    2. Why does `_present` check `__interrupt__` first? Points: an interrupted run has no reply yet; the card is the answer.
    3. What would you change first before deployment? Points: a verified identity claim in `get_current_user` (DESIGN section 8).
    </details>
13. **Done when:** `python -c "import app.api"` runs cleanly, and the 401 and 502 checks in Stage 7.2 pass.

### Stage 7.2: Factory, production models and the full offline suite

1. **Goal:** `create_app()` builds the production models with fail-fast config, or uses injected test doubles. `python -m pytest` passes offline.
2. **Files the learner creates or edits:** `app/main.py`, `tests/__init__.py`, `tests/conftest.py`, `tests/fakes.py` (complete), `tests/test_api.py`, `pytest.ini`, `requirements.txt`, `tests/fixtures/nps_survey_fictional.csv` (copied).
3. **Reference:** `code/app/main.py:1-11` (imports), `:13-19` (model branch and DB), `:21-23` (app, graph, router), `:25-27` (health), `:29`; `code/pytest.ini:1-3`; `code/tests/conftest.py:16-36` (env fixture, `sqlite_url` and `sessions`); `code/tests/fakes.py:1-55`; `code/tests/test_api.py:10-59`.
4. **Concepts to look up:** `fastapi.testclient.TestClient`, `monkeypatch.setenv` and `delenv`, `tmp_path`, `pytest.ini` `pythonpath`, `make_engine`, `create_schema`.
5. **Concept questions before coding:**
   - Q: Why does `create_app` accept a fake model?
     <details><summary>Answer key (tutor only)</summary>Tests run the same factory and graph as production; only the model and DB URL differ (DESIGN section 3).</details>
   - Q: What fails first in production if `DATABASE_URL` is unset?
     <details><summary>Answer key (tutor only)</summary>`config.database_url()` raises `ValueError` (`code/app/config.py:53-58`) before the app starts.</details>
6. **Pseudocode:**
   1. `create_app(model=None, writer_model=None, database_url=None)`: if no model is given, call `get_llm(max_tokens=500)` for the analysts and `get_llm(max_tokens=1500)` for the writer when no writer is given.
   2. `engine = make_engine(database_url or config.database_url())`; `create_schema(engine)`.
   3. `app = FastAPI(...)`; `app.state.graph = build_graph(model, make_session_factory(engine), writer_model=writer_model)`; include the router.
   4. Add the `/health` route.
   5. `conftest.py`: an autouse fixture sets `NPS_SURVEY_PATH` to the fixture and clears `survey._read` before and after each test; a `sqlite_url` fixture uses `tmp_path`.
   6. `pytest.ini`: `pythonpath = .` and `testpaths = tests`.
7. **Learner writes:** `create_app` in `main.py`; `tests/__init__.py` (empty); `conftest.py`; `fakes.py` with `RoutedFakeChat`, the four analyst and planner JSON strings, `GOOD_BRIEF`, `BAD_BRIEF` and `standard_rules`; `tests/test_api.py` with the four API tests; `pytest.ini`.
8. **Review checklist (tutor):**
   - `create_app()` with no arguments calls `get_llm` and fails fast without env.
   - Analysts use `max_tokens=500`; the writer uses 1500 (C6).
   - `create_schema` runs before the graph is built.
   - `conftest.py` clears the survey cache between tests.
   - `pytest.ini` sets `pythonpath = .` so `app` and `tests.fakes` import.
   - Tests need no network and no real key.
9. **Common mistakes:**
   - Building `FastAPI` at import time with env reads, so `import app.main` fails. Spot it at module level.
   - Forgetting the cache clear, so a test sees another test's CSV. Spot it in the conftest.
   - Missing `tests/__init__.py`, so `from tests.fakes import ...` fails. Spot it in the import error.
10. **Verify:** from the learner folder run `python -m pytest -q`. Pass: all tests pass. Then turn the network off (for example switch Wi-Fi off) and run it again. Pass again. PHASES P7 requires the offline run.
11. **Known reference issues:** the reference suite has never been run, so the first run may expose import-path or API-shape problems (`code/README.md` "Verify on first install"). Fix them in the learner's version and note them in the reference README "Review pass" section only when the learner asks.
12. **Recall questions after the stage:**
    <details><summary>Answer key (tutor only)</summary>
    1. Why does the offline suite need no network? Points: the fake model and SQLite stand in for the LLM and the database; the survey is a fixture.
    2. What does `pythonpath = .` change? Points: imports resolve from the project root.
    3. Which test proves isolation between users? Points: `test_round_trip_saves_only_after_approve_and_lists_per_user` checks user-b sees no runs.
    </details>
13. **Done when:** `python -m pytest -q` passes with the network off.

**Phase 7 end**
- **Evidence Ledger prompt:** ask for *Ran & Passed* (`test_api.py` and the full `python -m pytest`), *Read statically* (the header trust and the 502 mapping), and *Untested* (a real provider timeout, which is open question 2).
<details><summary>Senior interview questions (tutor only; ask four)</summary>

1. Why is `X-User-Id` not authentication, and what replaces it? Hint: DESIGN section 8; a verified token claim in `get_current_user`.
2. Why does the per-user thread key stop one cross-user resume but not a cross-user read of runs? Hint: the thread key guards resume; `list_runs` guards reads; both are needed.
3. What does a 502 promise, and what does it not promise? Hint: nothing is saved; the provider may still have been charged; there is no retry (open question 2).
4. Why does the failure-mode suite test the bad-output path at the API and in the graph? Hint: the graph test shows the rule; the API test shows the status code a client sees.
</details>

---

## Phase 8: Scripts and terminal run (extra, new 27 Nov)

Delivers: `nps_by_hand.py` (site M0), `try_tools.py` (site M1), `app/trace.py` (CALL and OUTPUT lines from a LangChain callback), and `app/cli.py` (the terminal run with `--question`, `--survey`, `--trace`, `--verbose`, `--log-dir`, `--user`; answers both cards on stdin). Site M3 asks for the trace. Done when: `tests/test_scripts.py` and `tests/test_cli.py` pass offline, and the trace shows the three analyst CALL lines before the planner CALL. **Reference note:** these files are built last here because they import the tools and the graph; the site builds M0 first.

### Stage 8.1: Milestone scripts M0 and M1

1. **Goal:** `nps_by_hand.py` prints the overall NPS and each month with plain pandas and no app code. `try_tools.py` calls every tool and prints each result, marking any error dict as `[ERROR]`.
2. **Files the learner creates or edits:** `nps_by_hand.py` and `try_tools.py` at the learner's project root, next to `app/`; `tests/test_scripts.py` (the reference tests, copied or rewritten).
3. **Reference:** `code/nps_by_hand.py:14-17` (`nps`), `:20-27` (`main`); `code/try_tools.py:15-17` (`show`), `:20-28` (`main`); `code/tests/test_scripts.py:10-23` (two tests).
4. **Concepts to look up:** `pandas.read_csv`, boolean masks with `.mean()`, `groupby`, `round`, `os.getenv` with a default, `SystemExit` with a message, pytest `capsys`.
5. **Concept questions before coding:**
   - Q: Why must `nps_by_hand.py` not import from `app`?
     <details><summary>Answer key (tutor only)</summary>M0 is the check that the numbers are right without the app. If it shares code with the app, a bug in that shared code gives the same wrong number twice, and the check proves nothing.</details>
   - Q: Why does `nps` take shares, not counts?
     <details><summary>Answer key (tutor only)</summary>A share works for any group size. Promoter share minus detractor share, times 100, is the NPS on the -100 to +100 scale. Counts would need the group size as a second input.</details>
6. **Pseudocode:**
   1. `nps(scores)`: promoter share = share of scores 9 or more; detractor share = share of scores 6 or less; return the promoter share minus the detractor share, times 100, rounded to 1 decimal place (round after the multiply; see recall question 3).
   2. `main(argv)`: take the path from the first argument, or from `NPS_SURVEY_PATH`; if neither is set, exit with a message.
   3. Read the CSV with pandas; print the overall line with the sign format and the answer count.
   4. For each month group, print the month, its NPS and its count.
   5. `try_tools.py`: a helper `show(name, result)` prints `[ok]` or `[ERROR]` with the name and the result; `main()` calls each tool with the arguments written in the file and shows the result.
7. **Learner writes:** `nps_by_hand.py` with `nps` and `main`; `try_tools.py` with `show` and `main`; `tests/test_scripts.py` with the two tests.
8. **Review checklist (tutor):**
   - `nps_by_hand.py` imports only pandas and the standard library.
   - Scores 9 and 10 count as promoters; 0 to 6 count as detractors; 7 and 8 count for nothing.
   - The printed NPS carries a sign (`+.1f`).
   - Months print in the order `groupby` gives them.
   - `try_tools.py` prints `[ERROR]` for any result that has an `error` key.
   - `try_tools.py` calls `find_score_comment_mismatches` and `rank_fixes` at the end, after the revenue and callback calls.
9. **Common mistakes:**
   - `> 9` instead of `>= 9`, which drops every customer who scored 9. Spot it in the promoter line.
   - Dividing by the total of all answers inside the monthly loop. Spot it: the share must come from `group`, not the whole frame.
   - Reading `os.getenv(...)` with no default, so an unset variable crashes with a `TypeError`. Spot it where the path is read.
10. **Verify:** from the learner folder, run `NPS_SURVEY_PATH=tests/fixtures/nps_survey_fictional.csv python nps_by_hand.py`. Pass: it prints `Overall NPS +7.5 on 40 answers` and `2026-07 NPS +40.0 on 15 answers`. Then `python try_tools.py` prints no `[ERROR]` line. Then `python -m pytest -q tests/test_scripts.py`. Pass: both tests pass.
11. **Known reference issues:** the course file should give +18.5 with counts 268, 175 and 157 (DESIGN section 10). Check that with `nps_by_hand.py` before you trust any live number.
12. **Recall questions after the stage:**
    <details><summary>Answer key (tutor only)</summary>
    1. Why does M0 come before the agents? Points: a number a reviewer can reproduce in twenty lines is the baseline the agents must match.
    2. What does `try_tools.py` show that the tests do not? Points: each tool's output in one run on the chosen CSV path; the tests use the fixture only.
    3. Why round after multiplying by 100? Points: rounding a share first moves the last digit of the NPS (Stage 1.2, recall 3).
    </details>
13. **Done when:** the three verify commands pass, and the M0 numbers match the fixture.

### Stage 8.2: Trace and terminal run (site M3)

1. **Goal:** `python -m app.cli --trace` runs the team in a terminal. Each model call prints `CALL <node>` when it starts and `OUTPUT <node>` when it returns. The settings card and the approval card are answered on stdin.
2. **Files the learner creates or edits:** `app/trace.py` (`TraceHandler`), `app/cli.py` (`parse_args`, `answer_card`, `run_cli`, `main`), `tests/test_cli.py` (the reference tests, copied or rewritten).
3. **Reference:** `code/app/trace.py:17-36` (`TraceHandler`; `_node` at `:23-24`, `on_chat_model_start` at `:26-32`, `on_chat_model_end` at `:34-36`); `code/app/cli.py:27-36` (`parse_args`), `:38-55` (`answer_card`), `:58-104` (`run_cli`), `:106-109` (`main`); `code/tests/test_cli.py:14-21` (`run_with`), `:33-41` (trace order test).
4. **Concepts to look up:** `langchain_core.callbacks.BaseCallbackHandler`, `on_chat_model_start`, `on_chat_model_end`, the `metadata` argument, the `langgraph_node` metadata key, `config["callbacks"]`, `argparse.ArgumentParser` with `action="store_true"`, `Command(resume=...)` in a loop, `result["__interrupt__"]`.
5. **Concept questions before coding:**
   - Q: Where does the node name come from inside a callback?
     <details><summary>Answer key (tutor only)</summary>LangGraph puts it in the callback's metadata under `langgraph_node`. The handler reads it there. If it is missing, the line says `?`, which means the installed LangGraph uses another key. Check the version first (code README, "Verify on first install").</details>
   - Q: Why is `input_fn` a parameter of `run_cli`?
     <details><summary>Answer key (tutor only)</summary>The offline test passes scripted answers, so the test never waits on a keyboard. The terminal uses the built-in `input`, and the same function serves both.</details>
6. **Pseudocode:**
   1. `TraceHandler(sink)`: keep the sink and an empty dict from run id to node name.
   2. `on_chat_model_start(...)`: read `langgraph_node` from `metadata` with `?` as the default; store it under `run_id`; call the sink with `CALL <node>`.
   3. `on_chat_model_end(response, run_id)`: pop the node name for `run_id`; call the sink with `OUTPUT <node>`.
   4. `parse_args(argv)`: flags `--question`, `--survey`, `--trace`, `--verbose`, `--log-dir`, `--user`, with the defaults the tests expect.
   5. `answer_card(card, input_fn, out)`: for `kind == "input"`, ask the scenario and the focus and return both; for `kind == "approval"`, print the details and the total, ask `[y/N]`, and return approve with the card's `payload_hash` or reject; any other kind raises `ValueError`.
   6. `run_cli(args, ...)`: set `NPS_SURVEY_PATH` when `--survey` is given; use `get_llm` only when no model is passed; build the engine and schema from `DATABASE_URL`; add the trace handler when `--trace` or `--log-dir` is given; `graph.invoke({"message": ...}, run_config)`; while `__interrupt__` is in the result, answer the card and invoke with `Command(resume=...)`; close the log file in a `finally`; print the reply.
   7. `main(argv)`: call `parse_args` and `run_cli`; return 0.
7. **Learner writes:** `TraceHandler` in `trace.py`; `parse_args`, `answer_card`, `run_cli` and `main` in `cli.py`; `tests/test_cli.py` with the trace-order test and the approve and reject tests.
8. **Review checklist (tutor):**
   - `TraceHandler` pops the run id on output, so the dict does not grow.
   - The resume passes the same `run_config` object as the first call (it carries the thread id and the handlers).
   - The approval answer echoes `payload_hash` from the card; the CLI never computes the hash itself.
   - The default for `[y/N]` is no.
   - `run_cli` closes the log file in a `finally`.
   - `main` does not build a model; `run_cli` does, only when no model is passed in.
9. **Common mistakes:**
   - Passing the handler to the first `invoke` only, so the resume prints no CALL lines. Spot it in the loop: the same `run_config` must go into both calls.
   - Answering the approval card with `decision: approve` and no hash, so the graph returns `stale`. Spot it in `answer_card`.
   - Calling `input()` inside `answer_card` instead of `input_fn`, so the tests block on the keyboard. Spot it in the function body.
10. **Verify:** `python -m pytest -q tests/test_cli.py`. Pass: all tests pass, including the trace test (the three analyst CALL lines come first, and the planner CALL comes after every analyst OUTPUT). Then, with the fixture as `NPS_SURVEY_PATH` and the Azure values in `.env`, run `python -m app.cli --trace --log-dir logs`. Pass: every CALL line names a node, not `?`. The timing of the three parallel CALL lines is a live check.
11. **Known reference issues:** the `langgraph_node` metadata key is the one used by LangGraph 0.2.x. If the trace prints `?`, check the installed version (`code/README.md`, "Verify on first install"). The test checks the fan-in order, not timing; the site's rubric asks for the live trace file in the submission.
12. **Recall questions after the stage:**
    <details><summary>Answer key (tutor only)</summary>
    1. Why does the trace use a callback and not prints inside each node? Points: a callback sees every model call, including the ones inside nodes, and the node code and prompts stay clean.
    2. Why do the three analyst CALL lines come before the planner CALL? Points: fan-in; the planner starts only after all three analysts return.
    3. Why is the trace file part of the submission? Points: it is evidence of the parallel phase from a real run (the site's 10-point rubric item).
    </details>
13. **Done when:** `python -m pytest -q tests/test_cli.py` passes, and a live `--trace` run prints node names on every CALL line (the live run is the learner's).

**Phase 8 end**
- **Evidence Ledger prompt:** ask for *Ran & Passed* (`test_scripts.py`, `test_cli.py`), *Read statically* (the trace handler and the resume loop), and *Untested* (the live trace, which needs real values).
<details><summary>Senior interview questions (tutor only; ask four)</summary>

1. Why keep an M0 script with no app imports in the repo? Hint: a baseline a reviewer can reproduce; it cannot share a bug with the app.
2. A reviewer asks whether the three analysts really run in parallel. What do you show? Hint: the trace file from a live run, the CALL and OUTPUT order, and the timing. Say that the offline test checks only the fan-in order.
3. The CLI and the API run the same graph. What differs between them, and what must stay the same? Hint: the card answers and the thread key differ; the user id, the approval hash and the saved rows must match.
4. Why is `--stream` not built, and what would it need? Hint: the writer is one call; streaming needs a streaming model call, a fact check that waits for the whole brief, and a UI.
</details>

---

## Phase 9: Ship and retro (extra)

Delivers: `README.md` (learner's own), `docs/` (ADRs for real trade-offs), a live run on the course CSV, and a live eval table (3 runs) in the README. **The live part was not run in this build.** Done when: someone can run the offline suite from the README in 10 minutes, and the live numbers are either recorded or marked "not run".

### Stage 9.1: README and the offline run from scratch

1. **Goal:** a README that a reviewer can follow. It sets up the venv, runs the offline suite with the network off, and lists what is not built and what was not run.
2. **Files the learner creates or edits:** `README.md` (learner folder), `.env.example` (names only), `docs/adr/` (one ADR if a trade-off is worth recording).
3. **Reference:** `code/README.md:1-136` (layout, setup, offline tests and the test map, terminal run, live run, not built, verify on first install, review pass, fix pass, open items). `code/.env.example` exists; open it to see the names (it is an example file, not `.env`). The ADR format is `code/docs/adr/ADR-001-numbers-from-code-llm-writes-words.md`.
4. **Concepts to look up:** `python -m venv`, `pip install -r requirements.txt`, `python -m pytest`, `cp .env.example .env`, the difference between "built" and "run" in a README.
5. **Concept questions before coding:**
   - Q: What is the difference between an offline test and a live run?
     <details><summary>Answer key (tutor only)</summary>Offline: fake model, fixture CSV, SQLite; no network. Live: real provider, the course CSV, real values in `.env`. Only the offline suite is claimed as run.</details>
   - Q: What belongs in `.env.example`?
     <details><summary>Answer key (tutor only)</summary>Variable names and placeholder text only. Never a real value, never a key (AGENTS.md secrets rule).</details>
6. **Pseudocode:**
   1. Sections: Layout, Setup, Offline tests, Live run (marked not run), Not built, Open issues.
   2. Setup: create venv, install requirements, copy `.env.example` to `.env` and fill it (never committed).
   3. Offline tests: `python -m pytest`, what the tests cover, and that no network is needed.
   4. Live run: the uvicorn command and the two curl calls, marked "not run" until the learner has run them.
   5. Not built: the in-memory checkpointer, per-user memory, follow-up Q&A.
   6. Open issues: copy the open items from DESIGN sections 9 and 12, accurately.
7. **Learner writes:** the README sections above; `.env.example` with names only.
8. **Review checklist (tutor):**
   - The setup commands work from a fresh folder.
   - The README says which parts are not run.
   - No secret value appears in the README or `.env.example`.
   - The three not-built items are listed (checkpointer, `BaseStore`, N7).
   - Any test count or result stated was actually observed by the learner.
   - Open issues match DESIGN sections 9 and 12.
9. **Common mistakes:**
   - Claiming a number that was never run. Spot it in any results section.
   - A real key in `.env.example`. Spot it with a search for `=` followed by a long string.
   - Copying the reference's "Review pass" into the learner's README. Spot it by its date heading.
10. **Verify:** in a fresh venv, with the network off, run `python -m venv .venv`, activate it, `pip install -r requirements.txt`, `python -m pytest -q`. Pass: all tests pass, and the whole run takes under 10 minutes. Then run `grep -n "=" .env.example` and check that no value looks like a real key.
11. **Known reference issues:** none in the reference README that block this stage. The reference's "Verify on first install" list still needs checking against the installed packages (Stage 3.1).
12. **Recall questions after the stage:**
    <details><summary>Answer key (tutor only)</summary>
    1. Why is the offline run the first claim a reviewer should be able to repeat? Points: it needs no key or network, so it can be checked by anyone.
    2. What is the honest way to list the live run? Points: "not run", with the exact command and the values needed.
    3. Why must a README list open issues? Points: a reviewer must know the limits before trusting the design (DESIGN section 12).
    </details>
13. **Done when:** the fresh-venv offline run passes with the network off, and the README matches what was run.

### Stage 9.2: Live run and eval table (the learner runs it; the tutor does not)

1. **Goal:** the learner records a live run on the course CSV: overall NPS, three runs with the same settings, fact check results, hidden-story keyword checks, latency and approximate cost. If the learner has not run it, the README says "not run" with a date.
2. **Files the learner creates or edits:** `README.md` (eval section). No code change is expected.
3. **Reference:** `code/README.md:70-79` (live run command), `:80-88` (not built and not run); `code/docs/DESIGN.md` section 10 (live targets) and section 11 (cost and latency budget); `code/docs/PHASES.md` P9 live row.
4. **Concepts to look up:** `time.perf_counter`, LangChain response `usage_metadata` (if the provider returns it), keyword rubric, mean versus p95 latency.
5. **Concept questions before coding:**
   - Q: What is the difference between a rubric check and a fact check?
     <details><summary>Answer key (tutor only)</summary>The fact check compares numbers with code's expected strings (Phase 5). A rubric check looks for words that must appear, such as "login" or "OTP" in the WHY section. The rubric checks coverage; it does not check figures.</details>
   - Q: Why three runs with the same settings?
     <details><summary>Answer key (tutor only)</summary>One run can pass by luck. Three runs show whether the fact check and the stories are stable (DESIGN section 10 targets 3 of 3).</details>
6. **Pseudocode:**
   1. Set `NPS_SURVEY_PATH` to the course file on the learner's own machine (the path stays out of the repo).
   2. Fill `.env` with real values on the learner's machine; never print them.
   3. Start the server; run chat, then resume with the same settings, then approve with the payload hash. Repeat three times.
   4. For each run, record: fact check passed; keyword hits for login or OTP (WHY), Wealth (MONEY), and the score-comment mismatch (DATA CAVEATS); latency; approximate tokens.
   5. Write the table and a short retro: what failed, what changed in the prompt.
7. **Learner writes:** the eval table and retro in the README.
8. **Review checklist (tutor):**
   - The course CSV path comes from env and is not committed.
   - The table gives the date and settings for each run, and shows failures as they happened.
   - Rubric: WHY mentions login or OTP; MONEY mentions Wealth; DATA CAVEATS mentions the score-comment mismatch.
   - Overall NPS on the course file should be checked first with the tool, before any brief is read. DESIGN section 10 gives +18.5 with counts 268, 175, 157 as the target.
   - Latency and cost are compared with the targets (under 60 s p95; under ₹5 per run), and marked as design targets until measured.
   - No `.env` value appears in logs or the README.
9. **Common mistakes:**
   - Writing numbers before the run. Spot it by the dates on the table.
   - Changing settings between runs. Spot it by the settings column.
   - Printing env values in logs. Spot it in terminal output pasted into the README.
10. **Verify:** with `NPS_SURVEY_PATH` set to the course file, run `python -c "from app.tools.survey import get_nps_overview; print(get_nps_overview()['nps'])"`. Expect 18.5 (DESIGN section 10 target). If it differs, stop and check the file before any live brief. Then the three runs.
11. **Known reference issues:** the live half was not run in this build (PHASES P9; `code/README.md` "Not built and not tested here"). The 60 s and ₹5 figures are design targets, not measurements. Do not treat +18.5 as verified until the learner's tool check prints it.
12. **Recall questions after the stage:**
    <details><summary>Answer key (tutor only)</summary>
    1. Which result would you trust less, a pass of one run or three passes of three? Points: three runs with the same settings; stability matters.
    2. What does p95 latency tell you that the mean does not? Points: the slow tail a user waits for.
    3. Which hidden story is hardest to detect with keywords? Points: the data-quality one; it needs the mismatch rule, and a keyword rubric is only a proxy.
    </details>
13. **Done when:** the README has either a three-run table with the learner's own numbers, or a dated "not run" line.

**Phase 9 end**
- **Evidence Ledger prompt:** ask for *Ran & Passed* (the offline suite, the overview check), *Read statically* (the rates and the approval path), and *Untested* (the live runs, unless the learner has run them).
<details><summary>Senior interview questions (tutor only; ask four)</summary>

1. What would you ship first, and what would you refuse to ship yet? Hint: identity (DESIGN open question 3), checkpointer (open question 1), retention (open question 4). Be blunt about the v1 shortcuts.
2. How would you measure the fact check pass rate and set a target? Hint: three runs with the same settings; DESIGN section 10 target 3 of 3; report the failures, not only the pass rate.
3. Which open failure modes remain, and how would you test each? Hint: DESIGN section 9 (restart, double click, provider timeout, quotes in the saved brief).
4. Which number in the brief would you least trust, and why? Hint: the what-if NPS that the fact check does not cover (Stage 2.2), or the MOE on a 40-row sample.
</details>

## Phase 10: Durability and per-user memory (extra; built 28 Nov, live restart not run)

One line: a checkpointer chosen by env (memory, sqlite or postgres) so an open approval survives a restart on the chosen store, and a per-user `BaseStore` for follow-up questions on a finished brief (N7). Done when: `pytest tests/test_checkpoint.py tests/test_followup.py -q` passes offline and a live Postgres restart keeps the approval card open (DESIGN open question 1; the live part is not run).

### Stage 10.1: Checkpointer chosen by env (built 28 Nov)

1. **Goal:** `build_checkpointer` returns `MemorySaver`, a SQLite saver or a Postgres saver from `CHECKPOINTER`; a missing URL or path fails before any connection.
2. **Files the learner creates or edits:** `app/core/checkpoint.py` (new); `app/main.py` (passes the saver to `build_graph`); `tests/test_checkpoint.py` (new).
3. **Reference:** `code/app/core/checkpoint.py:18` (`CHOICES`), `:25-29` (`checkpointer_kind`), `:32-55` (`build_checkpointer`; the SQLite branch and the Postgres branch with `setup()`). Wiring: `code/app/main.py:26-31`. Graph parameter: `code/app/graph.py:30` (`checkpointer`), `:61` (`compile`). Tests: `code/tests/test_checkpoint.py:17-46` (default, unknown kind, fail-fast for postgres and sqlite), `:49-70` (resumed thread sees prior state on a new graph and a new saver).
4. **Concepts to look up:** `langgraph.checkpoint.sqlite.SqliteSaver`, `langgraph.checkpoint.postgres.PostgresSaver`, `psycopg_pool.ConnectionPool` (`kwargs={"autocommit": True, "prepare_threshold": 0}`), `saver.setup()`, `config["configurable"]["thread_id"]`, `Command(resume=...)`.
5. **Concept questions before coding:**
   - Q: Why does a restart lose an open approval with `MemorySaver`?
     <details><summary>Answer key (tutor only)</summary>`MemorySaver` keeps checkpoints in process memory. A restart clears them, so the paused thread cannot resume (DESIGN section 9).</details>
   - Q: Why import the Postgres driver only inside its branch?
     <details><summary>Answer key (tutor only)</summary>The offline suite and the memory path then run without the driver or a database. A missing URL fails before the import.</details>
6. **Pseudocode:**
   1. `checkpointer_kind()`: read `CHECKPOINTER`, default `memory`; anything outside `CHOICES` raises `ValueError`.
   2. `build_checkpointer(kind)`: memory returns `MemorySaver()`.
   3. sqlite: require `CHECKPOINT_PATH`; open `sqlite3.connect(path, check_same_thread=False)`; return `SqliteSaver(conn)`.
   4. postgres: require `CHECKPOINT_URL`; open a `ConnectionPool`; `PostgresSaver(pool)`; call `setup()` once.
   5. `main.py`: call it once in `create_app` and pass the result to `build_graph`.
   6. Test: run to the approval card on one graph, build a second graph on the same SQLite file, resume with the card's `payload_hash`, and count one `nps_runs` row.
7. **Learner writes:** `app/core/checkpoint.py` with the four functions; the wiring line in `app/main.py`; `tests/test_checkpoint.py` with the fail-fast tests and the resume test.
8. **Review checklist (tutor):**
   - A missing `CHECKPOINT_URL` or `CHECKPOINT_PATH` raises before any import of a saver.
   - The URL and the path are not printed in an error message.
   - `setup()` runs once at startup, not per request.
   - The resume test builds a new graph and a new saver (a simulated restart), not the same objects.
   - The resume uses the thread key stored in the checkpoint, and the approval hash from the card.
   - Nothing writes above `interrupt()` (`callback_approval` holds no write).
9. **Common mistakes:**
   - Passing a SQLite path when `CHECKPOINTER=postgres`. Spot it in the empty-URL check, which looks at `CHECKPOINT_URL` only.
   - Calling `setup()` in each request. Spot it in the route code.
   - Resuming in the test with the same graph object. That proves nothing about a restart.
10. **Verify:** from `code/`, `pytest tests/test_checkpoint.py -q` gives 6 passed (offline). A live check: set `CHECKPOINTER=postgres` and `CHECKPOINT_URL` to a local Postgres, run a chat to the approval card, restart the server, resume. **Not run in this build.**
11. **Known reference issues:** the `langgraph-checkpoint-postgres` 3.x `PostgresSaver` and its pool arguments are checked by import and the fail-fast tests only, not against a live server (`code/README.md`, verify on first install).
12. **Recall questions after the stage:**
    <details><summary>Answer key (tutor only)</summary>
    1. What survives a restart with `CHECKPOINTER=sqlite`? Points: the checkpoint file, so the paused thread and its card; not the in-memory graph.
    2. Which setting is checked first for postgres? Points: `CHECKPOINT_URL`, before any import or connection.
    3. Why is the resume test a restart test? Points: it builds a new graph and saver on the same file, so only stored state can answer.
    </details>
13. **Done when:** `pytest tests/test_checkpoint.py -q` passes offline, and the learner can say which part of the restart is still untested (the live Postgres run).

### Stage 10.2: Per-user memory and follow-up Q&A (built 28 Nov)

1. **Goal:** after an approved run, the brief is saved under the user's namespace; a follow-up question is answered from that brief and from no one else's.
2. **Files the learner creates or edits:** `app/memory.py` (new: `build_store`, `save_brief`, `load_brief`); `app/followup.py` (new: `answer_followup`); the save call in `app/nodes/team.py` (`save_run`); `tests/test_followup.py` (new).
3. **Reference:** `code/app/memory.py:14` (`NAMESPACE`), `:17-29` (`build_store`, in-memory unless a URL is given), `:32-35` (`save_brief`), `:38-43` (`load_brief`). `code/app/followup.py:13-18` (`FOLLOWUP_SYSTEM`, marker `ROLE:followup`), `:21-27` (`answer_followup`). The save: `code/app/nodes/team.py:147`, after `persist_run`. Store parameter: `code/app/nodes/team.py:64-68`, `code/app/graph.py:31-33`, `:61`. Tests: `code/tests/test_followup.py:29-35` (answer from saved brief), `:37-41` (another user is refused), `:44-51` (nothing stored before approval), `:59-64` (keys by user and thread).
4. **Concepts to look up:** `langgraph.store.base.BaseStore` (`put`, `get`), `langgraph.store.memory.InMemoryStore`, `langgraph.store.postgres.PostgresStore`, namespace tuples, `langchain_core` model `invoke` via `app/core/llminfo.enquire_text`.
5. **Concept questions before coding:**
   - Q: Why is the brief saved in `save_run` and not in `report_writer`?
     <details><summary>Answer key (tutor only)</summary>`report_writer` runs above the approval `interrupt()`. A write there would repeat on resume, and it would save a brief the user never approved (no writes above `interrupt()`).</details>
   - Q: Why is `user_id` part of the namespace and not only the key?
     <details><summary>Answer key (tutor only)</summary>Every read names the namespace, so a wrong user id finds nothing. The rule is enforced by the store lookup, not by a check the caller might forget.</details>
6. **Pseudocode:**
   1. `save_brief(store, user_id, thread_id, brief, alert_level)`: refuse an empty user or thread; `store.put((NAMESPACE, user_id), thread_id, {...})`.
   2. `load_brief(store, user_id, thread_id)`: `store.get((NAMESPACE, user_id), thread_id)`; return the value or `None`.
   3. `answer_followup(model, store, user_id, thread_id, question)`: refuse an empty question; load the brief; raise `ValueError` if none; call `enquire_text` with the brief wrapped as data.
   4. In `save_run`, after `persist_run`, call `save_brief` with the run's brief and alert level.
7. **Learner writes:** `app/memory.py`, `app/followup.py`, the one `save_brief` line in `save_run`, and `tests/test_followup.py` with the four refusal and isolation tests.
8. **Review checklist (tutor):**
   - Every `load_brief` call passes the caller's `user_id` from the request, never from the model reply.
   - The brief is wrapped in `<brief>` and labelled as data in the system prompt.
   - `save_brief` is called after the approval decision, in `save_run`.
   - An empty question raises before any model call.
   - `build_store("")` returns the in-memory store, so the offline tests never touch Postgres.
9. **Common mistakes:**
   - Saving the brief in `report_writer`. The approval test then passes but a rejected brief is still stored. Spot it in `test_nothing_is_stored_before_the_approval_decision`.
   - Using `thread_id` without the `user:` prefix in one place and with it in another. The lookup then misses. Use the config's `thread_id` in both.
   - Returning `None` as an empty answer. The caller then answers from nothing. Raise `ValueError` instead.
10. **Verify:** from `code/`, `pytest tests/test_followup.py -q` gives 7 passed (offline).
11. **Known reference issues:** the in-process follow-up is not exposed through an HTTP route yet (`code/README.md`). The Postgres store (`PostgresStore`) is built only when `CHECKPOINTER=postgres`; it has not been run against a live server.
12. **Recall questions after the stage:**
    <details><summary>Answer key (tutor only)</summary>
    1. Where is the brief saved, and why there? Points: `save_run`, after approval, so only an approved brief is stored.
    2. What does another user get from `load_brief`? Points: `None`; the namespace holds the user id.
    3. What does the follow-up model receive? Points: the saved brief inside `<brief>` and the question, under a data-only system prompt.
    </details>
13. **Done when:** `pytest tests/test_followup.py -q` passes and the learner can explain why the save is after the interrupt.

**Phase 10 end**
- **Evidence Ledger prompt:** ask for *Ran & Passed* (the offline suites: `tests/test_checkpoint.py` and `tests/test_followup.py`, and the whole suite at 78 passed), *Read statically* (`app/core/checkpoint.py`, `app/memory.py`, `app/followup.py`), and *Untested* (the live Postgres restart and `PostgresStore`).
<details><summary>Senior interview questions (tutor only; ask four)</summary>

1. Why is a restart test the right test for durable approvals? Hint: the approval is only real if the state survives a new process. The test builds a new graph and saver on the same file (DESIGN section 9).
2. Why can't each API worker keep its own in-memory saver? Hint: a `MemorySaver` lives in one process, so a resume that lands on another worker finds no thread. The Postgres saver is the shared store (Stage 10.1; DESIGN C4).
3. Who may read a stored brief, and how do you prove it? Hint: the namespace holds the user id, and the test `test_another_user_cannot_read_the_brief` proves a different user gets nothing. Identity still comes from the header (DESIGN open question 3).
4. Why does a rejected run store nothing? Hint: the save sits after the interrupt, in `save_run`, and only runs on approve. Writes above `interrupt()` would repeat on resume.
</details>
