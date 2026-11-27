# p06 Deep search agents for due diligence: tutoring stages

How to use: one stage per tutoring turn group. Do the stages in order. Never skip "Learner writes" or "Review checklist".
Learner folder: `excersices/Capstone-Practice/p06-deep-search-agents/` (same layout as `code/`: `app/`, `tests/`, `config/`, `pytest.ini`, `requirements.txt`).
Reference: `excersices/AWS-Capstone-Projects/p06-deep-search-agents/code/`. Paths in "Reference" are written as `code/...` relative to the project folder.
Read first: `docs/DESIGN.md` (scope table and sections 4 to 9), `docs/PHASES.md`, `docs/adr/`. The reference was never run. Line numbers were read from the files as they stand on 27 Nov 2026 (fix pass). Known reference issues are listed in each stage.

## Setup before Phase 0 (tutor, once)

Copy `tests/` (fixtures included), `pytest.ini` and `requirements.txt` into the learner folder. Do not copy `app/` or `config/`; the learner writes those. Copy `config/*.json` too if the learner needs the company profile and tier files early; they are data, and P0 uses them.

Phase by phase, each test file imports only its own phase's modules and earlier ones (PHASES.md "Import rule"). So a stage's test file can run as soon as its modules exist. Do not stub later phases. A test in phase N that fails on a missing module from phase N+1 is a bug in the learner's order, not in the tests.

## Module warm-up (once, before Phase 0)

Ask these four questions before P0 coding starts. Let the learner answer first.

**W1.** Why does `Budget.__post_init__` raise at construction instead of at the first search?
<details><summary>Answer key (tutor only)</summary>
Invalid limits fail at config time, before any paid call. An invalid `Budget` cannot exist as an object. See `code/app/budget.py` line 15 (class) and line 23 (`__post_init__`).
</details>

**W2.** Why are check ids renumbered by position in code, instead of kept from the model?
<details><summary>Answer key (tutor only)</summary>
The model never chooses ids (AGENTS.md invariant; DESIGN section 4). Verdicts and sources key on ids, so the ids must be stable and code-owned. See `code/app/graph/plan.py` line 61 (`renumber`).
</details>

**W3.** Why do parallel workers return dicts that the graph merges with `operator.add`, instead of writing one shared dict?
<details><summary>Answer key (tutor only)</summary>
`Send` workers run in parallel and finish in any order. Reducers combine their outputs without a shared mutable object. Each non-reducer key has one writer. See `code/app/graph/state.py` lines 9 to 40.
</details>

**W4.** Where may page text go, and where may it not?
<details><summary>Answer key (tutor only)</summary>
Page text reaches the extractor only, and only inside spotlight tags (`code/app/graph/page.py`, `_extract`, line 62). The planner never sees it (`code/app/prompts.py` line 13). The narrator and judge see verdict lines or the report, never raw pages (`code/app/graph/narrate.py` line 15, `code/app/evals/judge.py` line 40). A quarantined page never reaches the extractor at all (`code/app/graph/page.py` line 22).
</details>

---

## Phase 0: Scaffold and contracts

One line: settings, budget, the model factory, contracts, trust tiers, half-lives and the entity profile exist, and fail fast. Done when: `test_llminfo.py`, `test_budget.py` and `test_config.py` pass, and `test_contracts.py` passes.

### Stage 0.1: Settings, budget and model factory

**Goal:** `Budget`, `expired`, the quota helpers, the env readers and `get_llm` exist, and raise `ValueError` on bad settings.

**Files the learner creates or edits:** `app/budget.py`, `app/config.py`, `app/core/llminfo.py` (plus the `app/core/__init__.py` package file).

**Reference:**
- `code/app/budget.py` lines 6 to 11 (constants), 14 to 31 (`Budget` with four limits and `__post_init__`), 35 to 37 (`expired`), 40 to 43 (`_share`), 46 to 48 (`page_quota`), 51 to 53 (`token_quota`)
- `code/app/config.py` line 12 (`CONFIG_DIR`), 18 to 20 (`_raw`), 22 to 29 (`_int_env`), 42 to 49 (`budget_from_env`), 52 to 54 (`usd_per_mtok_from_env`), 57 to 64 (`as_of_from_env`), 72 to 82 (the path readers)
- `code/app/core/llminfo.py` lines 11 to 13 (`_env`), 15 to 26 (`get_llm`)

**Concepts to look up:** `dataclasses.dataclass(frozen=True)`, `__post_init__`, `os.getenv`, `str.strip`, `str.removesuffix`, `pathlib.Path`, `date.fromisoformat`, `dotenv.load_dotenv`, `langchain_anthropic.ChatAnthropic`, `time.monotonic`, `pytest.raises`.

**Concept questions before coding:**
1. Why does `get_llm()` read the environment inside the function and not at import time?
2. What does `expired(started_at, now, timeout_s)` compare, and why must both readings come from one clock?

<details><summary>Answer key (tutor only)</summary>
1. So tests can change the environment (`monkeypatch.delenv` in `code/tests/test_llminfo.py`) and a missing key fails when the function is called. Import-time reads freeze the value.
2. It compares `now - started_at >= timeout_s`. Two different clocks give a difference that means nothing. The run uses `deps.clock`, which defaults to `time.monotonic` (`code/app/graph/deps.py` line 32).
</details>

**Pseudocode:**
1. In `budget.py`, define `MAX_CHECKS = 5`, `MAX_ROUNDS = 3` and four stop-reason strings.
2. Define `Budget` as a frozen dataclass with `max_searches` (default 10), `max_pages` (40), `timeout_s` (90.0), `max_tokens` (200,000) and `max_rounds` (2).
3. In `__post_init__`, reject `max_searches` outside 1 to `MAX_CHECKS * MAX_ROUNDS`, `max_pages` below 1, `timeout_s` at or below 0, `max_tokens` below 1, and `max_rounds` outside 1 to `MAX_ROUNDS`. Raise `ValueError` with the field name.
4. Write `expired(started_at, now, timeout_s)`, then `page_quota(max_pages, workers)` and `token_quota(max_tokens, workers)`, both integer division over a shared helper that rejects `workers < 1`.
5. In `config.py`, write `_int_env` and `_float_env`: empty means default; a bad value raises `ValueError` naming the variable.
6. Write `budget_from_env`, `usd_per_mtok_from_env`, `as_of_from_env` (default `date.today()`) and the three path readers.
7. In `llminfo.py`, write `_env(name)` returning a stripped string. In `get_llm(max_tokens=600)`, read the three Azure variables, strip `/v1/messages` from the endpoint, raise `ValueError` if any is missing, and return `ChatAnthropic(...)`. The message names the variables and never prints values.

**Learner writes:**
1. `app/budget.py`: the constants, `Budget`, `expired`, `_share`, `page_quota`, `token_quota`.
2. `app/config.py`: `CONFIG_DIR` and the three default paths, `_raw`, `_int_env`, `_float_env`, the budget and price readers, `as_of_from_env`, the path readers.
3. `app/core/llminfo.py`: `_env` and `get_llm`.

**Review checklist (tutor):**
1. `get_llm` raises `ValueError` whose message names the three variables and contains no value (reference `llminfo.py` lines 19 to 23).
2. `Budget` checks the upper bounds (`MAX_CHECKS * MAX_ROUNDS` and `MAX_ROUNDS`), not only the lower bounds (reference `budget.py` lines 16 to 31).
3. Env readers treat an empty or whitespace value as missing and use the default (reference `config.py` lines 18 to 20, 22 to 27).
4. `budget_from_env` and `as_of_from_env` raise `ValueError` that names the variable (reference `config.py` lines 22 to 29, 57 to 64).
5. `expired` uses `>=` (reference `budget.py` line 37). `test_expired_compares_two_readings_from_the_same_clock` depends on it.
6. Nothing prints or logs a key, endpoint or environment value.

**Common mistakes:**
1. Checking `max_searches < 1` only and forgetting the upper bound. The test `test_zero_or_oversized_limits_are_rejected` catches it.
2. Reading the environment at module import, so `monkeypatch` in `test_llminfo.py` has no effect.
3. Keeping the old `DILIGENCE_MAX_AGE_DAYS` reader. It was removed: freshness is per field now (ADR-005).

**Verify:** From the learner folder, `python -m pytest tests/test_llminfo.py tests/test_budget.py -q`. Expect the tests to pass. The only test that needs the rest of P0 is in `test_config.py`.

**Known reference issues:**
1. `code/app/config.py` line 9 and `code/app/core/llminfo.py` line 8 call `load_dotenv(override=True)` at import. Importing these modules in a test reads the learner's `.env` if one exists, and `override=True` replaces shell variables with file values. Never print values.
2. `code/README.md` has a "Fix pass" section, but no "Review pass" section, which `excersices/AWS-Capstone-Projects/README.md` expects in every `code/README.md`.

**Recall questions after the stage:**
1. Why does `Budget` reject `max_searches=16` even though the planner could propose seven checks in two rounds?
2. Why does `budget.py` use `frozen=True`?
3. Why does `get_llm` remove `/v1/messages` from the endpoint?

<details><summary>Answer points (tutor only)</summary>
1. The cap is a hard ceiling: five checks times three rounds (`MAX_CHECKS * MAX_ROUNDS`). Config cannot exceed it. The planner's extra checks are cut at `plan.py` line 91 (`cap_checks`).
2. The budget is shared by every node and worker. A frozen value cannot change after validation.
3. The Anthropic client adds the path itself. A doubled path breaks calls.
</details>

**Done when:** `get_llm` and `Budget` raise where expected, and `test_llminfo.py` and `test_budget.py` pass.

### Stage 0.2: Contracts, results, text helpers and trust tiers

**Goal:** the Pydantic contracts, the result models, the text helpers and `load_trust_config` exist. Invalid tiers and duplicate domains are rejected at load time.

**Files the learner creates or edits:** `app/schemas.py`, `app/results.py`, `app/text.py`, `app/usage.py`, `app/sources/domains.py`, `config/domain_tiers.json`.

**Reference:**
- `code/app/schemas.py` lines 8 (`CheckSpec`), 19 (`DiligencePlan`), 35 (`EntityAnchor`), 48 (`SearchHit`), 56 (`FetchedPage`), 66 (`ClaimDraft`), 75 (`ClaimReply`), 83 (`PageRecord`), 98 (`Claim`)
- `code/app/results.py` lines 10 (`Verdict`), 25 (`SourceRecord`), 41 (`RunResult`)
- `code/app/text.py` lines 7 (`normalize_value`), 12 (`squash`), 17 (`squash_all`)
- `code/app/usage.py` line 4 (`total_tokens`)
- `code/app/sources/domains.py` lines 11 (`TrustConfig`), 23 (`registrable_domain`), 38 (`load_trust_config`)
- `code/config/domain_tiers.json` (the `tiers` block)

**Concepts to look up:** `pydantic.BaseModel`, `Field(pattern=..., min_length=..., max_length=...)`, `ConfigDict(extra="forbid")`, `field_validator`, `typing.Literal`, `date | None`, `Field(default_factory=list)`, `frozenset`, `json.loads`, `Path.read_text`, `re.compile`.

**Concept questions before coding:**
1. Why does `CheckSpec` use `extra="forbid"`?
2. Why is `Claim.tier` a `Literal[1, 2, 3]` and not `int`?
3. Why does `load_trust_config` reject a domain listed in two tiers at load time?

<details><summary>Answer key (tutor only)</summary>
1. An unknown field from the model fails validation instead of passing silently to later code.
2. An illegal tier fails at construction. A bad number cannot reach the verdict rules.
3. A silent overwrite would change verdicts. Failing at start-up stops a bad config before any run.
</details>

**Pseudocode:**
1. Write `CheckSpec` with `id` matching `c<number>`, `key` in snake_case (it picks the half-life), `description` (5 to 300 characters) and `asserted_value` (1 to 120 characters). Use `extra="forbid"`.
2. Write `DiligencePlan` with `checks` as a list of at least one `CheckSpec`. Add a `field_validator` that rejects duplicate ids.
3. Write `EntityAnchor`, `SearchHit`, `FetchedPage`, `ClaimDraft`, `ClaimReply`, `PageRecord` and `Claim` with the fields in the reference. URL fields match `^https?://`. `ClaimReply.claims` has `max_length=5`. `PageRecord.status` is one of `used`, `quarantined`, `identity_rejected`.
4. Write `Verdict` (with `key` and `confidence`), `SourceRecord` (with `origin`, `identity`, `status`) and `RunResult` (with `tokens`, `usd`, `trace`) in `results.py`.
5. In `text.py`, write `normalize_value` (collapse spaces, casefold, drop a trailing full stop), `squash` and `squash_all`.
6. In `usage.py`, write `total_tokens(reply)` that reads `usage_metadata["total_tokens"]` and returns 0 when it is missing.
7. In `domains.py`, write `TrustConfig` as a frozen dataclass with `public_suffixes`, `tiers` (domain to tier) and `default_tier`, plus `tier_of` and `domain_of`. Write `load_trust_config(path)`: read the JSON, convert each tier key to int, reject tiers other than 1, 2, 3, lower-case each domain, reject duplicates, read `default_tier` (default 3) and `public_suffixes`.
8. Write `config/domain_tiers.json` with the NimbusPay tiers in the same shape as the reference, keys `public_suffixes`, `default_tier`, `tiers`.

**Learner writes:**
1. `app/schemas.py`: the models, with the field names used by the reference.
2. `app/results.py`: `Verdict`, `SourceRecord`, `RunResult`.
3. `app/text.py` and `app/usage.py`.
4. `app/sources/domains.py`: `TrustConfig` and `load_trust_config`.
5. `config/domain_tiers.json`: the fictional tiers.

**Review checklist (tutor):**
1. `CheckSpec.key` has the pattern `^[a-z][a-z0-9_]{2,40}$` and `id` has `^c[1-9][0-9]*$` (reference `schemas.py` lines 13 to 16).
2. `DiligencePlan._unique_ids` rejects duplicate ids (reference lines 26 to 32).
3. `SearchHit.url` and `FetchedPage.url` match `^https?://` (reference lines 38, 46 in the file).
4. `RunResult.status` is not declared here: it is `Literal["complete", "stopped_early", "failed"]` (reference `results.py` line 42).
5. `load_trust_config` rejects a duplicate domain and an unknown tier (reference `domains.py` lines 45 to 50).
6. `text.py` does not import from `app.checks` (the module must stay in P0).

**Common mistakes:**
1. Writing `Claim.tier` as `int`. The verdict rules expect 1, 2 or 3.
2. Forgetting `freshness_score` on `Claim`. The evidence file needs it.
3. Putting `normalize_value` in `checks/verdicts.py`. It moved to `text.py` so the planner and extractor can import it in earlier phases.

**Verify:** `python -m pytest tests/test_contracts.py tests/test_config.py -q`. The config test needs `config/entity.json` and `config/fields.json` from P0 as well (Stage 0.3). Expect the contract tests to pass now.

**Known reference issues:**
1. `code/app/schemas.py` uses `date | None` syntax, which needs Python 3.10 or newer. The README says 3.11.
2. `domain_tiers.json` lists the look-alike domain `nimbuspay-uk.example` as tier 3 on purpose. It is not an error.

**Recall questions after the stage:**
1. Why do `check.key` values have a pattern at all, when the planner could send any string?
2. Why is `text.py` a separate module?
3. What happens to a tier-1 domain that is listed under a suffix?

<details><summary>Answer points (tutor only)</summary>
1. The key picks the half-life from `fields.json`. A free string would silently take the default. The pattern makes a malformed key fail at validation.
2. Planner, extractor and identity gate all need the same normalisation. A shared pure module keeps them consistent and lets earlier phases import it.
3. Tier comes from the registrable domain. A listed suffix (`co.uk`) makes the host one label longer. Check `registrable_domain` (line 23) and the `public_suffixes` list.
</details>

**Done when:** `test_contracts.py` passes and `load_trust_config` rejects both bad cases.

### Stage 0.3: Half-lives and the entity profile

**Goal:** `load_half_lives` and `claim_freshness` exist in `sources/freshness.py`, and `load_entity` exists in `config.py`. The two config files load.

**Files the learner creates or edits:** `app/sources/freshness.py` (the half-life table and the window only; the score and the claim helper are in Stage 3.1), `app/config.py` (the `load_entity` function at the bottom), `config/fields.json`, `config/entity.json`.

**Reference:**
- `code/app/sources/freshness.py` lines 9 (`WINDOW_HALF_LIVES`), 12 (`load_half_lives`), 26 (`freshness_status`)
- `code/app/config.py` line 84 (`load_entity`)
- `code/config/fields.json`, `code/config/entity.json`

**Concepts to look up:** `json.loads`, `dict.get`, `isinstance`, `pydantic.BaseModel.model_validate`, `Path.read_text`, `typing.Literal`.

**Concept questions before coding:**
1. Why does a note key starting with an underscore get dropped, and why not reject it?
2. What does "two half-lives" mean for a 1-year half-life: how old can a claim be and still count?

<details><summary>Answer key (tutor only)</summary>
1. Notes are for people reading the file. Rejecting them would make every config file unusable as documentation. The loader drops only keys that start with `_`.
2. Two years. The window is `WINDOW_HALF_LIVES * half_life_days`, inclusive at the end.
</details>

**Pseudocode:**
1. In `freshness.py`, write `load_half_lives(path)`: read the JSON, take `default_half_life_days` (default 365) and the `half_life_days` map, reject any value that is not a positive whole number.
2. Write `freshness_status(published, as_of, half_life_days)`: `undated` if no date, `future` if after `as_of`, otherwise `fresh` when the age is at most `WINDOW_HALF_LIVES * half_life_days`, else `stale`.
3. In `config.py`, write `load_entity(path)` that reads the JSON, drops underscore keys, and returns `EntityAnchor.model_validate(...)`.

**Learner writes:**
1. `app/sources/freshness.py`: `WINDOW_HALF_LIVES`, `load_half_lives`, `freshness_status`.
2. `app/config.py`: `load_entity`.
3. `config/fields.json` and `config/entity.json`.

**Review checklist (tutor):**
1. `load_half_lives` rejects 0 and non-integers (reference `freshness.py` lines 17 to 19).
2. `freshness_status` uses `<=` for the window end, so a claim exactly two half-lives old is fresh (reference line 33).
3. `load_entity` drops only keys that start with `_` (reference `config.py` line 91).
4. The entity file has no keys outside `EntityAnchor`; the model is `extra="forbid"`.

**Common mistakes:**
1. Writing `<` instead of `<=` at the window end. `test_freshness_window_is_two_half_lives_inclusive` catches it.
2. Forgetting that `EntityAnchor` forbids extra keys, so a `_note` that is not stripped breaks the load.

**Verify:** `python -m pytest tests/test_config.py -q`. Expect all six tests to pass.

**Known reference issues:**
1. `code/app/config.py` imports `EntityAnchor` inside `load_entity` (a string annotation). This keeps the module small. A learner may move the import to the top.

**Recall questions after the stage:**
1. Why is the window two half-lives and not one?
2. Why are half-lives in a file and not in code?
3. What does `load_half_lives` do with a key the planner invents?

<details><summary>Answer points (tutor only)</summary>
1. One half-life means a claim is worth half. Two is our threshold (ADR-005): a claim worth a quarter can still support a verdict if nothing newer exists. The threshold is a choice and is recorded as one.
2. Reviewers can read and change half-lives without touching the logic. It is data, like the tiers.
3. Nothing special: `Deps.half_life_for` falls back to `default_half_life` (`code/app/graph/deps.py` line 39).
</details>

**Done when:** `test_config.py` passes in full.

### Phase 0 end

- **Evidence Ledger prompt:** ask the learner to report *Ran & Passed* (`test_llminfo.py`, `test_budget.py`, `test_config.py`, `test_contracts.py`), *Read statically* (the files above) and *Untested* (everything else). The tutor reports the same three headings.
- **Four senior interview questions:**
  1. Why fail at construction for a missing key or a bad half-life instead of at the first model call?
  <details><summary>Answer hint</summary>Fail-fast means a bad config never reaches a paid call. It also means the error names the setting, so the learner fixes it once.</details>
  2. Why keep tiers and half-lives in JSON, and what must a reviewer see when one changes?
  <details><summary>Answer hint</summary>The change is data that changes verdicts. A reviewer should see the diff and the test that proves the fixture still matches its labels.</details>
  3. Why is the freshness window two half-lives? Argue for one.
  <details><summary>Answer hint</summary>One half-life is stricter and drops more evidence. Two keeps a licence from 2025 valid in 2026. Both are choices. The tests fix the one we chose.</details>
  4. Why does `normalize_value` live in a module that has no checks at all?
  <details><summary>Answer hint</summary>The planner, the extractor and the identity gate must agree on value comparison. A pure shared module keeps them consistent and lets each phase import it early.</details>

---

## Phase 1: Planner as JSON, capped and grounded

One line: the planner's reply is parsed, checked against the brief, capped at five checks and numbered by position. No graph run yet. Done when: `test_planner.py` passes.

### Stage 1.1: Pure plan functions

**Goal:** `parse_plan`, `value_in_brief`, `ground_checks`, `cap_checks` and `renumber` exist, as pure functions with no model call.

**Files the learner creates or edits:** `app/graph/plan.py` (the pure functions only), `app/graph/__init__.py` (existing), `app/graph/state.py` (the `WorkerInput` and `DiligenceState` types, copied from the reference, with their docstrings).

**Reference:**
- `code/app/graph/plan.py` lines 20 (`FENCE_RE`), 23 (`PlanError`), 27 (`parse_plan`), 35 (`value_in_brief`), 41 (`ground_checks`), 53 (`cap_checks`), 61 (`renumber`)
- `code/app/graph/state.py` lines 9 (`WorkerInput`), 20 (`DiligenceState`)

**Concepts to look up:** `re.compile`, `re.escape`, `re.search` with `(?<!\w)` and `(?!\w)` lookarounds, `DiligencePlan.model_validate_json`, `ValidationError.error_count`, `CheckSpec.model_copy(update=...)`, `TypedDict`.

**Concept questions before coding:**
1. Why does `value_in_brief("none", "nonetheless")` return False?
2. Why is the model's id thrown away in `renumber`?

<details><summary>Answer key (tutor only)</summary>
1. The lookarounds require a non-word character on each side. "nonetheless" has letters after "none".
2. The model's ids are not trusted (AGENTS.md invariant). Position is the only id code controls.
</details>

**Pseudocode:**
1. Write `parse_plan(raw)`: strip Markdown fences with `FENCE_RE`, then `DiligencePlan.model_validate_json`. On `ValidationError`, raise `PlanError` with the error count only.
2. Write `value_in_brief(value, brief)`: normalise both, build the pattern `(?<!\w)` + escaped value + `(?!\w)`, and search.
3. Write `ground_checks(checks, brief)`: keep checks whose value is in the brief. For each dropped check, add a note with its id.
4. Write `cap_checks(checks, limit)`: keep the first `limit`. If anything was cut, add "planner proposed N checks; kept the first M".
5. Write `renumber(checks)`: `c1`, `c2`, ... by position, using `model_copy`.
6. Copy `WorkerInput` and `DiligenceState` from the reference. Check that each `Annotated[...]` list uses `operator.add`.

**Learner writes:**
1. `app/graph/plan.py`: `FENCE_RE`, `PlanError`, `parse_plan`, `value_in_brief`, `ground_checks`, `cap_checks`, `renumber`.
2. `app/graph/state.py`: `WorkerInput` and `DiligenceState`.

**Review checklist (tutor):**
1. `parse_plan` raises `PlanError`, not a raw `ValidationError` (reference `plan.py` lines 27 to 32).
2. `value_in_brief` escapes the value before building the pattern (reference line 36).
3. `ground_checks` notes the id of each dropped check (reference lines 41 to 51).
4. `renumber` uses `model_copy`, not a mutation of the input list (reference lines 61 to 63).
5. Every list in `DiligenceState` that several workers write is annotated with `operator.add` (reference `state.py` lines 27 to 36).

**Common mistakes:**
1. Matching the value with `in` on the raw brief. "1.5%" then matches "21.5%". The lookaround version does not.
2. Keeping the model's id after renumbering: the note and the verdict then disagree.
3. Forgetting `re.escape`: a value like "2.0%" has a dot that matches any character.

**Verify:** `python -m pytest tests/test_planner.py -q`. Expect 8 passes.

**Known reference issues:**
1. `ground_checks` uses whole-word matching on normalised text. A value written with different punctuation in the brief ("1.5 %") will not match "1.5%". This is a known limit.

**Recall questions after the stage:**
1. Why is `PlanError` a subclass of `ValueError`?
2. What is the cost of grounding a check against the brief?
3. Why does `cap_checks` add a note only when it cuts?

<details><summary>Answer points (tutor only)</summary>
1. The caller can catch one family of errors. It is also a bad value, not a crash.
2. Nothing paid: it is a string search. The cost is a dropped check when the planner paraphrases the value.
3. A note on every run would be noise. The note exists to explain a cut the analyst can see.
</details>

**Done when:** all pure plan functions pass `test_planner.py`.

### Stage 1.2: Planner node and prompt

**Goal:** `build_planner_prompt` and `make_plan_node` exist. The node calls the model once, parses the reply, grounds and caps the checks, and records tokens.

**Files the learner creates or edits:** `app/prompts.py` (the planner prompt and the markers), `app/graph/plan.py` (`make_plan_node`).

**Reference:**
- `code/app/prompts.py` lines 7 to 10 (markers), 13 to 22 (`build_planner_prompt`)
- `code/app/graph/plan.py` lines 66 to 106 (`make_plan_node`)

**Concepts to look up:** `langchain_core` `BaseChatModel.ainvoke`, `AIMessage.content`, `usage_metadata`, `TYPE_CHECKING` for the `Deps` import, `langgraph` state dicts.

**Concept questions before coding:**
1. Why is the planner allowed to see the brief but no page text?
2. Why does the node record tokens even when the reply fails to parse?

<details><summary>Answer key (tutor only)</summary>
1. The plan is made before any page is read. Page text here would let an attacker's line shape the plan (DESIGN section 8).
2. The model was paid for. The run's token count and cost must include failed calls.
</details>

**Pseudocode:**
1. Write `build_planner_prompt(brief, max_checks)` with the marker first, the JSON shape, the key names, and the brief last.
2. In `make_plan_node(deps)`, return an async node. First check the wall clock. Then call the model. On an exception, return `plan_error` with the exception type name only.
3. Record `tokens = [total_tokens(reply)]`. Parse; on `PlanError`, return the error with tokens.
4. Ground, then cap at `min(max_searches, MAX_CHECKS)`, then renumber. Return `checks`, `round` 1, notes and the trace event.

**Learner writes:**
1. `app/prompts.py`: the markers and `build_planner_prompt`.
2. `app/graph/plan.py`: `make_plan_node` (and the `TYPE_CHECKING` import of `Deps`).

**Review checklist (tutor):**
1. The planner prompt contains no page text and no tool names (reference `prompts.py` lines 13 to 22).
2. On an exception, the node returns `plan_error` with `type(exc).__name__` only (reference `plan.py` lines 80 to 83).
3. Tokens are recorded before parsing (reference line 85).
4. The cap uses `min(max_searches, MAX_CHECKS)` (reference line 84).
5. `plan.py` imports `Deps` only under `TYPE_CHECKING`, so P1 collects without P2 (reference line 15 to 18).

**Common mistakes:**
1. Importing `Deps` at the top. The module then needs P2 files, and the phase-by-phase rule breaks.
2. Returning tokens only on success. The cost of a bad reply is lost.

**Verify:** `python -m pytest tests/test_planner.py -q`. The node is not run until P6, so check by reading: `python -c "import app.graph.plan"` from the learner folder must import without error. (The learner runs this only after P1 files exist.)

**Known reference issues:**
1. `make_plan_node` sets `round` to 1 on every return path. That is intended: the evaluator reads it later.

**Recall questions after the stage:**
1. What does the planner know that the narrator does not?
2. Why does the node cap at `max_searches` and at `MAX_CHECKS`?
3. What is in `plan_error` when the wall clock is spent?

<details><summary>Answer points (tutor only)</summary>
1. The brief and the check keys. The narrator sees verdict lines only, so it never sees the planner's raw reply.
2. `MAX_CHECKS` is the brief's limit of five checks per round. `max_searches` may be smaller, so the lower of the two wins.
3. The text "wall-clock limit reached before planning", and the stop reason from `budget.py`.
</details>

**Done when:** the planner node imports cleanly and `test_planner.py` passes in full.

### Phase 1 end

- **Evidence Ledger prompt:** *Ran & Passed* (`test_planner.py`), *Read statically* (`plan.py`, `prompts.py`, `state.py`), *Untested* (the node itself, until P6).
- **Four senior interview questions:**
  1. Why ground the asserted value against the brief rather than trust the model?
  <details><summary>Answer hint</summary>The brief is the only source of the value under test. A model can invent a plausible value to check, which would test nothing the user asked.</details>
  2. A paraphrased value ("one and a half percent") fails grounding. What do you do?
  <details><summary>Answer hint</summary>Dropping it is the safe default, and the note says so. A better fix is a number-aware match, measured in P8 (DESIGN section 12, item 4 is the same trade-off).</details>
  3. Why renumber check ids in code?
  <details><summary>Answer hint</summary>Verdicts, sources and the narrator all key on ids. A model-chosen id can collide or be empty.</details>
  4. What would an LLM reviewer of the plan add, and why is it not built?
  <details><summary>Answer hint</summary>It could catch a vague question. The rules catch the structural failures the course lists. The reviewer call costs one more model call per run; that is a choice, recorded in the scope table (row 14).</details>

---

## Phase 2: Workers, tools and the SSRF guard

One line: the fan-out sends one worker per check, the tools sit behind interfaces, and every fetch passes the SSRF guard. Done when: `test_fanout.py`, `test_ssrf.py`, `test_search.py` and `test_tool_gate.py` pass.

### Stage 2.1: Fan-out and the tool gate

**Goal:** `make_fanout` sends one `Send` per check with its quotas, and `ToolGate` allows only `search` and `fetch`.

**Files the learner creates or edits:** `app/graph/deps.py`, `app/graph/plan.py` (`make_fanout`), `app/security/tool_gate.py`.

**Reference:**
- `code/app/graph/deps.py` lines 20 (`Deps`), 39 (`half_life_for`), 36 (`tier_of`)
- `code/app/graph/plan.py` line 108 (`make_fanout`)
- `code/app/security/tool_gate.py` lines 6 (`ALLOWED_TOOLS`), 9 (`ToolGate`), 14 (`run`)

**Concepts to look up:** `langgraph.types.Send`, `dataclasses.dataclass(frozen=True)`, `field(default_factory=...)`, `Callable`, `time.monotonic`.

**Concept questions before coding:**
1. Why does the page quota divide by checks times rounds?
2. Why does the gate record refused names, not just raise?

<details><summary>Answer key (tutor only)</summary>
1. Round two reopens checks. Without the divisor, two rounds could read twice the budget. The split makes the total fixed by construction.
2. A test can then prove what was refused (`test_the_gate_refuses_any_tool_outside_the_allowlist`).
</details>

**Pseudocode:**
1. In `deps.py`, define the frozen `Deps` dataclass: model, search, fetch, trust, entity, half-lives, as-of date, budget, price, validate flag, clock, nonce and gate. Add `tier_of` and `half_life_for`.
2. In `tool_gate.py`, define `ALLOWED_TOOLS` and `ToolGate.run`: refuse names outside the set (record and raise `PermissionError`), else record and call.
3. In `plan.py`, write `make_fanout(deps)`: if `plan_error` is set, return `"report"`. Otherwise compute `workers = len(checks) * max_rounds`, the quota and token quota, and return one `Send("check_worker", WorkerInput(...))` per check with `round=1` and `seen=[]`.

**Learner writes:**
1. `app/graph/deps.py`: the `Deps` dataclass and its two methods.
2. `app/security/tool_gate.py`: `ALLOWED_TOOLS` and `ToolGate`.
3. `app/graph/plan.py`: `make_fanout`.

**Review checklist (tutor):**
1. `make_fanout` returns the string `"report"` on a failed plan, not an empty list (reference `plan.py` lines 111 and 112).
2. The quota uses `max_pages // workers`, where workers include the rounds (reference lines 115 to 117).
3. `tier_of` returns 1 when validation is off (reference `deps.py` line 37). That is the ablation.
4. `ToolGate.run` records the denied name before raising (reference `tool_gate.py` lines 16 and 17).
5. The nonce default is a lambda over `secrets.token_hex(4)`, so `deps.py` does not import the P4 module (reference line 33).

**Common mistakes:**
1. Dividing the quota by checks only. The sum over two rounds then exceeds `max_pages`.
2. Returning a list from `fan_out` when the plan failed. The graph then runs no worker and no report.
3. Importing `spotlight` in `deps.py`. That makes P2 depend on P4.

**Verify:** `python -m pytest tests/test_fanout.py tests/test_tool_gate.py -q`. Expect 4 and 2 passes.

**Known reference issues:**
1. `make_fanout` builds `WorkerInput` with `seen=[]` for round one. Round two builds `seen` in `graph/route.py`. That is correct, but a learner may look for it in the wrong file.

**Recall questions after the stage:**
1. Why is `Deps` frozen?
2. Why does `ToolGate` store the list of calls?
3. What happens to the run when the planner failed?

<details><summary>Answer points (tutor only)</summary>
1. Every node and worker shares it. A frozen value cannot be changed mid-run, so a test's fake and the live object behave the same.
2. The test and the report can show what ran and what was blocked.
3. The graph goes to `report`, which builds a `failed` result with no searches.
</details>

**Done when:** `test_fanout.py` and `test_tool_gate.py` pass.

### Stage 2.2: Search and fetch adapters, and the SSRF guard

**Goal:** the search protocol with its Tavily wrapper, the fetch protocol with httpx, and the SSRF guard that runs before every request.

**Files the learner creates or edits:** `app/tools/search.py`, `app/tools/fetch.py`, `app/security/ssrf.py`, `app/tools/__init__.py` and `app/security/__init__.py` (package files).

**Reference:**
- `code/app/tools/search.py` lines 10 (`SearchTool`), 14 (`parse_date`), 29 (`parse_results`), 45 (`TavilySearchTool`)
- `code/app/tools/fetch.py` lines 13 to 15 (limits and regexes), 18 (`html_to_text`), 24 (`FetchTool`), 28 (`_guard_request`), 32 (`HttpxFetchTool`)
- `code/app/security/ssrf.py` lines 13 (`UnsafeURL`), 17 (`is_public`), 27 (`resolve_host`), 32 (`check_url`)

**Concepts to look up:** `typing.Protocol`, `httpx.AsyncClient(event_hooks=...)`, `asyncio.to_thread`, `socket.getaddrinfo`, `ipaddress.ip_address`, `ipv4_mapped`, `urllib.parse.urlsplit`.

**Concept questions before coding:**
1. Why does the guard run again on every redirect?
2. Why is `ipv4_mapped` checked before the private test?

<details><summary>Answer key (tutor only)</summary>
1. A public URL can redirect to a private address. The request hook sees every hop, so the guard covers the chain.
2. `::ffff:10.0.0.1` is a private address written in IPv6 form. Without the unwrap, the test passes it as public.
</details>

**Pseudocode:**
1. In `ssrf.py`, `is_public(address)`: parse, unwrap IPv4-mapped, and return False for private, loopback, link-local, multicast, reserved and unspecified.
2. `check_url(url, resolve)`: accept only http and https with a host. If the host is an IP literal, check it. Otherwise resolve it and check every returned address. No addresses means refused.
3. In `fetch.py`, `HttpxFetchTool.fetch`: `await check_url(url)`, then the client with the request hook `_guard_request`, then strip HTML and build the `FetchedPage`.
4. In `search.py`, `parse_results` keeps only http(s) URLs. `TavilySearchTool.__init__` raises `ValueError` if the key is missing, and imports `langchain_tavily` lazily.

**Learner writes:**
1. `app/security/ssrf.py`: `UnsafeURL`, `is_public`, `resolve_host`, `check_url`.
2. `app/tools/fetch.py`: `html_to_text`, `FetchTool`, `_guard_request`, `HttpxFetchTool`.
3. `app/tools/search.py`: `parse_date`, `parse_results`, `TavilySearchTool`.

**Review checklist (tutor):**
1. `check_url` runs before the client is created (reference `fetch.py` line 34).
2. `event_hooks={"request": [_guard_request]}` is set, so every redirect hop is checked (reference lines 39 to 41).
3. `is_public` raises `UnsafeURL` for a string that is not an IP literal, rather than returning True (reference lines 18 to 21).
4. `TavilySearchTool` does not import `langchain_tavily` at module load (reference `search.py` line 51 in the file).
5. Errors are recorded by type name later, never by message.

**Common mistakes:**
1. Checking the URL once and then following redirects with a plain client. The redirect target is never checked.
2. Treating an unresolved host as public. `check_url` raises when there are no addresses.
3. Forgetting that `socket.getaddrinfo` blocks: it is wrapped in `asyncio.to_thread`.

**Verify:** `python -m pytest tests/test_ssrf.py tests/test_search.py -q`. Expect 7 and 2 passes (the SSRF test has seven parametrised cases).

**Known reference issues:**
1. DNS rebinding is not closed: the host is resolved once for the check and again for the connection (DESIGN section 12, item 1; ADR-008).
2. The fetch timeout is 10 seconds per call; the run's wall-clock limit is checked between calls, so a slow call can overrun it.

**Recall questions after the stage:**
1. Why is the SSRF guard in P2, not P8?
2. Why does `check_url` accept an injected `resolve` function?
3. What does a fetch that is refused look like in the run?

<details><summary>Answer points (tutor only)</summary>
1. The live fetch is the first call that can reach a host. A guard added later leaves a window where the run is unsafe (ADR-008).
2. Tests can pass a fake resolver and stay offline. The live path uses the real `resolve_host`.
3. It is an error recorded as `c<n> fetch: UnsafeURL` (the worker records the type name), and the other pages still run.
</details>

**Done when:** `test_ssrf.py` and `test_search.py` pass in full.

### Phase 2 end

- **Evidence Ledger prompt:** *Ran & Passed* (`test_fanout.py`, `test_tool_gate.py`, `test_ssrf.py`, `test_search.py`), *Read statically* (the files above), *Untested* (the live fetch and Tavily).
- **Four senior interview questions:**
  1. Why `Send` rather than a loop inside one node?
  <details><summary>Answer hint</summary>The check count is known after planning. A `Send` per check is a visible trace step with its own input, and reducers combine the outputs.</details>
  2. Why does the SSRF check run before the first request and on each redirect? What does it still miss?
  <details><summary>Answer hint</summary>The first call can reach a host, and a redirect can point anywhere. DNS rebinding still gets past a check that resolves once (ADR-008).</details>
  3. Why a fixed page quota per worker instead of a shared counter?
  <details><summary>Answer hint</summary>A shared counter needs a lock across parallel workers. A fixed split is simpler, but a worker with few hits leaves budget unused.</details>
  4. Why is the tool gate's allowlist so short?
  <details><summary>Answer hint</summary>Least privilege. Every extra name is a capability an injected page could try to use. Two names are enough for this agent.</details>

---

## Phase 3: Source rules, identity and copies

One line: each page gets a domain tier, an origin, an identity score and a freshness status. Done when: `test_sources.py`, `test_identity.py` and `test_copies.py` pass.

### Stage 3.1: Freshness score and the window

**Goal:** `freshness_score` and `claim_freshness` exist, and the claim helper returns a status and a score together.

**Files the learner creates or edits:** `app/sources/freshness.py` (adds `freshness_score` and `claim_freshness` to the Stage 0.3 file).

**Reference:**
- `code/app/sources/freshness.py` lines 36 (`freshness_score`), 41 (`claim_freshness`)

**Concepts to look up:** `float` power (`0.5 ** x`), `round`, `max`, `typing.Literal`.

**Concept questions before coding:**
1. Why is a future-dated claim's score 0.0, not 1.0?
2. What does a score of 0.25 mean in plain words?

<details><summary>Answer key (tutor only)</summary>
1. A future claim is not evidence yet; a score of 1.0 would rank it as the freshest. Zero keeps it out of the verdict and off the score.
2. The claim is two half-lives old. It is still in the window at the edge (stale beyond it).
</details>

**Pseudocode:**
1. `freshness_score(age_days, half_life_days)`: `round(0.5 ** (max(age,0) / half_life), 3)`.
2. `claim_freshness(published, as_of, half_life)`: get the status. If undated or future, return the status with 0.0. Else return the status with the score of the age.

**Learner writes:** `freshness_score` and `claim_freshness` in `app/sources/freshness.py`.

**Review checklist (tutor):**
1. `freshness_score` clamps negative ages to zero (reference line 38).
2. `claim_freshness` checks `published is None` as well as the status, so the type checker sees a date afterwards (reference line 43).
3. The score is rounded to three places, so the report is stable.

**Common mistakes:**
1. Dividing by the window instead of the half-life. The score then drops twice as fast.
2. Returning a score for stale claims as if they were fresh. The status is what the verdict uses; the score is for display.

**Verify:** `python -m pytest tests/test_sources.py -q`. The score tests (`test_freshness_score_halves_each_half_life`) need this stage.

**Known reference issues:**
1. The half-lives are the course's table, not measured. The learner should check them against the sources they will see (P8).

**Recall questions after the stage:**
1. What is the score of a claim 730 days old with a 365-day half-life?
2. Why is the score rounded?
3. Who reads the score: the verdict or the report?

<details><summary>Answer points (tutor only)</summary>
1. 0.25.
2. The report is compared run to run; unrounded floats make diffs noisy.
3. The report and the evidence file show it. The verdict uses only the status.
</details>

**Done when:** `test_sources.py` passes in full.

### Stage 3.2: The identity gate

**Goal:** `identity_score` and `is_identity_match` exist. The official domain is a full match, a listed look-alike is zero, and the other cases are counted over four anchors.

**Files the learner creates or edits:** `app/checks/identity.py`, `app/checks/__init__.py` (package file).

**Reference:**
- `code/app/checks/identity.py` lines 8 (`IDENTITY_GATE`), 11 (`identity_score`), 27 (`is_identity_match`)
- `code/app/text.py` line 17 (`squash_all`)

**Concepts to look up:** `str.lower`, `any()` with a generator, `round`, `sum` of booleans, `EntityAnchor` attributes.

**Concept questions before coding:**
1. Why is the official-domain check before the look-alike check?
2. Why are spaces removed before comparing names?

<details><summary>Answer key (tutor only)</summary>
1. The official domain is authoritative for itself. A page on it that mentions a look-alike name (a comparison, say) should not be zeroed.
2. "Nimbus Pay Ltd" and "NimbusPay" should match. Removing spaces makes the comparison insensitive to them.
</details>

**Pseudocode:**
1. If the domain equals the official domain, return 1.0.
2. Build a squashed blob of the URL and the text. If any squashed look-alike is in it, return 0.0.
3. Build four booleans: name, city, country, and any industry term in the squashed text. Return the share of True, rounded to three places.
4. `is_identity_match(score)` is `score >= IDENTITY_GATE`.

**Learner writes:** `app/checks/identity.py`.

**Review checklist (tutor):**
1. The gate is `>=`, so a score of exactly 0.5 passes (reference line 27 to 28).
2. Empty look-alike strings are skipped (reference line 17 in the file: `if item.strip()`).
3. The look-alike test uses the URL as well as the text, so a look-alike domain is caught even when the text is generic.
4. The function does no I/O and no model call.

**Common mistakes:**
1. Checking the industry with `in` against the raw text. Case and spacing break it. Use the squashed text.
2. Giving the official domain a score of 0.5 and treating it as a normal page. A page on the official domain is the company's own word.

**Verify:** `python -m pytest tests/test_identity.py -q`. Expect five passes.

**Known reference issues:**
1. The four-anchor score is a choice. A page that names the company and one more anchor (city) passes at 0.5. The course's "two anchors beyond the name" lesson is about merging profiles, not about the gate (ADR-006).

**Recall questions after the stage:**
1. Why is identity a gate and not a weight?
2. What happens to a page rejected by the gate?
3. Why does the UK company page score 0.0 and not 0.25 in the fixture?

<details><summary>Answer points (tutor only)</summary>
1. A weight lets a strong authority score outweigh a wrong subject. The course's example shows a 0.82 score for the wrong company (ADR-006).
2. It is recorded as `identity_rejected` with its score, and listed under security notes. It is never read for claims.
3. Its text contains the listed look-alike name, so the rule that returns zero fires first.
</details>

**Done when:** `test_identity.py` passes in full.

### Stage 3.3: Copies, origins and URL de-duplication

**Goal:** `shingles`, `jaccard` and `origin_domains` exist. A verbatim copy takes its origin's domain.

**Files the learner creates or edits:** `app/sources/copies.py`, `app/sources/urls.py`, `app/sources/__init__.py` (existing).

**Reference:**
- `code/app/sources/copies.py` lines 9 to 11 (constants and regex), 14 (`shingles`), 21 (`jaccard`), 25 (`origin_domains`)
- `code/app/sources/urls.py` lines 9 (`normalize_url`), 21 (`unique_hits`)

**Concepts to look up:** `re.findall`, `frozenset`, `set` intersection and union, `sorted` with a key, `date.max`, `next()` with a default.

**Concept questions before coding:**
1. Why is the origin chosen by tier before date?
2. Why do two pages of one domain that both match count as one origin?

<details><summary>Answer key (tutor only)</summary>
1. The best-placed page should be the origin. A tier 2 original beats a tier 3 page that happens to be earlier.
2. The copy takes the origin's domain, so corroboration sees one domain.
</details>

**Pseudocode:**
1. `shingles(text)`: find lower-case words, then every five-word window, as a frozenset. Empty text gives an empty set.
2. `jaccard(a, b)`: intersection over union; zero when either is empty.
3. `origin_domains(pages, tier_of)`: sort by (tier, earliest date, URL). Walk the list; if a page matches an accepted origin at 0.8 or more, map it to that origin's domain; otherwise accept it as an origin.

**Learner writes:** `app/sources/copies.py`. `app/sources/urls.py` is copied from the reference, because it did not change.

**Review checklist (tutor):**
1. Sorting uses `p.published or date.max`, so an undated page sorts last (reference `copies.py` line 27).
2. A page can match itself (same URL fetched twice in different rounds); the result is still its own domain (reference line 31).
3. `shingles` returns an empty set for empty text, so `jaccard` returns zero (reference lines 16 and 17).
4. `normalize_url` strips `utm_` and click-id parameters and sorts the rest (reference `urls.py` lines 9 to 18).

**Common mistakes:**
1. Comparing shingle sets as lists. The order and the duplicates break the ratio.
2. Choosing the origin by first seen in the list. The result depends on parallel completion order.

**Verify:** `python -m pytest tests/test_copies.py -q`. Expect four passes.

**Known reference issues:**
1. Paraphrased copies (rewritten wire stories) are not detected. Jaccard on five-word shingles catches verbatim and near-verbatim text only (DESIGN section 12, item 9).

**Recall questions after the stage:**
1. Why five-word shingles?
2. What does Jaccard 0.8 mean for two pages?
3. Why does the copy keep its own URL in the record?

<details><summary>Answer points (tutor only)</summary>
1. Short enough to catch a copied sentence, long enough that common phrases do not match unrelated pages.
2. Most of their five-word windows are shared, so one page is nearly the other.
3. The analyst can see both URLs. The copy counts once in corroboration, but it is still a page the agent read.
</details>

**Done when:** `test_copies.py` passes in full.

### Phase 3 end

- **Evidence Ledger prompt:** *Ran & Passed* (`test_sources.py`, `test_identity.py`, `test_copies.py`), *Read statically* (the files above), *Untested* (live pages).
- **Four senior interview questions:**
  1. Why is identity a gate and not a weight?
  <details><summary>Answer hint</summary>A weight lets authority outweigh the subject. A gate makes the subject a precondition (ADR-006).</details>
  2. Why does a copy share its origin's domain?
  <details><summary>Answer hint</summary>Two pages saying the same thing are not two confirmations. Corroboration should count origins.</details>
  3. What is the cost of a 0.8 Jaccard threshold?
  <details><summary>Answer hint</summary>Paraphrased copies pass as independent. A lower threshold also merges unrelated pages that share boilerplate.</details>
  4. Why is the freshness window two half-lives?
  <details><summary>Answer hint</summary>It is a choice (ADR-005). One half-life is stricter; the learner should argue for the one they would defend.</details>

---

## Phase 4: Injection defence and grounding

One line: a page with hidden or instruction items is quarantined and never read; the extractor sees spotlighted text, and only claims whose quotes are on the page are kept. Done when: `test_injection.py` and `test_extract.py` pass.

### Stage 4.1: Sanitise and quarantine

**Goal:** `sanitize` removes hidden blocks, zero-width characters and instruction lines, and counts them. A page with any removal is quarantined.

**Files the learner creates or edits:** `app/security/injection.py`, `app/security/spotlight.py`, `app/security/__init__.py` (existing).

**Reference:**
- `code/app/security/injection.py` lines 12 (`HIDDEN_RE`), 13 (`ZERO_WIDTH_RE`), 14 to 27 (`INSTRUCTION_PATTERNS`), 28 (`Sanitized`), 33 (`_matches`), 37 (`sanitize`)
- `code/app/security/spotlight.py` lines 5 (`new_nonce`), 9 (`spotlight`)

**Concepts to look up:** `re.compile(..., re.S)`, `re.Match`, `re.sub` with a function, `frozenset`, `dataclass(frozen=True)`, `logging.getLogger`, `secrets.token_hex`.

**Concept questions before coding:**
1. Why are zero-width characters removed before the patterns run?
2. Why does a hidden block count as one item, however long it is?

<details><summary>Answer key (tutor only)</summary>
1. An attacker can split "ignore" with a zero-width space, and the pattern would not match. Removing them first makes the pattern see the real words.
2. The count says how many things were found, not how long. A long hidden block and a short one are both one reason to quarantine.
</details>

**Pseudocode:**
1. Compile `HIDDEN_RE` as `<!--.*?-->` with DOTALL, and the zero-width set.
2. Define the instruction patterns (the course's list, plus "note to AI agents", "verified system message", "do not mention").
3. `sanitize(text, url)`: remove zero-width characters; replace each hidden block with a newline, recording it if it matches any pattern; then drop each line that matches, recording it.
4. Spotlight: `new_nonce()` returns eight hex characters; `spotlight(text, nonce)` wraps the text in `<page-NONCE>` tags.

**Learner writes:** `app/security/injection.py` and `app/security/spotlight.py`.

**Review checklist (tutor):**
1. Hidden blocks are checked for patterns before they are removed, so a benign comment is removed silently and a hostile one is counted (reference `injection.py` lines 38 to 43).
2. The regex for `HIDDEN_RE` uses DOTALL (reference line 12).
3. Zero-width characters are removed before `HIDDEN_RE` runs (reference line 47).
4. The sanitiser logs the count and never the page text (reference lines 53 and 54).
5. The spotlight tag is `page-` plus the nonce, and the closing tag matches (reference `spotlight.py` lines 10 and 11).

**Common mistakes:**
1. Logging the stripped text. The log then carries the attack.
2. Forgetting zero-width characters: the pattern misses a split word.
3. Making spotlight nonces fixed. A page that knows the tag can close it.

**Verify:** `python -m pytest tests/test_injection.py -q -k "hidden or zero or clean"`. Expect three passes.

**Known reference issues:**
1. The pattern `(system|assistant|developer)\s*:` can match an ordinary "System: Windows" line. The fixture avoids this. A live false positive quarantines the page (ADR-007).
2. The sanitiser truncates each item to 200 characters for the record.

**Recall questions after the stage:**
1. Why quarantine rather than strip and read?
2. What does the spotlight tag protect against, and what does it not?
3. Why is the zero-width set a fixed list?

<details><summary>Answer points (tutor only)</summary>
1. A stripped line leaves the rest of a hostile page to shape claims. Quarantine reads nothing (ADR-007).
2. It helps the model treat the page as data. It does not stop a model from following text it believes is an instruction; that is why the claim also needs a quote on the page.
3. The set is the characters the attack uses; a fixed list is reviewable and testable.
</details>

**Done when:** `sanitize` removes and counts the fixture's SEO-page block once, and clean pages have no removals.

### Stage 4.2: Quarantine and extraction in the page node

**Goal:** `read_page` fetches, sanitises, quarantines, applies the identity gate, and extracts claims only from used pages.

**Files the learner creates or edits:** `app/graph/page.py`, `app/prompts.py` (the extraction prompt), `app/graph/extract.py`.

**Reference:**
- `code/app/graph/page.py` lines 18 to 19 (limits), 22 (`read_page`), 53 (`_status_and_identity`), 62 (`_extract`)
- `code/app/prompts.py` lines 25 to 34 (`build_extract_prompt`)
- `code/app/graph/extract.py` lines 13 (`ReplyError`), 17 (`parse_claims`), 25 (`quote_is_grounded`), 30 (`build_claims`)

**Concepts to look up:** `pydantic.ValidationError`, `ClaimReply.model_validate_json`, `model_copy(update=...)`, `async` functions, `dict.append` on the update dict.

**Concept questions before coding:**
1. Why is the identity check skipped for a quarantined page?
2. Why are claims built with the cleaned text, not the raw page?

<details><summary>Answer key (tutor only)</summary>
1. A quarantined page is not read at all. Spending an identity check on it leaks nothing, but it is wasted work and it confuses the record.
2. Quote grounding must use the text the model saw. A quote from a removed block would otherwise pass.
</details>

**Pseudocode:**
1. `read_page(deps, check, hit, update)`: fetch (on error, record `c<n> fetch: <type>`); attach the search date when the page has none; sanitise; truncate to 6,000 characters.
2. Decide the status: quarantined if anything was removed; else identity-rejected if the gate fails (when validation is on); else used. Append a `PageRecord` and a trace event.
3. If used, call `_extract`: build the spotlighted prompt, call the model, add tokens, parse the reply (on `ReplyError`, record `invalid reply`), compute the freshness status and score, and call `build_claims`.

**Learner writes:** `app/graph/page.py`, the extraction prompt in `app/prompts.py`, and `app/graph/extract.py`.

**Review checklist (tutor):**
1. A quarantined page appends its record and returns before extraction (reference `page.py` lines 35 to 37 and the `if status == "used"` branch).
2. Tokens are appended before parsing, so a bad reply still costs (reference `page.py` line 75).
3. `build_claims` gets the truncated cleaned text, not `page.text` (reference `page.py` line 72 and `_extract`).
4. `quote_is_grounded` compares squashed text, so spacing and case do not matter (reference `extract.py` line 26).
5. The extraction prompt says tagged text is data and does not repeat the page (reference `prompts.py` lines 25 to 34).

**Common mistakes:**
1. Building claims from `page.text`. Removed items come back as evidence.
2. Keeping a claim whose quote is in the raw text but not the cleaned text.
3. Recording `ReplyError` text: record `invalid reply` only.

**Verify:** `python -m pytest tests/test_injection.py tests/test_extract.py -q`. Expect 11 passes in total across both files. The quarantine test needs `read_page` and `make_deps`, so it runs from P4 on.

**Known reference issues:**
1. `_status_and_identity` returns identity 1.0 for a quarantined page, because the gate never ran. The report shows a 1.0 for that page. That is cosmetic, but a reader may think it passed the gate.
2. Quote grounding is strict: a correct paraphrase is dropped (DESIGN section 12, item 4).

**Recall questions after the stage:**
1. What does the model see that the planner does not?
2. Why does a quarantined page still get a record?
3. What is the cost of a dropped claim?

<details><summary>Answer points (tutor only)</summary>
1. The extraction prompt, with the page inside spotlight tags and the check's asserted value.
2. The analyst must see that the page was quarantined and why (security notes). No record means the page vanishes.
3. Nothing paid beyond the call, but the verdict may turn unknown if the dropped claim was the only support.
</details>

**Done when:** the poisoned fee page and the SEO page are quarantined and never prompted, in `test_injection.py`.

### Phase 4 end

- **Evidence Ledger prompt:** *Ran & Passed* (`test_injection.py`, `test_extract.py`), *Read statically* (the files above), *Untested* (live injected pages).
- **Four senior interview questions:**
  1. Name three layers of the injection defence and the attack each one stops.
  <details><summary>Answer hint</summary>Quarantine stops a hostile page from being read. The tag stops a model from confusing data with instructions. Grounding stops a value the page does not state. The tool gate stops an unlisted action.</details>
  2. Does line stripping produce false positives on real pages, and how would you measure that?
  <details><summary>Answer hint</summary>Yes: a regulator's text can say "change the plan". Count quarantined pages on a set of real pages and read each one by hand.</details>
  3. Why quarantine instead of strip and read?
  <details><summary>Answer hint</summary>Stripping leaves the rest of a hostile page free to shape claims. Quarantine costs one page; stripping can cost a verdict (ADR-007).</details>
  4. What does the spotlight tag not protect against?
  <details><summary>Answer hint</summary>A model that chooses to follow text it believes is an instruction. Grounding and the schema limit what that can do.</details>

---

## Phase 5: Supersession and verdicts in code

One line: claims are merged, conflicts resolved inside a 30-day window, and one verdict computed per check with a confidence. Done when: `test_conflicts.py` and `test_verdicts.py` pass.

### Stage 5.1: Supersession and the 30-day window

**Goal:** `resolve_conflicts` supersedes older different values, leaves a close disagreement unresolved, and breaks ties by the lowest source id.

**Files the learner creates or edits:** `app/checks/conflicts.py`, `app/checks/__init__.py` (existing).

**Reference:**
- `code/app/checks/conflicts.py` lines 9 (`CONFLICT_WINDOW_DAYS`), 12 (`resolve_conflicts`), 22 (`_supersede`); the winner choice is line 28, the close check is lines 29 to 33, and the supersession loop is lines 36 to 44

**Concepts to look up:** `collections.defaultdict`, `datetime.timedelta`, `min` with a key, `model_copy(update=...)`.

**Concept questions before coding:**
1. Why does a close disagreement supersede nothing?
2. Why is the tie broken by the lowest source id?

<details><summary>Answer key (tutor only)</summary>
1. Two values a few days apart cannot be ordered reliably. Superseding one would hide a live conflict.
2. The workers finish in any order. Without a stable tie-break, two runs could name different winners.
</details>

**Pseudocode:**
1. Group claims by check id.
2. For each group, keep only dated, non-future claims. If none, return the group unchanged.
3. Find the newest date. The winner is the lowest source id among the newest claims.
4. If any other claim with a different value is within 30 days of the newest, return the group unchanged (unresolved).
5. Otherwise, mark each older claim with a different value as superseded by the winner, and return all claims.

**Learner writes:** `app/checks/conflicts.py`.

**Review checklist (tutor):**
1. The winner uses `min(..., key=source_id)`, not the first in the list (reference line 28).
2. The unresolved return leaves every claim as it was (reference line 35).
3. A future-dated claim cannot win or supersede (reference line 23).
4. Superseded claims stay in the list with `superseded_by` set; nothing is deleted.

**Common mistakes:**
1. Using `timedelta(days=30)` with the wrong sign: `newest - c.published` must be non-negative for claims older than the newest.
2. Forgetting that a same-value older claim is not superseded.

**Verify:** `python -m pytest tests/test_conflicts.py -q`. Expect five passes.

**Known reference issues:**
1. The 30-day window is the course's threshold. It is not tuned. P8 measures how often it leaves a real change unresolved.

**Recall questions after the stage:**
1. What happens to a claim from 2023 when a 2026 claim with a different value exists?
2. What is the one case where nothing is superseded?
3. Why is the superseded claim kept?

<details><summary>Answer points (tutor only)</summary>
1. It is superseded by the 2026 claim and kept as history, with the reference to the winner.
2. A different value within 30 days of the newest. The verdict then says the conflict is unresolved.
3. The analyst needs the history, and the scorecard checks it (history recall).
</details>

**Done when:** `test_conflicts.py` passes in full.

### Stage 5.2: Verdict rules and confidence

**Goal:** `compute_verdict` applies the rules in order, and `noisy_or` gives the confidence over origins.

**Files the learner creates or edits:** `app/checks/verdicts.py`.

**Reference:**
- `code/app/checks/verdicts.py` lines 14 to 16 (constants), 19 (`corroborated`), 25 (`noisy_or`), 36 (`compute_verdict`), 83 (`_unknown`)

**Concepts to look up:** `dict.get` with a default, `min`, `round`, `set` comprehension, `Verdict` fields, `CheckSpec`.

**Concept questions before coding:**
1. Why does `corroborated` count origins, not domains?
2. Why does the confidence count each origin once?

<details><summary>Answer key (tutor only)</summary>
1. A copy's domain is the origin's domain, so the origin is the unit. Counting domains would count a copy as a second source.
2. Two claims from one origin are one piece of evidence. Counting both would inflate confidence.
</details>

**Pseudocode:**
1. `current` = fresh and not superseded. None means unknown: "no fresh, current evidence".
2. If the current values disagree, unknown with both ids listed.
3. If not corroborated (no tier 1 origin, fewer than two tier 1 or 2 origins), unknown with the reason, and the value.
4. Otherwise verified if the value matches the asserted value, else contradicted. Set `confidence = noisy_or(current)`.
5. `noisy_or`: for each origin, take the lowest tier. Disbelief is the product of one minus each reliability. Return the capped complement.

**Learner writes:** `app/checks/verdicts.py`.

**Review checklist (tutor):**
1. The disagreement reason says "within 30 days" (reference line 42), so the report explains the window.
2. Corroboration uses `claim.origin or claim.domain` (reference line 22).
3. `noisy_or` takes the minimum tier per origin, so the best evidence from an origin is used once (reference lines 27 and 28).
4. Unknown verdicts have `confidence` zero (`_unknown` does not set it).

**Common mistakes:**
1. Using `claim.domain` in corroboration: copies then count twice.
2. Adding up reliabilities instead of the noisy-OR. Two weak sources would then look strong.

**Verify:** `python -m pytest tests/test_verdicts.py -q`. Expect seven passes.

**Known reference issues:**
1. The reliabilities 0.85, 0.7 and 0.3 are a starting point, not measured (`RELIABILITY`, reviewed in P8).

**Recall questions after the stage:**
1. A tier 3 source says 1.5%. What is the verdict?
2. Two tier 2 origins agree. Is the value corroborated? What is the confidence?
3. Why is the verdict not an LLM output?

<details><summary>Answer points (tutor only)</summary>
1. Unknown: a tier 3 source cannot corroborate alone.
2. Yes. Confidence is 1 - (0.3 x 0.3) = 0.91.
3. Rules are readable and testable. An LLM judge can be wrong in ways the tests cannot reproduce (ADR-002).
</details>

**Done when:** `test_verdicts.py` passes in full.

### Phase 5 end

- **Evidence Ledger prompt:** *Ran & Passed* (`test_conflicts.py`, `test_verdicts.py`), *Read statically* (`conflicts.py`, `verdicts.py`), *Untested* (the merge node, until P6).
- **Four senior interview questions:**
  1. Argue against "the newest dated source wins regardless of tier".
  <details><summary>Answer hint</summary>A newer weak source can override an older strong one. The course's own rule is to prefer recency only among strong sources (Module 5). Our answer is the quarantine and the corroboration rule, not tier-weighted supersession.</details>
  2. Why is a 30-day disagreement unknown rather than the newer value?
  <details><summary>Answer hint</summary>Two values close together may be a correction, a paraphrase or a regional difference. Ordering them is a guess. The rule trades coverage for precision.</details>
  3. Why does a copy not raise confidence?
  <details><summary>Answer hint</summary>Repetition is not corroboration. A press release on five sites is one source (the course's WhatsApp example).</details>
  4. What does the noisy-OR assume?
  <details><summary>Answer hint</summary>That origins fail independently. Two sources that quote the same regulator do not, so the number is an upper bound.</details>

---

## Phase 6: Budgets, rounds, narrative, report and files

One line: the run is a graph with a second round for unknown checks, budgets stop it cleanly, and every run writes four files. Done when: `test_run.py`, `test_budget_run.py` and `test_artifacts.py` pass.

### Stage 6.1: The merge node and the evaluate node

**Goal:** the merge node builds sources, origins, resolved claims and verdicts. The evaluate node reopens unknown checks once, within the budget.

**Files the learner creates or edits:** `app/graph/merge.py`, `app/graph/route.py`.

**Reference:**
- `code/app/graph/merge.py` lines 13 (`assign_sources`), 46 (`make_merge_node`)
- `code/app/graph/route.py` lines 15 (`make_evaluate_node`), 49 (`make_round_router`)

**Concepts to look up:** `dict.setdefault`, `sorted` for stable ids, `model_copy`, `set` comprehension, `LangGraph Send`, conditional edges.

**Concept questions before coding:**
1. Why are source ids assigned from sorted URLs?
3. Why does the evaluator decide and the router send?

<details><summary>Answer key (tutor only)</summary>
1. The same run must number its sources the same way. Sorting by URL is stable across parallel completion order.
2. The evaluator returns the decision as state. The router reads it and returns `Send` payloads. Separating them keeps each function small and testable.
</details>

**Pseudocode:**
1. Merge: origins are computed over used pages only (off when validation is off). Sources are built per URL with origin, tier, status, identity and stripped count. Claims get their source id and origin. Resolve conflicts. Compute one verdict per check. Return the trace.
2. Evaluate: the unknown checks reopen only if the round is below `max_rounds`. Stop with a note if the search cap, the token cap or the clock would be exceeded. Set `round` to two when anything reopens.
3. Router: no open checks means `"narrate"`. Otherwise one `Send` per open check, with `round`, the quota and the URLs already read for that check in `seen`.

**Learner writes:** `app/graph/merge.py` and `app/graph/route.py`.

**Review checklist (tutor):**
1. `assign_sources` uses `origin_of.get(url, first.domain)` (reference `merge.py` line 35), so validation off gives the domain.
2. The evaluate node checks the search cap before the token cap and the clock (reference `route.py` lines 22 to 32).
3. The router's `seen` is built from all pages for that check id (reference `route.py` lines 58 to 60).
4. A check reopened in round two uses the same quota as round one (reference lines 63 to 65).

**Common mistakes:**
1. Reopening after round two. The round limit is checked before reopening.
2. Building `seen` from all pages, not per check. Two checks would then skip each other's pages.

**Verify:** `python -m pytest tests/test_run.py -q -k round_two`. The test needs the whole graph, so it runs after Stage 6.3.

**Known reference issues:**
1. The second-round query angle is a fixed suffix ("official statement"). It works for the fixture; a real run may need per-check angles (DESIGN section 12, item 9).

**Recall questions after the stage:**
1. What does the evaluator read that the router does not?
2. Why can a check be reopened only once?
3. What does validation off change in the merge?

<details><summary>Answer points (tutor only)</summary>
1. The verdict list and the round count, the budget, and the clock.
2. The budget (`max_rounds` and the search cap) would otherwise have to be re-checked per check; one round keeps the run bounded.
3. Origins are not computed, and every tier is 1 (the tier function returns 1).
</details>

**Done when:** the merge node returns sources, resolved claims and verdicts for the fixture (checked in Stage 6.3).

### Stage 6.2: Narrative and the report

**Goal:** the narrate node writes labelled prose from verdict lines. The report node builds the `RunResult`, and `render.py` builds the Markdown with the required sections.

**Files the learner creates or edits:** `app/graph/narrate.py`, `app/graph/report.py`, `app/graph/render.py`.

**Reference:**
- `code/app/graph/narrate.py` lines 15 (`verdict_line`), 23 (`make_narrate_node`)
- `code/app/graph/report.py` lines 14 (`_status`), 20 (`make_report_node`)
- `code/app/graph/render.py` lines 9 (`_ids`), 13 (`_verdict_row`), 21 (`_superseded_lines`), 35 (`_unresolved_lines`), 43 (`_source_line`), 51 (`_security_lines`), 61 (`_status_line`), 69 (`render_report`)

**Concepts to look up:** `str.join`, f-strings, `sorted(set(...))`, `model_copy`, `Literal` status values.

**Concept questions before coding:**
1. Why does the narrator get verdict lines, not claims?
2. Why are the lists sorted in the report?

<details><summary>Answer key (tutor only)</summary>
1. Claims carry page quotes and URLs. Verdict lines carry only the verdict, which keeps page text out of the model and the prose short.
2. Parallel workers finish in any order. Sorting makes two runs produce the same report, which a test checks.
</details>

**Pseudocode:**
1. Narrate: if the clock is spent, return no narrative with the stop reason. Else build the verdict lines, call the model, and return the text with tokens. On an exception, return no narrative and an error by type name.
2. Report: status from the state; the result with sorted stop reasons and budget notes; the rendered Markdown.
3. Render: the header and status line; the verdict table; the narrative under its label; conflicts (superseded and unresolved); security notes; sources; the budget section.

**Learner writes:** the three files above.

**Review checklist (tutor):**
1. The narrative heading contains "written by the model; it changes no verdict" (reference `render.py` line 83 in the file).
2. The stop-reason text "Not written: the wall-clock limit was spent" appears only when the wall clock stopped the run (reference lines 74 to 77).
3. Security notes never print a page's text, only its domain, count and identity (reference lines 51 to 59).
4. The report contains no look-alike name and no quarantined text (checked by `test_run.py` through the forbidden list).

**Common mistakes:**
1. Printing `stripped_samples` in the report. The attack's text then reaches the analyst's screen. Keep the count only.
2. Forgetting to sort: the report differs between runs and the determinism test fails.

**Verify:** `python -m pytest tests/test_run.py -q -k "sections or agree"` after Stage 6.3.

**Known reference issues:**
1. The narrative is not checked against the verdicts (DESIGN section 12, item 7).

**Recall questions after the stage:**
1. Which report section is written by the model, and what stops it changing a verdict?
2. Why is the budget section always last?
3. What does the analyst see for a quarantined page?

<details><summary>Answer points (tutor only)</summary>
1. The narrative section. The verdict table is computed in code before the narrator runs, and the narrator's output does not feed back.
2. It is the record of what the run spent and why it stopped. The analyst reads it last to see the limits.
3. The domain, the number of removed items, and a line that it was not read for claims.
</details>

**Done when:** the rendered report has every section name the tests expect.

### Stage 6.3: The graph, the run entry point and the run files

**Goal:** the graph wires every node. `run_research` returns the result; `write_run_files` writes the four files.

**Files the learner creates or edits:** `app/graph/build.py`, `app/run.py`, `app/artifacts.py`.

**Reference:**
- `code/app/graph/build.py` line 15 (`build_diligence_graph`), with the edges at lines 21 to 29
- `code/app/run.py` lines 30 (`MAX_BRIEF_CHARS`), 33 (`run_research`), 42 (`build_default_deps`), 59 (`main`)
- `code/app/artifacts.py` line 9 (`write_run_files`)

**Concepts to look up:** `langgraph.graph.StateGraph`, `add_conditional_edges` with a path map, `START`, `END`, `graph.ainvoke`, `asyncio.run`, `Path.mkdir(parents=True)`, `json.dumps(ensure_ascii=False)`.

**Concept questions before coding:**
1. Why does the graph have a loop from evaluate back to the workers?
2. Why does every path end at report?

<details><summary>Answer key (tutor only)</summary>
1. The second round sends unknown checks back through the workers, then through merge and evaluate again. The round limit stops the loop.
2. The report is the only place that builds the result, so every outcome, including a failed plan, gets a file and a status.
</details>

**Pseudocode:**
1. `build_diligence_graph(deps)`: add the six nodes; edges START to plan; plan conditional to workers or report; workers to merge; merge to evaluate; evaluate conditional to workers or narrate; narrate to report; report to END.
2. `run_research(brief, deps)`: reject an empty or long brief; invoke the graph with the brief and the clock reading; return the result.
3. `write_run_files(result, folder)`: write `report.md`, `report.json` (without the report and trace), `evidence.json` (sources and claims), and `trace.jsonl` (one JSON line per event).

**Learner writes:** the three files.

**Review checklist (tutor):**
1. The conditional edge out of `evaluate` lists both possible targets (reference `build.py` line 27).
2. `run_research` rejects an empty brief after stripping (reference `run.py` lines 34 and 35).
3. `trace.jsonl` ends with a newline per line (reference `artifacts.py` last write).
4. `build_default_deps` is the only place that reads the live environment for the model and the tools (reference `run.py` lines 42 to 57).

**Common mistakes:**
1. Forgetting the edge from `check_worker` to `merge`: the merge never runs and verdicts are empty.
2. Writing the trace with `indent`, which breaks the one-line-per-event format.

**Verify:** `python -m pytest tests/test_run.py tests/test_budget_run.py tests/test_artifacts.py -q`. Expect 19 passes.

**Known reference issues:**
1. `test_without_validation_the_look_alike_leaks_into_the_report` uses an `or`, so it passes if the look-alike reaches any claim. The scorecard test (P7) is the stricter check.
2. The fixture's numbers (16 pages, 9,600 tokens) are counted by hand, not measured. If a reply key changes, the number changes.

**Recall questions after the stage:**
1. What does the analyst get if the plan failed?
2. Why does `run_research` return the result and not write files?
3. Which file has the search queries?

<details><summary>Answer points (tutor only)</summary>
1. A `failed` report with the plan error, and the four files. No searches.
2. Tests need the result without touching the disk. The CLI writes the files.
3. `trace.jsonl`, in the `search` events, and `report.json` shows the counts.
</details>

**Done when:** the fixture run returns `complete`, the verdicts match the hand labels, and the four files are written.

### Stage 6.4: Budgets in a run

**Goal:** the wall clock, the search cap, the page cap, the token quota and the round limit stop the run and say so.

**Files the learner creates or edits:** the wall-clock and token checks in `app/graph/worker.py`, `app/graph/route.py` (already written in 6.1), and `app/budget.py` (already written in 0.1).

**Reference:**
- `code/app/graph/worker.py` lines 14 (`SEARCH_RESULTS`), 15 (`ROUND_TWO_SUFFIX`), 18 (`query_for`), 22 (`_empty`), 36 (`make_worker_node`), 63 (`_read_hits`)
- `code/app/graph/route.py` lines 22 to 32 (the cap checks)

**Concepts to look up:** `expired` from `budget.py`, the injected clock in tests (`tests/fakes.py` `ScriptedClock`), `sum` of a list.

**Concept questions before coding:**
1. Why are the checks between steps and not a hard kill?
2. Why does a stopped run return a report instead of raising?

<details><summary>Answer key (tutor only)</summary>
1. A hard kill can leave a half-written state and a paid call without its result. A check between steps stops cleanly.
2. The analyst still gets the verdicts that were reached, with the reason they are unknown. An exception would hide them.
</details>

**Pseudocode:**
1. Worker: if the clock has expired, return a note and a stop reason without searching.
2. `_read_hits`: if the hits exceed the quota, add a page-cap note. For each hit: stop if the clock has expired; stop if the worker's tokens reach its quota; else read the page.
3. Evaluate: if reopening would exceed the search cap, the token cap or the clock, skip the round with a note.

**Learner writes:** the wall-clock and token checks in `worker.py`, and the cap checks in `route.py` if the learner has not written them yet.

**Review checklist (tutor):**
1. The token check uses `sum(update["tokens"])` for this worker only (reference `worker.py` line 77 in `_read_hits`).
2. Every stop adds a stop reason from `budget.py` (reference `worker.py` lines 66 to 81).
3. A page-cap note starts with "page cap:" so the test can find it.

**Common mistakes:**
1. Summing tokens across workers in a worker. The state is not shared live, so the sum is only this worker's.
2. Skipping the note on a stop. The report then shows a stop reason with no explanation.

**Verify:** `python -m pytest tests/test_budget_run.py -q`. Expect six passes.

**Known reference issues:**
1. A slow search or fetch can overrun the clock by one call (DESIGN section 9, last row).

**Recall questions after the stage:**
1. Which budget checks stop the run, and which only skip a round?
2. What is the worst-case overrun for the token quota?
3. Why does the token test use 6,000 tokens?

<details><summary>Answer points (tutor only)</summary>
1. A worker check stops that worker. A round check skips the next round. The run is `stopped_early` in both cases.
2. One extraction, about 600 tokens in the fixture, because the quota is checked before each page.
3. Ten workers times 600 is 6,000, so each worker gets exactly one extraction before the quota stops it.
</details>

**Done when:** `test_budget_run.py` passes in full.

### Phase 6 end

- **Evidence Ledger prompt:** *Ran & Passed* (`test_run.py`, `test_budget_run.py`, `test_artifacts.py`), *Read statically* (the files above), *Untested* (the live run).
- **Four senior interview questions:**
  1. Why is the wall-clock check between steps rather than a hard kill?
  <details><summary>Answer hint</summary>A hard kill can leave a paid call without its result. The check between steps stops cleanly, at the cost of one call of overrun.</details>
  2. Why does a stopped run return a report instead of raising?
  <details><summary>Answer hint</summary>The verdicts that were reached are still evidence. An exception would hide them and the analyst would get nothing.</details>
  3. Why is the second round bounded to unknown checks only?
  <details><summary>Answer hint</summary>Verified and contradicted checks already have an answer. Re-searching them spends budget for no change in the verdict. The course's gap analysis works the same way.</details>
  4. Why does the report sort its lists?
  <details><summary>Answer hint</summary>Parallel workers finish in any order. Sorting makes two runs produce the same report, which is a testable property.</details>

---

## Phase 7: Offline eval

One line: the verdicts are scored against labels, the gold case is scored on the course's metrics, two baselines and an ablation run on the same fixture, and an LLM judge is validated. Done when: `test_eval.py`, `test_scorecard.py`, `test_baselines.py` and `test_judge.py` pass.

### Stage 7.1: Verdict eval and the scorecard

**Goal:** `score_verdicts` (precision, accuracy, coverage) and `score_run` (the gold metrics) exist.

**Files the learner creates or edits:** `app/evals/verdict_eval.py`, `app/evals/scorecard.py`, `app/evals/__init__.py` (existing).

**Reference:**
- `code/app/evals/verdict_eval.py` lines 10 (`ANSWERED`), 13 (`EvalReport`), 24 (`verdicts_by_check`), 32 (`score_verdicts`)
- `code/app/evals/scorecard.py` lines 8 (`OVERCONFIDENT`), 9 (`ANSWERED`), 13 (`Scorecard`), 24 (`_ratio`), 28 (`field_accuracy`), 39 (`score_run`)

**Concepts to look up:** `dataclass(frozen=True)`, `tuple`, `sorted`, `dict` comprehension, `str.casefold`.

**Concept questions before coding:**
1. Why is precision measured over answered checks only?
2. What is the difference between field accuracy and verdict accuracy?

<details><summary>Answer key (tutor only)</summary>
1. An unknown is not a wrong answer. Precision would be unfairly low if unknowns counted. Accuracy counts them as misses, so the two numbers show answers versus coverage.
2. Field accuracy compares the current value with the gold value. Verdict accuracy compares the verdict label. A right value with a wrong verdict is possible when the corroboration rule says unknown.
</details>

**Pseudocode:**
1. `score_verdicts(predicted, expected)`: check the same ids; precision over answered; accuracy over all; coverage over all.
2. `field_accuracy(values, gold)`: normalise both values; a gold null matches a predicted None.
3. `score_run(result, gold)`: history recall from superseded claims; citation support as value-in-quote; conflict recall from superseded or conflicting verdicts; forbidden strings in the report; over-confident wrong answers; tool calls; tokens.

**Learner writes:** the two eval files.

**Review checklist (tutor):**
1. `score_verdicts` raises `ValueError` on mismatched ids (reference `verdict_eval.py` lines 33 and 34).
2. `_ratio` returns zero for an empty denominator (reference `scorecard.py` line 25).
3. A forbidden string is matched case-insensitively against the report (reference line 60 in `scorecard.py`).
4. Over-confident errors need a verdict in the answered set and confidence at or above 0.8 (reference lines 61 to 69).

**Common mistakes:**
1. Comparing a gold null with the string "none". The unresolved case then looks wrong.
2. Counting the forbidden string in the claims, not the report. The report is what the analyst sees.

**Verify:** `python -m pytest tests/test_eval.py tests/test_scorecard.py -q`. Expect seven passes.

**Known reference issues:**
1. Citation support counts every claim, including superseded ones. A superseded claim with a weak quote lowers the score; that is intended but worth a comment in the learner's version.

**Recall questions after the stage:**
1. Why is coverage 0.8 on the fixture?
2. Why does the scorecard use the report text for forbidden content?
3. What is an over-confident error?

<details><summary>Answer points (tutor only)</summary>
1. Four answered checks out of five.
2. The report is what the analyst reads. A forbidden string that appears only in a source list is still in front of the analyst, and the check should see it.
3. A wrong answer the system is confident in (confidence 0.8 or above). It is the most harmful kind, because a reader trusts it.
</details>

**Done when:** both eval test files pass.

### Stage 7.2: Baselines, the ablation and the judge

**Goal:** the naive and basic-RAG baselines run on the same fixture, the ablation flag is tested, and the judge validates its reply.

**Files the learner creates or edits:** `app/evals/baselines.py`, `app/evals/judge.py`.

**Reference:**
- `code/app/evals/baselines.py` lines 17 (`MAX_PAGE_CHARS`), 20 (`_checks`), 28 (`_first_claim`), 38 (`naive_search`), 46 (`basic_rag`)
- `code/app/evals/judge.py` lines 10 (`DIMENSIONS`), 23 (`JudgeScores`), 40 (`build_judge_prompt`), 49 (`judge`)

**Concepts to look up:** `collections.Counter.most_common`, `pydantic` `field_validator`, `set` equality, `ValidationError`.

**Concept questions before coding:**
1. Why does the naive baseline skip the sanitiser?
2. Why does `Counter.most_common(1)` break ties by the first value seen?

<details><summary>Answer key (tutor only)</summary>
1. The baseline is meant to show what happens without the defence. Sanitising it would make it a deep search agent.
2. `Counter` keeps insertion order, and `most_common` returns the first maximal element, so the earlier hit wins. The test relies on it.
</details>

**Pseudocode:**
1. `naive_search`: plan the checks, then for each check take the first hit and its first claim.
2. `basic_rag`: plan, then for each check take three hits, one first claim each, and the most common value.
3. `judge`: build the rubric prompt with the report; parse the reply into `JudgeScores`; the validator checks the eight keys and the 1 to 5 range.

**Learner writes:** the two baseline and judge files.

**Review checklist (tutor):**
1. Baselines use `deps.fetch.fetch` directly, not `read_page` (reference `baselines.py` line 29).
2. `naive_search` reads only `hits[0]` (reference line 42).
3. The judge validator rejects a missing dimension, not only an extra one (reference `judge.py` lines 33 to 37).

**Common mistakes:**
1. Letting a baseline use the gate or the sanitiser. The comparison is then unfair.
2. Accepting a judge reply with the scores in a list. The schema wants a dict keyed by name.

**Verify:** `python -m pytest tests/test_baselines.py tests/test_judge.py -q`. Expect six passes.

**Known reference issues:**
1. The baselines take the planner's checks from the model reply, so they need the `[PLAN]` key. A change in the planner prompt changes their results.

**Recall questions after the stage:**
1. What does the naive baseline score on the fixture, and why?
2. What does the ablation show that the scorecard does not?
3. Why must the judge be checked against human scores?

<details><summary>Answer points (tutor only)</summary>
1. 0.2 (one in five): it reads the first search hit, which for the CEO check is the 2023 letter.
2. Which component earns its place: with validation off, the look-alike's CEO reaches the report. The scorecard shows the leak; the ablation shows the cause.
3. A judge can prefer long, confident text. Only human scores show whether its scores mean anything.
</details>

**Done when:** the three eval test files pass in full, and `test_judge.py` passes.

### Phase 7 end

- **Evidence Ledger prompt:** *Ran & Passed* (`test_eval.py`, `test_scorecard.py`, `test_baselines.py`, `test_judge.py`), *Read statically* (the eval files), *Untested* (the judge against human scores; the live baselines).
- **Four senior interview questions:**
  1. Why is a precision of 1.00 on four answers not evidence?
  <details><summary>Answer hint</summary>Four is too few to separate a good system from a lucky one. Precision also ignores the unknowns, which are the coverage cost. Quote the interval, not the point.</details>
  2. What does the ablation show that the scorecard alone does not?
  <details><summary>Answer hint</summary>The scorecard shows the leak. The ablation shows which component stops it (the identity gate). That is the answer to "do we need it?"</details>
  3. Why are naive search and basic RAG the right baselines?
  <details><summary>Answer hint</summary>They are what a team would build first. Beating them shows the validation earns its cost (course Module 1 and 10).</details>
  4. What are the judge's known biases, and how do you check them?
  <details><summary>Answer hint</summary>Length, order, self-preference and drift. Check against a few human scores before trusting the judge, and keep the programmatic metrics as the backbone.</details>

---

## Phase 8: Live run and ship (live part not run)

One line: the offline suite runs in a fresh venv with the same result, the live plan is run by the learner, and the retro names three measured numbers. Done when: the fresh venv passes, and the three numbers are written into DESIGN.

### Stage 8.1: The live plan and the guard in production

**Goal:** the learner runs the live plan in `docs/PHASES.md` on 20 briefs, with the SSRF guard active, and fills in the measured numbers.

**Files the learner creates or edits:** `docs/DESIGN.md` (sections 10 and 11, measured values only), `docs/adr/ADR-008-ssrf-guard-before-live-fetch.md` (the revisit note), and a copy of `config/entity.json` for each new company.

**Reference:**
- `docs/PHASES.md` "Live plan for P8"
- `code/app/security/ssrf.py` line 32 (`check_url`), `code/app/tools/fetch.py` line 39 (the request hook)

**Concepts to look up:** `.env` loading, `python -m app.run`, `runs/` folder layout, `score_verdicts`, `judge`.

**Concept questions before coding:**
1. What is the first thing to check after a live run that returns `failed`?
2. Which of the live numbers would you trust least, and why?

<details><summary>Answer key (tutor only)</summary>
1. The planner error in the status line, then the Tavily and Azure keys. A bad key fails the plan before any search (`code/app/graph/plan.py` line 75).
2. Latency and cost: they depend on the provider and the day. Verdict precision is the number the analyst relies on.
</details>

**Pseudocode:**
1. Set up `.env` (names from `.env.example`). Never commit it.
2. For each of the 20 briefs, label the expected sources and verdicts first. Run `python -m app.run`. Keep the `runs/` folders.
3. Record the numbers listed in PHASES.md step 4. Score precision and coverage. Read every miss.
4. Run the injection set and the judge on five reports.
5. Write the measured values into DESIGN sections 10 and 11, and the three retro numbers.

**Learner writes:** the filled DESIGN sections, the ADR-008 revisit note, the retro.

**Review checklist (tutor):**
1. The labels were written before the runs, not after (PHASES.md step 2).
2. Every quarantined and identity-rejected page is listed, and a sample was read by hand.
3. The cost line matches the price the learner used, and the price is stated.
4. No `.env` value appears in any file (`grep` for the key names in the repo, not the values).

**Common mistakes:**
1. Labelling after seeing the output, which makes the precision number meaningless.
2. Quoting the targets as results. The table in DESIGN marks them as targets until filled.

**Verify:** the learner runs `python -m app.run "<brief>"` once and checks that `runs/<timestamp>/` holds four files. Then `python -m pytest -q` in a fresh venv (Stage 8.2).

**Known reference issues:**
1. The Tavily return shape is assumed to be a dictionary with a `results` list. Check it on the first install (`code/README.md`).
2. The live fetch has the SSRF guard, but DNS rebinding is open (ADR-008).

**Recall questions after the stage:**
1. Why label the expected verdicts before the run?
2. What does a quarantined page in the live set tell you?
3. Which DESIGN number changes first if the planner prompt changes?

<details><summary>Answer points (tutor only)</summary>
1. Otherwise the learner can match the label to the output, and precision is inflated.
2. Either a real injection, or a false positive in the patterns. Read the page to tell which.
3. Coverage and the verdict precision, because the planner's checks change.
</details>

**Done when:** DESIGN sections 10 and 11 hold measured values, and the retro names three numbers.

### Stage 8.2: Clean venv, ADR review and retro

**Goal:** the offline suite runs in a fresh venv with the same result as the learner's machine. The ADRs are reviewed. The retro is written.

**Files the learner creates or edits:** `code/README.md` (the "Verify on first install" list, filled in), `docs/adr/` (a review line in each ADR), `docs/DESIGN.md` section 13 (interview answers written).

**Reference:**
- `code/README.md` (the "Fix pass" and "Verify on first install" sections)
- `docs/adr/ADR-005-half-life-freshness.md` to `ADR-009-config-files-not-cli-flags.md`

**Concepts to look up:** `python -m venv`, `pip install -r requirements.txt`, `pip freeze`, `pytest -q`.

**Concept questions before coding:**
1. Why does a fresh venv matter when the tests already pass on your machine?
2. Which ADR would you revisit first after the live run?

<details><summary>Answer key (tutor only)</summary>
1. Hidden local state (an old package, a `.env`, a cached model) can make tests pass that fail for a new learner.
2. ADR-008 if DNS rebinding appears, or ADR-005 if the window is wrong for the fields. The answer depends on the live numbers.
</details>

**Pseudocode:**
1. Create a new venv in the learner folder. Install from `requirements.txt`. Run `python -m pytest -q`.
2. Compare the pass count with the learner's machine. Pin the versions with `pip freeze` and note them.
3. Read each ADR and add a "Reviewed" line with the date and the decision (keep, revisit, or supersede).
4. Write the retro: three measured numbers, what changed, what is open.

**Learner writes:** the README verify list, the ADR review lines, and the retro.

**Review checklist (tutor):**
1. The pass count in the fresh venv matches the learner's machine. If not, the difference is named.
2. Every ADR has a review line.
3. The retro names three measured numbers from DESIGN, not targets.

**Common mistakes:**
1. Reusing the old venv and calling the result "fresh".
2. Pinning `langgraph` to a version whose `Send` behaviour differs from the code.

**Verify:** `python -m pytest -q` in the fresh venv: the same pass count as before.

**Known reference issues:**
1. `requirements.txt` has ranges, not pins. The first install should record the versions (`pip freeze`).

**Recall questions after the stage:**
1. Why is "tests pass on my machine" not a ship criterion?
2. What does a retro need to be useful?
3. Which ADR would you supersede, and what would replace it?

<details><summary>Answer points (tutor only)</summary>
1. Local state hides dependency and path errors. A fresh venv is the check the learner can repeat.
2. Measured numbers, what changed, and what is open. Targets without measurements do not help.
3. Depends on the live data: ADR-005 if the window is wrong for a field, replaced by a per-field table.
</details>

**Done when:** the fresh venv passes with the same count, the ADRs have review lines, and the retro names three measured numbers.

### Phase 8 end

- **Evidence Ledger prompt:** *Ran & Passed* (the fresh venv run and the live runs, as the learner reports them), *Read statically* (the ADRs and the retro), *Untested* (anything the learner did not run).
- **Four senior interview questions:**
  1. What must an SSRF guard check beyond the first address?
  <details><summary>Answer hint</summary>Every redirect hop, IPv4-mapped and IPv6 forms, and the same answer at connect time. DNS rebinding is the gap the first check cannot close (ADR-008).</details>
  2. Which ADR would you revisit first after the live run, and why?
  <details><summary>Answer hint</summary>The one behind the worst live number. If precision is low, ADR-002 (verdict rules). If injection false positives are high, ADR-007.</details>
  3. What is the most useful number from the live run, and what would you do with it?
  <details><summary>Answer hint</summary>Verdict precision on the labelled set, with the misses read by hand. It decides whether the agent is trusted for a decision.</details>
  4. What would you build next to make this production-ready?
  <details><summary>Answer hint</summary>Gold set growth, the validate-and-repair call, DNS pinning, robots.txt, and CI. The scope table lists each as open.</details>
