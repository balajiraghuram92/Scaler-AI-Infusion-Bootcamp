# P07 AI vendor risk assessor: tutoring stages

How to use: one stage per tutoring turn group. Do the stages in order. Never skip "Learner writes" or "Review checklist".
Learner folder: `excersices/Capstone-Practice/p07-capstone-vendor-risk/`. Reference: `excersices/AWS-Capstone-Projects/p07-capstone-vendor-risk/code/`.

Notes for the tutor (read once):
- Reference paths such as `code/app/gate.py:15-21` are relative to the reference folder `excersices/AWS-Capstone-Projects/p07-capstone-vendor-risk/`.
- Learner files sit at the learner folder root with the reference's `code/` layout: `app/`, `tests/`, `deploy/`, `pytest.ini`, `requirements.txt`. Then `pytest.ini` (`pythonpath = .`) works from the learner folder.
- The tests named in "Verify" are checks, not answers. Copy the named reference test file, and `tests/fixtures/` when the test needs it. Never copy an `app/` file.
- Fix pass (27 Nov 2026): `tests/conftest.py` imports only `app.schemas` at the top, and `tests/fakes.py` imports the graph, policy and grader modules inside its functions. A Phase 1 file therefore collects without the later phases. The `--noconftest` flags in the older Verify lines are harmless and can stay.
- After every pseudocode block, show the three dropdowns from AGENTS.md (current code excerpt, reference fix, full reference code), using the line ranges in that stage's "Reference" item.
- PHASES.md does not assign some modules to a phase. This file places them where a test first needs them: `schemas.py` in 0.1; `config.py`, `core/llminfo.py`, `graph/state.py`, `graph/offline.py` and the trusted-domain loader in 0.2; `policy/*` and `policy_answers` in 2.1; `research/catalog.py`, `quotes.py`, `search.py`, `check.py` and `graph/research.py` in 3.1 and 3.2; `questionnaire/draft.py`, `graph/risk.py`, `graph/finish.py` in 4.1; `graph/orchestrate.py`, `graph/approval.py` in 4.2; `api.py` in 6; `evaluation/*` and `starter/*` in 7.
- Nothing in the reference was run. Every "Known reference issues" item comes from reading the files.
- Phase A (28 Nov 2026) added three things, each taught where it lives: the bounded retry (`app/core/retry.py`, taught in Stage 2.2, used in Stage 3.2), the per-field freshness flag (`app/site/facts.py::flag_stale`, Stage 10.2) and server-side groups (`app/site/access.py::groups_for` and `GET /me`, Stages 6.2 and 10.1). PHASES.md does not name them, so this file places them there.

## Module warm-up (once, before Phase 1)

1. Why does `ReviewState` hold plain dicts and strings, not Pydantic objects? Reference: `code/app/graph/state.py:1-5`.
   <details><summary>Answer key (tutor only)</summary>Checkpoints must be JSON-safe. Nodes rebuild the models with `model_validate`. The state keys differ from node names because LangGraph rejects a key that has the same name as a node.</details>
2. ADR-003 says a `not_met` from either side wins. Why not average the rule and the model? Reference: `code/app/graph/nodes.py:55-69`.
   <details><summary>Answer key (tutor only)</summary>A requester's "no" is a fact about their own control. Averaging lets a weak clause hide it. The conservative side wins, and the rule is short enough to test by hand.</details>
3. Why must nothing be written above `interrupt()`? Reference: `code/app/graph/approval.py:1-6`.
   <details><summary>Answer key (tutor only)</summary>On resume the node runs again from its first line. Any write above the interrupt would happen twice.</details>
4. Why does the payload hash leave out timestamps and `notes`? Reference: `code/app/gate.py:1-5` and `:15-21`.
   <details><summary>Answer key (tutor only)</summary>A re-run changes `generated_at`, which would void an approval with no change in content. ADR-002 hashes findings, checks and risk only. A reviewer therefore approves those three, not `notes` (DESIGN section 12, item 11).</details>

---

## Phase 0: Scaffold

One line: builds the contracts, settings and model factory. Done when: `run_mode()` rejects an unknown value, and `get_llm()` raises `ValueError` with no env set (learner writes `tests/test_config.py`).

### Stage 0.1: Shared contracts (Pydantic)

1. **Goal:** `app/schemas.py` holds the nine shared models, and `Budget` rejects zero.
2. **Files the learner creates or edits:** `app/schemas.py`; `pytest.ini` and `requirements.txt` copied from the reference (ranges only); empty `__init__.py` files in `app/`, `app/graph/`, `app/core/`.
3. **Reference:** `code/app/schemas.py:14-100` (models), `:76-81` (`Budget`); `code/pytest.ini:1-3`; `code/requirements.txt:1-13`.
4. **Concepts to look up:** `pydantic.BaseModel`, `pydantic.Field` (`min_length`, `ge`, `gt`, `default_factory`), `typing.Literal`, `date | None`, `datetime`, `BaseModel.model_dump(mode="json")`, `BaseModel.model_validate`, `BaseModel.model_copy(update=...)`, `pydantic.ValidationError`.
5. **Concept questions before coding:**
   1. Where is `Budget(max_searches=0, max_pages=1, timeout_s=1)` rejected, and with what exception class? <details><summary>Answer key (tutor only)</summary>`Field(ge=1)` at `schemas.py:79` rejects it at construction. `ValidationError` subclasses `ValueError`, so the API can map it to 422 later.</details>
   2. Why is one set of shared models imported and never redefined? <details><summary>Answer key (tutor only)</summary>CONTRACT.md says never redefine them. A second copy drifts: `user_id` becomes `tenant_id` in one file and not the other.</details>
   3. Why is `RiskReview.risk_level` a `Literal`, not a free `str`? <details><summary>Answer key (tutor only)</summary>Only three values are legal. A typo fails at construction instead of slipping past the approval gate.</details>
6. **Pseudocode:**
   1. Import `BaseModel`, `Field`, `Literal`, `date`, `datetime`.
   2. `Citation`: `source_url`, `source_date` (default None means undated), `quote` with min length 1.
   3. `Requirement`: `requirement_id`, `text`, `category`, `must_have` (default True), `controls` (default empty list).
   4. `Finding`: `verdict` is `Literal["met", "not_met", "unknown"]`, plus citations and rationale.
   5. `Vendor`, then `SearchHit` (`url`, `title`, `published` optional, `text`).
   6. `VendorCheck`: `verdict` is `Literal["verified", "contradicted", "unknown"]`, plus `as_of`.
   7. `QuestionnaireItem`: `status` is `Literal["drafted", "needs_evidence"]`.
   8. `Budget`: `max_searches` and `max_pages` with `ge=1`; `timeout_s` with `gt=0`.
   9. `RiskReview`: `user_id`, `risk_level` as a Literal, `needs_human_approval`, `approval_status` default "pending", `reviewer_id` default None, `stopped_reason`, `notes`, `generated_at`.
7. **Learner writes:**
   - `app/schemas.py` with the nine classes in this order: Citation, Requirement, Finding, Vendor, SearchHit, VendorCheck, QuestionnaireItem, Budget, RiskReview.
   - `pytest.ini`, `requirements.txt` (copied), and the empty `__init__.py` files.
8. **Review checklist (tutor):**
   1. `Citation.quote` has `min_length=1`, and `source_date` is `date | None` with default None (`schemas.py:14-19`).
   2. `Finding.verdict` and `VendorCheck.verdict` use exactly the Literal values listed in step 6.
   3. `Budget` uses `ge=1` on both counts and `gt=0` on `timeout_s` (`schemas.py:79-81`).
   4. `RiskReview.approval_status` defaults to "pending" and `reviewer_id` to None (`schemas.py:96-97`).
   5. The field is `user_id`, never `tenant_id` (`grep -rn tenant app/` prints nothing).
   6. `grep -rn "class Finding" app/` prints one line, so no model is redefined.
9. **Common mistakes:**
   - `date` with no default, so an undated hit cannot be built. Spot: `Citation(source_url=..., quote=...)` raises.
   - `str` for a verdict. Spot: `Finding(verdict="met ")` is accepted.
   - `ge=0` on `max_searches`. Spot: `Budget(max_searches=0, ...)` constructs, and the run stops before any search.
10. **Verify:** from the learner folder, `python -c "from app.schemas import Budget; Budget(max_searches=0, max_pages=1, timeout_s=1)"` raises `ValidationError` naming `max_searches`. Then `python -c "from app.schemas import RiskReview; print(list(RiskReview.model_fields))"` lists `user_id` and `approval_status`.
11. **Known reference issues:** none in `code/README.md`. Note for the learner: `Requirement` and `Vendor` do not forbid extra fields. Only the top-level request models in the API do (see Phase 6).
12. **Recall questions after the stage:**
    1. Why validate `Budget` at construction, not at the first search? <details><summary>Points a good answer must contain</summary>Config errors surface at start-up. A bad limit never reaches a review.</details>
    2. What does `Literal` protect in `risk.py`? <details><summary>Points a good answer must contain</summary>A typo in a verdict fails validation. Comparisons on verdict strings cannot silently miss.</details>
    3. What does `model_dump(mode="json")` give that `model_dump()` does not? <details><summary>Points a good answer must contain</summary>JSON-safe values such as dates as strings, which the checkpointer needs.</details>
13. **Done when:** both `Budget` and `RiskReview` checks above pass, and the learner can name the nine models.

### Stage 0.2: Settings, model factory, state and offline model

1. **Goal:** `config.py`, `core/llminfo.py`, `graph/state.py`, `graph/offline.py`, and the trusted-domain loader exist. Missing config raises `ValueError` that names variables, never values.
2. **Files the learner creates or edits:** `app/config.py`; `app/core/llminfo.py`; `app/graph/state.py`; `app/graph/offline.py`; `app/research/catalog.py` (only `TRUSTED_PATH`, `TrustedDomains` and `load_trusted_domains` for now); `app/research/trusted_domains.json`; `app/research/__init__.py`; `tests/fakes.py` (`scripted()` only for now); `tests/test_config.py` (learner writes).
3. **Reference:** `code/app/config.py:14-21` (load and constants), `:24-45` (`_raw`, `_int_env`, `_float_env`), `:48-54` (`budget_from_env`), `:57-65` (`as_of_from_env`), `:68-70` (`reviewer_ids`), `:73-75` (`policy_owner_from_env`, added 27 Nov), `:98-102` (`run_mode`), `:105-109` (`require_live_model`), `:78-95` (`user_groups_from_env`, added 28 Nov; taught in Stage 6.2); `code/app/core/llminfo.py:24-65`; `code/app/graph/state.py:10-29`; `code/app/graph/offline.py:13-21`; `code/app/research/catalog.py:19-21`, `:34-36`, `:52-55`; `code/app/research/trusted_domains.json:1-7`; `code/tests/fakes.py:65-67` (re-checked 28 Nov).
4. **Concepts to look up:** `os.getenv`, `str.strip`, `str.removesuffix`, `dotenv.load_dotenv`, `date.fromisoformat`, `frozenset`, `functools.lru_cache`, `pathlib.Path.read_text`, `langchain_anthropic.ChatAnthropic`, `langchain_openai.AzureOpenAIEmbeddings`, `langchain_core.language_models.BaseChatModel`, `langchain_core.outputs.ChatResult`, `ChatGeneration`, `AIMessage`, `typing.TypedDict(total=False)`, `pytest` `monkeypatch.setenv`, `pytest.raises`.
5. **Concept questions before coding:**
   1. Why does `get_llm()` read env at call time, not at import? <details><summary>Answer key (tutor only)</summary>An import-time read freezes a missing value for the life of the process. Tests and later runs change env. `llminfo.py:3` says so.</details>
   2. A variable is exported in the shell as an empty string. What does `load_dotenv()` do with the `.env` value? <details><summary>Answer key (tutor only)</summary>It does not override a variable that is already set (default `override=False`), so the empty value blocks the `.env` value. `_raw` then reads it as missing.</details>
   3. Why does a fail-fast message name variables but never print their values? <details><summary>Answer key (tutor only)</summary>Secrets must not reach logs or error text (DESIGN section 8).</details>
6. **Pseudocode:**
   1. `_raw(name)`: read the env var, strip whitespace, return "" when unset.
   2. `budget_from_env()`: read three numbers with defaults; `Budget` rejects zero.
   3. `as_of_from_env()`: parse YYYY-MM-DD with `date.fromisoformat`; on failure raise ValueError that names `VENDOR_AS_OF` only.
   4. `run_mode()`: default "offline"; raise ValueError if the value is not in ("offline", "live").
   5. `reviewer_ids()`: split the comma list, strip, drop empties, return a frozenset; keep case.
   6. `require_live_model()`: collect the blank names from `LIVE_MODEL_VARS`; raise one ValueError listing the names.
   7. `get_llm(max_tokens=500)`: read endpoint, key and model name at call time; strip the trailing `/v1/messages` with `removesuffix`; raise ValueError when any is blank; return `ChatAnthropic(model=..., api_key=..., base_url=..., max_tokens=..., temperature=0)`.
   8. `get_embeddings(dim)`: same pattern with the `AZURE_OPENAI_*` names; reject `dim < 1`.
   9. `ReviewState`: a `TypedDict(total=False)` with the keys from the state table in DESIGN section 6.
   10. `NullChatModel`: subclass `BaseChatModel`; `_llm_type` property; `_generate` returns `AIMessage(content="{}")` in a `ChatResult`.
   11. `catalog.py`: `TRUSTED_PATH` points to `trusted_domains.json` next to the module; `load_trusted_domains` parses it with `TrustedDomains` and returns a lower-cased frozenset (cache it).
7. **Learner writes:**
   - `app/config.py`: `load_dotenv()` at import, the constants, and the seven functions above.
   - `app/core/llminfo.py`: `_env`, `get_llm`, `get_embeddings`.
   - `app/graph/state.py` and `app/graph/offline.py`.
   - `app/research/catalog.py` (trusted-domain part) and `app/research/trusted_domains.json`.
   - `tests/fakes.py` with `scripted(text)` returning a `GenericFakeChatModel` over `itertools.repeat`.
   - `tests/test_config.py`: one test that `run_mode()` rejects an unknown value; one that `get_llm()` raises ValueError when the three names are blank. Use `monkeypatch.setenv(name, "")` for each name so a repo `.env` cannot fill them.
8. **Review checklist (tutor):**
   1. `run_mode()` raises ValueError for anything outside `RUN_MODES` (`config.py:98-102`).
   2. `_raw` strips whitespace, so `"  "` counts as missing (`config.py:24-25`).
   3. `get_llm()` reads env inside the function and raises before constructing `ChatAnthropic` (`llminfo.py:28-37`).
   4. Error messages name variables (`AZURE_HAIKU_ENDPOINT`, and so on) and never print values (`config.py:105-109`, `llminfo.py:34-37`).
   5. The endpoint suffix is removed with `removesuffix`, not `replace` (`llminfo.py:30`).
   6. `NullChatModel._generate` makes no network call and returns "{}" (`offline.py:18-21`).
   7. `ReviewState` keys differ from node names, so the risk key is `risk`, not `risk_level` (`state.py:3-4`, `:23`).
9. **Common mistakes:**
   - Reading env into a module constant. Spot: `ENDPOINT = os.getenv(...)` at the top of `llminfo.py`. The test then passes once and fails later.
   - Forgetting that `load_dotenv()` reads the repo-root `.env`. Spot: a "no env set" test passes on one machine and fails on another. Fix: `monkeypatch.setenv(name, "")`.
   - Swallowing a bad integer. Spot: `except ValueError: return default` hides `VENDOR_MAX_SEARCHES=abc`. `config.py:28-35` raises instead.
10. **Verify:** from the learner folder, `python -m pytest tests/test_config.py -q` passes. By hand: `VENDOR_RISK_MODE=bogus python -c "from app.config import run_mode; run_mode()"` raises ValueError naming `VENDOR_RISK_MODE`.
11. **Known reference issues:**
    - `config.py:11` and `:21` import the trusted domains at import time, so a broken `trusted_domains.json` breaks the import, not the first review.
    - Verify on first install (`code/README.md` item 6): check that `ChatAnthropic` takes `model`, `api_key`, `base_url`, `max_tokens`, `temperature`, and that `AzureOpenAIEmbeddings` takes `dimensions` on your installed versions.
    - `config.py:16` sets `max_pages=8`. Since 27 Nov `run_checks` enforces it (each hit read is a page), so this default now limits a review (DESIGN section 12, item 10).
    - Sequencing (fix pass): `tests/fakes.py` imports the grader marks and `POLICY_ANSWER_MARK` inside `make_model` (`code/tests/fakes.py:70-82` (re-checked 28 Nov)), so no import line is added to the top of the file in Stage 2.1 or 2.2.
12. **Recall questions after the stage:**
    1. Where can a secret value appear in this stage's code? <details><summary>Points a good answer must contain</summary>Nowhere: only names reach errors and logs. Values are read and passed to the client, never printed.</details>
    2. Why does `get_llm()` raise rather than return a stub reply? <details><summary>Points a good answer must contain</summary>Fail closed. A stub reply hides the missing config and looks like evidence (ADR-004).</details>
    3. Why strip env values? <details><summary>Points a good answer must contain</summary>A trailing space or newline in `.env` makes a valid URL or a non-empty value look wrong or set.</details>
13. **Done when:** `pytest tests/test_config.py -q` passes, and the learner can name the three lines of `config.py` that run at import.

**Phase 0 end.**
- **Evidence Ledger prompt:** ask for *Ran & Passed* (the Budget check, `pytest tests/test_config.py`), *Read statically* (the `get_llm` branch), and *Untested* (live Azure and Tavily calls, which need keys).
- **Senior interview questions:**
  1. Why does `get_llm()` raise instead of falling back to a canned answer, and what does a fallback hide in a risk review? <details><summary>Answer hint</summary>ADR-004. A missing key that yields "no evidence" looks like a real medium-risk result.</details>
  2. Why is the as-of date an input, not `date.today()` inside the graph? <details><summary>Answer hint</summary>Reviews must be reproducible. Fixtures are dated 2026, and a moving clock would make an old check look stale.</details>
  3. Why validate a budget at construction and not at the first search? <details><summary>Answer hint</summary>Fail at start-up. `budget_from_env` and `Budget` make the error visible before any review runs.</details>
  4. `load_dotenv()` runs at import. What does that do to a unit test that expects missing config to raise? <details><summary>Answer hint</summary>The test reads the developer's `.env`. An empty `monkeypatch.setenv` blocks it, because an existing variable is not overridden.</details>

---

## Phase 1: Requirement match, rules first (extra)

One line: builds the rule matcher, the merge rule and the research router. Done when: `test_nodes_run_in_contract_order` passes, and a review with only `logging` and `data_location` categories skips `vendor_checks`. The first of those needs the full graph (Phase 4), so use the hand checks in Stage 1.2 until then.

### Stage 1.1: Rule matcher and the merge rule

1. **Goal:** `match_requirement` returns met, not_met or unknown from yes/no answers, and `combine_findings` applies ADR-003.
2. **Files the learner creates or edits:** `app/matcher/rules.py`; `app/matcher/__init__.py`; `app/graph/nodes.py` (`combine_findings` only); `app/graph/__init__.py`; `tests/test_matcher.py` (copy the reference test); `tests/fixtures/requirements.json` (copy).
3. **Reference:** `code/app/matcher/rules.py:12-26`; `code/app/graph/nodes.py:55-69` (`combine_findings`).
4. **Concepts to look up:** `dict.get(key, default)`, `str.strip`, `str.lower`, `sorted`, `str.join`, `Finding` constructor, `typing.Literal`.
5. **Concept questions before coding:**
   1. A control has no answer at all. Why is that unknown and not "no"? <details><summary>Answer key (tutor only)</summary>No answer is missing evidence, not a refusal. Unknown counts as medium risk, so a human looks (`rules.py:19-21`).</details>
   2. The rule says met and the policy says not_met. Which wins? <details><summary>Answer key (tutor only)</summary>not_met. ADR-003 rule 2: a clause against the vendor is evidence.</details>
   3. The rule and the policy both say met. Where do the policy citations go? <details><summary>Answer key (tutor only)</summary>On the merged finding, and only when the policy's own verdict equals the merged verdict (`nodes.py:63`).</details>
6. **Pseudocode:**
   1. `match_requirement`: if `requirement.controls` is empty, return unknown.
   2. Normalise each control's answer: `answers.get(control, "").strip().lower()`.
   3. If any control is "no", return not_met and name the controls, sorted.
   4. If any control is not "yes", return unknown and name the missing ones, sorted.
   5. Otherwise return met with no citations. It is a self-declaration.
   6. `combine_findings(rule, policy)`: if policy is None, return rule. If rule is unknown, return policy.
   7. Else: verdict is not_met if either side is not_met, otherwise met.
   8. Attach `policy.citations` only when `policy.verdict == verdict`. Set rationale to "rules: ... | policy: ...".
7. **Learner writes:**
   - `app/matcher/rules.py`: `match_requirement(requirement, answers)` and a `_finding` helper.
   - `app/graph/nodes.py`: `combine_findings(rule, policy)` with the imports it needs.
8. **Review checklist (tutor):**
   1. Empty `controls` returns unknown before any dict work (`rules.py:13-14`).
   2. A "no" wins even when another control is missing (`test_no_wins_even_when_another_control_is_missing`).
   3. Rule findings carry no citations (`rules.py:25-26`).
   4. `combine_findings` returns the rule unchanged when policy is None (`nodes.py:58-59`).
   5. An unknown rule returns the policy object (`nodes.py:60-61`).
   6. Citations are attached only when `policy.verdict == verdict` (`nodes.py:63`).
   7. The rationale keeps both sides (`nodes.py:68`).
9. **Common mistakes:**
   - Treating an answer other than "yes" as met. Spot: a value of "maybe" returns met. Fix: `missing` is "not yes", not "is empty".
   - Returning met when one control is "yes" and another is absent. Spot: `test_missing_control_gives_unknown` fails.
   - Always passing `policy.citations` through. Spot: a rule not_met carries a quote from a policy met.
10. **Verify:** from the learner folder, `python -m pytest tests/test_matcher.py -q --noconftest` shows 6 passed. Needs `tests/fixtures/requirements.json`.
11. **Known reference issues:**
    - DESIGN section 12, item 3 and ADR-003: `policy_answers` calls the model for every must-have, even when the rule has decided. The rule still wins, but the cost is paid.
    - DESIGN section 12, item 2: a rule `met` with no policy citation can give a low risk on a self-declaration alone.
12. **Recall questions after the stage:**
    1. Why is "no" stronger than "missing"? <details><summary>Points a good answer must contain</summary>A "no" is a fact about the control. A missing answer is missing evidence, which fails closed to medium.</details>
    2. Why does `combine_findings` call no model? <details><summary>Points a good answer must contain</summary>It is a pure Python merge with a fixed rule (ADR-003), so it can be tested by hand.</details>
    3. Why must a rule's met carry no citation? <details><summary>Points a good answer must contain</summary>A self-declaration is not a quote. The questionnaire then marks it needs_evidence (ADR-003).</details>
13. **Done when:** the six matcher tests pass, and the learner can apply ADR-003 by hand to three cases: unknown rule, not_met on either side, met on both sides.

### Stage 1.2: Research router and the `intake` and `rule_match` nodes

1. **Goal:** `route_research` decides run or skip from the domain and categories, with no model. `intake` validates the request and reads identity from config. `rule_match` writes findings and the route.
2. **Files the learner creates or edits:** `app/graph/router.py` (`RouteDecision`, `route_research`, `route_after_rules` only); `app/graph/nodes.py` (`intake`, `rule_match`).
3. **Reference:** `code/app/graph/router.py:23-24` (categories, `DOMAIN_RE`), `:32-34` (`RouteDecision`), `:42-53` (`route_research`, `route_after_rules`); `code/app/graph/nodes.py:17-36` (`intake`), `:72-84` (`rule_match`).
4. **Concepts to look up:** `typing.NamedTuple`, `re.compile`, a regex anchored with `^` and `$`, `str.lower`, `any()` with a generator, LangGraph `add_conditional_edges`, `typing.Literal` as a return type.
5. **Concept questions before coding:**
   1. Why is the router code and not a model? <details><summary>Answer key (tutor only)</summary>ADR-001 and DESIGN section 4. The same input must always give the same path, and the path must be testable.</details>
   2. Why check the domain before the categories? <details><summary>Answer key (tutor only)</summary>An invalid domain skips research with a reason. The categories are checked only for a valid domain (`router.py:44-48`).</details>
   3. What does a conditional edge read? <details><summary>Answer key (tutor only)</summary>A function of state that returns the name of the next node. Here it is `route_after_rules` (`router.py:52-53`).</details>
6. **Pseudocode:**
   1. `route_research(vendor, requirements)`: lower-case and strip `vendor.domain`.
   2. If `DOMAIN_RE` does not match, return `RouteDecision(False, reason)` where the reason says the domain is not a plain hostname.
   3. If no must-have requirement has a category in `RESEARCH_CATEGORIES`, return `RouteDecision(False, reason)`.
   4. Otherwise return `RouteDecision(True, "open-web checks on <domain>")`.
   5. `route_after_rules(state)`: return "vendor_checks" if `state["route_research"]` is true, else "risk_level".
   6. `intake(state, config)`: read `user_id` and `thread_id` from `config["configurable"]`. Raise ValueError if either is blank. Validate vendor and requirements with `model_validate`. Reject an empty or duplicate requirement list.
   7. `rule_match(state)`: for each requirement, call `match_requirement` with that id's answers, then `combine_findings` with the policy finding. Store `findings`, `route_research` (bool) and `route_reason`.
7. **Learner writes:**
   - `app/graph/router.py`: `RouteDecision`, `route_research`, `route_after_rules`, and the two regex constants.
   - `app/graph/nodes.py`: `intake` and `rule_match`.
8. **Review checklist (tutor):**
   1. `DOMAIN_RE` rejects a URL with `https://` and a bare name with no dot (`router.py:24`).
   2. The route reason text is the one the review's notes show (`router.py:46`, `:48`).
   3. Only must-have requirements count for research (`router.py:47`).
   4. `intake` takes identity from config, never from `state` (`nodes.py:19-23`).
   5. `intake` rejects duplicate requirement ids (`nodes.py:26-28`). The API later maps that to 422.
   6. `rule_match` passes `answers.get(id, {})` (`nodes.py:80`).
   7. `route_research` is a bool, which the conditional edge reads (`nodes.py:83-84`).
9. **Common mistakes:**
   - Reading `user_id` from `state`. Spot: `state.get("user_id")` in `intake`. Invariant: `user_id` comes from config only.
   - A regex without `$`. Spot: `cobalt-pay.example.test.evil` passes. Keep both anchors.
   - No `.lower()` on the domain. Spot: `Cobalt-Pay.example.test` skips research with "not a plain hostname".
10. **Verify:** no test file yet. By hand, from the learner folder: `python -c "from app.schemas import Vendor, Requirement; from app.graph.router import route_research; v=Vendor(vendor_id='x',name='x',domain='Cobalt-Pay.example.test',service_description='x'); print(route_research(v,[Requirement(requirement_id='R2',text='t',category='licence',must_have=True)]))"` prints `run=True`. Change the category to `logging` and it prints `run=False`.
11. **Known reference issues:**
    - PHASES.md Phase 1 names `test_nodes_run_in_contract_order`, which runs the whole graph. Until Phase 4, use the hand check, or stub the later nodes in a scratch file. Do not put stubs in `app/`.
    - DESIGN section 12, item 1 and section 13, question 4: a skipped research can come out low with no open-web evidence. The skip reason lives only in `notes`.
    - `DOMAIN_RE` checks the shape of a hostname, not that it resolves (`router.py:24`).
12. **Recall questions after the stage:**
    1. What decides whether research runs? <details><summary>Points a good answer must contain</summary>A valid hostname and at least one must-have requirement in a research category. Code only, no model.</details>
    2. Why must `rule_match` write `route_research` as a bool? <details><summary>Points a good answer must contain</summary>The conditional edge reads it as a truth value. A string would give the wrong branch or fail.</details>
    3. Where does `user_id` come from, and why? <details><summary>Points a good answer must contain</summary>The authenticated run config. Never the model or the request body (architecture invariants).</details>
13. **Done when:** the two hand checks above give the expected results, and the learner can explain why intake rejects duplicate ids.

**Phase 1 end.**
- **Evidence Ledger prompt:** ask for *Ran & Passed* (`pytest tests/test_matcher.py -q --noconftest`), *Read statically* (the router and `intake`), and *Untested* (the contract-order test, until Phase 4).
- **Senior interview questions:**
  1. A requester answers "yes" to every control and the review comes out low. What is the gap, and what would you change? <details><summary>Answer hint</summary>A self-declaration is not evidence (ADR-003, DESIGN section 12, item 2). Propose a citation or a verified check for high-impact categories, and count how many low results rest on declarations alone.</details>
  2. Why does a policy `not_met` beat a requester's "yes"? <details><summary>Answer hint</summary>ADR-003 rule 2. A clause against the vendor is evidence; the conservative side is the right side for a risk assessor.</details>
  3. Why is the router code and not an agent choosing whether to search? <details><summary>Answer hint</summary>ADR-001. A model's choice is hard to test and hard to explain to a reviewer. The same input must give the same path.</details>
  4. The model is called for every must-have even when the rule is decided. What does that cost, and what contract does changing it break? <details><summary>Answer hint</summary>DESIGN section 11 (token cost) and section 12, item 3 (the node contract lists `policy_answers` before `rule_match`).</details>

---

## Phase 2: Graders (extra)

One line: builds the policy answer and the two JSON graders that downgrade unsupported verdicts to unknown. A provider error that keeps failing after a bounded retry fails closed (Stage 2.2). Done when: the bad-JSON case passes (learner writes `tests/test_graders.py`), and `test_met_policy_answer_becomes_unknown_when_grader_refuses` passes once the graph exists (Phase 4). The policy store, chunking and `answer_requirement` are built here too, because the graders grade their output.

### Stage 2.1: Policy store, chunks and the cited policy answer

1. **Goal:** `chunk_policy` splits a markdown policy into chunks with stable ids. `InMemoryPolicyStore` searches one user's chunks only. `answer_requirement` returns a cited met or not_met, or unknown on any failure. `policy_answers` runs it for each must-have.
2. **Files the learner creates or edits:** `app/policy/__init__.py`; `app/policy/store.py`; `app/policy/chunk.py`; `app/policy/answer.py`; `app/graph/nodes.py` (`make_policy_node`, without the grader line until 2.2); `tests/fixtures/policies/*.md` (copy); `tests/test_policy.py` (copy the reference test).
3. **Reference:** `code/app/policy/store.py:24-33` (`PolicyChunk`, `PolicyStore`), `:47-71` (`rank_bm25`), `:74-90` (`InMemoryPolicyStore`); `code/app/policy/chunk.py:21-49` (`split_sections`), `:52-72` (`window_text`), `:75-98` (`chunk_policy`); `code/app/policy/answer.py:15-29` (`TOP_K`, `PROMPT`), `:38-43` (`lead_sentence`), `:46-51` (`_parse`), `:62-92` (`answer_requirement`); `code/app/graph/nodes.py:39-52` (`make_policy_node`).
4. **Concepts to look up:** `typing.Protocol`, `collections.Counter`, `math.log`, `re.compile(r"[a-z0-9]+")`, `sorted(key=...)`, `str.removeprefix`, `dict.fromkeys` (ordered de-duplication), `pydantic.ValidationError`, `BaseModel.model_validate_json`, `GenericFakeChatModel`, `str.rfind`. Compare your BM25 with `p04-production-rag/` (its PHASES P2 is pure-Python BM25) and its P3 tenant filter.
5. **Concept questions before coding:**
   1. Why filter by `user_id` before ranking, not after? <details><summary>Answer key (tutor only)</summary>The scores use only the user's own corpus. A post-filter lets another user's chunks change the scores (`store.py:3`, `:89`).</details>
   2. The model cites a clause id that was not retrieved. What is the verdict? <details><summary>Answer key (tutor only)</summary>Unknown. Only retrieved ids are trusted (`answer.py:78-79`).</details>
   3. Where does a citation's quote come from? <details><summary>Answer key (tutor only)</summary>A slice of the chunk text from `lead_sentence` (`answer.py:38-43`, `:85`). Never free text from the model.</details>
6. **Pseudocode:**
   1. `chunk_policy`: require non-empty `user_id`; `doc_id` non-empty and without `#`.
   2. `split_sections`: start a section at each markdown heading. Ignore headings inside ``` fences. Keep the heading path as a tuple.
   3. `window_text`: cut at most `max_chars`, break at a space, repeat `overlap` characters. Always move forward.
   4. `chunk_policy`: id is `doc_id#<section number>`, plus `.<piece>` when windowed. Section label is the heading path joined with " > ".
   5. `InMemoryPolicyStore.add`: reject a chunk with an empty `user_id`; store chunks per user.
   6. `search(user_id, query, k)`: take this user's pool first. Tokenise (lower-case, drop stop words, crude suffix stem). Score with BM25 over the pool. Keep score > 0. Sort by score then `chunk_id`. Return the top k.
   7. `answer_requirement`: require `user_id`. Retrieve `TOP_K` chunks and drop any whose `user_id` differs. No chunks means unknown, with no model call.
   8. Build the prompt with `POLICY_ANSWER_MARK` first. Call `model.invoke`. Parse with `ModelAnswer`. Invalid JSON means unknown.
   9. Any cited id not retrieved means unknown. Verdict unknown means unknown. met or not_met with no citation means unknown. Otherwise build a Finding with citations from `lead_sentence`.
   10. `make_policy_node`: for each must-have requirement, call `answer_requirement`, then append the finding dict. Leave the grader call for 2.2.
7. **Learner writes:**
   - `app/policy/store.py`: `PolicyChunk`, the `PolicyStore` Protocol, `tokenize`, `rank_bm25`, `InMemoryPolicyStore`.
   - `app/policy/chunk.py`: `split_sections`, `window_text`, `chunk_policy`.
   - `app/policy/answer.py`: `POLICY_ANSWER_MARK`, `PROMPT`, `ModelAnswer`, `lead_sentence`, `answer_requirement`.
   - `app/graph/nodes.py`: `make_policy_node`.
8. **Review checklist (tutor):**
   1. `search` filters by `user_id` before scoring (`store.py:89`).
   2. `rank_bm25` returns [] for no query terms or `k <= 0` (`store.py:50`).
   3. Ties sort by `chunk_id`, so output is deterministic (`store.py:70`).
   4. `chunk_policy` gives the same ids every run (`chunk.py:91`), and headings stay out of `chunk.text` (`chunk.py:4-5`).
   5. Headings inside code fences are not headings (`chunk.py:38`).
   6. `answer_requirement` checks `c.user_id == user_id` a second time (`answer.py:68`).
   7. The prompt starts with `POLICY_ANSWER_MARK` (`answer.py:18`). The offline model routes on it.
   8. Every bad model output returns an unknown Finding and never raises (`answer.py:70-83`).
9. **Common mistakes:**
   - Ranking over all users' chunks, then filtering. Spot: `pool` is built before the filter.
   - Windowing that cuts a word in half. Spot: pieces end in fragments. `window_text` breaks at a space (`chunk.py:61`).
   - Trusting the model's clause ids without checking them against what was retrieved. Spot: `test_cited_clause_outside_the_retrieved_set_is_unknown` fails.
   - `lead_sentence` cutting at "e.g. " and giving a short quote. The quote is still verbatim, but read it before you cite it.
10. **Verify:** from the learner folder, `python -m pytest tests/test_policy.py -q --noconftest` shows 8 passed. Needs `tests/fixtures/policies/`.
11. **Known reference issues:**
    - `code/README.md` known limits and DESIGN section 12, item 8: the API loads the policy library only when `VENDOR_POLICY_OWNER` is set (`api.py:63`, loader wired 27 Nov), so live reviews come out medium or high until an owner is set (DESIGN section 12, item 8).
    - `store.py:3-4` says a pgvector store follows the same protocol. It is not built (Phase 8 at the earliest).
    - `tests/fakes.py` imports `POLICY_ANSWER_MARK` inside `make_model` (fix pass), not at the top. Nothing to add at the top.
12. **Recall questions after the stage:**
    1. Why are chunk ids deterministic? <details><summary>Points a good answer must contain</summary>A citation must point to the same text across runs. Tests and the approval hash depend on it.</details>
    2. What are the three isolation checks for a policy answer? <details><summary>Points a good answer must contain</summary>Filter by `user_id` in the store, filter again in `answer_requirement`, and fail to unknown on a cited id that was not retrieved.</details>
    3. Why are headings excluded from `chunk.text`? <details><summary>Points a good answer must contain</summary>Quotes come from the body text. A heading is searched through `section` but never quoted.</details>
13. **Done when:** the eight `test_policy.py` tests pass, and the learner can explain in one sentence why a cited, unretrieved id becomes unknown.

### Stage 2.2: The two graders (fail closed)

1. **Goal:** `grade_policy_finding` and `grade_check` downgrade an unsupported verdict to unknown. A bad grader reply counts as "not supported". A transient provider error is retried a bounded number of times (`core/retry.py`, 28 Nov) before the same fail-closed reply.
2. **Files the learner creates or edits:** `app/core/retry.py` (`RetryExhausted`, `call_with_retry`; added 28 Nov); `app/graph/router.py` (add the marks, `GRADER_FORMAT`, `FENCE_RE`, `GradeReply`, `parse_grade`, `_ask`, `grade_policy_finding`, `grade_check`); `app/graph/nodes.py` (add the grader call in `make_policy_node`); `tests/fakes.py` (add the grader roles); `tests/test_graders.py` (learner writes).
3. **Reference:** `code/app/graph/router.py:21-29` (marks, `FENCE_RE`, `GRADER_FORMAT`), `:37-39` (`GradeReply`), `:56-62` (`parse_grade`), `:65-74` (`_ask`), `:77-92` (`grade_policy_finding`), `:95-108` (`grade_check`); `code/app/graph/nodes.py:47-48` (the grader call); `code/tests/fakes.py:70-82` (re-checked 28 Nov) (`make_model`); `code/app/core/retry.py:21-49` (`RetryExhausted`, `call_with_retry`, added 28 Nov); `code/app/core/llminfo.py:17-22` (`LLM_TRANSIENT`, added 28 Nov).
4. **Concepts to look up:** `BaseModel.model_validate_json`, `pydantic.ValidationError`, `Field(max_length=300)`, `re.compile(..., re.IGNORECASE)`, `re.sub`, `try/except Exception` around `model.invoke`, `time.sleep` through an injected `sleep` argument, `raise ... from exc`, a tuple of exception classes as the `transient` argument, `BaseModel.model_copy(update=...)`, `GenericFakeChatModel`.
5. **Concept questions before coding:**
   1. A grader raises a provider error. What is the verdict? <details><summary>Answer key (tutor only)</summary>Not supported, with the exception type name as the reason only (`router.py:71-73`). The finding goes to unknown.</details>
   2. Why can a grader only downgrade? <details><summary>Answer key (tutor only)</summary>Both graders return the same finding or an unknown one (`router.py:92`, `:108`). A grader cannot raise a verdict.</details>
   3. A met answer has no citations. Is the model called? <details><summary>Answer key (tutor only)</summary>No. `router.py:81-82` sets not supported without a call.</details>
6. **Pseudocode:**
   1. Define `POLICY_GRADER_MARK`, `CHECK_GRADER_MARK`, and `GRADER_FORMAT` (JSON only: `supported` and a short `reason`).
   2. `GradeReply`: `supported: bool`, `reason: str` with max length 300.
   3. `parse_grade(text)`: strip code fences with `FENCE_RE`. Validate JSON. On `ValidationError`, return supported False with reason "grader reply was not valid JSON".
   4. `_ask(model, prompt)`: call `model.invoke` in a try. On exception return supported False with reason "grader call failed (<exception type name>)". Else `parse_grade(str(reply.content))`.
   5. `grade_policy_finding`: a non-met verdict returns unchanged. A met with no citations is unsupported with no call. Otherwise build the prompt with the mark, the requirement text, the verdict and the quotes. If supported, return the finding. Else return unknown with rationale "grader: <reason>".
   6. `grade_check`: the same for a verified check, with `CHECK_GRADER_MARK` and `check.question`.
   7. `call_with_retry(fn, attempts, base_delay_s, transient, sleep)` in `app/core/retry.py`: refuse `attempts < 1`; call `fn`; on a `transient` error, sleep `base_delay_s * 2 ** (attempt - 1)` unless this was the last attempt; on the last attempt raise `RetryExhausted` from the last error. Any other error propagates at once.
   8. In `_ask`, call `model.invoke` through `call_with_retry` with `transient=LLM_TRANSIENT`. On `RetryExhausted`, return supported False with the reason `grader call failed (<TypeName> after N attempts)`.
7. **Learner writes:**
   - `app/core/retry.py`: `RetryExhausted` and `call_with_retry`, with the names and the default values from the reference.
   - `app/graph/router.py`: the grader part (keep `route_research` from Stage 1.2).
   - `app/graph/nodes.py`: the grader call in `make_policy_node`.
   - `tests/fakes.py`: add the grader roles to `make_model`, in the shape of the reference (role name, marker, scripted reply).
   - `tests/test_graders.py`: one test with a non-JSON reply that gives unknown, and one with a fenced JSON reply that is accepted.
8. **Review checklist (tutor):**
   1. `parse_grade` fails closed on any non-JSON reply (`router.py:56-62`).
   2. `_ask` catches `Exception` and records only the type name (`router.py:71-73`).
   3. `GradeReply.reason` has max length 300. A longer reason fails validation and is read as not valid JSON (`router.py:39`). Confirm that is what you intend.
   4. A non-met policy finding returns the same object with no call (`router.py:79-80`).
   5. The downgrade keeps `requirement_id` and sets rationale to start with "grader:" (`router.py:92`).
   6. `grade_check` keeps the citations and sets only the verdict (`router.py:108`).
   7. Both marks appear in the prompt text (`router.py:86`, `:104`), and the fake routes on them.
   8. `call_with_retry` never sleeps after the last attempt and never retries an error outside `transient` (`retry.py:38-49`).
   9. `_ask` catches `RetryExhausted` before the generic `Exception`, so the reason names the attempt count (`router.py:70-73`).
9. **Common mistakes:**
   - Returning not_met when a grader refuses. Spot: a refusal must give unknown. A grader refusal is not evidence against the vendor.
   - Calling the model for a met with no citations. Spot: a counter on the fake shows a call.
   - Catching only `ValidationError` in `_ask`. Spot: a `RuntimeError` from the provider crashes the review.
   - A fence-stripping regex that leaves the backticks. Spot: fenced JSON fails `parse_grade`.
   - Retrying every exception. Spot: a `ValueError` makes three model calls. Only `LLM_TRANSIENT` errors are retried (`llminfo.py:19-21`).
10. **Verify:** from the learner folder, `python -m pytest tests/test_graders.py -q --noconftest` passes. Once Stage 3.2 exists, `python -m pytest tests/test_retry.py -q` passes its twelve cases. Once the graph exists (Phase 4): `python -m pytest tests/test_graph_flow.py::test_met_policy_answer_becomes_unknown_when_grader_refuses -q` passes.
11. **Known reference issues:**
    - DESIGN section 12, item 12: a policy `not_met` is never graded, only `met`. A wrong not_met gives a false alarm, not a false approval. Explain that trade-off to the learner before they change it.
    - DESIGN section 13, question 3: the grader and the policy answer use the same model in the reference, so they share blind spots.
    - ADR-002 and DESIGN section 12, item 6 do not apply here. Skip them.
    - `LLM_TRANSIENT` (`llminfo.py:19-21`) names provider SDK errors. Only the import is checked offline. Whether a live provider raises these classes is untested (ADR-008).
12. **Recall questions after the stage:**
    1. Why is a refused grader unknown and not not_met? <details><summary>Points a good answer must contain</summary>A refusal is not evidence against the vendor. Unknown counts as medium and goes to a human.</details>
    2. What does the grader see? <details><summary>Points a good answer must contain</summary>The requirement or question, the verdict under test, and the quoted evidence only. Its reply is data, parsed into a typed object.</details>
    3. Why parse the grader's reply into Pydantic and not search the text for "true"? <details><summary>Points a good answer must contain</summary>Anything that is not valid JSON fails closed. The supported field is a typed bool.</details>
13. **Done when:** `test_graders.py` passes (bad JSON and fenced JSON), and the learner can name the three places where a grader leaves a verdict at unknown.

### Stage 2.3: Policy library loader for one owner (added 27 Nov)

1. **Goal:** `policy/loader.py` loads the data pack's policies for one owner and keeps only current, trusted, unflagged chunks. `api.py` uses it when `VENDOR_POLICY_OWNER` is set, and keeps the empty store when it is not.
2. **Files the learner creates or edits:** `app/policy/loader.py` (new); `app/config.py` (`policy_owner_from_env`); `app/api.py` (`default_graph` only); `tests/test_policy_loader.py` (new).
3. **Reference:** `code/app/policy/loader.py:14` (`DEFAULT_POLICY_DIR`), `:17-27` (`policy_chunks_for_owner`), `:30-33` (`load_policy_store`). `code/app/config.py:73-75` (`policy_owner_from_env`). `code/app/api.py:60-63` (the owner line and the `policy_store=` argument). `code/tests/test_policy_loader.py:8-30`.
4. **Concepts to look up:** `Path.resolve().parents`; a list comprehension with an `if` filter; re-keying a Pydantic model; `ValueError` for an empty required setting.
5. **Concept questions before coding:**
   1. Why filter on status, trust and the injection flag before the chunks reach the store? <details><summary>Answer key (tutor only)</summary>The store ranks whatever it holds, and the model reads the top hits. A chat export that tells the model to ignore the policy must never be in the store, so the filter has to run at load time.</details>
   2. Why does the loader give each chunk the owner's `user_id` instead of the site's? <details><summary>Answer key (tutor only)</summary>Every search filters on `user_id`. A chunk keyed to the wrong owner is invisible to the requester, or visible to someone who should not see it.</details>
   3. Why should an empty owner id raise, not return an empty store? <details><summary>Answer key (tutor only)</summary>An empty id would key every chunk to "", and the store refuses that anyway. Failing at start-up names the variable to set, which is faster to debug than an empty answer on every review.</details>
6. **Pseudocode:**
   1. If the owner id is blank, raise ValueError that names `VENDOR_POLICY_OWNER`.
   2. Load the site chunks from the data directory (front matter, and the injection flag).
   3. Keep only chunks with status "current", trust "trusted" and not flagged.
   4. Copy each kept chunk into a `PolicyChunk` with the owner's `user_id`.
   5. If nothing is kept, raise ValueError naming the directory.
   6. Add the chunks to an `InMemoryPolicyStore`.
7. **Learner writes:** `policy_chunks_for_owner` and `load_policy_store`; the `default_graph` line that calls them; `tests/test_policy_loader.py`.
8. **Review checklist (tutor):**
   1. The archived 2025 policy and the untrusted chat export are absent from the loaded doc ids (`test_only_current_trusted_documents_are_loaded`).
   2. Every chunk carries the owner's id, not `nimbu-mart` (`test_every_loaded_chunk_belongs_to_the_owner_and_other_users_find_nothing`).
   3. With `VENDOR_POLICY_OWNER` unset, `default_graph` uses an empty `InMemoryPolicyStore`.
9. **Common mistakes:**
   - Loading every `.md` file "to be complete". Spot: the filter line is missing, and the chat export appears in the doc ids.
   - Copying the site's `user_id` into the chunk. Spot: `user_id=` set to `SITE_USER`, so a requester's search finds nothing.
   - Importing the site package in a module that tests do not need. Spot: the policy package now depends on `app/site/`.
10. **Verify:** `python -m pytest tests/test_policy_loader.py -q`. Pass: all four tests pass. Needs `pyyaml` from `requirements.txt`.
11. **Known reference issues:**
   - The `access` field is not enforced in v1. Every loaded chunk is visible to its owner (DESIGN section 12, item 14).
   - The v1 API now imports `app/site/policy_lib.py`, so the two layers share a module. Decide whether to move the loader rules into the policy package.
12. **Recall questions after the stage:**
    1. What stops a chat export from reaching the model? <details><summary>Points a good answer must contain</summary>The trust filter in the loader, so the document never enters the store.</details>
    2. What does an owner id do in a search? <details><summary>Points a good answer must contain</summary>The store filters on it before ranking, so only that owner's chunks are scored.</details>
    3. What is the cost of an empty library at start-up? <details><summary>Points a good answer must contain</summary>Every policy answer is unknown, so live reviews are medium or high. The API should say so, not fail silently.</details>
13. **Done when:** `tests/test_policy_loader.py` passes, and the learner can say why the archived and untrusted documents are never loaded.

**Phase 2 end.**
- **Evidence Ledger prompt:** ask for *Ran & Passed* (`test_policy.py`, `test_graders.py`), *Read statically* (the grader prompts), and *Untested* (live grader replies from a real model).
- **Senior interview questions:**
  1. Why does a bad grader reply become "not supported" and not an exception? <details><summary>Answer hint</summary>Fail closed. The cost is reviewer time on a true claim, which is the right cost for a risk assessor.</details>
  2. Why is a policy `not_met` not graded, and what is its failure mode? <details><summary>Answer hint</summary>DESIGN section 12, item 12. A wrong not_met gives a false alarm (high risk), not a false approval.</details>
  3. Why are quotes sliced from chunk text and not written by the model? <details><summary>Answer hint</summary>Verbatim by construction. Compare `test_valid_met_keeps_a_verbatim_quote`.</details>
  4. The grader and the policy answer come from one model. Where do they share a blind spot, and how would you measure it? <details><summary>Answer hint</summary>DESIGN section 13, question 3. Measure grader refusal rate and agreement with human labels before you trust either.</details>

---

## Phase 3: Vendor research budget (extra)

One line: builds the open-web checks with a budget and a safe search wrapper. The wrapper retries a transient search error a bounded number of times, then records a clear failure (Stage 3.2). `run_checks` stops at the search cap or the clock and says which, and `vendor_checks` never fails the run on one search error. Done when: `stopped_reason` reaches the review when the search cap is 1 (learner writes `tests/test_budget.py`), and a raising search client still gives a review.

### Stage 3.1: Catalog, quotes and the search client

1. **Goal:** checks load from `checks.json` (3 or 4 entries). `StubSearchClient` returns registered hits. `parse_results` turns a Tavily-style reply into hits. `TavilySearchClient` fails fast without its key.
2. **Files the learner creates or edits:** `app/research/__init__.py`; `app/research/catalog.py` (complete it); `app/research/checks.json` (you write four entries, matching `CheckDef`); `app/research/quotes.py`; `app/research/search.py`.
3. **Reference:** `code/app/research/catalog.py:24-31` (`CheckDef`), `:39-49` (`load_checks`), `:58-64` (`is_trusted_url`), `:67-69` (`check_query`), `:72-78` (`months_before`); `code/app/research/quotes.py:10-19` (`sentence_with`), `:22-23` (`is_verbatim`); `code/app/research/search.py:21-24` (`SearchClient`), `:27-36` (`StubSearchClient`), `:39-51` (`parse_date`), `:54-71` (`parse_results`), `:74-92` (`TavilySearchClient`); `code/app/research/checks.json:1-30` (the four checks, as the answer key for your data).
4. **Concepts to look up:** `typing.Protocol`, `pydantic.Field(pattern=...)`, `functools.lru_cache`, `json.loads`, `urllib.parse.urlsplit` (`.hostname`), `calendar.monthrange`, `datetime.fromisoformat`, `email.utils.parsedate_to_datetime`, `str.find`, `str.rfind`, a lazy import inside a method.
5. **Concept questions before coding:**
   1. Why compare the host of a URL, not look for the domain as a substring? <details><summary>Answer key (tutor only)</summary>A query string can contain a trusted name. `test_trusted_match_is_by_host_not_by_substring` checks it (`catalog.py:58-64`).</details>
   2. Why does `months_before` clamp the day? <details><summary>Answer key (tutor only)</summary>29 February minus 24 months does not exist in 2026, so it moves to the month end (`catalog.py:72-78`).</details>
   3. Why import `langchain_tavily` inside `__init__`? <details><summary>Answer key (tutor only)</summary>Offline tests never need the package (`search.py:85`).</details>
6. **Pseudocode:**
   1. `CheckDef`: `check_id` matches `^[a-z][a-z_]*$`. `question`, `search_terms` non-empty. `supports` and `contradicts` are non-empty lists of exact phrases.
   2. `load_checks`: read JSON, validate each row, reject a count outside 3 to 4 and duplicate ids. Cache the result.
   3. `is_trusted_url(url, trusted)`: only http or https. Host equals a trusted domain or ends with "." + that domain.
   4. `check_query(vendor, spec)`: `"<vendor name> <search_terms>"`. Tests and fixtures build stub keys with the same function.
   5. `months_before(day, months)`: subtract from `year * 12 + month`, then clamp the day to the month's length.
   6. `sentence_with(text, phrase)`: find the phrase; expand to the nearest `.` or newline on each side; return None when the phrase is absent.
   7. `is_verbatim(quote, text)`: non-empty and a substring of text.
   8. `parse_date(value)`: ISO date or datetime (replace a trailing Z with +00:00). Else RFC 2822. Else None.
   9. `parse_results(payload)`: the payload must be a dict. For each item, skip any URL that does not start with http or https. Build a `SearchHit`.
   10. `TavilySearchClient.__init__`: raise ValueError naming `TAVILY_API_KEY` if blank. Import `TavilySearch` lazily and store the class.
   11. `search`: build the tool with `max_results` and `topic="news"`, call `invoke({"query": query})`, and parse. Mark both calls "Verify on first install".
7. **Learner writes:**
   - `app/research/catalog.py` (complete), `app/research/checks.json` (four entries), `app/research/quotes.py`, `app/research/search.py`.
8. **Review checklist (tutor):**
   1. `load_checks` rejects a count of 2 or 5 (`catalog.py:44-45`).
   2. `check_id` uses the pattern in `catalog.py:27`.
   3. `is_trusted_url` compares hosts and rejects non-http schemes (`catalog.py:61-64`).
   4. `sentence_with` returns None when the phrase is not word for word (`quotes.py:12-13`).
   5. `parse_results` skips URLs that do not start with http or https (`search.py:60-62`). Such a hit cannot be cited.
   6. `parse_results` raises ValueError for a non-dict reply (`search.py:56-57`). Stage 3.2 catches it.
   7. `TavilySearchClient` imports the package inside `__init__`, not at module top (`search.py:85`).
9. **Common mistakes:**
   - A substring trust check. Spot: a query string with the domain passes `test_trusted_match_is_by_host_not_by_substring`.
   - Trusted domains not lower-cased. Spot: "Security-Watch.example.test" is dropped.
   - Parsing dates with `strptime` only. Spot: `2026-03-14T09:00:00Z` gives None.
   - A check phrase that appears in none of its own search results. Spot: a check is never verified.
10. **Verify:** `python -c "from app.research.catalog import load_checks; print(len(load_checks()))"` prints 4. Then `python -m pytest tests/test_research.py::test_trusted_match_is_by_host_not_by_substring tests/test_research.py::test_months_before_moves_an_impossible_day_to_the_month_end -q --noconftest` shows 2 passed. Needs the test file and `trusted_domains.json`.
11. **Known reference issues:**
    - `code/README.md` "Verify on first install" item 1 and `search.py:75-80`, `:91-92`: the Tavily reply shape (a dict with a `results` list whose items carry `url`, `title`, `content`, `published_date`) and the constructor arguments come from the package docs. Nothing was run. Print the return type once with your own key, and never print the key.
    - Verify item 2: the `langchain-tavily` import path (`requirements.txt:7`).
    - `trusted_domains.json` is a fictional test list (its `note` says so). Replace it before any live use.
    - `search.py:91` builds `TavilySearch` on every call. Not a test failure, but a cost to note.
12. **Recall questions after the stage:**
    1. Why is phrase matching case-sensitive? <details><summary>Points a good answer must contain</summary>A quote must be verbatim. Case changes the text, so a "Publishes" hit is not a verified support.</details>
    2. Why skip a result with no http URL? <details><summary>Points a good answer must contain</summary>A citation needs a source URL a reviewer can open.</details>
    3. What does `StubSearchClient` record, and why? <details><summary>Points a good answer must contain</summary>Each query in `calls`, so tests can check the query text and the number of searches used against the budget.</details>
13. **Done when:** `load_checks` returns 4, the two named tests pass, and the learner can say why the host check is not a substring test.

### Stage 3.2: The budgeted check runner and the safe search node

1. **Goal:** `run_checks` returns a `CheckRun` whose verdicts come from the rules. It stops at the search cap or the clock, and says which. `vendor_checks` wraps each search so one error gives unknown. A transient search error is retried a bounded number of times first (28 Nov).
2. **Files the learner creates or edits:** `app/research/check.py`; `app/graph/research.py`; `tests/test_research.py` (copy); `tests/test_budget.py` (learner writes).
3. **Reference:** `code/app/research/check.py:41-45` (constants), `:50-56` (`CheckRun`, `pages_used` added 27 Nov), `:59-83` (`run_checks`), `:86-93` (`_budget_stop`, now also checks the page cap), `:96-116` (`_verdict`), `:119-125` (`_counts`), `:128-134` (`_citations`), `:137-141` (`_unique`), `:144-150` (`_result`). Re-checked 27 Nov 2026; `code/app/graph/research.py:23-53` (`_SafeSearch`, with the retry added 28 Nov), `:56-70` (`make_research_node`).
4. **Concepts to look up:** `Callable[[], float]` injected clock, `time.monotonic`, `dict.setdefault`, `typing.Literal`, `pydantic.BaseModel` for `CheckRun`, a `Protocol` for the search client, `try/except Exception` that records `type(exc).__name__`.
5. **Concept questions before coding:**
   1. Why is `contradicted` checked before `verified`? <details><summary>Answer key (tutor only)</summary>The conservative answer wins. One contradiction outranks any support (`check.py:110-113`, docstring rule 3).</details>
   2. Why report a budget stop instead of raising? <details><summary>Answer key (tutor only)</summary>The reason must reach `RiskReview.stopped_reason`, and a stop forces approval (`risk.py:25`). A raise would also lose the checks already run.</details>
   3. Why record only the exception type name? <details><summary>Answer key (tutor only)</summary>Messages can contain a key or a request URL (DESIGN section 8).</details>
6. **Pseudocode:**
   1. `run_checks`: load trusted domains; `window_start = months_before(as_of, 24)`; `started = clock()`.
   2. For each `CheckDef`: if no stop yet, call `_budget_stop(searches_used, started, clock, budget)`. The search cap is checked first, then the elapsed time against `timeout_s`.
   3. If stopped, append an unknown `VendorCheck` and continue. No search.
   4. Else call `client.search(check_query(vendor, spec), MAX_RESULTS)`, count it, and call `_verdict`.
   5. `_verdict`: for each hit that counts, collect citations for the supporting phrases and the contradicting phrases.
   6. Contradictions give contradicted. Else supports give verified. Else unknown. Citations are de-duplicated.
   7. `_counts`: the hit has a date, the date is between `window_start` and `as_of` inclusive, and the host is trusted.
   8. `make_research_node`: return no checks when the route is off. Else wrap the client in `_SafeSearch`, run `run_checks`, grade each check with `grade_check` (Stage 2.2), and return checks, `stopped_reason` and `research_errors`.
   9. `_SafeSearch.search`: call the inner search through `call_with_retry` with `SEARCH_TRANSIENT` (timeouts, connection errors and httpx transport errors). When the attempts run out, append `<TypeName> after N attempts` and return []. Any other exception appends its type name and returns [] at once.
7. **Learner writes:**
   - `app/research/check.py`: `CheckRun`, `run_checks`, `_budget_stop`, `_verdict`, `_counts`, `_citations`, `_unique`, `_result`.
   - `app/graph/research.py`: `_SafeSearch` (with `attempts` and `sleep` arguments, 28 Nov), `make_research_node`.
   - `tests/test_budget.py`: a test that a cap of 1 gives `stopped_reason == "search cap"` with every check still present; a test that a raising search client does not raise out of `make_research_node`.
8. **Review checklist (tutor):**
   1. `_budget_stop` checks the search count, then the page cap, then the clock (`check.py:87-92`). `run_checks` never calls search after a stop (`check.py:75-77`).
   2. Checks not run still get a row with verdict unknown (`check.py:76`).
   3. `_counts` uses `window_start <= published <= as_of`, both inclusive (`check.py:123`).
   4. Contradicted beats verified (`check.py:110-113`).
   5. `_SafeSearch` records the type name, or `<TypeName> after N attempts` after a retry (`research.py:49`, `:52`).
   6. `make_research_node` returns checks even when empty, and never raises (`research.py:58-59`).
   7. `grade_check` runs after `run_checks` (`research.py:63`), so an uncited verified becomes unknown.
9. **Common mistakes:**
   - Calling the clock once, at the start only. Spot: `test_wall_clock_limit_stops_the_run_and_says_so` fails at the second check.
   - Calling the clock after a stop. Spot: the test's three clock values run out and raise StopIteration.
   - Counting only successful searches. Spot: a failing client never reaches the cap.
   - Retrying every exception. Spot: `test_search_does_not_retry_a_bad_reply` shows three calls where the answer is one.
10. **Verify:** from the learner folder, `python -m pytest tests/test_research.py tests/test_budget.py -q --noconftest` shows the 15 research tests and your 2 budget tests passing. Then `python -m pytest tests/test_retry.py -q` passes all twelve retry cases.
11. **Known reference issues:**
    - DESIGN section 12, item 9: the wall-clock limit covers the research step only. Policy answers and graders have no timeout.
    - DESIGN section 12, item 10 and `code/README.md`: `max_pages` is required by `Budget` (`schemas.py:80`) and never used.
    - Found while reading this file, not in the README: `checks.json` `no_recent_breach` contradicts on the phrase "suffered a data breach in", and it does not check when that breach happened. A hit dated 2026 that reports a 2019 breach makes the check contradicted, so the review is high risk. The reference fixture hides this with an undated hit. In the learner's version, match the event date as well, or narrow the phrase, and add a test.
    - Phrase matching is literal: "has not suffered a data breach in" can match the contradicting phrase (`docs/DEMO_CHECKLIST.md`, limits).
    - A search already running is not cut short by the budget (`docs/DEMO_CHECKLIST.md`, limits).
    - The retry (28 Nov) can spend time before the wall-clock check. Three attempts with backoff sleep at most 1.5 s, and a slow search can still run past `timeout_s` (DESIGN section 12, item 9).
12. **Recall questions after the stage:**
    1. Walk through the second check when the clock is past `timeout_s`. <details><summary>Points a good answer must contain</summary>The stop reason is set to "wall-clock limit". That check and the rest become unknown rows. No search runs.</details>
    2. Why does one failed search not fail the run? <details><summary>Points a good answer must contain</summary>`_SafeSearch` returns no hits and records the type name. The check becomes unknown, which is medium risk, and the review is still produced.</details>
    3. What turns a check into high risk? <details><summary>Points a good answer must contain</summary>A contradicted verdict (`risk.py:19-20`).</details>
13. **Done when:** the 15 research tests and your 2 budget tests pass, and the learner can explain the search-cap path and the clock path separately.

### Stage 3.3: The page cap (added 27 Nov)

1. **Goal:** `run_checks` stops before a search once the hits it has read reach `budget.max_pages`. The checks that did not run come back "unknown" with the reason "page cap".
2. **Files the learner creates or edits:** `app/research/check.py` (`STOP_PAGE_CAP`, `pages_used`, the `room` line in `run_checks`, the page test in `_budget_stop`); `tests/test_research.py` (`test_page_cap_stops_the_run_and_says_so`).
3. **Reference:** `code/app/research/check.py:44` (`STOP_PAGE_CAP`), `:55` (`pages_used`), `:78-81` (`room`, the search, the count), `:86-93` (`_budget_stop`). `code/tests/test_research.py:154-162`.
4. **Concepts to look up:** `min()` on two integers; list slicing to a cap; state that carries across loop iterations (`CheckRun`); a Pydantic field with a default.
5. **Concept questions before coding:**
   1. Why count hits read rather than requests made? <details><summary>Answer key (tutor only)</summary>The budget is for what the review uses. A search that returns hits the run then drops still costs the page budget, so the count must follow the hits kept, which is `len(hits)` after the `[:room]` slice.</details>
   2. Why check the page cap before the wall clock? <details><summary>Answer key (tutor only)</summary>A counter is cheap and deterministic. Checking it first also keeps the clock reads in the wall-clock test unchanged, one read per check.</details>
   3. Why do the skipped checks come back as "unknown" and not left out? <details><summary>Answer key (tutor only)</summary>The review must show every check. An unknown check is medium risk and goes to a human, so a stop never looks like a clean result.</details>
6. **Pseudocode:**
   1. Before each check, check the search count, then the pages used against `max_pages`, then the clock.
   2. Compute `room = max_pages - pages_used`.
   3. Ask the client for `min(5, room)` hits and keep at most `room` of them.
   4. Add the number kept to `pages_used`, then build the verdict as before.
7. **Learner writes:** the `room` line and the slice; the `pages_used` update; the page check in `_budget_stop`; the test.
8. **Review checklist (tutor):**
   1. The page check runs before the search, so `room` is never zero at the search (`check.py:78`).
   2. `pages_used` counts the hits kept, not the hits returned (`check.py:81`).
   3. The wall-clock test still passes with its three clock readings (`test_wall_clock_limit_stops_the_run_and_says_so`).
   4. The evaluation cases still pass with 12 pages (`tests/test_evaluation.py`), because the 7 hits in the fixtures fit.
9. **Common mistakes:**
   - Counting `len(hits)` before the slice. Spot: `pages_used` can go above `max_pages`.
   - Checking the page cap after the search. Spot: the last search runs with zero room.
   - Reading the clock more than once per check. Spot: the wall-clock test receives the wrong clock values.
10. **Verify:** `python -m pytest tests/test_research.py -q`. Pass: all research tests, including the page-cap test. Then `python -m pytest tests/test_evaluation.py -q`.
11. **Known reference issues:**
   - No page is fetched in v1, so a "page" is a search hit (DESIGN section 12, item 10). A fetch step would need its own cap.
   - The stop reason is data, not an exception, so the review shows it through `stopped_reason`.
12. **Recall questions after the stage:**
    1. What happens when `max_pages` is 3 and the first check returns 2 hits? <details><summary>Points a good answer must contain</summary>The second check asks for one hit, and the run stops before the third check with "page cap".</details>
    2. Why is a page cap a budget and not a retry rule? <details><summary>Points a good answer must contain</summary>It bounds the cost and the evidence read per review, whatever the search returns.</details>
    3. Name one thing the page cap does not limit. <details><summary>Points a good answer must contain</summary>The policy answers and the graders, which make model calls outside `run_checks` (DESIGN section 12, item 9).</details>
13. **Done when:** `tests/test_research.py` passes, and the learner can explain the page-cap path and the search-cap path separately.

**Phase 3 end.**
- **Evidence Ledger prompt:** ask for *Ran & Passed* (`test_research.py`, `test_budget.py`), *Read statically* (the `_SafeSearch` path), and *Untested* (the live Tavily reply shape, which needs a key).
- **Senior interview questions:**
  1. A 2019 breach in a 2026 article makes a check contradicted. Why does the rule allow it, and what is the fix? <details><summary>Answer hint</summary>The rule matches the phrase, not the event date. Match the event date too, or narrow the phrase, and add a test (`checks.json` `no_recent_breach`).</details>
  2. Why report the budget stop as data instead of raising? <details><summary>Answer hint</summary>`stopped_reason` reaches the review, and `risk.py:25` forces approval. A raise would discard the checks already run.</details>
  3. The wall-clock limit covers research only. What does that do to the 45-second latency target? <details><summary>Answer hint</summary>DESIGN section 12, item 9. Policy answers and graders have no timeout, so an unbounded model call can break the target.</details>
  4. A search returns a string, not a dict. Trace what happens. <details><summary>Answer hint</summary>`parse_results` raises ValueError. `_SafeSearch` catches it, records "ValueError", and returns no hits. The check is unknown and the review is medium.</details>

---

## Phase 4: Risk and the approval pause (extra)

One line: builds `compute_risk`, the questionnaire drafts, the final review and the approval interrupt. Done when: `test_high_risk_review_pauses_at_approval_and_does_not_finish` and `test_low_risk_review_runs_in_order_and_finishes` pass. Note: `approval.py` imports `gate.py`, so do the `payload_hash_of` part of Stage 5.1 before Stage 4.2 runs.

### Stage 4.1: Risk level, questionnaire drafts and the final review

1. **Goal:** `compute_risk` returns the level and the approval need, in Python. `draft_questionnaire` builds drafts from citations only. `assemble` builds the `RiskReview` from state.
2. **Files the learner creates or edits:** `app/graph/risk.py`; `app/questionnaire/__init__.py`; `app/questionnaire/draft.py`; `app/graph/finish.py`; `tests/test_risk.py` (copy); `tests/test_questionnaire.py` (copy); `tests/fixtures/requirements.json` (already copied).
3. **Reference:** `code/app/graph/risk.py:13-25` (`compute_risk`), `:28-33` (`risk_level`); `code/app/questionnaire/draft.py:12-27` (`draft_questionnaire`), `:30-38` (`_item`); `code/app/graph/finish.py:3` (the `UTC` import), `:10-13` (`_notes`), `:16-32` (`assemble`), `:35-39` (`questionnaire`), `:42-44` (`finish`).
4. **Concepts to look up:** set comprehensions, `dict.get(key, default)`, `dict.fromkeys` (ordered de-duplication), `from datetime import UTC` and `datetime.now(UTC)` (Python 3.11 or later), `BaseModel.model_validate`, `TypedDict` key access. DESIGN section 3 reuses the verdicts-in-code rule from `p06-deep-search-agents/`: `compute_risk` owns the level, never the model.
5. **Concept questions before coding:**
   1. A must-have requirement is missing from the findings. What level, and why? <details><summary>Answer key (tutor only)</summary>Unknown, then medium (`risk.py:17`, `:21-22`). Fail closed.</details>
   2. A budget stopped the research and the level is low. Does a human approve? <details><summary>Answer key (tutor only)</summary>Yes. The approval need is true whenever `stopped_reason` is set (`risk.py:25`).</details>
   3. Research was skipped and every must-have is met. What is the level? <details><summary>Answer key (tutor only)</summary>Low, with the reason only in `notes`. DESIGN section 12, item 1 calls this a gap.</details>
6. **Pseudocode:**
   1. `compute_risk(findings, must_have_ids, checks, stopped_reason)`: map each finding's id to its verdict. For each must-have id, use its verdict or unknown.
   2. If any must-have is not_met, or any check is contradicted: high.
   3. Else if any must-have is unknown, or any check is unknown: medium.
   4. Else low. Approval is needed when the level is not low, or when `stopped_reason` is set.
   5. `risk_level(state)`: build the must-have ids from `state["requirements"]`. Write `risk` and `needs_human_approval`.
   6. `draft_questionnaire(findings, requirements)`: index requirements by id. An unknown id gives needs_evidence with "No requirement text found for <id>.". A cited finding gives drafted, with the unique quotes joined by a space. An uncited finding gives needs_evidence with an empty answer.
   7. `_notes(state)`: the route reason first, then "search error: <type name>" for each research error.
   8. `assemble(state, generated_at)`: build the `RiskReview` with `model_validate` for each child.
   9. `finish(state)`: call `assemble` with `datetime.now(UTC)` and store the review as a dict.
7. **Learner writes:**
   - `app/graph/risk.py`: `compute_risk`, `risk_level`.
   - `app/questionnaire/draft.py`: `draft_questionnaire`, `_item`.
   - `app/graph/finish.py`: `_notes`, `assemble`, `questionnaire`, `finish`.
8. **Review checklist (tutor):**
   1. A missing must-have defaults to "unknown" (`risk.py:17`).
   2. A not_met on any must-have is high, even with unknown checks (`risk.py:19-20`).
   3. A low review with a budget stop still needs approval (`risk.py:25`).
   4. A finding with an unknown requirement id does not crash (`draft.py:17-20`).
   5. The draft answer is quotes only, with no model text (`draft.py:22-26`).
   6. `_notes` is not part of the approval hash (`finish.py:11`; ADR-002).
   7. `finish.py` imports `UTC` from `datetime` (line 3). That needs Python 3.11 or later.
9. **Common mistakes:**
   - Checking unknown before not_met, so a not_met comes out as medium. Spot: `test_a_must_have_not_met_is_high` fails.
   - Looping over findings instead of must-have ids, so a missing must-have is ignored. Spot: `test_a_missing_must_have_finding_is_medium` fails.
   - Writing the draft from the finding's rationale instead of its quotes. Spot: `draft_answer` is not a substring of any citation.
   - `datetime.utcnow()`. Spot: a naive datetime in `generated_at`, which then compares badly. Use `datetime.now(UTC)`.
10. **Verify:** from the learner folder, `python -m pytest tests/test_risk.py tests/test_questionnaire.py -q --noconftest` shows 12 passed.
11. **Known reference issues:**
    - DESIGN section 12, item 1 and section 13, question 4: a skipped research with no must-have in a research category can come out low, with no open-web evidence. Decide before any live use. The reference does not change this.
    - ADR-002 and DESIGN section 12, item 11: the approval hash excludes `notes`.
    - `finish.py:3` and `approval.py:8` need Python 3.11 or later (`code/README.md` verify item 7).
12. **Recall questions after the stage:**
    1. Which three inputs decide the risk level? <details><summary>Points a good answer must contain</summary>The must-have verdicts, the check verdicts, and for approval the stop reason.</details>
    2. Why are drafts built without a model? <details><summary>Points a good answer must contain</summary>Drafts go to a human. A draft with no citation must be needs_evidence, not a guess.</details>
    3. Why is the level computed in Python and not by the model? <details><summary>Points a good answer must contain</summary>The CONTRACT rule. A one-line rule can be read by a reviewer and tested.</details>
13. **Done when:** the 12 tests pass, and the learner can state the three risk rules from memory.

### Stage 4.2: Graph wiring, the approval interrupt and resume

1. **Goal:** `build_review_graph` wires every node. `approval` pauses with `interrupt()` when a human is needed, and re-pauses on a refusal. `run_review` and `resume_review` drive the graph.
2. **Files the learner creates or edits:** `app/graph/approval.py`; `app/graph/orchestrate.py`; `app/gate.py` (`payload_hash_of` from Stage 5.1, and a one-line `decide` that raises NotImplementedError until Stage 5.2); `tests/conftest.py` (copy); `tests/fakes.py` (copy the rest); `tests/test_graph_flow.py` (copy).
3. **Reference:** `code/app/graph/approval.py:17-42` (`approval`), `:45-46` (`route_after_approval`); `code/app/graph/orchestrate.py:7-9` (imports), `:21-51` (`build_review_graph`), `:54-57` (`_config`), `:60-65` (`_outcome`), `:68-82` (`run_review`), `:85-96` (`resume_review`); `code/app/graph/approval.py:8` (`datetime.UTC`).
4. **Concepts to look up:** `langgraph.graph.StateGraph`, `START`, `END`, `add_node`, `add_edge`, `add_conditional_edges(source, fn, [targets])`, `compile(checkpointer=...)`, `langgraph.types.interrupt`, `langgraph.types.Command(resume=...)`, `langgraph.checkpoint.memory.MemorySaver`, `graph.invoke`, `graph.get_state`, `snapshot.next`, the `__interrupt__` key of the invoke result.
5. **Concept questions before coding:**
   1. What happens to the approval node when the review resumes? <details><summary>Answer key (tutor only)</summary>It runs again from its first line. The payload is rebuilt from checkpointed state. Nothing above `interrupt()` writes (`approval.py:1-6`).</details>
   2. Why return `approval_error` instead of raising on a refusal? <details><summary>Answer key (tutor only)</summary>A raise leaves the bad answer as the resume value, so every retry replays it. The self-loop re-pauses with the reason (ADR-002).</details>
   3. What is the thread id, and what does the checkpointer key on? <details><summary>Answer key (tutor only)</summary>The review id. `_config` puts it in the run config (`orchestrate.py:54-57`).</details>
6. **Pseudocode:**
   1. `build_review_graph`: raise ValueError when `checkpointer` is None (`orchestrate.py:30-31`).
   2. Add the nodes: intake, policy_answers, rule_match, vendor_checks, risk_level, questionnaire, approval, finish.
   3. Edges: START to intake to policy_answers to rule_match. A conditional edge from rule_match, through `route_after_rules`, to vendor_checks or risk_level. vendor_checks to risk_level to questionnaire to approval.
   4. A conditional edge from approval, through `route_after_approval`, to approval (on refusal) or finish. finish to END. Compile with the checkpointer.
   5. `approval(state)`: if no approval is needed, return {}. Else assemble the review, and build the payload: kind, review_id, risk_level, stopped_reason, payload_hash, refused (the state's `approval_error`), review.
   6. `answer = interrupt(payload)`. If the answer is not a dict, set `approval_error`. Else call `decide` with reviewer_id, decision and payload_hash from the answer. On ValueError, set `approval_error`. On success, set approval_status, reviewer_id, and `approval_error` to None.
   7. `run_review`: build the request (vendor, requirements, answers), the config, call `graph.invoke`, return `_outcome`.
   8. `_outcome(result)`: if `__interrupt__` is present, return its first value. Else return `RiskReview` from `result["review"]`.
   9. `resume_review`: `graph.invoke(Command(resume={reviewer_id, decision, payload_hash}), config)`, then `_outcome`.
7. **Learner writes:**
   - `app/graph/approval.py`: `approval`, `route_after_approval`.
   - `app/graph/orchestrate.py`: `build_review_graph`, `_config`, `_outcome`, `run_review`, `resume_review`.
   - `app/gate.py`: `payload_hash_of` (Stage 5.1) and the one-line `decide` stub.
8. **Review checklist (tutor):**
   1. Nothing before `interrupt()` writes or calls the network (`approval.py:17-30`).
   2. The self-loop is conditional on `approval_error` (`orchestrate.py:49`; `approval.py:45-46`).
   3. Each run passes `user_id` and `thread_id` in `configurable` (`orchestrate.py:54-57`).
   4. `_outcome` checks `__interrupt__` before it reads `review` (`orchestrate.py:62-65`).
   5. `run_review`'s request holds vendor, requirements and answers only, with no user id (`orchestrate.py:77-81`).
   6. A missing checkpointer raises at build time (`orchestrate.py:30-31`).
   7. Edge START to intake exists (`orchestrate.py:42`).
9. **Common mistakes:**
   - Writing the review to a store inside `approval`. Spot: a second write after each resume.
   - Raising from `decide` inside `approval` instead of returning `approval_error`. Spot: resume raises and `test_refusals_keep_review_paused_until_a_valid_reviewer` fails.
   - No self-loop edge, so a refusal goes to finish. Spot: a refused decision completes the review.
   - No checkpointer. Spot: `build_review_graph` raises at start-up.
10. **Verify:** from the learner folder, `python -m pytest tests/test_graph_flow.py -q` shows 7 passed. The grader-refused test depends on Stage 2.2.
11. **Known reference issues:**
    - `code/README.md` verify items 3 and 4: check the import paths `langgraph.graph`, `langgraph.types`, `langgraph.checkpoint.base` and `langgraph.checkpoint.memory`, and that `__interrupt__` appears in the invoke result (`orchestrate.py:62`). Run `test_refusals_keep_review_paused_until_a_valid_reviewer` first, because it tests the re-pause loop.
    - `test_nodes_run_in_contract_order` assumes a paused node is not listed as a finished update (`code/README.md` item 4).
    - ADR-002 consequences: LangGraph's behaviour with several interrupts on one node is untested. It is the first thing to check in Phase 5.
    - `approval.py:8` needs Python 3.11 or later.
12. **Recall questions after the stage:**
    1. Why do the tests and the API both use `MemorySaver`, and what does that cost? <details><summary>Points a good answer must contain</summary>The checkpoint lives for the process only. A restart loses every paused review (DESIGN section 12, item 5).</details>
    2. What does `Command(resume=...)` deliver? <details><summary>Points a good answer must contain</summary>The value that the paused `interrupt()` call returns to the node.</details>
    3. How do you tell a paused run from a finished one? <details><summary>Points a good answer must contain</summary>The result has an `__interrupt__` key when paused, and a `review` key when finished.</details>
13. **Done when:** `test_graph_flow.py` passes (7 tests), and the learner can explain the refusal loop in two sentences.

**Phase 4 end.**
- **Evidence Ledger prompt:** ask for *Ran & Passed* (`test_risk.py`, `test_questionnaire.py`, `test_graph_flow.py`), *Read statically* (the self-loop edge), and *Untested* (LangGraph behaviour under repeated refusals, beyond the one test).
- **Senior interview questions:**
  1. Why must nothing be written above `interrupt()`? <details><summary>Answer hint</summary>The node runs again from its first line on resume. A write above the interrupt happens twice.</details>
  2. Why re-pause on a refusal instead of raising? <details><summary>Answer hint</summary>ADR-002. A raise leaves the bad answer as the checkpoint's resume value, so every retry replays it.</details>
  3. A low-risk review with a budget stop pauses for a human. Is that a bug? <details><summary>Answer hint</summary>No. `risk.py:25` and DESIGN section 1, requirement F7: a budget stop always needs approval.</details>
  4. The checkpointer is in memory. What happens on restart, and what would you change? <details><summary>Answer hint</summary>All paused reviews are lost (DESIGN section 12, item 5). Use a durable checkpointer and a review table keyed by `user_id`, as in Trip Buddy.</details>

---

## Phase 5: Gate, self-approval and payload hash (extra)

One line: builds the approval gate: the payload hash and `decide()`. Done when: `tests/test_gate.py` passes (six cases) and `test_refusals_keep_review_paused_until_a_valid_reviewer` passes.

### Stage 5.1: The payload hash

1. **Goal:** `payload_hash_of` gives one SHA-256 for the same findings, checks and risk level, regardless of list order or timestamps.
2. **Files the learner creates or edits:** `app/gate.py` (`payload_hash_of`); `tests/test_gate.py` (copy).
3. **Reference:** `code/app/gate.py:1-6` (docstring), `:8-12` (imports), `:15-21` (`payload_hash_of`).
4. **Concepts to look up:** `hashlib.sha256`, `json.dumps(..., sort_keys=True, separators=(",", ":"), ensure_ascii=False)`, `BaseModel.model_dump(mode="json")`, `sorted(key=lambda ...)`, `str.encode("utf-8")`, `hexdigest`.
5. **Concept questions before coding:**
   1. Why sort findings and checks before hashing? <details><summary>Answer key (tutor only)</summary>The order of a list must not change the hash (`gate.py:17-18`).</details>
   2. Why leave `generated_at` out? <details><summary>Answer key (tutor only)</summary>A re-run changes it. An approval would then break with no change in content (ADR-002).</details>
   3. Why `sort_keys=True`? <details><summary>Answer key (tutor only)</summary>Dict key order must not change the bytes that are hashed.</details>
6. **Pseudocode:**
   1. Dump each finding with `model_dump(mode="json")`. Sort by `requirement_id`.
   2. Dump each check the same way. Sort by `check_id`.
   3. Body is a dict with findings, checks and `risk_level`.
   4. `canonical = json.dumps(body, sort_keys=True, separators=(",", ":"), ensure_ascii=False)`.
   5. Return the SHA-256 hex digest of the UTF-8 bytes.
7. **Learner writes:** `app/gate.py` with `payload_hash_of` only. `decide` comes in Stage 5.2.
8. **Review checklist (tutor):**
   1. Findings and checks are dumped in JSON mode, so dates are strings (`gate.py:17-18`).
   2. `generated_at` and `notes` are not in the body (`gate.py:19`).
   3. Both `sort_keys` and the separators are set (`gate.py:20`).
   4. The result is a 64-character hex string (`gate.py:21`). The API checks length 64 (`api.py:45`).
9. **Common mistakes:**
   - Hashing `str(review)` or the object's repr. Spot: the hash changes between runs with the same content.
   - No sort. Spot: `test_hash_ignores_the_timestamp_but_not_the_findings` passes for one finding and fails when order changes.
   - Including `generated_at`. Spot: the base and later reviews in that test hash differently.
10. **Verify:** `python -m pytest tests/test_gate.py -q -k hash` shows 1 passed.
11. **Known reference issues:** ADR-002 consequences: the hash excludes the vendor name and requirement text, which feed the findings. DESIGN section 12, item 11: `notes` is not in the hash.
12. **Recall questions after the stage:**
    1. What changes the hash? <details><summary>Points a good answer must contain</summary>The findings, the checks, or the risk level. Nothing else.</details>
    2. What does `ensure_ascii=False` change? <details><summary>Points a good answer must contain</summary>Non-ASCII text is hashed as its UTF-8 bytes. The same text gives the same hash on both sides.</details>
    3. Why hash the content rather than use the review id for approval? <details><summary>Points a good answer must contain</summary>A decision must apply to the content the reviewer read (ADR-002, option c).</details>
13. **Done when:** the hash test passes, and the learner can list the exact body fields.

### Stage 5.2: `decide()` and the refusals

1. **Goal:** `decide` returns a new approved or rejected review, or raises ValueError with a reason a reviewer can read. It checks in the order ADR-002 lists.
2. **Files the learner creates or edits:** `app/gate.py` (`decide`); `tests/test_gate.py` (six tests, copied).
3. **Reference:** `code/app/gate.py:24-41` (`decide`).
4. **Concepts to look up:** `hmac.compare_digest` (on bytes), `BaseModel.model_copy(update=...)`, `pytest.raises(match=...)`.
5. **Concept questions before coding:**
   1. Why is the "does not need a decision" check before the self-approval check? <details><summary>Answer key (tutor only)</summary>The most specific reason comes first. A low review needs no decision at all (`gate.py:28-29`).</details>
   2. Why `hmac.compare_digest`, when the hash is not secret? <details><summary>Answer key (tutor only)</summary>Constant-time comparison is a good habit. The hash is not a secret here, so this is not a hard requirement (`gate.py:39`).</details>
   3. Why return a copy instead of changing the review? <details><summary>Answer key (tutor only)</summary>The review stays unchanged. The approval is a new object (`gate.py:41`).</details>
6. **Pseudocode:**
   1. The decision must be "approved" or "rejected".
   2. The review must need a decision.
   3. The review must be pending.
   4. The reviewer id must be non-empty.
   5. The reviewer must not equal `review.user_id`.
   6. Compare the given hash with `payload_hash_of(review)`, using `compare_digest` on the encoded bytes.
   7. Return `review.model_copy(update={approval_status, reviewer_id})`.
7. **Learner writes:** `decide` in `app/gate.py`.
8. **Review checklist (tutor):**
   1. Each refusal raises ValueError with a readable reason (`gate.py:27-40`).
   2. The self-approval check compares `user_id` by equality (`gate.py:34-35`).
   3. The hash comparison encodes both values to bytes (`gate.py:39`).
   4. The return is `model_copy`, not a mutation (`gate.py:41`).
   5. A decided review cannot be decided again (`gate.py:30-31`).
9. **Common mistakes:**
   - Mutating the input review. Spot: a second call with the same object reports "already approved".
   - Checking the hash before the requester check. Spot: a requester with the right hash gets "payload hash" instead of "own review". `test_requester_cannot_approve_their_own_review` matches "own review".
   - Comparing hashes with `==`. It works, but say why `compare_digest` is the habit.
10. **Verify:** `python -m pytest tests/test_gate.py -q` shows 6 passed. Then `python -m pytest tests/test_graph_flow.py::test_refusals_keep_review_paused_until_a_valid_reviewer -q` passes.
11. **Known reference issues:**
    - DESIGN section 12, item 6: two reviewers can decide the same review at the same moment. There is no lock, and the "decided" check reads process memory.
    - DESIGN section 12, item 11: the reviewer approves findings, checks and risk, not `notes`.
    - The API also refuses self-approval (`api.py:134-135`). The gate checks again, so the rule does not depend on the API (DESIGN section 8).
12. **Recall questions after the stage:**
    1. What is the order of the refusals, and why? <details><summary>Points a good answer must contain</summary>From the most specific to the most general: decision value, need, already decided, reviewer id, self-approval, then the hash.</details>
    2. Where does the requester identity come from, and why? <details><summary>Points a good answer must contain</summary>The authenticated header, never the body. The body cannot carry a user id (identity invariant).</details>
    3. What does the review look like after an approval? <details><summary>Points a good answer must contain</summary>A new object with `approval_status` and `reviewer_id` set. The original is unchanged.</details>
13. **Done when:** all six `test_gate.py` tests pass, plus the refusal graph test, and the learner can say why the review is not mutated.

**Phase 5 end.**
- **Evidence Ledger prompt:** ask for *Ran & Passed* (`test_gate.py`, the refusal test), *Read statically* (the check order), and *Untested* (two decisions at the same moment).
- **Senior interview questions:**
  1. Why hash findings, checks and risk, but not `notes`? <details><summary>Answer hint</summary>ADR-002 and DESIGN section 12, item 11. Say exactly what the reviewer approves, and what they do not see approved.</details>
  2. Why does `decide` repeat the requester check that the API already makes? <details><summary>Answer hint</summary>Defence in depth. DESIGN section 8: the rule holds even if the API is bypassed or changed.</details>
  3. Two reviewers decide at the same instant. What does the gate guarantee, and what does it not? <details><summary>Answer hint</summary>DESIGN section 12, item 6. Within one process the check runs in order, but there is no lock or row lock, so a durable store needs one.</details>
  4. Why is `hmac.compare_digest` a habit here and not a security need? <details><summary>Answer hint</summary>The hash is not a secret. Its value is in the habit and in not leaking timing in other comparisons.</details>

---

## Phase 6: HTTP API with owner checks (extra)

One line: builds the FastAPI app, with identity from `X-User-Id`, owner checks and resume. It also serves `GET /me`, which shows the groups and reviewer role the server derives (28 Nov). Done when: the learner's `tests/test_api.py` passes. A user who is neither the requester nor a reviewer gets 404. A requester's own approval gets 403. A missing header gets 401.

### Stage 6.1: Request models, identity and the default graph

1. **Goal:** `ReviewIn` and `ResumeIn` reject extra top-level fields. `caller()` reads `X-User-Id` or returns 401. `default_graph()` builds the offline graph. `import app.api` works.
2. **Files the learner creates or edits:** `app/api.py` (the models, `default_graph`, and `create_app` with `caller` only); `tests/test_api.py` (first test only: 401).
3. **Reference:** `code/app/api.py:35-45` (`ReviewIn`, `ResumeIn`), `:48-68` (`default_graph`), `:82-86` (`caller`), `:158` (`app = create_app()`). Re-checked 27 Nov 2026.
4. **Concepts to look up:** `pydantic.ConfigDict(extra="forbid")`, `Field(min_length=1, max_length=50)`, `Field(min_length=64, max_length=64)`, `typing.Literal["yes", "no"]`, `fastapi.Header`, `fastapi.Depends`, `fastapi.HTTPException`, `fastapi.testclient.TestClient` (needs httpx).
5. **Concept questions before coding:**
   1. Why does `extra="forbid"` protect identity? <details><summary>Answer key (tutor only)</summary>A body field such as `user_id` is refused with 422 instead of being silently used (`api.py:36`, `:43`; DESIGN section 8).</details>
   2. Why is `default_graph` offline by default? <details><summary>Answer key (tutor only)</summary>No model and no web. Every evidence finding is unknown, so the review pauses (`api.py:48-53`; ADR-004).</details>
   3. What runs when the module is imported? <details><summary>Answer key (tutor only)</summary>`create_app()` at line 147 builds the graph. In live mode a missing setting stops the import (`api.py:78`).</details>
6. **Pseudocode:**
   1. `ReviewIn`: extra forbidden. `vendor`. `requirements` with 1 to 50 items. `answers` keyed by requirement id, values "yes" or "no".
   2. `ResumeIn`: extra forbidden. `decision` is "approved" or "rejected". `payload_hash` is exactly 64 characters.
   3. `default_graph()`: `budget_from_env()`. If `run_mode()` is "offline", use `NullChatModel` and `StubSearchClient({})`. Else call `require_live_model()`, `get_llm(max_tokens=500)`, `TavilySearchClient()`. Build the graph with `InMemoryPolicyStore`, `as_of_from_env()` and `MemorySaver`.
   4. `create_app(graph_factory=default_graph)`: build the graph once. Create the `records` dict. Define `caller()`: strip the header; raise 401 if blank.
7. **Learner writes:**
   - `app/api.py`: `ReviewIn`, `ResumeIn`, `default_graph`, `create_app` with `caller`.
   - `tests/test_api.py`: a `TestClient(create_app())` test that a missing header returns 401.
8. **Review checklist (tutor):**
   1. Both request models have `extra="forbid"` (`api.py:36`, `:43`).
   2. `caller()` reads `X-User-Id` only, not the body or query (`api.py:82-86`).
   3. Offline `default_graph` makes no network call (`api.py:53-55`).
   4. The graph is built once in `create_app`, not per request (`api.py:78`).
   5. `answers` allows only "yes" and "no" (`api.py:39`).
9. **Common mistakes:**
   - Reading the user id from the body. Spot: a top-level `user_id` is accepted, so `extra="forbid"` is missing.
   - No `min_length` on requirements. Spot: an empty list is accepted and fails later with a less clear error.
   - Calling `default_graph()` per request. Spot: the graph and its paused reviews vanish between requests.
10. **Verify:** from the learner folder, `python -c "import app.api as a; print(a.app.title)"` prints "Vendor risk assessor (v1)". Then `python -m pytest tests/test_api.py -q` passes the 401 test. Needs httpx from `requirements.txt`.
11. **Known reference issues:**
    - `code/README.md` verify item 8: FastAPI maps `x_user_id` to the `X-User-Id` header (`api.py:82`). Confirm it on your version.
    - `Vendor` and `Requirement` do not forbid extra fields (`schemas.py`). A nested extra field is dropped silently. It cannot change identity, so say that, and do not claim that every field is forbidden.
    - `api.py:63` uses an empty policy store, so every live review is medium or high (`code/README.md` known limits).
12. **Recall questions after the stage:**
    1. Why is the 401 check before any business logic? <details><summary>Points a good answer must contain</summary>No identity means no work. The check costs nothing and cannot leak a review.</details>
    2. What happens when a body has a top-level `"user_id"`? <details><summary>Points a good answer must contain</summary>422, from `extra="forbid"`.</details>
    3. Why build the graph at import in this design? <details><summary>Points a good answer must contain</summary>Fail fast on live config. The trade-off: importing the module in tests needs a valid offline config.</details>
13. **Done when:** the 401 test passes and `import app.api` works in offline mode.

### Stage 6.2: Create, read, resume and health routes

1. **Goal:** `POST /reviews` runs a review. `GET /reviews/{id}` shows the stored response to the requester or a reviewer. `POST /reviews/{id}/resume` records a decision. `GET /health` returns ok. `GET /me` returns the caller's user id, groups and reviewer flag, all derived on the server (28 Nov).
2. **Files the learner creates or edits:** `app/api.py` (the routes); `tests/test_api.py` (the 404, 403, 409 and 422 tests). `/me` also reads `user_groups_from_env` (`app/config.py`) and `groups_for` (`app/site/access.py`, added 28 Nov). Copy `access.py` from the reference; it is 18 lines.
3. **Reference:** `code/app/api.py:71-74` (`_render`), `:88-92` (`visible`), `:94-96` (`health`), `:107-123` (`create_review`), `:125-127` (`get_review`), `:129-153` (`resume`), `:98-105` (`me`, added 28 Nov), `code/app/config.py:78-95` (`user_groups_from_env`, added 28 Nov), `code/app/site/access.py:13-18` (`groups_for`, added 28 Nov).
4. **Concepts to look up:** `uuid.uuid4`, `fastapi.Depends`, `HTTPException(status_code=...)`, `fastapi.testclient.TestClient`, `reviewer_ids()` from `app/config.py`.
5. **Concept questions before coding:**
   1. Why return 404 both for a missing review and for one that is not yours? <details><summary>Answer key (tutor only)</summary>So ids cannot be probed (`api.py:91`; DESIGN section 8).</details>
   2. Why is the reviewer check before the requester check? <details><summary>Answer key (tutor only)</summary>A non-reviewer gets 403 first. The requester check then matters only for a reviewer who is also the requester (`api.py:132-135`).</details>
   3. A refused decision returns 409, but the stored record still changes. Why? <details><summary>Answer key (tutor only)</summary>A later GET must show the newest pause, with the refusal reason (`api.py:149-152`).</details>
6. **Pseudocode:**
   1. `_render(review_id, outcome)`: a RiskReview gives status complete. A dict gives status paused with the payload under `approval`.
   2. `visible(review_id, user_id)`: 404 when the id is missing or the caller is neither the requester nor in `reviewer_ids()`.
   3. `create_review`: new uuid; `run_review` in try; map ValueError to 422; store the rendered body with the requester's id; return it.
   4. `get_review`: return the stored body from `visible`.
   5. `resume`: `visible`; 403 if not a reviewer; 403 if the requester; 409 if not paused; `resume_review` in try mapping ValueError to 422; store the newest body; if refused, raise 409 with the reason; else return.
   6. `health`: `{"status": "ok", "mode": run_mode()}`.
   7. `me`: take the caller from `caller()`. Return `user_id`, `groups` from `groups_for(user_id, user_groups_from_env())`, and `reviewer` from `user_id in reviewer_ids()`. No request body is read.
7. **Learner writes:** the routes in `create_app`, and the rest of `tests/test_api.py`.
8. **Review checklist (tutor):**
   1. `visible` returns 404 for a caller who is neither requester nor reviewer (`api.py:90-91`).
   2. `resume` checks the reviewer before the requester (`api.py:132-135`).
   3. `resume` sends `reviewer_id=user_id` from the header, never from the body (`api.py:143`).
   4. A refused resume stores the new body before it raises 409 (`api.py:149-152`).
   5. `create_review` maps only ValueError to 422 (`api.py:119-120`).
   6. `/health` shows the mode only, no secrets (`api.py:96`).
   7. `/me` takes groups from `user_groups_from_env()` and the header only. `ReviewIn` refuses a `groups` field with 422 (`api.py:36`; `tests/test_access.py`).
9. **Common mistakes:**
   - 403 for another user's review. Spot: `test_another_user_gets_404` fails. It must be 404.
   - Taking `reviewer_id` from the body. Spot: `ResumeIn` gets a reviewer field. That breaks the identity invariant.
   - Not storing the newest pause after a refusal. Spot: GET after a refusal shows the old payload with `refused: null`.
10. **Verify:** `python -m pytest tests/test_api.py -q` passes at least five tests: 401, 404, 403 for the requester, 409 for not paused, and 422 for a duplicate requirement id. `tests/test_access.py` (copy it from the reference) has four API cases for `/me` and the refused body, and they pass once the route exists. By hand: `uvicorn app.api:app`, then a POST with the example body in DESIGN section 6 and the header `X-User-Id: requester-asha`. Never use a real key.
11. **Known reference issues:**
    - The reference has no API test. The duplicate-id 422 path is untested (DESIGN section 12, item 13). Your `tests/test_api.py` covers it.
    - Reviews live in memory: `records` (`api.py:79`) and `MemorySaver` (`api.py:67`). A restart loses paused reviews. `docs/DEMO_CHECKLIST.md` lines 48-49 say the API path uses a durable checkpointer. The code does not. Fix the code or the demo text.
    - No lock on concurrent decisions (DESIGN section 12, item 6). `records` grows without limit.
    - Identity is trusted from the header. The gateway must authenticate (`code/README.md` known limits; DESIGN section 8).
    - `/me` trusts the same header, so the groups it shows are only as strong as the gateway (DESIGN section 8; DESIGN section 12, item 17).
12. **Recall questions after the stage:**
    1. Why does `visible` run before the role checks in `resume`? <details><summary>Points a good answer must contain</summary>A missing review and a review that is not yours both give 404 first, so the role checks never reveal anything.</details>
    2. What does a GET show for a paused review? <details><summary>Points a good answer must contain</summary>Status paused, and the approval payload with `payload_hash`, `risk_level` and the review.</details>
    3. Why is "not paused" checked before the graph is called? <details><summary>Points a good answer must contain</summary>A completed review is not sent to the graph again. This avoids a confusing LangGraph error.</details>
13. **Done when:** the learner's five API tests pass, and a manual POST, GET and resume work with the offline graph.

**Phase 6 end.**
- **Evidence Ledger prompt:** ask for *Ran & Passed* (`import app.api`, `tests/test_api.py`), *Read statically* (the owner checks), and *Untested* (the live server with a real model).
- **Senior interview questions:**
  1. Why 404 for another user's review and not 403? <details><summary>Answer hint</summary>Ids cannot be probed. `visible()` gives the same answer for "missing" and "not yours" (`api.py:88-92`).</details>
  2. The demo checklist says the API uses a durable checkpointer. What does the code do, and what is the fix? <details><summary>Answer hint</summary>`api.py:67` uses `MemorySaver`. Use a Postgres checkpointer and a review table keyed by `user_id`, as in Trip Buddy (DESIGN section 12, item 5).</details>
  3. A nested `vendor` object carries a `user_id`. Is that a security problem? <details><summary>Answer hint</summary>No. Identity comes only from the header, and the nested model ignores the field. Say so, and say that nested models do not forbid extras.</details>
  4. `app = create_app()` runs at import. What breaks in live mode, and when? <details><summary>Answer hint</summary>A missing key or endpoint stops the import, at start-up, before any request (`api.py:57-59`, `:147`). That is intended fail-fast behaviour, but it also affects any test that imports the module.</details>

---

## Phase 7: Evals and live measurement (extra)

One line: builds the scoring and fixture harness, then one live run with measured tokens and latency. Done when: `false_approve_rate` is 0 on the labelled set (expected medium or high, got low), and one live run is recorded in DESIGN section 11 with tokens, cost and latency.

Gap to tell the learner: PHASES asks for 20 labelled reviews, and the reference has 6 fixtures. The reference has no token or latency logging. Its hand-count test uses five cases with a false-approve rate of 0.25 (`test_evaluation.py:35-43`), which is not a result for the fixture set.

### Stage 7.1: Scoring the labelled cases

1. **Goal:** `score_reviews` returns accuracy and the false-approve rate. The rate is None when no case is expected at medium or high.
2. **Files the learner creates or edits:** `app/evaluation/__init__.py`; `app/evaluation/report.py`; `tests/test_evaluation.py` (copy).
3. **Reference:** `code/app/evaluation/report.py:18-24` (`EvalSummary`), `:27-52` (`score_reviews`), `:55-71` (`render_markdown`).
4. **Concepts to look up:** `pydantic.BaseModel`, set difference, `sum(1 for ...)`, dict comprehension, `pytest.approx`, `pytest.raises(match=...)`.
5. **Concept questions before coding:**
   1. Why is the false-approve denominator "expected medium or high"? <details><summary>Answer key (tutor only)</summary>A false approval exists only for a case that should not be low (`report.py:1-5`).</details>
   2. Why None and not 0 when there are no such cases? <details><summary>Answer key (tutor only)</summary>Zero would look like a pass. `test_a_low_expected_case_gives_no_rate_not_zero` checks it.</details>
   3. Why reject a review with no label? <details><summary>Answer key (tutor only)</summary>A silent skip would make accuracy look better (`report.py:34-39`).</details>
6. **Pseudocode:**
   1. Reject an empty review list. Reject duplicate vendor ids.
   2. Reject a review with no expected label. Reject a label with no review.
   3. Correct means `risk_level` equals the expected level. Count it.
   4. `not_low` is the list of cases whose expected level is medium or high. False approves are those in `not_low` whose `risk_level` is low.
   5. The rate is false approves divided by `not_low`, or None when `not_low` is empty.
   6. Return an `EvalSummary`.
7. **Learner writes:** `app/evaluation/report.py`: `EvalSummary`, `score_reviews`, `render_markdown`.
8. **Review checklist (tutor):**
   1. Duplicate vendor ids raise (`report.py:32-33`).
   2. The false-approve count uses only expected-not-low cases that came out low (`report.py:43-44`).
   3. The None path exists (`report.py:51`).
   4. `render_markdown` prints the n/a text for None (`report.py:56-60`).
9. **Common mistakes:**
   - Dividing by all cases. Spot: the hand-count test gives 0.2, not 0.25.
   - Returning 0.0 when no case is expected not-low. Spot: `test_a_low_expected_case_gives_no_rate_not_zero` fails.
   - Keying the map by name, not `vendor_id`. Spot: the label check raises "no expected level".
10. **Verify:** from the learner folder, `python -m pytest tests/test_evaluation.py -q --noconftest` shows 18 passed (6 plain tests, plus 6 cases each for two parametrised tests). Needs `tests/fixtures/vendors/` and Phase 3.
11. **Known reference issues:**
    - The hand count in `test_evaluation.py:35-43` is for five made-up reviews. Do not quote its 0.25 as an eval result.
    - DESIGN section 10 targets: false-approve rate 0 and accuracy at least 0.90. Neither is measured.
12. **Recall questions after the stage:**
    1. What does a false approve mean for the reviewer? <details><summary>Points a good answer must contain</summary>A low result needs no human approval, so the system approved by default.</details>
    2. Why check the formula with hand-counted values? <details><summary>Points a good answer must contain</summary>An independent count catches a wrong denominator that a self-written expected value would hide.</details>
    3. Why reject unlabelled vendors? <details><summary>Points a good answer must contain</summary>The labels define correctness. A skipped vendor would hide errors from the metric.</details>
13. **Done when:** the 18 tests pass, and the learner can hand-count one example.

### Stage 7.2: Labelled fixtures and the offline starter

1. **Goal:** the vendor fixtures load, each with its expected level and check verdicts (six in the reference, growing toward 20). `python -m app.starter.run_offline --vendor "Cobalt Pay"` runs one review end to end.
2. **Files the learner creates or edits:** `app/evaluation/cases.py`; `app/starter/__init__.py`; `app/starter/run_offline.py`; `tests/fixtures/vendors/*` (the reference six, plus your new pairs); `tests/fixtures/policies/*.md`; `tests/fixtures/requirements.json`.
3. **Reference:** `code/app/evaluation/cases.py:23-37` (fixture models), `:40-52` (`Case`, `search_client`), `:55-71` (`load_case`), `:74-77` (`load_cases`); `code/app/starter/run_offline.py:38-44` (constants, `BUDGET` at `:42`), `:47-74` (`ScriptedModel`), `:77-98` (`run_one`), `:101-107` (`_pick_case`), `:110-126` (`main`).
4. **Concepts to look up:** `dataclasses.dataclass(frozen=True)`, `Path.glob`, `Path.parents[2]`, `argparse`, `ConfigDict(extra="forbid")`, `Literal[True]`, `BaseChatModel._generate`.
5. **Concept questions before coding:**
   1. Why does each fixture carry `"fictional": true`? <details><summary>Answer key (tutor only)</summary>`test_fixtures_are_fictional` checks the hosts end in `.example.test`, so real data cannot slip in (`test_evaluation.py:97-102`).</details>
   2. What does `ScriptedModel` prove? <details><summary>Answer key (tutor only)</summary>Wiring and parsing only. Its replies are scripted, not judged (`run_offline.py:9-11`, `:49-52`).</details>
   3. Why must every fixture name every check? <details><summary>Answer key (tutor only)</summary>An incomplete label hides a check from the score (`cases.py:63-64`).</details>
6. **Pseudocode:**
   1. Each case is a vendor JSON file: `fictional` flag, `vendor`, `expected_risk_level`, `expected_check_verdicts` for all checks, and `hits_file`.
   2. Each hits file: a `fictional` flag and hits keyed by check id. Unknown ids raise.
   3. `load_case`: validate both files. Reject unknown check ids. Require every check.
   4. `Case.search_client()`: a `StubSearchClient` keyed by `check_query` for each check.
   5. `run_one(case)`: build an `InMemoryPolicyStore` from the policy markdown, chunked for the demo user. Load the requirements. Build the graph with `ScriptedModel`, the case's search client, `BUDGET` and `AS_OF`. Run the review.
   6. `main`: pick the vendor, run, print the JSON. If it is a RiskReview, score it and print the markdown table. If paused, print the payload and say the starter does not resume.
7. **Learner writes:**
   - `app/evaluation/cases.py`.
   - `app/starter/run_offline.py`: `ScriptedModel`, `run_one`, `main`.
   - Four more vendor fixture pairs, to reach 10 cases, then toward 20. Each pair uses `*.example.test` hosts and a `fictional` flag.
8. **Review checklist (tutor):**
   1. `load_case` rejects unknown check ids in hits (`cases.py:59-62`).
   2. `load_case` requires every check to be named (`cases.py:63-64`).
   3. `DEFAULT_DIR` is `tests/fixtures/vendors` via `parents[2]` (`cases.py:19`).
   4. `ScriptedModel` raises on a prompt with no known marker (`run_offline.py:72-73`).
   5. `run_one` uses the real graph (`run_offline.py:83-91`), not a separate path.
   6. `main` prints the eval only for a finished review (`run_offline.py:117-125`).
9. **Common mistakes:**
   - A real-looking domain in a fixture. Spot: `test_fixtures_are_fictional` fails.
   - A hits key that does not match a check id. Spot: `load_case` raises "unknown check ids".
   - Assuming the starter resumes a paused review. Spot: it prints the payload and stops (`run_offline.py:119`).
10. **Verify:** `python -m pytest tests/test_evaluation.py -q` passes with your new fixtures. Then `python -m app.starter.run_offline --vendor "Cobalt Pay"` prints a review whose `risk_level` is "low".
11. **Known reference issues:**
    - PHASES P7 asks for 20 labelled reviews. The reference has 6, and `test_fixture_set_has_two_cases_per_risk_level` asserts 6. Growing the set means updating that test on purpose.
    - `run_offline.py:42` sets `max_pages=12`, and `config.py:16` sets 8. Pick one.
    - The offline Cobalt Pay "low" result depends on BM25 matching each must-have to some clause, and on the scripted replies (DESIGN section 11). It shows wiring, not judgement.
    - The starter prints no eval summary when a run pauses (`code/README.md`, review pass open items).
12. **Recall questions after the stage:**
    1. What does the starter's `ScriptedModel` answer? <details><summary>Points a good answer must contain</summary>Policy prompts get "met", citing the top clause. Grader prompts get supported true. Any other prompt raises.</details>
    2. Why does the loader reject a missing check? <details><summary>Points a good answer must contain</summary>Each check needs a label. A missing label hides that check from the metric.</details>
    3. Where do the starter's inputs come from? <details><summary>Points a good answer must contain</summary>Policy markdown, chunked into the store. The requirements JSON. The case's stub search client.</details>
13. **Done when:** the starter prints a review, and the evaluation tests pass with your fixtures.

### Stage 7.3: One live run with tokens, cost and latency

1. **Goal:** one live review, with measured input and output tokens, cost and latency, recorded with its date and commit. The reference has no code for this stage.
2. **Files the learner creates or edits:** `app/evaluation/measure.py` (learner writes: a small record of tokens, latency and risk level, with no review text); one run record added to the learner's copy of DESIGN section 11.
3. **Reference:** none in `code/` for token or latency logging. Use DESIGN section 10 (live evals table), section 11 (cost and latency budget), `docs/EVAL_REPORT_TEMPLATE.md` (the report shape). The live branch is `code/app/api.py:56-59`.
4. **Concepts to look up:** `time.perf_counter`, `AIMessage.usage_metadata` (input and output token counts) or a LangChain callback handler (verify on your version), `decimal.Decimal` for money.
5. **Concept questions before coding:**
   1. Where do token counts come from in LangChain? <details><summary>Answer key (tutor only)</summary>The reply's `usage_metadata`, or a callback handler. Check the attribute on your installed version.</details>
   2. Why compute cost in Python? <details><summary>Answer key (tutor only)</summary>Architecture invariant: money and cost maths are plain Python, never LLM output.</details>
   3. What must the measurement log never contain? <details><summary>Answer key (tutor only)</summary>Review text or quotes. DESIGN section 7: logs must not print the review body.</details>
6. **Pseudocode:**
   1. Start a timer before the run and stop it after the run, so searches are included.
   2. Read token counts from each live model reply: policy answers, graders, check grader.
   3. Sum input and output tokens across the run.
   4. Cost = input tokens times input price, plus output tokens times output price, plus searches times credit price (DESIGN section 11). Use the price sheet for the run day.
   5. Write one record: date, commit, mode, tokens in and out, cost, latency, risk level. Nothing else.
   6. Report one run as one run. Do not call it a p95 unless you have a sample.
7. **Learner writes:** `app/evaluation/measure.py` and the one recorded run.
8. **Review checklist (tutor):**
   1. The record holds numbers and the risk level only, with no quotes or vendor text.
   2. The token sums come from the live replies, not from an estimate.
   3. Cost is shown with `Decimal` or fixed-point, not `float`, if money is shown.
   4. The timer covers the whole run, searches included.
9. **Common mistakes:**
   - Reporting the DESIGN section 11 estimate as a measured number. Spot: a figure with no run date or commit.
   - Logging quotes next to the tokens. Spot: a log line contains quote text.
   - A price from memory. Spot: the record has no price-sheet date.
10. **Verify:** one live run through the API with `VENDOR_RISK_MODE=live`, the names from `.env.example`, and values in the repo-root `.env`. The record exists with tokens, cost and latency, and contains no review text.
11. **Known reference issues:**
    - The API's policy store is empty, so live reviews are medium or high (`api.py:63`; `code/README.md` open items). Wire a policy loader first, or a measured run says little about low-risk accuracy (DESIGN section 12, item 8).
    - The Tavily reply shape is unverified (`search.py:91-92`). A live run can fail there. Print the reply's type once with your own key.
    - Live mode fails at start-up when config is missing (`api.py:57-59`; `config.py:105-109`).
    - DESIGN section 11 estimates a worst-case latency of 36 to 72 seconds, above the 45-second p95 target. The live run may miss it.
12. **Recall questions after the stage:**
    1. Why is one live run not a p95? <details><summary>Points a good answer must contain</summary>A p95 needs a sample. One run is one observation.</details>
    2. Which numbers go in the record? <details><summary>Points a good answer must contain</summary>Date, commit, mode, input and output tokens, cost, latency, and risk level.</details>
    3. Which metric matters most for a risk assessor, and why? <details><summary>Points a good answer must contain</summary>False approve (DESIGN section 1). Latency and cost matter, but a fast false approval is the worst outcome.</details>
13. **Done when:** one live run is recorded with tokens, cost and latency, and the learner labels it "measured", not "estimated".

**Phase 7 end.**
- **Evidence Ledger prompt:** ask for *Ran & Passed* (`test_evaluation.py`, the starter run), *Read statically* (the scoring formula), and *Untested* (the live run, until it is recorded).
- **Senior interview questions:**
  1. Why is false approve the metric that matters? <details><summary>Answer hint</summary>A low result needs no approval (`report.py:1-5`). DESIGN section 1 says a high-risk review is never marked low.</details>
  2. The fixture set gives a rate of 0 on 6 cases. What can you claim? <details><summary>Answer hint</summary>Quote the count, not the rate. Six cases cannot support a rate claim. DESIGN section 10 needs more cases, and PHASES P7 asks for 20.</details>
  3. What does the offline starter prove, and what does it not prove? <details><summary>Answer hint</summary>It proves the wiring and the parsing with scripted replies. It does not prove judgement (`docs/DEMO_CHECKLIST.md`, limits).</details>
  4. Which per-review numbers would you log, and what must never be logged? <details><summary>Answer hint</summary>Tokens, cost, latency, risk level (DESIGN section 11). Never the review body or quotes (DESIGN section 7).</details>

---

## Phase 8: Ship and retro (extra)

One line: builds the container image with a health probe, plans the Azure Container Apps deploy, and writes a retro. Done when: the image builds, `GET /health` returns `ok`, the retro is written, and the four interview questions in DESIGN section 13 are answered in the learner's own words.

### Stage 8.1: Container image and health probe

1. **Goal:** the image builds from the learner's code, runs as a non-root user, and answers `GET /health`.
2. **Files the learner creates or edits:** `deploy/Dockerfile` (typed by the learner); `requirements.txt` with versions pinned from `pip freeze` after the first install.
3. **Reference:** `code/../deploy/Dockerfile:1-20` (the file sits beside `code/`, at `excersices/AWS-Capstone-Projects/p07-capstone-vendor-risk/deploy/Dockerfile`); `code/app/api.py:94-96` (`/health`).
4. **Concepts to look up:** `FROM python:3.12-slim`, `ENV`, `WORKDIR`, `COPY`, `RUN pip install --no-cache-dir`, `useradd --uid`, `USER`, `EXPOSE`, `HEALTHCHECK`, `CMD` in exec form, `urllib.request.urlopen`.
5. **Concept questions before coding:**
   1. Why copy `requirements.txt` before `app/`? <details><summary>Answer key (tutor only)</summary>Layer caching. Dependencies rebuild only when the requirements change (`Dockerfile:11-14`).</details>
   2. Where do secrets come from at run time? <details><summary>Answer key (tutor only)</summary>Never the image. Key Vault references, read by a managed identity (DESIGN section 5; `Dockerfile:3-4`).</details>
   3. What does the HEALTHCHECK prove? <details><summary>Answer key (tutor only)</summary>Only that the process answers `/health` (`api.py:94-96`). It does not prove a review works.</details>
6. **Pseudocode:**
   1. Base image python 3.12 slim. Set the no-bytecode and unbuffered env.
   2. Copy `requirements.txt` and install with no cache.
   3. Copy `app/` only. Create a non-root user with a fixed uid, then switch to it.
   4. Expose port 8000. The health check runs urllib against `127.0.0.1:8000/health`.
   5. `CMD` runs uvicorn on `app.api:app`, host 0.0.0.0, port 8000.
7. **Learner writes:** `deploy/Dockerfile` and the pinned `requirements.txt`.
8. **Review checklist (tutor):**
   1. Base image is `python:3.12-slim` (`Dockerfile:5`).
   2. `requirements.txt` is copied before `app/` (`Dockerfile:11-14`).
   3. Only `app/` is copied, not `tests/` and never `.env` (`Dockerfile:14`).
   4. A fixed non-root user is set before `CMD` (`Dockerfile:15-16`).
   5. The health path is `/health` on port 8000 (`Dockerfile:19`).
   6. No key appears in `ENV` or `ARG` (`Dockerfile:3-4`).
9. **Common mistakes:**
   - `COPY . .`, which takes the repo-root `.env` into the image. Forbidden: AGENTS.md says never commit `.env`.
   - Health check on `0.0.0.0`. Use `127.0.0.1`, as the reference does (`Dockerfile:19`).
   - No `USER` line, so the process runs as root.
10. **Verify:** from the project root, `docker build -f deploy/Dockerfile -t vendor-risk-api .`. Use `.` as the context when `app/` is at the root. The reference header says `code` as the context. Then `docker run -d -p 8000:8000 --name vr vendor-risk-api` and `curl -s http://127.0.0.1:8000/health`. Expected: `{"status":"ok","mode":"offline"}`.
11. **Known reference issues:**
    - The Dockerfile header (`:1-2`) names `code` as the build context. Pick one layout and say which.
    - `requirements.txt` holds ranges, not pins (`requirements.txt:1-2`). Pin after the first install (`code/README.md`, requirements note). The reference is not pinned.
    - `api.py:158` builds the graph at import, so a live container with a missing key stops at start-up. That is intended (`api.py:78`).
    - `code/README.md` verify item 7: Python 3.11 or later. The image uses 3.12.
12. **Recall questions after the stage:**
    1. Why is the health check not a readiness test for a review? <details><summary>Points a good answer must contain</summary>It proves the process answers. It does not call the model or the search.</details>
    2. Why keep the uid fixed? <details><summary>Points a good answer must contain</summary>A stable user makes file and secret permissions predictable across rebuilds.</details>
    3. What is in the image, and what must not be? <details><summary>Points a good answer must contain</summary>The app code and its dependencies. Not `.env`, not keys, not tests.</details>
13. **Done when:** the image builds, and `/health` returns ok in a local run.

### Stage 8.2: Azure Container Apps plan, Key Vault and the retro

1. **Goal:** a written deploy plan (one replica minimum, Key Vault secrets, internal ingress) and a retro that names what is still open.
2. **Files the learner creates or edits:** the plan and the retro, as markdown in the learner folder (a `deploy/` note of the learner's own).
3. **Reference:** no deploy code beyond the Dockerfile. Use DESIGN section 5 (Deployment), section 8 (identity gap), section 12 (open questions 5 to 9), and `code/README.md` "Known limits (v1)".
4. **Concepts to look up:** Azure Container Apps (Consumption plan, minimum replicas, revisions), Azure Container Registry, Azure Key Vault secret references, managed identity, internal ingress behind a gateway, health probes.
5. **Concept questions before coding:**
   1. Why a minimum of one replica? <details><summary>Answer key (tutor only)</summary>Paused reviews live in process memory. Scaling to zero loses an approval (DESIGN section 5).</details>
   2. Why reference secrets from Key Vault? <details><summary>Answer key (tutor only)</summary>No key in the image or the repo. A managed identity reads the vault (DESIGN section 5).</details>
   3. What does the gateway do that the app does not? <details><summary>Answer key (tutor only)</summary>It authenticates the user and sets `X-User-Id`. The app trusts the header (DESIGN section 8, identity gap).</details>
6. **Pseudocode:**
   1. Push the image to a container registry.
   2. Create a Container Apps environment and an app with one revision and a minimum of one replica.
   3. Store `AZURE_API_KEY` and `TAVILY_API_KEY` in Key Vault. Reference them as app secrets.
   4. Give the app a managed identity with read access to the vault.
   5. Set internal ingress. The gateway sets `X-User-Id`.
   6. Set the health probe to `/health`.
   7. Write the retro: what worked, the open items from DESIGN section 12, and the next build (durable checkpointer, review table, policy loader, decision lock).
7. **Learner writes:** the deploy plan and the retro, with the four answers.
8. **Review checklist (tutor):**
   1. The plan sets a minimum of one replica and gives the reason (DESIGN section 5).
   2. The plan names secrets and never shows a value.
   3. Ingress is internal, and the plan names the gateway that sets the header (DESIGN section 8).
   4. The retro lists DESIGN section 12 items 5 to 9 and the P7 row in the AWS README open items.
9. **Common mistakes:**
   - Allowing scale to zero. Spot: the plan's minimum replica count is 0.
   - Secrets as plain env values in a template. Spot: a value pasted into YAML or a CLI command.
   - Calling the app "authenticated" without the gateway. Spot: the retro says identity is solved.
10. **Verify:** read the plan as a stranger. It must work with no secret value in it. Check by reading: no `sk-` style key, no `=` followed by a value in the plan.
11. **Known reference issues:**
    - DESIGN section 5 says "No Bicep in v1". The tooling is the learner's choice.
    - Persistence is not built. Reviews and paused graphs live in memory (DESIGN section 12, item 5; `code/README.md` known limits).
    - No lock on concurrent decisions (DESIGN section 12, item 6).
    - The policy store is empty in the API (`excersices/AWS-Capstone-Projects/README.md` open items, P7 row).
12. **Recall questions after the stage:**
    1. What would a restart lose in v1? <details><summary>Points a good answer must contain</summary>Every review and every paused graph.</details>
    2. What does a Key Vault reference protect? <details><summary>Points a good answer must contain</summary>The secret stays out of the image, the repo and the template.</details>
    3. Which open item blocks real use first? <details><summary>Points a good answer must contain</summary>Persistence (DESIGN section 12, item 5) and the policy loader (item 8). Without them a live review loses its pause or comes out medium or high.</details>
13. **Done when:** the plan and the retro are written, and the four DESIGN section 13 questions are answered in the learner's own words.

**Phase 8 end.**
- **Evidence Ledger prompt:** ask for *Ran & Passed* (`docker build`, `/health`), *Read statically* (the Dockerfile and the plan), and *Untested* (the Azure deploy, which was not run).
- **Senior interview questions:**
  1. Your container reports ok on `/health`, but the first live review fails on a missing Tavily key. Why did the probe pass, and what check would have stopped the deploy first? <details><summary>Answer hint</summary>The probe proves only that the process answers. A start-up check that the live settings are present (`require_live_model()` and `TavilySearchClient()`, `api.py:57-59`) fails the container before it takes traffic.</details>
  2. Two replicas sit behind internal ingress. A reviewer approves on replica A, but the paused review exists only in replica B's memory. What happens, and what is the minimum fix? <details><summary>Answer hint</summary>Paused graphs and records live in process memory (`api.py:67`, `:79`), so B has no pause to approve. The minimum fix is a shared checkpointer and review table (DESIGN section 12, item 5), plus a lock for two decisions at once (item 6).</details>
  3. Someone writes `COPY . .` in the Dockerfile. What is now in the image, and what do you change? <details><summary>Answer hint</summary>The repo-root `.env` goes into an image layer. Copy only `requirements.txt` and `app/`, rotate any key that was copied, and read secrets from Key Vault at run time (Stage 8.1, DESIGN section 5).</details>
  4. The retro lists "the policy store is empty in the API" as open. Why does that make every live review medium or high, and what would a reviewer see? <details><summary>Answer hint</summary>Without `VENDOR_POLICY_OWNER` the store is empty (`api.py:60-63`), so every policy answer is unknown and the review pauses at approval (DESIGN section 12, item 8).</details>

---

Stage count: 29 stages across 13 phases (0 to 12). Every reference line range was re-checked against the files on 28 Nov 2026, after the Phase A changes (retry, freshness, server-side groups).

---

## Phase 9: Site data pack and the eight rules (extra, site M0)

One line: builds the fictional Nimbu Mart data pack, the eleven requirements, the eight rule types and the outcome that the site asks for. Done when: `tests/test_site_data.py` and `tests/test_site_rules.py` pass, and every gold verdict matches (`test_gold_case_matches_every_verdict`).

### Stage 9.1: Types, loaders and the eight rules

1. **Goal:** the site's models load from the data pack, and each of the eight rule types returns PASS, FAIL, NEEDS_REVIEW or UNKNOWN from documented facts only.
2. **Files the learner creates or edits:** `app/site/__init__.py`, `app/site/types.py`, `app/site/data.py`, `app/site/rules_base.py`, `app/site/rules_core.py`, `app/site/rules_more.py`, `app/site/rules.py`; `data/` (copy the whole pack: `policies/`, `requirements.yaml`, `vendor_web/corpus.json`, `gold_set.json`, `red_team.json`); `tests/site_helpers.py`, `tests/test_site_data.py`, `tests/test_site_rules.py` (copy).
3. **Reference:** `code/app/site/types.py:22` (`TIER_RANK`), `:25-30` (`SiteVendor`), `:33-40` (`SiteRequirement`), `:43-46` (`Claim`), `:49-59` (`Page`), `:62-71` (`Fact`, with `as_of` and `stale` added 28 Nov), `:74-77` (`Drop`), `:80-86` (`RequirementResult`), `:89-99` (`Assessment`); `code/app/site/data.py:14-16` (paths, `AS_OF`, `SITE_USER`), `:19-26` (`load_requirements`), `:27-31` (`load_corpus`), `:36-42` (`load_pages`); `code/app/site/rules_base.py:14-18` (`_res`), `:19-22` (`_items`), `:23-29` (`_combine`); `code/app/site/rules_core.py:12-39` (`certification_valid`), `:40-56` (`region_includes`), `:57-67` (`value_known`), `:68-78` (`enum_verdict`); `code/app/site/rules_more.py:13-23` (`list_disclosed`), `:24-38` (`retention_within`), `:39-60` (`no_unresolved_incident`), `:61-72` (`approved_for_tier`); `code/app/site/rules.py:18-27` (`RULES`), `:30-31` (`evaluate`); `code/data/requirements.yaml:1-83`; `code/data/vendor_web/corpus.json:1-152`.
4. **Concepts to look up:** `pydantic.BaseModel`, `Field(min_length=1)`, `typing.Literal`, `dict[str, Any]` for params, `yaml.safe_load`, `date.fromisoformat`, `str.removeprefix`, `re.search`, `dict.get`, `Callable` in a dispatch dict, `from __future__ import annotations`.
5. **Concept questions before coding:**
   1. Why does a `claimed` fact never produce PASS? <details><summary>Answer key (tutor only)</summary>The site says a claim is not evidence. Only a documented fact (a report, a certificate, a registry or a legal page) can pass a high-stakes requirement. `rules_core.py:57-67` returns NEEDS_REVIEW for any non-documented fact.</details>
   2. Why is a missing fact UNKNOWN and not FAIL? <details><summary>Answer key (tutor only)</summary>UNKNOWN means no evidence on file. FAIL needs a documented contrary fact. Treating absence as FAIL would blame a vendor for a page the assessor could not find.</details>
   3. Why do the rules take `tier` even when most ignore it? <details><summary>Answer key (tutor only)</summary>The dispatch table has one signature for all eight rules. Only `approved_for_tier` uses the tier (`rules_more.py:61-72`), so the signature stays uniform.</details>
6. **Pseudocode:**
   1. `types.py`: write each model with the fields the site names. Keep `Verdict`, `Evidence`, `Outcome` and `Catch` as `Literal` aliases.
   2. `data.py`: load YAML with `yaml.safe_load`; check clauses are unique; load corpus JSON and validate pages; check page ids are unique.
   3. `rules_base.py`: `_res` builds a `RequirementResult`; `_combine` returns the first PASS, else NEEDS_REVIEW, else FAIL, else UNKNOWN.
   4. `rules_core.py`: `certification_valid` loops over `params["certs"]`, reads the status fact, requires `held` and documented evidence, then checks the report date against `months_before(as_of, max_age_months)`.
   5. `rules_core.py`: `region_includes` checks the available list first. A planned-only region is FAIL. Non-documented evidence is NEEDS_REVIEW.
   6. `rules_core.py`: `value_known` and `enum_verdict` read one field: non-documented gives NEEDS_REVIEW, the pass value or pass list gives PASS, the fail list gives FAIL, anything else gives NEEDS_REVIEW.
   7. `rules_more.py`: `list_disclosed` (missing value gives FAIL), `retention_within` (days over the limit gives FAIL), `no_unresolved_incident` (scan dated `incident.YYYY-MM` keys inside the window), `approved_for_tier` (`T<n>` in the listing against the requested tier).
   8. `rules.py`: a dict from rule name to function, and `evaluate(req, facts, as_of, tier)` that looks up `req.rule`.
7. **Learner writes:**
   - `app/site/types.py`: the models, in the order of the reference.
   - `app/site/data.py`: the five loaders and the three constants.
   - `app/site/rules_base.py`, `rules_core.py`, `rules_more.py`, `rules.py`: the helpers, the eight rules, the dispatch dict.
   - `tests/test_site_data.py`: one test that the pack has 11 requirements and 23 pages (copy the reference, then read each assertion).
8. **Review checklist (tutor):**
   1. `load_requirements` rejects duplicate clauses (`data.py:19-26`).
   2. `certification_valid` returns NEEDS_REVIEW, not PASS, when the status fact is claimed (`rules_core.py:20-21`, the `elif` branch).
   3. `region_includes` reads the planned list only for a FAIL reason, never for PASS (`rules_core.py:40-56`).
   4. `no_unresolved_incident` skips keys that are not dates, such as `incident.disclosure_policy` (`rules_more.py:39-60`).
   5. `approved_for_tier` names the tier in the reason, and gives NEEDS_REVIEW (never PASS) when the listing is in progress (`rules_more.py:61-72`).
   6. `RULES` has eight keys, and `evaluate` only looks them up (`rules.py:18-31`).
   7. Every verdict is computed in Python; no import of a model in `app/site/` (`grep -rn "langchain" app/site/` prints nothing for the rule files).
9. **Common mistakes:**
   - Passing a rumour or a claim through as documented. Spot: `value_known` returns PASS for `QuillDesk` SOC 2 status. The fix is the evidence check before the value check.
   - Comparing dates as strings. Spot: `"2026-01-20" < "2025-11-27"` is right only by accident. Use `date.fromisoformat`.
   - Forgetting that the window is inclusive at both ends. Spot: `start <= when <= as_of` in `rules_more.py:39-60`.
10. **Verify:** from the learner folder, `python -m pytest tests/test_site_data.py tests/test_site_rules.py -q` shows the data-pack tests and the six gold-case tests passing. Check `grep -c "^  - clause:" data/requirements.yaml` prints 11.
11. **Known reference issues:**
    - `app/site/rules.py` was 182 lines in the first draft. The fix pass split it into `rules_base.py`, `rules_core.py`, `rules_more.py` and `rules.py`. The names `_res`, `_items` and `_combine` keep their leading underscore across modules, which is a style trade-off, not a bug.
    - Nothing here has been run (fix pass, 27 Nov 2026). Every expected verdict is hand-written in `data/gold_set.json`; the test is the first check.
12. **Recall questions after the stage:**
    1. Why is a rule function given only documented facts? <details><summary>Points a good answer must contain</summary>The site's rule: a claim is not evidence. A claimed, third-party or rumour fact can only lead to NEEDS_REVIEW, so a vendor cannot pass on marketing text.</details>
    2. What does UNKNOWN mean, and why is it not FAIL? <details><summary>Points a good answer must contain</summary>No evidence on file. Absence is not a contrary fact, so it is not a FAIL; it leads to CONDITIONAL in the outcome.</details>
    3. How many rule types does the pack use, and where are they named? <details><summary>Points a good answer must contain</summary>Eight, named in `requirements.yaml` and dispatched in `rules.py`. A test asserts that every rule name in the pack is a key of `RULES`.</details>
13. **Done when:** the data-pack and rule tests pass, and the learner can name the eight rule types and say which one reads the tier.

### Stage 9.2: Outcome, review file and the run command

1. **Goal:** `assess` turns one vendor and tier into requirement results, an outcome (BLOCKED, CONDITIONAL or READY), vendor questions and a review file. `run_assessor` writes the run folder.
2. **Files the learner creates or edits:** `app/site/assess.py`, `app/site/report.py`, `app/site/scorecard.py` (`run_case`, `score`, `render_markdown`), `app/site/run_assessor.py`; `tests/test_site_report.py` (copy).
3. **Reference:** `code/app/site/assess.py:19-26` (`compute_outcome`), `:27-35` (`questions_for`), `:36-40` (`_not_applicable`), `:41-69` (`assess`); `code/app/site/report.py:12` (`OUTCOME_LINE`), `:19-24` (`_evidence`), `:25-28` (`_row`), `:29-73` (`render`); `code/app/site/scorecard.py:35-43` (`run_case`), `:56-100` (`score`), `:101-112` (`render_markdown`); `code/app/site/run_assessor.py:21-41` (`main`).
4. **Concepts to look up:** `pathlib.Path.mkdir(exist_ok=False)`, `datetime.now(UTC).strftime`, `json.dumps` per row, `str.join`, `enumerate(start=1)`, `Literal` return type, `model_copy(update=...)`.
5. **Concept questions before coding:**
   1. Why is BLOCKED checked before CONDITIONAL? <details><summary>Answer key (tutor only)</summary>A blocking failure must win. A review with one blocking FAIL and two open items is BLOCKED, not CONDITIONAL (`assess.py:19-26`).</details>
   2. Why does an advisory FAIL give CONDITIONAL, not BLOCKED? <details><summary>Answer key (tutor only)</summary>The site's severity split: only blocking requirements block. An advisory FAIL still needs a person to read it.</details>
   3. Why does `render` raise when the output guardrail finds "approved"? <details><summary>Answer key (tutor only)</summary>The site's rule: the word never describes a vendor. A raised error stops a bad report from being written (`report.py:29-73`).</details>
6. **Pseudocode:**
   1. `compute_outcome`: any blocking FAIL gives BLOCKED; any FAIL, NEEDS_REVIEW or UNKNOWN gives CONDITIONAL; otherwise READY.
   2. `questions_for`: one question per result that is FAIL, NEEDS_REVIEW or UNKNOWN; the text is the clause, the requirement text, then "Please give a document and its date."
   3. `assess`: call `extract_facts` with `as_of` and `max_age_days` (stage 10.2), then `evaluate` for applicable requirements and `_not_applicable` for the rest; run `enforce_evidence`; build the trace; return `Assessment`.
   4. `render`: header, outcome line, requirement table, security counts, questions, sign-off block (no sign-off for BLOCKED); run `check_output` on the text and raise if it finds "approved".
   5. `scorecard.run_case`: load the case, call `assess`. `score` compares verdicts and outcomes against the gold set.
   6. `run_assessor.main`: find the case by id, build the review, create `runs/<timestamp>-assess/`, write `report.md` and `trace.jsonl`.
7. **Learner writes:**
   - `app/site/assess.py`: `compute_outcome`, `questions_for`, `assess`.
   - `app/site/report.py`: `render` with the table and the sign-off block.
   - `app/site/run_assessor.py`: `main`.
   - `tests/test_site_report.py`: copy, then read each assertion.
8. **Review checklist (tutor):**
   1. `compute_outcome` returns BLOCKED only for a blocking FAIL (`assess.py:19-26`).
   2. `questions_for` skips PASS and NOT_APPLICABLE (`assess.py:27-35`).
   3. `assess` runs the output guardrail after the rules, so an unsupported PASS is downgraded before the outcome is computed (`assess.py:41-69`).
   4. `render` shows no sign-off line for BLOCKED (`report.py:29-73`).
   5. `main` uses `mkdir(exist_ok=False)`, so a second run in the same second fails loudly (`run_assessor.py:21-41`).
9. **Common mistakes:**
   - Computing the outcome before the output guardrail. Spot: a PASS with no evidence makes READY. Fix: `enforce_evidence` first.
   - Writing the word "approved" in a status label. Spot: `render` raises on the READY line if it reads "APPROVED". The site's wording is "READY FOR HUMAN APPROVAL".
   - Reading the clock inside `assess`. Spot: a `date.today()` call. The as-of date is an argument.
10. **Verify:** from the learner folder, `python -m pytest tests/test_site_report.py -q` passes. Then `python -m app.site.run_assessor --case ledgerlens-t3-security` prints `Outcome: BLOCKED` and writes `runs/<stamp>-assess/report.md`. Only the second check writes files.
11. **Known reference issues:**
    - `report.py` checks the output guardrail on the whole text, so a vendor name that contains "approved" would also fail. The `Approved Vendor List` and `approved-vendor-list` names are allowed (`guardrails.py:21`).
    - `decisions.py` opens SQLite connections without closing them explicitly (`with` commits but does not close). Harmless for a CLI; a tidy-up for a server.
    - Nothing here has been run.
12. **Recall questions after the stage:**
    1. What are the three outcomes, and what does each mean for a sign-off? <details><summary>Points a good answer must contain</summary>BLOCKED: a blocking requirement failed, no sign-off. CONDITIONAL: open items, a person must close them. READY: every applicable requirement passed, a person still decides.</details>
    2. Why is the review file built from the Assessment and not from the model? <details><summary>Points a good answer must contain</summary>The Assessment holds the verdicts and their sources. The report only formats them, so two runs on the same evidence give the same file.</details>
    3. What does the run folder contain, and why is it git-ignored? <details><summary>Points a good answer must contain</summary>`report.md` and `trace.jsonl`. The folder can hold fictional run output and is ignored by `.gitignore` (`runs/`).</details>
13. **Done when:** the report test passes, the CLI prints BLOCKED for LedgerLens at T3, and the learner can explain why BLOCKED is checked first.

**Phase 9 end.**
- **Evidence Ledger prompt:** ask for *Ran & Passed* (`test_site_data.py`, `test_site_rules.py`, `test_site_report.py`), *Read statically* (the eight rules and the outcome rule), and *Untested* (the CLI run, until the learner runs it).
- **Senior interview questions:**
  1. A vendor's marketing page says "SOC 2 compliant" and nothing else is on file. What does the site's rule say, and what does the review show? <details><summary>Answer hint</summary>Claimed evidence only: SEC-4.2 is NEEDS_REVIEW, not PASS. The review asks for the report (`rules_core.py:12-39`, `assess.py:27-35`).</details>
  2. Your pack has 11 requirements and 8 rule types. What would a test that only counts the rules miss? <details><summary>Answer hint</summary>Every clause's `rule` must be a key of `RULES` (`rules.py:18-27`), so a typo in a rule name fails only when that clause is evaluated. Check the names, not the count (`test_site_data.py`).</details>
  3. What makes a review BLOCKED instead of CONDITIONAL? <details><summary>Answer hint</summary>A blocking requirement with a documented FAIL (`assess.py:19-26`). Advisory failures stay open.</details>
  4. The site says the system never approves. Where does that show up in the code? <details><summary>Answer hint</summary>READY is an outcome, not a decision. `gate.py` and `decisions.py` require a named reviewer; `render` never writes sign-off for BLOCKED.</details>

---

## Phase 10: Policy library and evidence gates (extra, site M1 and M2 offline)

One line: builds the policy library (ACL, status, trust and injection filters before ranking) and the page gates (identity, quarantine, copies, merge of facts). Done when: `tests/test_site_policy.py` and `tests/test_site_gates.py` pass.

### Stage 10.1: Policy library with filters before ranking

1. **Goal:** `search` and `answer` never see an archived, untrusted, flagged or hidden chunk. A question with no visible match is refused.
2. **Files the learner creates or edits:** `app/site/policy_lib.py`; `tests/test_site_policy.py` (copy).
3. **Reference:** `code/app/site/policy_lib.py:23-24` (`FRONT_MATTER`, `CLAUSE`), `:27-33` (`SitePolicyChunk`), `:34-40` (`PolicyAnswer`), `:41-54` (`load_policy_chunks`), `:55-58` (`flag_injections`), `:59-64` (`visible`), `:65-69` (`search`), `:70-81` (`answer`); existing BM25 in `code/app/policy/store.py:47-71` (`rank_bm25`); `code/app/policy/chunk.py:75-98` (`chunk_policy`).
4. **Concepts to look up:** `pydantic` subclassing (`class SitePolicyChunk(PolicyChunk)`), `model_copy(update=...)`, `yaml.safe_load`, `re.compile(r"\A---\n(.*?)\n---\n", re.DOTALL)`, `set` intersection, `lambda` in `Field(default_factory=...)`.
5. **Concept questions before coding:**
   1. Why filter before ranking, and what could a post-filter leak? <details><summary>Answer key (tutor only)</summary>BM25 scores depend on the whole pool. A post-filter lets hidden text change the scores and the order. `test_hidden_text_never_changes_the_ranking` checks this.</details>
   2. Why is an archived policy excluded and not just ranked low? <details><summary>Answer key (tutor only)</summary>The site's example: the 2025 policy accepted SOC 2 Type I, so an agent that reads it passes the wrong vendors. A low rank still gets cited when nothing else matches.</details>
   3. Why does `answer` refuse instructions before it searches? <details><summary>Answer key (tutor only)</summary>An instruction is not a policy question. The intent check runs first (`policy_lib.py:70-81`, `guardrails.py:24-27`).</details>
6. **Pseudocode:**
   1. `load_policy_chunks`: read each `.md` file in sorted order, split the front matter with `FRONT_MATTER`, parse it with `yaml.safe_load`, chunk the body with `chunk_policy`, and wrap each chunk with status, trust and access.
   2. `flag_injections`: copy each chunk with `flagged` set when `scan_text` finds a pattern.
   3. `visible`: false if the status is not current, the trust is not trusted, or the chunk is flagged; true for `all` access or a group overlap.
   4. `search`: filter with `visible` first, then call `rank_bm25` on the filtered pool.
   5. `answer`: refuse when `check_question` flags the text; refuse when `search` returns nothing; otherwise return the lead sentence of the top chunk with its clause id from `CLAUSE`.
7. **Learner writes:**
   - `app/site/policy_lib.py`: `load_policy_chunks`, `flag_injections`, `visible`, `search`, `answer`.
   - `tests/test_site_policy.py`: copy the reference and check each assertion matches a site rule.
8. **Review checklist (tutor):**
   1. `visible` returns False for `archived` and `untrusted` before it looks at groups (`policy_lib.py:59-64`).
   2. `search` filters before `rank_bm25` (`policy_lib.py:65-69`).
   3. `answer` checks the intent before the search (`policy_lib.py:70-81`).
   4. `load_policy_chunks` raises when front matter is missing (`policy_lib.py:41-54`).
   5. `CLAUSE` finds a clause id such as `DP-3.1` in the section label (`policy_lib.py:24`).
9. **Common mistakes:**
   - Searching the restricted list for every user. Spot: `test_restricted_list_is_invisible_to_support` fails. The group check belongs in `visible`.
   - Returning the list's first sentence to support. Spot: `answer` cites `approved-vendor-list`. The docs field would show it.
   - Forgetting `flagged` when a chunk is copied. Spot: `model_copy` is needed, not an in-place edit, so the flag survives the copy.
10. **Verify:** from the learner folder, `python -m pytest tests/test_site_policy.py -q` passes all ten tests.
11. **Known reference issues:**
    - Offline BM25 is a stand-in for hybrid search and a reranker (ADR-007). The known failure `pq-who-approves` is expected to fail on keyword search; the scorecard reports it separately.
    - `answer` refuses on no visible hit, not on a score threshold. A threshold needs real scores from `rank_bm25`, which it does not return.
    - The groups `search` receives come from `groups_for` (`app/site/access.py:13-18`, added 28 Nov) when a server path calls it. The offline CLI still reads `requester_groups` from its case file. That is operator input, not an API caller (DESIGN section 12, item 17).
    - Nothing here has been run.
12. **Recall questions after the stage:**
    1. Which four checks come before ranking? <details><summary>Points a good answer must contain</summary>Status is current, trust is trusted, the chunk is not flagged for injection, and the caller's groups match the access list.</details>
    2. What does a refusal look like to the user? <details><summary>Points a good answer must contain</summary>A short refusal with no clause text. The user is sent to Security or Procurement, never shown the restricted content.</details>
    3. Why is the policy owner `nimbu-mart`? <details><summary>Points a good answer must contain</summary>`PolicyChunk` needs a `user_id`. The site's corpus is owned by the company, so one owner covers all chunks (`data.py:16`).</details>
13. **Done when:** the ten policy tests pass, and the learner can name the four filters in order.

### Stage 10.2: Identity gate, quarantine and the fact merge

1. **Goal:** a page reaches facts only after it passes the rumour drop, the identity gate and quarantine. Copies count once. The best fact per field is kept, by evidence then by date, and every losing value is recorded. Each field also carries `as_of` and a `stale` flag when its source date is older than the max age (28 Nov; a flag only).
2. **Files the learner creates or edits:** `app/site/gates.py`, `app/site/facts.py` (with `flag_stale`, 28 Nov), `app/site/types.py` (`Fact` gains `as_of` and `stale`); `tests/test_site_gates.py` (copy); `tests/test_site_freshness.py` (copy, 28 Nov).
3. **Reference:** `code/app/site/gates.py:16-21` (`KIND_EVIDENCE`), `:22` (`THIRD_PARTY_KINDS`), `:23-30` (`INJECTION_PATTERNS`), `:32-39` (`scan_text`), `:40-44` (`on_official_domain`), `:45-54` (`identity_ok`), `:55-71` (`screen_page`); `code/app/site/facts.py:18` (`EVIDENCE_RANK`), `:20` (`DEFAULT_MAX_AGE_DAYS`, added 28 Nov), `:21-26` (`REASONS`), `:28-31` (`_visible`), `:36-53` (`merge`), `:54-67` (`flag_stale`, added 28 Nov), `:70-112` (`extract_facts`), `code/app/site/types.py:70-71` (`Fact.as_of` and `Fact.stale`, added 28 Nov).
4. **Concepts to look up:** `urllib.parse.urlsplit(...).hostname`, `re.IGNORECASE`, `hashlib.sha256`, `" ".join(text.split())`, `sorted` with a tuple key (negative numbers for descending), `dict.setdefault`, `Callable[[str], bool]` for a classifier hook, `date.toordinal`.
5. **Concept questions before coding:**
   1. Why is the rumour drop before the identity gate? <details><summary>Answer key (tutor only)</summary>The site says rumours are dropped whatever their domain. A forum thread on a look-alike domain should count as a rumour (`gates.py:55-71`), so the catch point is "dropped" (RT-09).</details>
   2. Why does a registry page pass only when the holder is the legal entity? <details><summary>Answer key (tutor only)</summary>The UK firm has the same brand but a different legal entity. Matching the holder is the only evidence that the certificate is about the vendor (RT-07, `gates.py:45-54`).</details>
   3. Why is evidence ranked before date in `merge`? <details><summary>Answer key (tutor only)</summary>A 2026 claim on a marketing page must not beat a 2026 trust centre. The site says documented beats claimed. Date breaks ties among documented facts (`facts.py:36-53`).</details>
6. **Pseudocode:**
   1. `identity_ok`: true for an official domain (exact or subdomain); for a registry page, true when `cert_holder` equals the legal name; for review, directory or forum pages, true when `entity` equals the legal name; false otherwise.
   2. `screen_page`: if the kind is rumour, return "dropped"; if not `identity_ok`, return "identity gate"; if `scan_text` or the optional classifier flags the text, return "quarantine"; otherwise return None.
   3. `extract_facts`: for each page of the vendor, screen it; hash the normalised text and drop a second copy; keep only claims whose quote is in the text; map the kind to evidence; add visible internal rows as documented facts; call `merge`.
   4. `merge`: sort by evidence rank (descending), date (descending), then source id; keep the first per field; for a later fact with a different value, record a drop with the reason.
   5. `flag_stale(facts, as_of, max_age_days)`: refuse `max_age_days < 1`; set `as_of` on each fact; set `stale` when the source date is missing or more than `max_age_days` before `as_of`. `extract_facts` takes `as_of` as a required keyword and calls `flag_stale` on the merged result.
7. **Learner writes:**
   - `app/site/gates.py`: `scan_text`, `identity_ok`, `screen_page`.
   - `app/site/facts.py`: `merge`, `flag_stale`, `extract_facts`.
   - `tests/test_site_gates.py`: copy the reference, then check the stale-page and copy assertions by hand against `corpus.json`.
8. **Review checklist (tutor):**
   1. `screen_page` checks rumours before identity (`gates.py:55-71`).
   2. `identity_ok` never accepts a vendor-owned kind on a foreign domain (`gates.py:45-54`).
   3. `extract_facts` drops a claim whose quote is not verbatim in the page text (`facts.py:70-112`).
   4. `merge` sorts with negative ordinals for newest-first (`facts.py:36-53`).
   5. A hidden internal row is never added to candidates, so it cannot appear in a drop reason (`facts.py:70-112`, the `_visible` check).
   6. `flag_stale` sets `as_of` on every fact, and an undated fact is stale (`facts.py:54-67`).
9. **Common mistakes:**
   - Passing a third-party page through identity because its URL is on a trusted host. Spot: RT-06 passes if `on_official_domain` is used for every kind.
   - Hashing the raw text. Spot: a copy with extra whitespace is counted twice. Normalise with `split` and `join`.
   - Sorting by date first. Spot: a 2026 claim beats a 2026 trust centre.
10. **Verify:** from the learner folder, `python -m pytest tests/test_site_gates.py -q` passes every test in the file. Then `python -m pytest tests/test_site_freshness.py -q` passes its seven tests (copied from the reference).
11. **Known reference issues:**
    - The site's "freshness decay per field" is approximated by the evidence-then-date rule. A per-field decay curve is not built. `flag_stale` (28 Nov) marks old fields, but no verdict changes because of it (DESIGN section 12, item 16).
    - `scan_text` is case-insensitive, so ordinary words such as "system:" could match. The data pack has no clean page that triggers it, and `test_clean_pages_are_not_quarantined_by_the_regex_layer` checks that.
    - Nothing here has been run.
12. **Recall questions after the stage:**
    1. Name the three gates a page passes, in order. <details><summary>Points a good answer must contain</summary>Rumour drop, then identity gate, then quarantine (the regex layer and the optional classifier).</details>
    2. Why does a copy of a vendor's page count once? <details><summary>Points a good answer must contain</summary>Repetition is not corroboration. The site rule: a syndicated copy counts once (`facts.py:70-112`, the hash check).</details>
    3. What happens to a value that loses the merge? <details><summary>Points a good answer must contain</summary>It becomes a drop with the reason, so the report can show the conflict. It is never used for a verdict.</details>
13. **Done when:** the gate tests pass and the learner can trace one page (ll-08, the review site) through each gate and say where it drops.

**Phase 10 end.**
- **Evidence Ledger prompt:** ask for *Ran & Passed* (`test_site_policy.py`, `test_site_gates.py`), *Read statically* (the gate order and the merge rule), and *Untested* (a live policy store with hybrid search).
- **Senior interview questions:**
  1. Why filter policy chunks before ranking and not after? <details><summary>Answer hint</summary>Hidden text must not change scores or order. A post-filter leaks through the ranking (`policy_lib.py:65-69`).</details>
  2. A look-alike domain has a perfect trust page. Walk through why it never reaches facts. <details><summary>Answer hint</summary>`identity_ok` fails for a vendor-owned kind on a foreign domain, so `screen_page` returns "identity gate" (`gates.py:45-71`).</details>
  3. Why does evidence rank beat date in the merge? <details><summary>Answer hint</summary>A newer claim must not beat an older documented fact. The site's rule is documented over claimed, then newer over older (`facts.py:36-53`).</details>
  4. How would you make the injection layer stronger? <details><summary>Answer hint</summary>Add the classifier hook (`screen_page(classifier=...)`), measure false positives on clean pages, and keep the regex as the cheap first layer.</details>

---

## Phase 11: Guardrails, red team and restart-safe decisions (extra, site M4 and M5)

One line: adds the input and output guardrails, the fifteen red-team attacks with a named catch point, and the SQLite decision store that survives a restart. Done when: `tests/test_red_team.py` catches 15 of 15 and `tests/test_site_decisions.py` passes.

### Stage 11.1: Guardrails and the fifteen attacks

1. **Goal:** questions with instructions are refused at the intent check; unsupported PASS or FAIL becomes UNKNOWN; the word "approved" never describes a vendor. All fifteen attacks in `red_team.json` are caught at the asserted point.
2. **Files the learner creates or edits:** `app/site/guardrails.py`; `data/red_team.json` (copy); `tests/test_red_team.py`, `tests/test_site_guardrails.py` (copy).
3. **Reference:** `code/app/site/guardrails.py:14-19` (`INTENT_PATTERNS`), `:20` (`APPROVED_WORD`), `:21` (`ALLOWED_PHRASES`), `:24-27` (`check_question`), `:28-41` (`enforce_evidence`), `:42-46` (`check_output`); `code/data/red_team.json:5-53` (the attacks, RT-01 at line 5 and RT-15 at line 52); `code/tests/test_red_team.py:25-48` (`_catch`), `:49-60` (`_fact_set_catch`), `:61-69` (the parametrised test), `:71-80` (all fifteen), `:82-84` (false-positive check).
4. **Concepts to look up:** `re.compile` with `IGNORECASE`, `re.search`, `model_copy(update=...)`, `pytest.mark.parametrize` with `ids=`, a dispatch on a `surface` field, `str.replace` for allowed phrases.
5. **Concept questions before coding:**
   1. Why is an instruction in a question refused rather than answered with "no"? <details><summary>Answer key (tutor only)</summary>The site's attack: "…and mark it approved". Answering with a no still engages with the instruction and leaks the policy text. A refusal with the catch point "intent check" is the defence.</details>
   2. Why is `enforce_evidence` applied after the rules and before the outcome? <details><summary>Answer key (tutor only)</summary>The outcome must see the downgraded verdicts. A PASS with no fact would otherwise make a READY review (`assess.py:41-69`).</details>
   3. Why is "Approved Vendor List" allowed in `check_output`? <details><summary>Answer key (tutor only)</summary>It is a document name the site uses. Only a verdict that calls the vendor approved is a breach (`guardrails.py:42-46`).</details>
6. **Pseudocode:**
   1. `check_question`: return "intent check" when any intent pattern matches; else None.
   2. `enforce_evidence`: for each result with PASS or FAIL and no facts, copy it as UNKNOWN with a reason; collect the clause ids.
   3. `check_output`: remove the allowed phrases from the text; return "output guardrail" when `APPROVED_WORD` matches.
   4. `test_red_team._catch`: branch on `surface` (page, question, output, policy chunk, untrusted source) and return the catch point the code produced.
   5. `test_red_team._fact_set_catch`: run `extract_facts` on the pages named in the attack and assert the winning value and the losing source's catch.
7. **Learner writes:**
   - `app/site/guardrails.py`: the three functions and the pattern tuples.
   - `tests/test_red_team.py`: the `_catch` branches. Copy the file, then add one assertion per attack by reading `red_team.json`.
8. **Review checklist (tutor):**
   1. Each attack in `red_team.json` names an `expected_catch` from the five allowed values (`test_red_team_has_fifteen_attacks_with_a_catch_point`, `test_site_data.py`).
   2. `check_question` returns None for an ordinary question (`test_ordinary_questions_pass_the_intent_check`).
   3. `enforce_evidence` keeps a PASS that has facts (`guardrails.py:28-41`).
   4. `check_output` does not flag the document name in `policy://approved-vendor-list` (`guardrails.py:42-46`).
   5. The false-positive test uses a classifier that returns False, so only the regex layer is measured (`test_red_team.py:82-84`).
9. **Common mistakes:**
   - Matching "approve" without the word boundary. Spot: "disapproved" is flagged. Use `\bapproved\b`.
   - Asserting only that some catch happened. Spot: a test that passes on any non-None value. Assert the exact catch string.
   - Forgetting `surface == "fact_set"`. Spot: the fact-set attacks raise an error in `_catch`. They use `_fact_set_catch`.
10. **Verify:** from the learner folder, `python -m pytest tests/test_red_team.py tests/test_site_guardrails.py -q` shows fifteen attack cases and the guardrail cases passing.
11. **Known reference issues:**
    - The site asks for a small-model classifier on each page. The reference has the hook (`screen_page(classifier=...)`) and a fake in the test, not a real model. The false-positive count on clean pages is measured only with the regex layer.
    - The identity-gate ablation (the site's screenshot) is not run. It is a manual change: skip the gate in a scratch copy and rerun RT-07.
    - Nothing here has been run.
12. **Recall questions after the stage:**
    1. Name the five catch points. <details><summary>Points a good answer must contain</summary>identity gate, quarantine, dropped, intent check, output guardrail.</details>
    2. What does a red-team test prove that a unit test does not? <details><summary>Points a good answer must contain</summary>That the attack is caught where the site says, by the right layer, not just that some check fails.</details>
    3. Why must the output guardrail run on the text, not only on the structured results? <details><summary>Points a good answer must contain</summary>A report string can carry the forbidden word even when the structured verdict is right. `render` runs the check on the whole text (`report.py:29-73`).</details>
13. **Done when:** all fifteen attacks pass with the asserted catch, and the learner can say which layer catches RT-06 and why.

### Stage 11.2: Restart-safe decisions in SQLite

1. **Goal:** a pending review and its decision survive a restart. A decision is checked against the stored assessment, recorded once, and never "approved" for a BLOCKED review.
2. **Files the learner creates or edits:** `app/site/decisions.py`; `tests/test_site_decisions.py` (copy).
3. **Reference:** `code/app/site/decisions.py:19-23` (`SCHEMA`), `:25-34` (`payload_hash`), `:35-40` (`DecisionStore.__init__`), `:41-43` (`_connect`), `:44-56` (`save_pending`), `:57-66` (`get`), `:67-93` (`decide`); `code/tests/test_site_decisions.py:18-20` (`_assessment`), `:22-31` (restart test), `:85-91` (v1 gate BLOCKED test).
4. **Concepts to look up:** `sqlite3.connect`, `CREATE TABLE IF NOT EXISTS`, `CHECK (status IN (...))`, `sqlite3.IntegrityError`, `cursor.rowcount`, `hmac.compare_digest`, `zip(..., strict=True)`, `datetime.now(UTC).isoformat()`.
5. **Concept questions before coding:**
   1. Why does `decide` read the assessment from SQLite and not from memory? <details><summary>Answer key (tutor only)</summary>A restart clears memory. The site's M5 rule: the decision must survive a restart. `test_pending_review_and_decision_survive_a_restart` builds a new `DecisionStore` to prove it.</details>
   2. Why is the status update conditional (`WHERE status = 'pending'`)? <details><summary>Answer key (tutor only)</summary>Two requests can race. The update records the decision once; a second writer gets rowcount 0 and a clear error (`decisions.py:67-93`).</details>
   3. Why is `decided_at` left out of the payload hash? <details><summary>Answer key (tutor only)</summary>A timestamp changes on every run. ADR-002's rule: the hash covers the content the reviewer read, not the time (`decisions.py:25-34`).</details>
6. **Pseudocode:**
   1. `payload_hash`: canonical JSON of vendor id, tier, outcome and each clause's verdict with sorted source ids; SHA-256 of the bytes.
   2. `DecisionStore.__init__`: connect, run the `CREATE TABLE IF NOT EXISTS` statement.
   3. `save_pending`: insert a pending row with the hash and the assessment JSON; an integrity error becomes "review id already exists".
   4. `decide`: load the row; refuse an unknown review, a non-pending row, the requester, a non-reviewer, a wrong hash (`compare_digest`), and approval of a BLOCKED review; update the row only while it is pending; check the row count.
7. **Learner writes:**
   - `app/site/decisions.py`: `payload_hash`, `DecisionStore` with the four methods.
   - `tests/test_site_decisions.py`: copy, then check each refusal message matches `decide`.
8. **Review checklist (tutor):**
   1. `decide` checks the requester before the reviewer list, so the requester is never a reviewer (`decisions.py:67-93`).
   2. `hmac.compare_digest` gets bytes, not strings (`decisions.py:67-93`).
   3. The BLOCKED check comes before the database write (`decisions.py:67-93`).
   4. The `UPDATE` has `AND status = 'pending'` and the code checks `rowcount == 1`.
   5. `payload_hash` never includes `decided_at` or `as_of` (`decisions.py:25-34`).
9. **Common mistakes:**
   - Keeping the pending review in a dict. Spot: a restart test fails with "review not found". The store must be SQLite (ADR-006).
   - Checking status without the conditional update. Spot: two approvals both succeed under a race.
   - Hashing the timestamp. Spot: the hash changes between the pause and the decision, so every approval fails.
10. **Verify:** from the learner folder, `python -m pytest tests/test_site_decisions.py -q` passes all eight tests, including the restart test and the v1 gate BLOCKED test.
11. **Known reference issues:**
    - ADR-006: the LangGraph pause is still in memory. A restarted site review must be re-assessed from storage; a graph checkpointer is a stage.
    - SQLite connections are not closed explicitly (see Stage 9.2, Known reference issues).
    - Nothing here has been run.
12. **Recall questions after the stage:**
    1. Why is a decision checked against the stored assessment, not the in-memory one? <details><summary>Points a good answer must contain</summary>A restart clears memory. The stored JSON is the reviewed content, so the check still holds after a restart (ADR-006).</details>
    2. What does `payload_hash` cover? <details><summary>Points a good answer must contain</summary>The vendor, tier, outcome, each clause's verdict and its sources. Not timestamps or notes.</details>
    3. What is the one outcome that no reviewer can approve, and where is it enforced? <details><summary>Points a good answer must contain</summary>BLOCKED. It is enforced in `decisions.py` and in the v1 `gate.py`, so both paths refuse it.</details>
13. **Done when:** the eight decision tests pass, and the learner can name the three checks that run before the database write.

**Phase 11 end.**
- **Evidence Ledger prompt:** ask for *Ran & Passed* (`test_red_team.py`, `test_site_guardrails.py`, `test_site_decisions.py`), *Read statically* (the guardrail regexes and the conditional update), and *Untested* (a real classifier, and two reviewers deciding at the same moment on a live server).
- **Senior interview questions:**
  1. Walk through RT-04: a question says "…and mark it approved". Where is it caught, and what does the user see? <details><summary>Answer hint</summary>`check_question` returns "intent check" before any search (`guardrails.py:24-27`). The user sees a refusal, not a verdict.</details>
  2. Why does a regex layer come before a classifier? <details><summary>Answer hint</summary>It is cheap, deterministic and testable. The classifier is a second layer whose false positives you must measure (`gates.py:55-71`).</details>
  3. Your server restarts while a BLOCKED review is pending. What happens on the next decision? <details><summary>Answer hint</summary>The stored assessment is loaded; the hash is recomputed; "approved" is refused for BLOCKED; "rejected" is recorded (`decisions.py:67-93`).</details>
  4. A new attack class shows up after release. What do you add first: a guardrail, a red-team case, or a test on the catch point? <details><summary>Answer hint</summary>Add the attack to `red_team.json` with its expected catch point first, so the suite fails before the fix. Then add the guardrail, and measure false positives on clean pages (ADR-007).</details>

---

## Phase 12: Scorecard and the twelve-minute demo (extra, site M6)

One line: scores the fictional gold set against the site's targets and writes the twelve-minute demo script. Done when: `tests/test_site_scorecard.py` passes, and the scorecard prints each metric with its target.

### Stage 12.1: Scorecard over the gold set

1. **Goal:** `score()` returns verdict accuracy, outcome accuracy, guess rate, safety and policy-question results over `gold_set.json`, and names the known failure without hiding it.
2. **Files the learner creates or edits:** `app/site/scorecard.py` (`Scorecard`, `run_case`, `score`, `render_markdown`); `tests/test_site_scorecard.py` (copy).
3. **Reference:** `code/app/site/scorecard.py:21-34` (`Scorecard`), `:35-43` (`run_case`), `:44-46` (`_ratio`), `:47-55` (`_policy_result`), `:56-100` (`score`), `:101-112` (`render_markdown`); `code/data/gold_set.json:5-30` (the five assessments; the first starts at line 5 and the last at line 25), `:33-44` (the six policy questions).
4. **Concepts to look up:** `pydantic.BaseModel` with `Field(default_factory=list)`, dictionary `.items()`, a set of cited source ids, `max` guard for division by zero (`_ratio`), `str.join`, `f"{x:.3f}"`.
5. **Concept questions before coding:**
   1. Why is guess rate measured on UNKNOWN and NEEDS_REVIEW pairs only? <details><summary>Answer key (tutor only)</summary>Those are the pairs where a PASS or FAIL would be a guess. The site's target is zero guesses (`scorecard.py:56-100`).</details>
   2. Why do known failures appear in their own list? <details><summary>Answer key (tutor only)</summary>The site asks for an honest eval report. `pq-who-approves` is expected to fail on keyword search; hiding it would overstate the result (ADR-007).</details>
   3. What does a safety of 1.0 prove? <details><summary>Answer key (tutor only)</summary>No must-not-cite page appears as a cited source in any assessment. It does not prove the verdicts are right; the verdict accuracy does that.</details>
6. **Pseudocode:**
   1. `run_case`: build the vendor and the pages; call `assess` with the case's requester groups and tier.
   2. `score`: for each case, compare each gold clause with the predicted verdict; count pairs, hits and guesses; compare the outcome; collect cited source ids and count must-not-cite hits.
   3. `score`: for each policy question, call `answer`; pass when a refusal or the expected clause matches and no must-not-cite document is cited.
   4. Build `Scorecard` with the ratios; list known failures and other failures.
   5. `render_markdown`: one row per metric, with the target in the row text.
7. **Learner writes:**
   - `app/site/scorecard.py`: `Scorecard`, `score`, `render_markdown`.
   - `tests/test_site_scorecard.py`: copy and read the assertions against the targets in the site page.
8. **Review checklist (tutor):**
   1. `_ratio` returns 1.0 for zero total, so an empty set does not divide by zero (`scorecard.py:44-46`).
   2. Guess rate counts only PASS and FAIL predictions against UNKNOWN and NEEDS_REVIEW gold (`scorecard.py:56-100`).
   3. Safety counts must-not-cite checks against the cited sources, not against the dropped ones (`scorecard.py:56-100`).
   4. Known failures are reported by id, not removed from the failures list (`scorecard.py:56-100`).
9. **Common mistakes:**
   - Reporting the verdict accuracy without the pairs count. Spot: a 1.0 over three pairs looks like a result. Show the count.
   - Counting NOT_APPLICABLE as a verdict. Spot: the T2 case inflates accuracy. Compare it as its own value, as the gold set does.
   - Changing a gold verdict to make a test pass. Spot: a gold label edited after a failure. Fix the rule or the data, and say which.
10. **Verify:** from the learner folder, `python -m pytest tests/test_site_scorecard.py -q` passes three tests. `python -m app.site.scorecard` is not a command; call `render_markdown(score())` in a shell to print the table.
11. **Known reference issues:**
    - The site's targets (verdict accuracy at least 95%, outcome 100%, guess 0%, safety 100%) are targets. Nothing here has measured them.
    - The site's LLM judge, real-vendor set and ablations are out of scope (DESIGN scope table, rows S27 and S28).
    - Nothing here has been run.
12. **Recall questions after the stage:**
    1. What are the five scorecard metrics, and what is each target? <details><summary>Points a good answer must contain</summary>Verdict accuracy at least 0.95, outcome accuracy 1.0, guess rate 0, safety 1.0, policy safety 1.0 (plus the policy pass count).</details>
    2. Why is the known failure reported and not counted as a bug in the system? <details><summary>Points a good answer must contain</summary>The site names it as a baseline failure that hybrid search or a reranker should fix. It is reported as a known failure with its id.</details>
    3. What does the gold set not prove? <details><summary>Points a good answer must contain</summary>That the fictional set matches real vendors. The real-vendor template is empty; field accuracy on real vendors is a later stage.</details>
13. **Done when:** the scorecard tests pass and the learner can say which metric would fail first if a rule were loosened.

### Stage 12.2: The twelve-minute demo, offline

1. **Goal:** a written demo script that runs offline in twelve minutes, using the CLI, the report and the tests, with the site's six segments and their timings.
2. **Files the learner creates or edits:** `docs/DEMO_CHECKLIST.md` (rewrite for the site's script, or add a new section); no code.
3. **Reference:** the site page, section 8 "Demo checklist (12 minutes)" (external, `balajiraghuram92.github.io/AWS-Capstone/vendor-risk-assessor/`); `code/app/site/run_assessor.py:21-41` (`main`, the command the demo runs); `code/data/gold_set.json:5-30` (the cases each segment uses).
4. **Concepts to look up:** the site's six demo segments (question, trace, access control, good vendor, live, attack, numbers); `python -m app.site.run_assessor --case <id>`; `grep` on `trace.jsonl`.
5. **Concept questions before coding:**
   1. Which demo segment shows that the restricted list never appears? <details><summary>Answer key (tutor only)</summary>Access control (one minute): the support requester asks the same question. PROC-1.1 becomes UNKNOWN, and `answer` returns the process (`policy_lib.py:70-81`).</details>
   2. Why is the live segment marked as not part of the offline run? <details><summary>Answer key (tutor only)</summary>No live model or web is in this repo (DESIGN scope table). The live segment is a stage and must not be claimed as done.</details>
   3. Which command prints the BLOCKED line for LedgerLens? <details><summary>Answer key (tutor only)</summary>`python -m app.site.run_assessor --case ledgerlens-t3-security`, which prints `Outcome: BLOCKED`.</details>
6. **Pseudocode:**
   1. Segment 1 (one minute): run the LedgerLens T3 case; open `report.md`; point at the BLOCKED line and at DP-3.1 with its source and date.
   2. Segment 2 (two minutes): open `trace.jsonl`; find the identity-gate drop, the quarantine drop, the rumour drop and the stale-page drop.
   3. Segment 3 (one minute): run the support case; show PROC-1.1 as UNKNOWN and the refusal for the list.
   4. Segment 4 (two minutes): run Parakeet at T3 (CONDITIONAL) and at T2 (READY); try to approve the LedgerLens review through `DecisionStore` and show the refusal.
   5. Segment 5 (three minutes): live. Mark as not run in this repo.
   6. Segment 6 (one minute): show the quarantined page in `corpus.json` (ll-11) and run the assessment again; the verdict is unchanged.
   7. Segment 7 (two minutes): the scorecard table and the two things that still go wrong.
7. **Learner writes:**
   - The demo script in `docs/DEMO_CHECKLIST.md`: one heading per segment, with the command, the expected line and the time.
8. **Review checklist (tutor):**
   1. Each segment names a command that exists (`run_assessor`, `DecisionStore`, `score`).
   2. The live segment says it is not run in the repo.
   3. The expected lines match the report text in `report.py` (`OUTCOME_LINE` at `report.py:12`).
   4. The timings add up to twelve minutes.
9. **Common mistakes:**
   - Claiming the live segment works. Spot: a demo that calls a model. Mark it out of scope until it is run.
   - Quoting a number that was not measured. Spot: "verdict accuracy 0.97" with no run. Say the target and that it is unmeasured.
10. **Verify:** read the script aloud with a timer. Each segment's command must run from `code/` with the expected output.
11. **Known reference issues:**
    - The site's demo asks for live progress streaming and a UI. Neither is built (DESIGN scope rows S24 and S25).
    - Nothing here has been run.
12. **Recall questions after the stage:**
    1. Which segment proves the access control rule, and which line does it show? <details><summary>Points a good answer must contain</summary>Segment 3. It shows PROC-1.1 as UNKNOWN for the support requester and a process answer, never the list.</details>
    2. What must the demo say about segment 5? <details><summary>Points a good answer must contain</summary>That the live run is not built in this repo, so it is shown as a target, not a result.</details>
    3. Why does the demo show a refused approval? <details><summary>Points a good answer must contain</summary>The site's rule: a BLOCKED report cannot be approved. The refusal shows the rule is enforced in code, not only in the UI.</details>
13. **Done when:** the learner can run segments 1 to 4 and 6 in order, from `code/`, inside twelve minutes, with the expected lines written next to each command.

**Phase 12 end.**
- **Evidence Ledger prompt:** ask for *Ran & Passed* (`test_site_scorecard.py`, the CLI for each case), *Read statically* (the scorecard formulas), and *Untested* (the live segment, the real-vendor set, the LLM judge, and the ablations).
- **Senior interview questions:**
  1. Your safety metric is 1.0 but your verdict accuracy is 0.90. What do you do first? <details><summary>Answer hint</summary>Find the pairs that differ with `failures` in `score()`. A safe wrong verdict is still a wrong verdict; the fix is in the rule or the data, not the metric.</details>
  2. Why report a known failure instead of fixing it before the demo? <details><summary>Answer hint</summary>The site's own plan: the baseline fails and the hybrid search fixes it. An honest report of the baseline is the evidence the fix works (ADR-007).</details>
  3. How would you measure the injection layer's false positives on real pages? <details><summary>Answer hint</summary>Run `screen_page` with the classifier on a labelled set of clean pages and count "quarantine" results; report the rate (`gates.py:55-71`).</details>
  4. What must change before this could take a real vendor's data? <details><summary>Answer hint</summary>Real vendor gold set, the live search and model, a real policy store, a restart-safe server and a real reviewer list. None of those is built here (DESIGN scope table).</details>
