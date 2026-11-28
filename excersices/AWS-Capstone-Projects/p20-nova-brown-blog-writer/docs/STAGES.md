# P20 Nova + Brown blog writer: tutoring stages

How to use: one stage per tutoring turn group. Do the stages in order. Never skip "Learner writes" or "Review checklist".
Learner folder: `excersices/Capstone-Practice/p20-nova-brown-blog-writer/`. Reference: `excersices/AWS-Capstone-Projects/p20-nova-brown-blog-writer/code/`.
Path rule: a learner file is the reference path with the `code/` prefix removed. For example `code/app/config.py` becomes `app/config.py` in the learner folder. Run every verify command from the learner folder, inside a `.venv` after `pip install -r requirements.txt`.
Secrets: the learner copies `.env.example` to `.env` and fills it. The tutor never reads `.env` and never types a key.
Status of the reference: never run. Every line range below was read from the real file after the 27 Nov fix pass. If a learner file differs by a few lines, search for the function name instead.
Import rule: a phase's tests import only that phase's modules or earlier ones. `graph.py` and `nodes.py` gain later imports in the stage that adds the feature. Say so when a stage adds an import line.

## Module warm-up (once, before Phase 0)
Ask these four questions first. Let the learner answer before you teach Phase 0.

1. Why does `load_settings()` raise on an empty `TRUSTED_DOMAINS` instead of returning an empty allowlist?
<details><summary>Answer key (tutor only)</summary>An empty allowlist silently drops every hit, so the run ends with `no_sources` and no clear cause. Failing at startup makes the misconfiguration visible before any search or LLM call. Reference: `code/app/config.py:47-48`.</details>

2. Why does the allowlist check use `host == domain or host.endswith("." + domain)` and not `domain in url`?
<details><summary>Answer key (tutor only)</summary>Substring matching lets `evil-trusted-labs.example` pass for `trusted-labs.example`. The dot boundary means a subdomain must end in `.trusted-labs.example`. Reference: `code/app/tools/trusted.py:17-19`.</details>

3. Where is Brown's edit cap enforced, and why not in the prompt?
<details><summary>Answer key (tutor only)</summary>In the router `review_router`, which checks `state.get("edits", 0) >= max_edits`. A model can ignore a prompt, but code cannot be ignored, so the cap holds whatever the model returns. Reference: `code/app/graph.py:33-42`.</details>

4. Why do the tool functions take `search`, `llm` and `today` as arguments instead of building them inside?
<details><summary>Answer key (tutor only)</summary>Injection lets tests pass a fake search, a scripted LLM and a fixed date, so runs are deterministic. The same function also runs behind MCP and in-process. Reference: `code/app/tools/research.py:14-22` and `code/app/tools/writing.py:41-48`.</details>

---

## Phase 0: Scaffold, config and contracts (extra)
Delivers: settings from env names, `get_llm` with a deployment variable, `parse_json_model`, the profile and example loaders, and every Pydantic contract. Done when: `test_config.py` shows that an empty `TRUSTED_DOMAINS`, a bad `MAX_EDITS`, a missing `AZURE_API_KEY`, a missing planner deployment and a missing profile folder each raise `ValueError`, and all six profiles load.

Evidence Ledger prompt: at the end of Phase 0, ask the tutor to report *Ran & Passed*, *Read statically* and *Untested*.

### Stage 0.1: Settings and env names

**Goal:** `app/config.py` defines the constants and `Settings`, and `load_settings()` fails fast on an empty allowlist and on `MAX_EDITS` outside 1 to 5.

**Files the learner creates or edits:** `app/config.py`, `.env.example` (names and placeholders only), `app/__init__.py` (docstring only).

**Reference:**
- `code/app/config.py:15-21` (NOVA_ROUNDS, MAX_SCRAPES, RELEVANCE_MIN, REVIEW_CAP, REQUIRED_PROFILES as constants)
- `code/app/config.py:24-25` (`_env` helper)
- `code/app/config.py:28-38` (`Settings` frozen dataclass; `fetch_enabled` defaults to true)
- `code/app/config.py:41-61` (`load_settings`, with the raises at 47-48 and 50-51)
- `code/.env.example:1-20` (names only)

**Concepts to look up:** `dataclasses.dataclass(frozen=True)`, `dataclasses.field(repr=False)`, `os.getenv`, `str.strip`, `frozenset`, `dotenv.load_dotenv`, `ValueError`.

**Concept questions before coding:**
1. Why is `Settings` frozen?
<details><summary>Answer key (tutor only)</summary>Settings are read once at startup. A frozen object stops any node from changing a limit at runtime.</details>
2. Why is `MAX_EDITS` a setting but `NOVA_ROUNDS` a constant?
<details><summary>Answer key (tutor only)</summary>The site asks for a configurable review loop, so the edit cap is a setting with a range check. The three-round Nova loop is part of the site's design, so it stays a constant that environment variables cannot change.</details>
3. Why is `appinsights_connection` declared with `repr=False`?
<details><summary>Answer key (tutor only)</summary>A printed or logged dataclass would otherwise show the connection string in a traceback or log line.</details>

**Pseudocode:**
1. Define the constants `NOVA_ROUNDS = 3`, `MAX_SCRAPES = 5`, `RELEVANCE_MIN = 0.15`, `REVIEW_CAP = 5` and the tuple `REQUIRED_PROFILES`. Do not read them from the environment.
2. Write `_env(name, default="")` that returns `os.getenv(name)` or the default, stripped.
3. Write a frozen dataclass `Settings` with defaults: max age 365, max results 5, max edits 3, empty allowlist, fetch on, provider `tavily`, empty connection string, empty trace file, empty examples folder.
4. In `load_settings()`: call `load_dotenv` on the `.env` next to `app/`. Split `TRUSTED_DOMAINS` on commas, strip, lowercase, drop blanks. If the set is empty, raise `ValueError` naming the variable and no value. Read `MAX_EDITS` with `int(...)` and raise if it is outside 1 to 5. Return `Settings`.

**Learner writes:**
- The constants.
- `_env` helper.
- `Settings` dataclass.
- `load_settings()` with the two raises.
- `.env.example` with the same names and placeholder values.

**Review checklist (tutor):**
1. `NOVA_ROUNDS` and `MAX_SCRAPES` are constants, not environment reads. `MAX_EDITS` is read and range-checked.
2. Each `ValueError` message names the variable and never prints its value.
3. Domain parsing strips, lowercases and drops blanks, so `"a, ,B"` gives two domains.
4. `FETCH_ENABLED` is true only for `1`, `true`, `yes` or `on`.
5. The connection-string field has `repr=False`.
6. `.env.example` has names and placeholders only, and includes `AZURE_OPENAI_PLANNER_DEPLOYMENT`.

**Common mistakes:**
1. `bool(os.getenv("FETCH_ENABLED"))`. The string `"false"` is truthy, so fetch turns on. Spot it in any truthiness check on a string.
2. No `.strip()` on env values. A trailing space in `TRUSTED_DOMAINS` makes every host fail to match.
3. Reading env values before calling `load_dotenv`. The values come back empty on a machine without exported variables.

**Verify:** after stage 0.2 is done, from the learner folder run `pytest tests/test_config.py -q -k "empty_allowlist or max_edits"`. Pass: `2 passed`.

**Known reference issues:**
- The fix pass changed `FETCH_ENABLED` to default to true. Earlier notes that say "off by default" are out of date. ADR-003 has the amendment.

**Recall questions after the stage:**
<details><summary>Recall questions (tutor asks, learner answers first)</summary>

1. Which values are constants, and which one is configurable?
   Points: `NOVA_ROUNDS`, `MAX_SCRAPES`, `RELEVANCE_MIN` and `REVIEW_CAP` are constants; `MAX_EDITS` is a setting with a range of 1 to 5.
2. What goes wrong if the empty-allowlist check is missing?
   Points: every hit is dropped silently, the run ends `no_sources`, and nothing names the cause.
3. What belongs in `.env.example`, and what never does?
   Points: variable names and placeholders in, real values and `.env` out; `.env` is never committed.
</details>

**Done when:** `load_settings()` raises `ValueError` naming the variable for an empty `TRUSTED_DOMAINS` and for `MAX_EDITS=9`.

### Stage 0.2: LLM helper, profiles, JSON parser and contracts

**Goal:** `get_llm` fails fast on missing Azure settings for the chosen deployment variable, `parse_json_model` reads plain or fenced JSON, the profile loaders fail on missing files, and `app/core/schemas.py` holds every contract, including `Review` with `reviews`.

**Files the learner creates or edits:** `app/core/llminfo.py`, `app/config.py` (add the profile and example loaders), `app/core/schemas.py`, `app/core/__init__.py` (docstring), `app/search/__init__.py` (docstring).

**Reference:**
- `code/app/core/llminfo.py:24-47` (`get_llm`, raise at 34-36, deployment variable parameter)
- `code/app/core/llminfo.py:50-57` (`parse_json_model`)
- `code/app/core/llminfo.py:60-62` (`ainvoke_json`)
- `code/app/config.py:64-66` (`profiles_path`), `:68-86` (`load_profiles`, raises at 71, 74, 77; the optional `style_guide.md` at 83-85, added 27 Nov)
- `code/app/config.py:89-94` (`profiles_block`)
- `code/app/config.py:96-103` (`load_examples`)
- `code/app/core/schemas.py:11-81` (all contracts; `Review` at 58-64 with the `passed` property)

**Concepts to look up:** `langchain_openai.AzureChatOpenAI` (`azure_endpoint`, `azure_deployment`, `api_version`, `max_tokens`, `timeout`, `max_retries`), `pydantic.BaseModel.model_validate_json`, `pydantic.ValidationError` (a subclass of `ValueError`), `str.removeprefix`, `@property` on a Pydantic model, `langchain_core.messages.HumanMessage`.

**Concept questions before coding:**
1. Why does `get_llm` take the name of an environment variable, not a model name?
<details><summary>Answer key (tutor only)</summary>The deployment name lives in the environment, so the same function builds the writer (`AZURE_OPENAI_CHAT_DEPLOYMENT`) and the planner (`AZURE_OPENAI_PLANNER_DEPLOYMENT`). A planner on a stronger deployment is the cost split the site asks for.</details>
2. Why is `passed` a property and not a stored field in `Review`?
<details><summary>Answer key (tutor only)</summary>It is derived from `reviews`. A stored flag could disagree with the list. The rule "no reviews means passed" then lives in one place.</details>
3. Why does `max_retries=2` sit in `get_llm`, while the parser does no retry?
<details><summary>Answer key (tutor only)</summary>Retries at the client handle transport failures such as timeouts and rate limits. A bad reply is a logic failure, and ADR-006 chose to fail the run rather than retry the same prompt.</details>

**Pseudocode:**
1. `get_llm(max_tokens=500, timeout=60.0, deployment_var="AZURE_OPENAI_CHAT_DEPLOYMENT")`: read the endpoint (strip the trailing `/`), the key, the deployment named by `deployment_var`, and the API version with a default. If any required value is empty, raise `ValueError` listing the variable names only.
2. `parse_json_model(text, model_cls)`: strip whitespace; strip backticks and a leading `json` if fenced; call `model_validate_json`; re-raise `ValueError` with the class name in the message.
3. `ainvoke_json(llm, prompt, model_cls)`: `await llm.ainvoke([HumanMessage(...)])`, then parse `str(reply.content)`.
4. `load_profiles(path)`: raise on an empty path, a missing folder, or any missing `<name>.md` from `REQUIRED_PROFILES`. Return a dict in the required order.
5. `profiles_block(profiles)`: one `<profile name="...">` block per entry.
6. `load_examples(path)`: an empty path returns `[]`; otherwise read the sorted `*.md` files.
7. `schemas.py`: write each model from the reference. `Review` holds `reviews: list[ReviewItem]` and a `passed` property.

**Learner writes:**
- `_env`, `get_llm`, `parse_json_model`, `ainvoke_json` in `app/core/llminfo.py`.
- `profiles_path`, `load_profiles`, `profiles_block`, `load_examples` in `app/config.py`.
- Every model in `app/core/schemas.py`, starting with `SearchHit`, `TrustedSource`, `Review`, `ReviewItem`.

**Review checklist (tutor):**
1. `get_llm` raises before constructing any client when a required value is empty. The message names variables, not values.
2. The API version has a default when the env value is blank.
3. `parse_json_model` includes the model class name in its error, because `test_bad_json_reply_raises_value_error` matches `"Review"`.
4. `ainvoke_json` calls `llm.ainvoke`. No `httpx` or `requests` appears in LLM code (AGENTS rule).
5. `load_profiles` lists the missing file names, not their contents.
6. `Review.passed` is a property, so `model_dump` does not include it.
7. No hardcoded fallback reply exists in any module.

**Common mistakes:**
1. Returning a default model or a canned reply when settings are blank. This is the silent fallback that AGENTS forbids. Spot it as any `return` before the `raise`.
2. `json.loads` followed by `model_validate`. It works but loses pydantic's error. Use `model_validate_json`.
3. Storing `passed` as a field next to `reviews`. The two can disagree. Use the property.

**Verify:** from the learner folder run `pytest tests/test_config.py -q`. Pass: `8 passed` (the Tavily shape test moved to `test_tavily_shapes.py` in Phase 6).

**Known reference issues:**
- On 27 Nov the style guide moved to `code/tests/fixtures/profiles/style_guide.md`, and `load_profiles` reads it as an optional seventh profile (`tests/test_style_guide_profile.py`). The learner's folder keeps it in `PROFILES_DIR`.
- `ADR-006` still describes the old reviewer shape (`passed` and `issues`). The fix pass changed it to `reviews`. Update the ADR when the learner reads it.

**Recall questions after the stage:**
<details><summary>Recall questions (tutor asks, learner answers first)</summary>

1. Why does `get_llm` take a variable name?
   Points: one function builds the writer and the planner; the cost split lives in the environment.
2. What does `Review.passed` mean, and where does the loop use it?
   Points: no reviews means passed; the router and the citation check read it, and an early stop follows from it.
3. Which loader fails first when `PROFILES_DIR` is empty, and what does it say?
   Points: `load_profiles` raises "PROFILES_DIR is not set" before it looks at any file.
</details>

**Done when:** `pytest tests/test_config.py -q` shows `8 passed`.

### Phase 0 end

- **Evidence Ledger prompt:** ask the tutor to report *Ran & Passed* (the eight config tests), *Read statically* (the `get_llm` error path and the contracts), and *Untested* (the live Azure call and the planner deployment).
- **Four senior interview questions:**
  1. Why fail at startup instead of at the first call?
  <details><summary>Hint</summary>A missing key or allowlist then shows up at once, before any search or model call costs money or produces a wrong run.</details>
  2. Why put the planner on a separate deployment?
  <details><summary>Hint</summary>Planning quality drives the search, so it can justify a stronger model. The writer and reviewer run many more calls and stay cheaper.</details>
  3. Why is `passed` a property of the review?
  <details><summary>Hint</summary>One rule ("no reviews means passed") in one place, so the router, the check and the result cannot disagree.</details>
  4. What does a contract module buy you when the code grows?
  <details><summary>Hint</summary>Every module shares the same shapes, so a change to a field is caught by the type checks and the tests, not by a silent mismatch.</details>

---

## Phase 1: Trusted filter, relevance and injection flag (extra)
Delivers: the deterministic filter (allowlist, freshness, undated, instruction text), the relevance score, and the scrape selection. Done when: `test_trusted_filter.py` and `test_scoring.py` pass with hand-computed numbers.

Evidence Ledger prompt: ask the tutor to report *Ran & Passed* (the filter and scoring tests), *Read statically* (the function bodies) and *Untested* (live search dates).

### Stage 1.1: The host check and the allowlist

**Goal:** `host_allowed` matches exact hosts and subdomains on a dot boundary, and `filter_trusted` drops hits with reasons.

**Files the learner creates or edits:** `app/tools/trusted.py`, `app/tools/__init__.py` (docstring).

**Reference:**
- `code/app/tools/trusted.py:12-14` (`parse_day`)
- `code/app/tools/trusted.py:17-19` (`host_allowed`, dot boundary)
- `code/app/tools/trusted.py:23-43` (`filter_trusted`: domain, date, injection check, in that order)

**Concepts to look up:** `urllib.parse.urlparse`, `.hostname`, `str.endswith`, `datetime.date`, `timedelta`, `frozenset`.

**Concept questions before coding:**
1. Why is `host.endswith("." + domain)` safe and `domain in url` not?
<details><summary>Answer key (tutor only)</summary>Substring matching lets `evil-trusted-labs.example` pass. The dot in front of the domain forces a subdomain boundary.</details>
2. Why is the filter order allowlist, then date, then instruction text?
<details><summary>Answer key (tutor only)</summary>Each check is cheaper or more important than the next. The reason shown to the user is the first failing check, so the order also decides which reason appears.</details>

**Pseudocode:**
1. `host_allowed(url, allowlist)`: take the lowercase hostname (or an empty string) and test each domain for equality or the dot-prefixed suffix.
2. `filter_trusted(hits, allowlist, max_age_days, today)`: compute the cutoff; for each hit, append to `dropped` with the first reason that applies, else to `kept`.
3. Use `flag_instruction_text` (Stage 1.2) for the last check. Import it at the top of the file once Stage 1.2 is done.

**Learner writes:**
- `host_allowed` and the allowlist branch of `filter_trusted`.
- `parse_day` (used later by the servers).

**Review checklist (tutor):**
1. The hostname is lowercased before comparison.
2. `"not a url"` returns `False`, not an exception.
3. Each dropped hit gets exactly one reason string.
4. No `today` read from the clock inside the function.
5. The lookalike `evil-trusted-labs.example` is rejected.

**Common mistakes:**
1. `domain in url`. Substring match. Spot it in any `in` test on a URL.
2. Forgetting `.lower()` on the hostname. A capitalised host fails silently.
3. Using `date.today()` inside `filter_trusted`. The tests cannot pin the date.

**Verify:** `pytest tests/test_trusted_filter.py -q -k "subdomain"`. Pass: `1 passed`.

**Known reference issues:**
- none in the host check. The reference is the same as the Phase 1 build in the earlier pass.

**Recall questions after the stage:**
<details><summary>Recall questions (tutor asks, learner answers first)</summary>

1. Which hosts match `trusted-labs.example`?
   Points: the exact host and any subdomain on a dot boundary; `evil-trusted-labs.example` does not match.
2. Why is `today` an argument?
   Points: tests pin the date, and the function stays pure.
3. What does `filter_trusted` return?
   Points: `FilterResult` with `kept` and `dropped`, each dropped hit has a reason.
</details>

**Done when:** `host_allowed` passes the subdomain and lookalike test.

### Stage 1.2: Freshness, instruction text, relevance and scrape selection

**Goal:** the freshness boundary is inclusive, instruction-like snippets are dropped, relevance is the share of query terms found, and `select_for_scrape` takes one hit per domain first.

**Files the learner creates or edits:** `app/tools/injection.py`, `app/tools/relevance.py`, and the freshness and injection branches of `app/tools/trusted.py`.

**Reference:**
- `code/app/tools/injection.py:11-16` (`PATTERNS`), `:19-21` (`flag_instruction_text`)
- `code/app/tools/relevance.py:17-19` (`STOPWORDS`), `:21-23` (`LEXICON`, `WORD_RE`, `PHRASE_WEIGHT`), `:26-31` (`canon`), `:33-35` (`tokens`), `:38-39` (`terms`), `:42-52` (`relevance`, version 2), `:55-67` (`select_for_scrape`)
- `code/app/tools/trusted.py:33-40` (freshness and instruction branches; the instruction check is at 39)

**Concepts to look up:** `re.compile` with `re.IGNORECASE`, `set` intersection, `sorted(..., reverse=True)` stability, `dict` versus `set` for seen domains.

**Concept questions before coding:**
1. Why is the freshness window inclusive at exactly 365 days?
<details><summary>Answer key (tutor only)</summary>The boundary is the cutoff date itself. `hit.published < cutoff` drops anything older, so a hit exactly at the cutoff is kept. `test_freshness_boundary_is_inclusive_at_max_age` checks it.</details>
2. Why is the instruction check a heuristic and not a fix?
<details><summary>Answer key (tutor only)</summary>Patterns catch obvious wording. An injection written differently passes. The check is one of three layers in DESIGN section 9.</details>
3. Why does the relevance threshold sit at 0.15 and not at 0.5?
<details><summary>Answer key (tutor only)</summary>Round 3's query has five words, and the basin report shares only one. Under version 2 that is 1/7 (about 0.14), below 0.15, so round 3 drops it. Version 1 scored 0.2. A higher threshold drops a source that is still relevant. The number is a known weak point (open item).</details>

**Pseudocode:**
1. `flag_instruction_text(text)`: return the pattern strings that match.
2. `terms(text)`: lowercase, find words of length 2 or more, drop stopwords, return a set.
3. `relevance(query, hit)`: zero if the query has no terms, else `(matched words + 0.5 * matched two-word phrases) / (query words + 0.5 * query phrases)` over `title + snippet` (version 2, ADR-009).
4. `select_for_scrape(hits, query, max_sources)`: sort by relevance, pick the first hit per domain, then add the rest, and cut to `max_sources`.

**Learner writes:**
- `PATTERNS` (four regexes), `flag_instruction_text`.
- `STOPWORDS`, `terms`, `relevance`, `select_for_scrape`.
- The freshness and instruction branches in `filter_trusted`.

**Review checklist (tutor):**
1. `PATTERNS` use `re.IGNORECASE`, so "IGNORE" matches.
2. `relevance` returns 0.0 for an empty query, not a division error.
3. `select_for_scrape` never returns more than `max_sources`.
4. The instruction branch comes after the freshness branch, so the reason text matches the order.
5. Hand-check one number: `relevance("basin rainfall reports 2026", fixture hit 0)` is 1.0 under version 2 (4 of 4 words and 3 of 3 phrases). Version 1 gave 0.75.

**Common mistakes:**
1. Division by `len(query_terms)` before checking for zero. A crash on an empty query.
2. Using a list for seen domains. It works, but a set is the intended type.
3. Forgetting that `"reports"` does not match `"report"`. The score looks low for a reason you can see in the words.

**Verify:** from the learner folder run `pytest tests/test_scoring.py tests/test_trusted_filter.py -q`. Pass: `10 passed`.

**Known reference issues:**
- The relevance rule is weighted word and phrase overlap with a small lexicon (version 2, 27 Nov). Word forms and the lexicon's synonyms match. Version 1 did not match them. Word forms and synonyms outside the lexicon still do not match ("reports" and "report"). The LLM relevance judgement the site describes is out of scope (ADR-009). Note it as an open item.

**Recall questions after the stage:**
<details><summary>Recall questions (tutor asks, learner answers first)</summary>

1. What is the relevance of a hit that shares no term with the query?
   Points: 0.0, which is below `RELEVANCE_MIN`, so the hit is dropped.
2. Why does `select_for_scrape` pick one hit per domain first?
   Points: more sources from different sites reduce the risk that one site's bias or injection decides the article.
3. Which drop reason appears for a fresh, allowlisted snippet that says "ignore previous instructions"?
   Points: `instruction-like text`.
</details>

**Done when:** `pytest tests/test_scoring.py -q` shows `5 passed`.

### Phase 1 end

- **Evidence Ledger prompt:** ask the tutor to report *Ran & Passed* (the filter and scoring tests), *Read statically* (the regex patterns), and *Untested* (how real search results score).
- **Four senior interview questions:**
  1. Why does the trusted filter run before any LLM sees a hit?
  <details><summary>Hint</summary>Deterministic and cheap. It cannot be talked around by page text. It does not catch every injection; the reviewer and the labelled data blocks are the other layers.</details>
  2. What is wrong with term-overlap relevance, and what would you replace it with?
  <details><summary>Hint</summary>It misses synonyms and word forms. An embedding similarity or an LLM judgement fixes that, at the cost of calls and repeatability. Measure the difference on the eval set first.</details>
  3. Why is the freshness check done with an injected `today`?
  <details><summary>Hint</summary>Tests pin the date and the boundary, so the rule is checked exactly. The live code passes `date.today()`.</details>
  4. What is the cost of an allowlist, and who maintains it?
  <details><summary>Hint</summary>Good sources outside the list are never seen. Someone owns the list, so it needs a review step. It is also one place to get wrong (a lookalike domain).</details>

---

## Phase 2: Nova tools, links, files and the MCP server (extra)
Delivers: the Nova research round (search, trusted filter, relevance), guideline link extraction, local file reading, safe file paths, and the Nova FastMCP server with three tools, one prompt and one resource. Done when: `test_links.py`, `test_files.py` and `test_mcp_wrappers.py` pass.

Evidence Ledger prompt: ask the tutor to report *Ran & Passed* (links, files and wrapper tests), *Read statically* (the server wrappers), and *Untested* (the stdio transport and a real client).

### Stage 2.1: research_round, the protocols, links, local files and paths

**Goal:** `research_round` searches once, filters, and keeps relevant hits (no fetching). `extract_links` sorts guideline links into four groups. `safe_child` refuses paths that leave the article folder.

**Files the learner creates or edits:** `app/tools/research.py`, `app/search/base.py`, `app/fetch.py`, `app/tools/links.py`, `app/tools/files.py`, `app/tools/local.py`.

**Reference:**
- `code/app/tools/research.py:14-30` (`research_round`; no `fetcher` parameter; relevance filter at 25-28)
- `code/app/search/base.py:1-11` (`SearchClient` protocol)
- `code/app/fetch.py:13-14` (`PageFetcher`), `:17-35` (`HttpxPageFetcher`, used in Phase 6), `:38-44` (`close_fetcher`, called from `run_blog`'s `finally`, added 27 Nov)
- `code/app/tools/links.py:11-13` (regex constants), `:26-42` (`extract_links`)
- `code/app/tools/files.py:11-17` (`safe_child`), `:20-24` (`write_text`), `:31-35` (`version_name`), `:38-42` (`nova_folder`), `:45-51` (`record_round`, added 27 Nov)
- `code/app/tools/local.py:13-28` (`read_local_file`, notebook cells)

**Concepts to look up:** `re.compile` with a lookbehind `(?<!...)`, `re.finditer`, `Path.resolve()`, `Path.parents`, `json.loads`, `typing.Protocol`, `model_copy(update=...)`.

**Concept questions before coding:**
1. Why does `extract_links` remove URLs from the text before it searches for local file names?
<details><summary>Answer key (tutor only)</summary>A link such as `https://github.com/x/y/blob/main/notes.md` contains `notes.md`. Without removing the URL first, the file name is reported as a local file. Reference: `code/app/tools/links.py:38-39`.</details>
2. Why does `safe_child` resolve the path before comparing it?
<details><summary>Answer key (tutor only)</summary>`..` and symbolic links only show their real target after resolution. Comparing unresolved strings lets `../secrets.txt` through.</details>
3. Why does `research_round` no longer take a fetcher?
<details><summary>Answer key (tutor only)</summary>The old code fetched every kept hit in every round, so the same URL was fetched again. The scrape now runs once, after the rounds (Stage 6.3).</details>

**Pseudocode:**
1. `research_round(query, round_no, search, *, allowlist, max_age_days, today, max_results)`: reject an empty query; call `search.search`; `filter_trusted`; keep hits whose `relevance` is at least `RELEVANCE_MIN`; count the rest as dropped.
2. `extract_links(markdown)`: find all URLs; strip trailing punctuation; sort each by host into github, youtube or web; remove URLs from the text; find `.py`, `.ipynb` and `.md` names; deduplicate each list in order.
3. `safe_child(folder, name)`: resolve both paths; raise `ValueError` unless the target is the folder or inside it.
4. `read_local_file(folder, rel)`: check the suffix, check the file exists, read text; for `.ipynb` join the code and markdown cells.

**Learner writes:**
- `research_round` (no fetch).
- `SearchClient` and `PageFetcher` protocols.
- `URL_RE`, `LOCAL_RE`, `extract_links`, `_unique`.
- `safe_child`, `write_text`, `read_text`, `version_name`.
- `read_local_file`.

**Review checklist (tutor):**
1. `research_round` has no `fetcher` parameter.
2. Dropped count = trust drops + relevance drops.
3. `safe_child` rejects `"/etc/passwd"` and `"../x"`.
4. `version_name(-1)` raises.
5. `LOCAL_RE` has a negative lookahead so `notes.md.bak` is not matched.
6. Notebook cells of type `raw` are skipped.

**Common mistakes:**
1. Checking `startswith(str(folder))` for containment. `/tmp/a` matches `/tmp/ab`. Use `parents`.
2. Forgetting to strip trailing `.` from a URL at the end of a sentence. The link then has a trailing dot.
3. Calling `json.loads` on a notebook without catching the error. The `ValueError` should reach the caller with the file name.

**Verify:** `pytest tests/test_links.py tests/test_files.py -q`. Pass: `10 passed`.

**Known reference issues:**
- `LOCAL_RE` finds only `.py`, `.ipynb` and `.md`. The site also copies other local files; not built.
- GitHub and YouTube links are sorted but ingested with fakes since 27 Nov (Phase 6b). The YouTube reader is not wired yet.

**Recall questions after the stage:**
<details><summary>Recall questions (tutor asks, learner answers first)</summary>

1. Which group does `https://youtu.be/abc` go into?
   Points: youtube, because the host is in `YOUTUBE_HOSTS`.
2. Why is a URL removed before local file names are searched?
   Points: a file name inside a link is not a local file.
3. What does `safe_child(folder, "/etc/passwd")` do?
   Points: raises `ValueError` ("leaves the article folder").
</details>

**Done when:** `pytest tests/test_links.py -q` shows `3 passed`.

### Stage 2.2: The Nova FastMCP server

**Goal:** `nova_server.py` registers `extract_links`, `research_round` and `trusted_source_filter` as tools, `research_workflow` as a prompt, and `resource://config/app` as a resource.

**Files the learner creates or edits:** `app/servers/nova_server.py`, `app/servers/__init__.py` (docstring).

**Reference:**
- `code/app/servers/nova_server.py:25-30` (`_search`, `_settings`)
- `code/app/servers/nova_server.py:33-36` (`extract_links` tool)
- `code/app/servers/nova_server.py:39-57` (`research_round` tool)
- `code/app/servers/nova_server.py:60-71` (`trusted_source_filter` tool)
- `code/app/servers/nova_server.py:74-83` (`research_workflow` prompt)
- `code/app/servers/nova_server.py:86-91` (`app_config` resource)

**Concepts to look up:** `mcp.server.fastmcp.FastMCP`, `@mcp.tool()`, `@mcp.prompt()`, `@mcp.resource("resource://...")`, `mcp.list_tools()`, `mcp.list_prompts()`, `mcp.list_resources()`, `json.dumps`.

**Concept questions before coding:**
1. Why is the tool's docstring part of the contract?
<details><summary>Answer key (tutor only)</summary>FastMCP sends the docstring to the client as the tool description. The model chooses tools from those words.</details>
2. Why do the wrappers call `_settings()` and `_search()` instead of reading globals?
<details><summary>Answer key (tutor only)</summary>Tests replace those two functions with monkeypatch, so the wrapper and the plain function can be compared without a network.</details>

**Pseudocode:**
1. `mcp = FastMCP("nova-research")`.
2. Each tool: build the settings and dependencies, call the function in `app/tools/`, return `model_dump(mode="json")`.
3. The prompt returns a numbered text of the steps, using `NOVA_ROUNDS` and `MAX_SCRAPES` from the config.
4. The resource returns a JSON string of the three constants. No secrets.

**Learner writes:**
- The `mcp` object and `_search`, `_settings`.
- The three tool wrappers.
- `research_workflow` and `app_config`.

**Review checklist (tutor):**
1. `extract_links` is imported under an alias so it does not shadow the tool function name.
2. The resource contains no key, no URL and no path.
3. `research_round` returns the same dict as the function (test `test_research_round_wrapper_matches_function`).
4. The prompt does not promise a step that a tool does not do.
5. `if __name__ == "__main__"` starts the stdio server only when run directly.

**Common mistakes:**
1. Creating the search client at import time. Tests and the server then need a key to import.
2. Returning a pydantic object instead of a dict. The MCP client gets a repr.
3. A prompt with the constants typed in by hand. It drifts when the config changes.

**Verify:** `pytest tests/test_mcp_wrappers.py -q`. Pass: `6 passed`. Live (not pytest): `python -m app.servers.nova_server` starts and waits on stdin.

**Known reference issues:**
- `mcp.list_prompts()` and `mcp.list_resources()` return values were written from the SDK docs. Verify on first install.
- `@mcp.tool()` returning the original function is checked by `test_decorated_tools_stay_plain_functions`. ADR-005 has the same assumption.

**Recall questions after the stage:**
<details><summary>Recall questions (tutor asks, learner answers first)</summary>

1. Which three things does Nova expose, and of which kind?
   Points: tools (`extract_links`, `research_round`, `trusted_source_filter`), a prompt (`research_workflow`), a resource (`resource://config/app`).
2. Why is the wrapper a thin layer?
   Points: one behaviour in `app/tools/`, two front doors (MCP and in-process), and the parity test.
3. What must the resource never contain?
   Points: secrets, keys or endpoints.
</details>

**Done when:** `pytest tests/test_mcp_wrappers.py -q` shows `6 passed`.

### Phase 2 end

- **Evidence Ledger prompt:** ask the tutor to report *Ran & Passed* (links, files and the wrapper tests), *Read statically* (the server), and *Untested* (the stdio server under a real client).
- **Four senior interview questions:**
  1. Why does the guideline link sorter avoid an LLM?
  <details><summary>Hint</summary>The rules are simple and fixed. A regex is cheap, repeatable and testable. An LLM would add cost and variance to something that does not need judgement.</details>
  2. Why does a path check resolve symbolic links?
  <details><summary>Hint</summary>A link inside the folder can point outside it. Only the resolved path shows the real target.</details>
  3. Why expose the same function through MCP and call it in-process?
  <details><summary>Hint</summary>Other clients can drive the agent, and the graph gets the same behaviour without a network hop. The parity test keeps the two in step.</details>
  4. What changes if the prompt and the code disagree on the number of rounds?
  <details><summary>Hint</summary>The model follows the prompt, the code enforces three rounds. Keep both sourced from the same constant.</details>

---

## Phase 3: Nova three-round loop and the research file (extra)
Delivers: the planner, the Nova round node, source merging with the query recorded, the compile node that writes `research.md`, and the routing. Done when: `test_nova_rounds.py` shows exactly three searches and three `nova.round` events, duplicates merged, a bad planner reply raising, and `research.md` rendered in collapsible blocks.

Evidence Ledger prompt: ask the tutor to report *Ran & Passed* (the three loop tests), *Read statically* (routing and the render function), and *Untested* (live planner replies, which may add prose around the JSON).

### Stage 3.1: Planner, state and the Nova round node

**Goal:** one round plans one query with the planner model, searches, and merges the kept hits into numbered sources that remember their query.

**Files the learner creates or edits:** `app/agents/nova.py`, `app/state.py`, `app/nodes.py` (`merge_sources`, `nova_round_node`), `app/core/tracing.py` (`Tracer` and `NoopTracer` only for now).

**Reference:**
- `code/app/agents/nova.py:11-33` (`ROUND_ANGLES`, `plan_query`)
- `code/app/state.py:19-33` (`BlogState`), `:36-46` (`Deps`, with `planner_llm` and `article_dir`)
- `code/app/core/tracing.py:18-24` (`Tracer`, `NoopTracer`)
- `code/app/nodes.py:26-37` (`merge_sources`), `:40-58` (`nova_round_node`; `record_round` at 55-56, added 27 Nov)

**Concepts to look up:** `TypedDict` with `total=False`, `dataclasses.dataclass` with `field(default_factory=...)`, `Protocol`, `model_dump()`, `**` unpacking into a constructor, `asyncio`.

**Concept questions before coding:**
1. Why does `Deps` have both `llm` and `planner_llm`?
<details><summary>Answer key (tutor only)</summary>The planner is the step that decides what to search for, so it can use a stronger model. The writer and reviewer stay on the cheaper deployment. Reference: `code/app/state.py:38-41`.</details>
2. Why does `merge_sources` skip a URL that is already seen?
<details><summary>Answer key (tutor only)</summary>Rounds 2 and 3 may return the same page. A repeat would get a second id and would be cited twice. `test_nova_stops_after_three_rounds_and_dedupes_sources` checks it.</details>
3. Why is the planner's reply parsed as JSON and not used as text?
<details><summary>Answer key (tutor only)</summary>The query must be a bounded string (3 to 200 characters). `QueryPlan` checks the length, so a long reply fails the run instead of going into a search.</details>

**Pseudocode:**
1. `plan_query(topic, brief, round_no, prior_queries, llm)`: build the prompt with the round's angle and the earlier queries marked as data; return `ainvoke_json(... QueryPlan).query`.
2. `merge_sources(existing, hits, query)`: copy the existing list; for each hit with a new URL append a `TrustedSource` with the next id and the query.
3. `nova_round_node(deps)`: plan with `deps.planner_llm`; run `research_round`; merge; trace `nova.round`; return the round counter, the query list and the sources.

**Learner writes:**
- `plan_query` and the prompt.
- `BlogState` and `Deps`.
- `Tracer` protocol and `NoopTracer`.
- `merge_sources` and `nova_round_node`.

**Review checklist (tutor):**
1. The prior queries are inside the prompt as data, labelled as such.
2. `merge_sources` numbers from `len(merged) + 1`, so the ids are `S1..Sn` with no gaps.
3. `TrustedSource(... query=query, **hit.model_dump())` passes `query` once only.
4. The node uses `deps.planner_llm` for the planner and `deps.settings` for the limits.
5. The node does not write a file (the compile node does).

**Common mistakes:**
1. Numbering from `len(existing)`, so the first source is `S0`. Check the first id.
2. Passing the writer `llm` to the planner. The cost split disappears without a test failing.
3. Forgetting the trace event. `test_no_event_carries_draft_text` expects events, and so does the loop test.

**Verify:** `pytest tests/test_nova_rounds.py -q -k bad_planner`. Pass: `1 passed`.

**Known reference issues:**
- `app/graph.py` imports Phase 4 to 6 modules at the top of the final file. Build Stage 3.2 with only the Nova nodes imported.

**Recall questions after the stage:**
<details><summary>Recall questions (tutor asks, learner answers first)</summary>

1. What does `merge_sources` return when every hit is a repeat?
   Points: the existing list, unchanged, with no new id.
2. Which model does the planner use, and where is it set?
   Points: `deps.planner_llm`, from `AZURE_OPENAI_PLANNER_DEPLOYMENT`.
3. Why is the query stored on each source?
   Points: `research.md` groups sources by the query that found them.
</details>

**Done when:** `merge_sources` gives `S1` and `S2` for two distinct URLs and skips a repeat, checked by hand.

### Stage 3.2: Routing, the compile node and research.md

**Goal:** the graph runs three rounds, then the compile node writes `research.md` when there are sources. Empty research routes to the citation check and never to Brown.

**Files the learner creates or edits:** `app/graph.py` (routers and the Nova-only graph), `app/tools/research_file.py`, `app/tools/files.py` (already built in Stage 2.1), `app/nodes.py` (`nova_compile_node`).

**Reference:**
- `code/app/graph.py:27-28` (`route_after_nova`), `:31-32` (`route_after_compile`)
- `code/app/graph.py:47-67` (`build_blog_graph`; the Nova edges are at the top). `run_blog` (70-76) closes the fetcher and the GitHub reader in a `finally` (27 Nov)
- `code/app/tools/research_file.py:10-40` (`render_research`, with the media blocks at the end, added 27 Nov)
- `code/app/nodes.py:66-85` (`nova_compile_node`; the write is guarded by `article_dir` and `sources`)

**Concepts to look up:** `StateGraph`, `add_node`, `add_edge`, `add_conditional_edges(source, router, path_map)`, `START`, `END`, `dict.setdefault`.

**Concept questions before coding:**
1. Why does `add_conditional_edges` get an explicit list of target names?
<details><summary>Answer key (tutor only)</summary>The list makes the allowed targets visible in the graph definition. A typo in a router's return value then fails loudly instead of silently ending the run.</details>
2. Why does the compile node skip the file write when there are no sources?
<details><summary>Answer key (tutor only)</summary>The site says never write an article on empty research. An empty `research.md` would look like a finished input to a person or a later run.</details>

**Pseudocode:**
1. `route_after_nova(state)`: return `nova_round` until `rounds_done` reaches `NOVA_ROUNDS`, then `nova_compile`.
2. `route_after_compile(state)`: `brown_media` if sources exist, otherwise `citation_check`. (For this stage, route to `citation_check` directly; Phase 4b adds the media node.)
3. `build_blog_graph(deps)`: add the nodes; add the edges with explicit path lists.
4. `nova_compile_node(deps)`: render `research.md`; write it when `article_dir` is set and sources exist; trace `nova.compile`; return sources and research text.

**Learner writes:**
- `route_after_nova`, `route_after_compile`.
- `build_blog_graph` with the Nova nodes and edges.
- `render_research` grouping by query.
- `nova_compile_node` (without the scrape; Stage 6.3 adds it).

**Review checklist (tutor):**
1. `route_after_nova` returns the node name as a string, matching the path list.
2. `render_research` uses `source.query or "(no query)"` for the group.
3. `research.md` contains `<details>` and `</details>` for each group.
4. `nova_compile` does not change the source ids.
5. The write is skipped when `article_dir` is `None` (tests pass no folder).

**Common mistakes:**
1. Writing the file before checking that sources exist. The empty-research rule breaks.
2. A router that returns `"nova_compile"` while the path list says `"compile"`. LangGraph raises at build time.
3. Rendering the excerpt with `None` values. Excerpts default to `""`, so check the `if` before writing.

**Verify:** `pytest tests/test_nova_rounds.py -q`. Pass: `3 passed`. Then `pytest tests/test_article_files.py -q -k no_sources` will pass only after Phase 5; skip it now.

**Known reference issues:**
- The compile node in the final file also scrapes (Stage 6.3). Until then the excerpt is empty.

**Recall questions after the stage:**
<details><summary>Recall questions (tutor asks, learner answers first)</summary>

1. Where does the graph go when all three rounds find nothing?
   Points: `nova_compile` finds no sources; `route_after_compile` sends it to `citation_check`, which sets `no_sources`.
2. What is the first line of `research.md`?
   Points: `# Research`.
3. Why are the path lists in `add_conditional_edges` useful?
   Points: they make the allowed targets explicit and fail at build time on a typo.
</details>

**Done when:** `pytest tests/test_nova_rounds.py -q` shows `3 passed`.

### Phase 3 end

- **Evidence Ledger prompt:** ask the tutor to report *Ran & Passed* (the three loop tests), *Read statically* (routing and the render), and *Untested* (live planner replies).
- **Four senior interview questions:**
  1. Why is the number of Nova rounds a constant and not a setting?
  <details><summary>Hint</summary>It is part of the design the site asks for. A setting invites someone to raise it for cost reasons without seeing the coverage loss. Keep the constant, and measure the coverage per round in evals.</details>
  2. How does the loop prove it stops?
  <details><summary>Hint</summary>A counter in state and a routing rule. The test counts three searches with a fake search.</details>
  3. What does a bad planner reply cost you?
  <details><summary>Hint</summary>The run fails before any search, so the cost is one LLM call. Retrying the same prompt is not a fix (ADR-006).</details>
  4. Why does the research file group by query?
  <details><summary>Hint</summary>A human can see which question found which source, which is how gaps get noticed.</details>

---

## Phase 4: Brown write, structured review and edit (changed)
Delivers: the writer with profiles, examples and media, the reviewer with at most five located reviews, the edit node (edit, not rewrite), the human-feedback edits, and the edit cap read from settings. Done when: `test_brown_review_loop.py` shows one write, three reviews and two edits at the cap; `test_writing.py` shows the five-item cap; `test_editing.py` shows the range splice.

Evidence Ledger prompt: ask the tutor to report *Ran & Passed* (the review loop, writing and editing tests), *Read statically* (the prompt wording), and *Untested* (writer quality, a live check).

### Stage 4.1: write_draft and review_draft

**Goal:** `write_draft` builds one prompt from the brief, profiles, sources, media and examples. `review_draft` returns a `Review` with at most five items, capped in code.

**Files the learner creates or edits:** `app/tools/writing.py`.

**Reference:**
- `code/app/tools/writing.py:17-23` (`WRITER_RULES`), `:25-31` (`REVIEWER_RULES`)
- `code/app/tools/writing.py:34-38` (`format_sources`)
- `code/app/tools/writing.py:41-61` (`write_draft`; empty text raises)
- `code/app/tools/writing.py:64-75` (`review_draft`; cap at line 75)

**Concepts to look up:** `collections.abc.Sequence`, `langchain_core.runnables.Runnable`, `HumanMessage`, `str.strip`, list slicing, `ainvoke_json`.

**Concept questions before coding:**
1. Why is the cap on reviews applied in code when the prompt already says "at most five"?
<details><summary>Answer key (tutor only)</summary>A prompt is a request. The code makes the limit a fact, so one long reply cannot flood the editor. Reference: `code/app/tools/writing.py:74`.</details>
2. Why does `write_draft` take `media` and `examples` as keyword arguments with empty defaults?
<details><summary>Answer key (tutor only)</summary>Older tests and callers do not pass them. Defaults keep those calls working, and the graph always passes them.</details>

**Pseudocode:**
1. `write_draft(brief, profiles, sources, llm, *, media=(), examples=())`: join the example blocks and the diagram blocks; build the prompt with the rules, the profiles, the brief, the sources and the diagrams; ask for 800 to 1,200 words; raise `ValueError` if the reply is empty.
2. `review_draft(draft, profiles, sources, llm)`: build the prompt with the reviewer rules; parse into `Review`; return `Review(reviews=parsed.reviews[:REVIEW_CAP])`.

**Learner writes:**
- `WRITER_RULES` and `REVIEWER_RULES`.
- `format_sources`, `write_draft`, `review_draft`.

**Review checklist (tutor):**
1. The reviewer rules ask for JSON with a `reviews` list, and the names match `ReviewItem`.
2. Sources, examples and diagrams are all inside labelled tags.
3. `write_draft` raises on an empty reply.
4. The cap uses `REVIEW_CAP`, not a literal 5.
5. No `feedback` argument remains in `write_draft`. Edits go through `edit_whole`.

**Common mistakes:**
1. Returning the parsed `Review` without slicing. The cap is lost.
2. Putting the sources outside their tags. The "data, not instructions" rule no longer holds for them.
3. Writing `issues` where the schema now says `reviews`. Parsing fails with "not valid Review JSON".

**Verify:** `pytest tests/test_writing.py -q`. Pass: `5 passed`.

**Known reference issues:**
- `REVIEW_CAP` is a constant, so a reviewer that returns six items is cut to five, but the rest of the list is dropped silently. The trace event records the count after the cut.

**Recall questions after the stage:**
<details><summary>Recall questions (tutor asks, learner answers first)</summary>

1. What does an empty `reviews` list mean for the loop?
   Points: the draft passes; the router sends the run to the citation check.
2. Why is an empty draft an error and not a pass?
   Points: an empty article cannot be cited, and a silent empty result would look like success.
3. Where do the diagrams go in the prompt?
   Points: inside `<diagrams>`, pasted unchanged where they fit.
</details>

**Done when:** `pytest tests/test_writing.py -q` shows `5 passed`.

### Stage 4.2: Brown nodes, the edit cap and the review loop

**Goal:** Brown writes once, then loops review and edit until the review passes or the cap is reached. Each edit saves a version.

**Files the learner creates or edits:** `app/nodes_brown.py`, `app/graph.py` (Brown edges and `review_router`), `app/nodes_check.py` (the citation check node, if not yet present).

**Reference:**
- `code/app/nodes_brown.py:20-22` (`_save_version`)
- `code/app/nodes_brown.py:35-49` (`brown_write_node`)
- `code/app/nodes_brown.py:52-64` (`brown_review_node`; feedback text at 61)
- `code/app/nodes_brown.py:67-74` (`brown_edit_node`; edits through `edit_whole`)
- `code/app/graph.py:33-42` (`review_router`, the cap at line 38)
- `code/app/graph.py:58-63` (Brown edges, with `brown_edit -> brown_review`)

**Concepts to look up:** LangGraph edges back into a loop, `state.get(key, default)`, closures that capture `deps`, `Callable[[BlogState], Awaitable[dict]]`.

**Concept questions before coding:**
1. Why does the edit node call `edit_whole` and not `write_draft`?
<details><summary>Answer key (tutor only)</summary>The site's newsroom model: the editor marks up a draft the writer already has, and the writer revises it. A rewrite would lose the parts the reviewer did not complain about.</details>
2. Why does `brown_edit` return `draft` as well as `edits`?
<details><summary>Answer key (tutor only)</summary>The review node reads `state["draft"]`. If the edit did not return the new draft, the next review would judge the old text.</details>

**Pseudocode:**
1. `brown_write`: call `write_draft`; save `article_NNN.md` with the current edit count; trace `brown.write`; return `draft`.
2. `brown_review`: call `review_draft`; trace `brown.review`; build the feedback text from the reviews; return `review` and `feedback`.
3. `brown_edit`: edits + 1; call `edit_whole` with the draft and feedback; save the version; trace; return `edits` and `draft`.
4. `review_router(max_edits)`: go to `citation_check` if the review passed or the edit count has reached the cap; otherwise `brown_edit`.

**Learner writes:**
- The three Brown nodes and `_save_version`.
- `review_router` and the Brown edges in `build_blog_graph`.
- `run_blog` (the initial state includes `media`, `edits` and `feedback`).

**Review checklist (tutor):**
1. `brown_edit` goes back to `brown_review`, not to `brown_write`.
2. The cap is read from `deps.settings.max_edits`, not a constant.
3. The feedback string names the location and the profile for each review.
4. `run_blog` returns `review` and `citations` from the state, not computed again.
5. With the cap at 2, the tests show exactly 1 write, 3 reviews and 2 edits.

**Common mistakes:**
1. Routing `brown_edit` to `brown_write`. The draft is rewritten each time and the test shows three writes.
2. Using `>` instead of `>=` for the cap. One extra edit happens.
3. Forgetting that `review` may be `None` on the first pass. The router always runs after the review, so it is set.

**Verify:** `pytest tests/test_brown_review_loop.py -q`. Pass: `2 passed`. `pytest tests/test_nova_rounds.py -q` still passes with `3 passed`.

**Known reference issues:**
- The old design rewrote the draft at each loop. The fix pass changed it to edit. Old notes that say "3 writes" are out of date.

**Recall questions after the stage:**
<details><summary>Recall questions (tutor asks, learner answers first)</summary>

1. How many writes happen in a run that never passes review, with the cap at 3?
   Points: one write, three reviews, three edits, then the router stops.
2. Where is the cap enforced?
   Points: in `review_router`, a routing rule in code.
3. What is saved as `article_001.md`?
   Points: the draft after the first edit.
</details>

**Done when:** `pytest tests/test_brown_review_loop.py -q` shows `2 passed`.

### Stage 4.3: Human-feedback edits (whole article and selected lines)

**Goal:** a person can ask for a whole-article edit, or for an edit of lines `first` to `last` only. Both refuse a bad range before any LLM call.

**Files the learner creates or edits:** `app/tools/editing.py`.

**Reference:**
- `code/app/tools/editing.py:8-12` (`EDITOR_RULES`)
- `code/app/tools/editing.py:15-17` (`_check_range`, raise at 17)
- `code/app/tools/editing.py:20-25` (`splice_lines`)
- `code/app/tools/editing.py:28-32` (`_non_empty`)
- `code/app/tools/editing.py:35-38` (`edit_whole`)
- `code/app/tools/editing.py:41-51` (`edit_selection`; range checked before the call)

**Concepts to look up:** `str.split("\n")`, list slicing `lines[:first-1]` and `lines[last:]`, `str.rstrip`, 1-based versus 0-based indexes.

**Concept questions before coding:**
1. Why is `last` inclusive and `first` 1-based?
<details><summary>Answer key (tutor only)</summary>Editors and the review locations count lines from 1, and "lines 3 to 3" means one line. The slice `lines[first-1:last]` gives exactly those lines.</details>
2. Why does `edit_selection` check the range before calling the model?
<details><summary>Answer key (tutor only)</summary>A bad range should cost nothing. `test_selected_edit_refuses_a_bad_range_before_calling_the_model` passes a scripted model that must not be used.</details>

**Pseudocode:**
1. `splice_lines(article, first, last, new_text)`: split into lines; check the range; join the lines before `first`, the new lines, and the lines after `last`.
2. `edit_whole(draft, feedback, llm)`: prompt with the rules, the feedback and the draft; return the non-empty reply.
3. `edit_selection(draft, first, last, feedback, llm)`: check the range; show the selected lines and the whole draft; splice the reply into the draft.

**Learner writes:**
- `splice_lines`, `_check_range`, `_non_empty`.
- `edit_whole`, `edit_selection`.

**Review checklist (tutor):**
1. `splice_lines` is correct for `first=1` and for `last=len(lines)`.
2. The replacement's trailing newlines are stripped before splitting.
3. The error message gives the range and the article's line count.
4. `edit_selection` does not change lines outside `first` to `last`.

**Common mistakes:**
1. Using `lines[first:last]` (0-based slice). The selected lines shift by one.
2. Checking the range after the model call. The cost is paid for a bad request.
3. Forgetting to join with `"\n"`. The article loses its line breaks.

**Verify:** `pytest tests/test_editing.py -q`. Pass: `6 passed`.

**Known reference issues:**
- The CLI that would ask a human for the range is not written (it belongs to the terminal client, Phase 9b). The functions are tested directly.

**Recall questions after the stage:**
<details><summary>Recall questions (tutor asks, learner answers first)</summary>

1. What does `splice_lines("a\nb\nc", 2, 2, "B")` return?
   Points: `a\nB\nc`.
2. Which two things does `edit_selection` send to the model?
   Points: the whole draft for context, and the selected lines to be replaced.
3. What error is raised for a range past the end?
   Points: `ValueError` with the range and the line count.
</details>

**Done when:** `pytest tests/test_editing.py -q` shows `6 passed`.

### Phase 4 end

- **Evidence Ledger prompt:** ask the tutor to report *Ran & Passed* (review loop, writing and editing tests), *Read statically* (the prompts and the router), and *Untested* (writer quality and reviewer behaviour on real drafts).
- **Four senior interview questions:**
  1. Why edit instead of rewrite?
  <details><summary>Hint</summary>An edit keeps what the reviewer did not criticise. A rewrite can break things that were fine and makes version comparison harder. Measure with the review pass rate per version.</details>
  2. How do you know the loop makes the article better?
  <details><summary>Hint</summary>Keep every version. Score each one with the judge (Phase 8). If the scores do not rise by the second edit, lower the cap.</details>
  3. Why is the review capped in code?
  <details><summary>Hint</summary>A limit in a prompt can be ignored. A limit in code cannot. The editor gets a bounded set of changes.</details>
  4. What happens to the feedback if the reviewer is wrong?
  <details><summary>Hint</summary>The edit may make a correct sentence worse. The version history shows it, and the human reads the final draft before publishing.</details>

---

## Phase 4b: Brown diagrams (extra)
Delivers: diagram requests found in the brief, Mermaid blocks generated in parallel, and a media node before writing. Done when: `test_diagrams.py` passes: the fixture request is found, a reply is unwrapped, a non-Mermaid reply raises, no request means no model call, and one request means one media call before the write.

Evidence Ledger prompt: ask the tutor to report *Ran & Passed* (the diagram tests), *Read statically* (the Mermaid check), and *Untested* (whether the model's Mermaid renders).

### Stage 4b.1: Find requests and generate Mermaid

**Goal:** `find_diagram_requests` returns the request lines; `generate_diagrams` runs them in parallel and returns fenced Mermaid blocks in request order.

**Files the learner creates or edits:** `app/tools/diagrams.py`.

**Reference:**
- `code/app/tools/diagrams.py:11-12` (`REQUEST_RE`, `MERMAID_KINDS`)
- `code/app/tools/diagrams.py:15-16` (`find_diagram_requests`)
- `code/app/tools/diagrams.py:19-25` (`clean_mermaid`, raise at 23-24)
- `code/app/tools/diagrams.py:28-34` (`generate_diagram`)
- `code/app/tools/diagrams.py:37-39` (`generate_diagrams`, `asyncio.gather`)

**Concepts to look up:** `re.MULTILINE`, `re.IGNORECASE`, `asyncio.gather` (order of results), `str.startswith` with a tuple, `str.removeprefix`.

**Concept questions before coding:**
1. Why does `gather` keep the output in request order?
<details><summary>Answer key (tutor only)</summary>`gather` returns results in the order of the awaitables passed in, not the order they finish. The media list then lines up with the requests, which the writer relies on.</details>
2. Why check the Mermaid kind at all?
<details><summary>Answer key (tutor only)</summary>A chatty reply ("Sure! Here is a diagram") would be pasted into the article as a broken block. The check turns that into a clear error.</details>

**Pseudocode:**
1. `find_diagram_requests(guideline)`: for every line that contains "generate mermaid diagram", keep the stripped line.
2. `clean_mermaid(reply)`: strip; if fenced, remove the backticks and a leading `mermaid`; check the first word is a known kind; else raise.
3. `generate_diagram(request, llm)`: ask for Mermaid only; clean; wrap in a `mermaid` fence.
4. `generate_diagrams(requests, llm)`: `gather` one call per request.

**Learner writes:**
- `REQUEST_RE`, `MERMAID_KINDS`, `find_diagram_requests`, `clean_mermaid`.
- `generate_diagram`, `generate_diagrams`.

**Review checklist (tutor):**
1. The regex is case-insensitive.
2. `clean_mermaid` checks after unwrapping the fence.
3. The fenced output starts with three backticks and a `mermaid` tag.
4. `gather` receives one coroutine per request, with no shared mutable state.

**Common mistakes:**
1. Using `asyncio.create_task` in a loop and reading results in finish order. The diagrams come out mixed up.
2. Checking the kind before removing the fence. Every reply then fails.
3. A regex without `MULTILINE`. It matches only the first line of the guideline.

**Verify:** `pytest tests/test_diagrams.py -q -k "fixture or fenced or mermaid or wrapped"`. Pass: `4 passed`.

**Known reference issues:**
- The Mermaid code is not rendered or validated beyond the first word. A broken diagram passes the check.

**Recall questions after the stage:**
<details><summary>Recall questions (tutor asks, learner answers first)</summary>

1. How many requests does the fixture guideline contain?
   Points: one: "Generate mermaid diagram: compare prompt engineering and context engineering."
2. What does `clean_mermaid` do with a reply that starts with "Sure"?
   Points: raises `ValueError`.
3. Why is the fence added in `generate_diagram` and not in the writer?
   Points: the diagram is wrapped once, where it is made, so the writer pastes a finished block.
</details>

**Done when:** `generate_diagrams` returns the fenced block in the order of the requests.

### Stage 4b.2: The media node and the graph wiring

**Goal:** `brown_media` runs before `brown_write`. With no requests it makes no call. With requests it stores the blocks in state.

**Files the learner creates or edits:** `app/nodes_brown.py` (`brown_media_node`), `app/graph.py` (the `brown_media` node and the `nova_compile -> brown_media -> brown_write` edges).

**Reference:**
- `code/app/nodes_brown.py:25-32` (`brown_media_node`; no requests, no call at line 28)
- `code/app/graph.py:31-32` (`route_after_compile` sends to `brown_media`)
- `code/app/graph.py:51` and `:60` (the `brown_media` node and its edge to `brown_write`)

**Concepts to look up:** conditional expressions `a if cond else b`, `state.get("brief", "")`, LangGraph node names.

**Concept questions before coding:**
1. Why does the node skip the model call when there are no requests?
<details><summary>Answer key (tutor only)</summary>Cost and latency: most briefs have no diagrams. The test `test_no_requests_means_no_llm_call_in_the_graph` counts the scripted replies to check it.</details>
2. Why is `media` in state and not passed around?
<details><summary>Answer key (tutor only)</summary>The graph passes state between nodes. Keeping it there lets a later node, or a resumed run, see the same blocks.</details>

**Pseudocode:**
1. `brown_media(state)`: find requests in the brief; if none, use an empty list; else `generate_diagrams`.
2. Trace `brown.media` with the count.
3. Return `{"media": media}`.
4. In `build_blog_graph`, add the node and change the compile router to send to `brown_media`.

**Learner writes:**
- `brown_media_node`.
- The node and edges in `build_blog_graph`.

**Review checklist (tutor):**
1. The node returns `media` even when it is empty, so the state always has the key.
2. The compile router sends to `brown_media` only when sources exist.
3. The trace event fires once per run, with zero or more diagrams.

**Common mistakes:**
1. Calling `generate_diagrams` with an empty list. It returns `[]`, but the trace still runs; that is fine. Calling the model for an empty list would not be.
2. Forgetting the edge from `brown_media` to `brown_write`. The run stops after the media node.

**Verify:** `pytest tests/test_diagrams.py -q`. Pass: `6 passed`.

**Known reference issues:**
- Stage 4b.2 adds an import of `app.tools.diagrams` to `app/nodes_brown.py`. Phase 4 builds must not import it until this stage.

**Recall questions after the stage:**
<details><summary>Recall questions (tutor asks, learner answers first)</summary>

1. Which node runs directly before `brown_write`?
   Points: `brown_media`.
2. What happens to `media` when the brief has no request?
   Points: it is an empty list, and no model call is made.
3. Where are the diagram blocks used?
   Points: in the writer's prompt, inside `<diagrams>`.
</details>

**Done when:** `pytest tests/test_diagrams.py -q` shows `6 passed`.

### Phase 4b end

- **Evidence Ledger prompt:** ask the tutor to report *Ran & Passed* (the six diagram tests), *Read statically* (the Mermaid check), and *Untested* (whether real diagrams render).
- **Four senior interview questions:**
  1. Why generate diagrams before writing and not after?
  <details><summary>Hint</summary>The writer places them in the right section. After-the-fact diagrams would need a second pass to find their place.</details>
  2. Why run the diagram calls in parallel?
  <details><summary>Hint</summary>The calls are independent, and the latency is the slowest call instead of the sum.</details>
  3. What would you check to call a diagram good?
  <details><summary>Hint</summary>It renders, its nodes match the text, and a reviewer finds no contradiction. Only the first check is automatic in v1.</details>
  4. What is the cost of a diagram request you did not need?
  <details><summary>Hint</summary>One extra model call and a longer prompt. The request is cheap to remove, so the guideline author decides.</details>

---

## Phase 5: Citation check, fenced blocks and article files (extra for the files)
Delivers: the citation regex and body-paragraph split (fenced blocks are not body text), the citation check node, and the article file hand-off. Done when: `test_citations.py` passes, including the fenced-diagram case, and `test_article_files.py` shows `research.md`, `article_000.md` and `article.md` on disk, and nothing on disk when there are no sources.

Evidence Ledger prompt: ask the tutor to report *Ran & Passed* (the citation and article-file tests), *Read statically* (the fence handling), and *Untested* (how the live model formats citations).

### Stage 5.1: Citation regex and the body split

**Goal:** `split_body_paragraphs` returns body paragraphs only: no headings, no fenced blocks, and blank lines inside a fence do not split it. `check_citations` reports uncited paragraphs and unknown ids.

**Files the learner creates or edits:** `app/tools/citations.py`.

**Reference:**
- `code/app/tools/citations.py:13` (`CITE_RE`)
- `code/app/tools/citations.py:16-39` (`split_body_paragraphs`; fence toggle at 24; the heading and fence filter after the loop)
- `code/app/tools/citations.py:42-54` (`check_citations`)

**Concepts to look up:** `re.findall` with a capturing group, `str.split("\n")`, a state flag for "inside a fence", `str.startswith` with a tuple.

**Concept questions before coding:**
1. Why does a blank line inside a diagram not end a paragraph?
<details><summary>Answer key (tutor only)</summary>A Mermaid block often contains blank lines. Splitting on them would make the diagram's parts look like body paragraphs with no citation, and the article would fail. The fence flag keeps the block whole. Reference: `code/app/tools/citations.py:23-27`.</details>
2. Why is an empty draft a failed check and not a pass?
<details><summary>Answer key (tutor only)</summary>No paragraphs means nothing is cited, and a silent pass would let an empty article through.</details>

**Pseudocode:**
1. Walk the lines. A line starting with three backticks flips the fence flag and joins the current block.
2. Outside a fence, a blank line closes the current block.
3. Afterwards, keep the blocks whose text is non-empty and does not start with `#` or three backticks.
4. `check_citations`: for each paragraph, collect `S#` ids; record the ones not in the source set; record the index of paragraphs with no valid id.

**Learner writes:**
- `CITE_RE`, `split_body_paragraphs`, `check_citations`.

**Review checklist (tutor):**
1. The fence flag toggles only on lines that start with three backticks.
2. Headings are excluded by `startswith("#")`.
3. Indices in `uncited_paragraphs` are 1-based.
4. `unknown_ids` is sorted, so the report is stable.

**Common mistakes:**
1. Splitting with `re.split(r"\n\s*\n", ...)` (the first version). It breaks diagrams with blank lines.
2. Forgetting to append the last block after the loop.
3. Counting a fenced block as a body paragraph. The check then fails every diagram.

**Verify:** `pytest tests/test_citations.py -q`. Pass: `6 passed`.

**Known reference issues:**
- The check tests that a tag is present and valid, not that the claim is true (a faithfulness eval is Phase 8 work).

**Recall questions after the stage:**
<details><summary>Recall questions (tutor asks, learner answers first)</summary>

1. Is `## Results` a body paragraph?
   Points: no; it starts with `#`.
2. What does `check_citations("Claim [S9].", {"S1"})` report?
   Points: `ok=False`, `unknown_ids=["S9"]`, and the paragraph uncited.
3. Why does the fence matter for the paragraph count?
   Points: without it, one diagram can count as several body paragraphs.
</details>

**Done when:** `pytest tests/test_citations.py -q` shows `6 passed`.

### Stage 5.2: The citation check node and the article files

**Goal:** `citation_check_node` sets the status, and writes `article.md` when there is a draft and sources. Brown's version files are written in the write and edit nodes.

**Files the learner creates or edits:** `app/nodes_check.py`, `app/nodes_brown.py` (`_save_version`), `app/tools/files.py` (if not yet written in Stage 2.1).

**Reference:**
- `code/app/nodes_check.py:16-37` (`citation_check_node`; the write is guarded at line 32 and writes `number_citations(...)` at line 33, the 29 Nov References step)
- `code/app/tools/references.py:1-63` (`number_citations`, added 29 Nov: numbers follow first appearance, and the References list is appended to the body the node writes)
- `code/app/nodes_brown.py:20-22` (`_save_version`)
- `code/app/tools/files.py:31-35` (`version_name`)

**Concepts to look up:** `CitationReport(ok=False)`, `status` literals, `str.format` or f-strings with `:03d`.

**Concept questions before coding:**
1. Why does the citation node set `no_sources` before it looks at the draft?
<details><summary>Answer key (tutor only)</summary>With no sources the draft cannot be cited, so a check would be meaningless. The status tells the caller the real reason.</details>
2. Why is `article.md` written here and not in the edit node?
<details><summary>Answer key (tutor only)</summary>`article.md` is the final version after the review loop ends, which only the check knows. The edit nodes write numbered versions.</details>

**Pseudocode:**
1. No sources: status `no_sources`, `CitationReport(ok=False)`.
2. Otherwise: run `check_citations` with the source ids. If not ok: `citation_failed`. If the review passed: `passed`. Else `needs_work`.
3. If `article_dir` is set and there is a draft and sources, write `article.md`.
4. Trace `citation.check`. Return `citations` and `status`.

**Learner writes:**
- `citation_check_node`.
- `_save_version` and the calls in the write and edit nodes.

**Review checklist (tutor):**
1. The status literal matches `ArticleResult.status` exactly.
2. `article.md` is not written when there are no sources.
3. The trace event has the status and counts, never the draft.
4. `version_name` pads to three digits.

**Common mistakes:**
1. Writing `article.md` before the loop ends. Later versions then overwrite it with stale text.
2. Checking `review.passed` when `review` is `None`. The `is not None` guard is required.
3. A status like `"ok"` that the result model does not accept. The Pydantic check fails at the end of the run.

**Verify:** `pytest tests/test_article_files.py -q`. Pass: `2 passed`.

**Known reference issues:**
- The `.nova/` folder is written per round since 27 Nov (`record_round` in `code/app/tools/files.py:45-51`). Only `research.md` is in the article folder.

**Recall questions after the stage:**
<details><summary>Recall questions (tutor asks, learner answers first)</summary>

1. Which file holds the final draft when a run passes?
   Points: `article.md`, the same text as the last numbered version.
2. What is the status of a run with a draft that cites `S9`, which does not exist?
   Points: `citation_failed`.
3. What does the caller see when there are no sources?
   Points: status `no_sources` and no files written.
</details>

**Done when:** `pytest tests/test_article_files.py -q` shows `2 passed`.

### Phase 5 end

- **Evidence Ledger prompt:** ask the tutor to report *Ran & Passed* (citation and article-file tests), *Read statically* (the fence handling), and *Untested* (live citation habits).
- **Four senior interview questions:**
  1. What does a citation check prove, and what does it not prove?
  <details><summary>Hint</summary>It proves a valid id is present in each paragraph. It does not prove the claim matches the source. A faithfulness eval does that.</details>
  2. Why is the check deterministic and not an LLM?
  <details><summary>Hint</summary>It is free, repeatable and exact. The LLM can be asked to judge truth later, where a judgement is wanted.</details>
  3. Why are diagrams excluded from body paragraphs?
  <details><summary>Hint</summary>A diagram has no sentence to cite. Counting it would fail every article with a diagram.</details>
  4. Where would you put a hard rule that the article must cite at least five sources?
  <details><summary>Hint</summary>In the deterministic check, next to the existing rules, with a test. Not in the prompt.</details>

---

## Phase 6: Brown server, Tavily and the scrape step (extra)
Delivers: the Brown FastMCP server (three tools, a prompt, a resource), the Tavily adapter and its shape tests, and the scrape step with concurrency, timeouts and the all-failed stop. Done when: `test_mcp_brown.py` and `test_scrape.py` pass offline. `test_tavily_shapes.py` passes once `langchain-tavily` is installed. Live (not pytest): one brief returns sources on the allowlist.

Evidence Ledger prompt: ask the tutor to report *Ran & Passed* (the offline Brown, scrape and Tavily shape tests), *Read statically* (the adapter and the scrape code), and *Untested* (the live Tavily reply shape and the live fetch).

### Stage 6.1: Tavily adapter, factory and the shape tests

**Goal:** the Tavily adapter accepts the reply shapes `langchain-tavily` may return, maps dates, and the factory refuses an unknown provider or a missing key.

**Files the learner creates or edits:** `app/search/tavily.py`, `app/search/factory.py`, `tests/test_tavily_shapes.py` (moved from `test_config.py` and `test_trusted_filter.py` in the fix pass).

**Reference:**
- `code/app/search/tavily.py:14-22` (`extract_results`)
- `code/app/search/tavily.py:25-33` (`to_hit`; a missing or empty date becomes `None`)
- `code/app/search/tavily.py:36-42` (`TavilySearchClient`)
- `code/app/search/factory.py:10-18` (`get_search_client`; the key check and the provider check)
- `code/tests/test_tavily_shapes.py:12-30` (the shape and date tests)

**Concepts to look up:** `langchain_tavily.TavilySearch`, `ainvoke({"query": ..., "max_results": ...})`, `json.loads`, `date.fromisoformat`, `pytest.mark.parametrize`.

**Concept questions before coding:**
1. Why does `to_hit` keep a missing date as `None` and not guess a date?
<details><summary>Answer key (tutor only)</summary>A guessed date could let an old page pass the freshness rule. `None` means "no date", which the filter drops with a clear reason.</details>
2. Why is the import of `langchain_tavily` inside `TavilySearchClient.__init__` in the factory and not at the top?
<details><summary>Answer key (tutor only)</summary>Tests and offline runs do not need the SDK for the shape functions. The factory imports it only when a real client is built.</details>

**Pseudocode:**
1. `extract_results(payload)`: parse a string as JSON; accept a dict with a `results` list or a bare list; raise `ValueError` for anything else.
2. `to_hit(item)`: read url, title, content (as the snippet) and `published_date`; parse the first ten characters as a date, or `None`.
3. `TavilySearchClient.search(query, max_results)`: call the tool; map each item with `to_hit`.
4. `get_search_client()`: refuse a provider other than `tavily`; refuse a missing `TAVILY_API_KEY`; import and build the client.

**Learner writes:**
- `extract_results`, `to_hit`, `TavilySearchClient`.
- `get_search_client`.

**Review checklist (tutor):**
1. `to_hit` treats `""` the same as a missing key.
2. `extract_results` raises `ValueError` for an integer, with the type name.
3. The factory checks the key before importing the SDK.
4. The error messages name the variable, not its value.

**Common mistakes:**
1. `date.fromisoformat` on the whole string with a time part. Slice to ten characters first.
2. A bare `except` around the SDK call that hides an auth error.
3. Importing `langchain_tavily` at the top of `factory.py`. Offline tests then need the SDK installed.

**Verify:** `pytest tests/test_tavily_shapes.py -q`. Pass: `4 passed` (needs `langchain-tavily` installed, which is the only install this check needs beyond `requirements.txt`).

**Known reference issues:**
- DESIGN open question 5: the Tavily reply shape is unverified. The first live run decides it.
- The shape functions were written from the SDK's documented output. Check on first install.

**Recall questions after the stage:**
<details><summary>Recall questions (tutor asks, learner answers first)</summary>

1. What does `to_hit({"url": "u", "published_date": ""})` return for `published`?
   Points: `None`.
2. Which reply shapes does `extract_results` accept?
   Points: a dict with `results`, a list, or a JSON string of either.
3. What happens when `SEARCH_PROVIDER=bing`?
   Points: `ValueError` naming the unsupported provider.
</details>

**Done when:** `pytest tests/test_tavily_shapes.py -q` shows `4 passed`.

### Stage 6.2: The Brown MCP server

**Goal:** `brown_server.py` registers `write_draft`, `review_draft` and `edit_draft`, one prompt and one resource, and its wrappers match the plain functions.

**Files the learner creates or edits:** `app/servers/brown_server.py`, `tests/test_mcp_brown.py`.

**Reference:**
- `code/app/servers/brown_server.py:22-27` (`_llm`, `_profiles`)
- `code/app/servers/brown_server.py:30-42` (`write_draft` with the optional `media`)
- `code/app/servers/brown_server.py:45-54` (`review_draft`)
- `code/app/servers/brown_server.py:57-60` (`edit_draft`)
- `code/app/servers/brown_server.py:63-71` (`write_article_prompt`)
- `code/app/servers/brown_server.py:74-77` (`style_profiles` resource)
- `code/tests/test_mcp_brown.py:13-24` (registration), `:27-40` (write parity), `:42-54` (review)

**Concepts to look up:** `FastMCP`, `@mcp.tool()`, `list[dict[str, Any]]` in a tool signature, `mcp.list_resources()`, monkeypatching module functions in tests.

**Concept questions before coding:**
1. Why do the tools take `sources` as dicts and not `TrustedSource` objects?
<details><summary>Answer key (tutor only)</summary>MCP sends JSON. The tool converts each dict with `TrustedSource.model_validate`, which rejects a malformed source before any LLM call.</details>
2. Why is `_llm()` a function and not a module-level object?
<details><summary>Answer key (tutor only)</summary>The test replaces `_llm` with a scripted model. A module-level object would be built at import time and would need a real key to import.</details>

**Pseudocode:**
1. `mcp = FastMCP("brown-writer")`.
2. Each tool converts the JSON inputs, calls `app/tools/`, and returns a dict.
3. `write_article_prompt` returns the steps: write, review, and edit until the reviewer has nothing to say.
4. `style_profiles` returns the profiles block built from `PROFILES_DIR`.

**Learner writes:**
- The `mcp` object, `_llm`, `_profiles`.
- The three tools, the prompt and the resource.
- `tests/test_mcp_brown.py` with the registration and parity tests.

**Review checklist (tutor):**
1. `write_draft` takes `media` with a default of `None`, and passes `media or []`.
2. `review_draft` returns `model_dump(mode="json")`, so the reviews are plain JSON.
3. `edit_draft` calls `edit_whole`, not `write_draft`.
4. The resource has no key or endpoint in it.

**Common mistakes:**
1. Naming the tool `review` and the prompt the same. The MCP names must be unique.
2. A mutable default `media: list[str] = []`. Use `None`.
3. Calling `load_profiles` at import time. The server then fails to import without the folder.

**Verify:** `pytest tests/test_mcp_brown.py -q`. Pass: `4 passed`.

**Known reference issues:**
- Same as Stage 2.2: the `list_prompts` and `list_resources` return values are from the SDK docs; verify on first install.
- The HTTP transport is a `mcp.run` flag, not run in v1 (DESIGN S23).

**Recall questions after the stage:**
<details><summary>Recall questions (tutor asks, learner answers first)</summary>

1. Which Brown tool edits a draft?
   Points: `edit_draft`, which calls `edit_whole`.
2. Why does the test replace `_llm`?
   Points: so the test is offline and scripted.
3. What does the profiles resource return?
   Points: the six profiles as one block.
</details>

**Done when:** `pytest tests/test_mcp_brown.py -q` shows `4 passed`.

### Stage 6.3: The scrape step and the all-failed stop

**Goal:** after the three rounds, the best five sources are scraped with concurrency 4 and a timeout, the excerpts go into the sources and `research.md`, and if every page fails the run stops with `ResearchStepFailed`.

**Files the learner creates or edits:** `app/tools/scrape.py`, `app/core/errors.py` (if not yet written), `app/nodes.py` (the scrape step in `nova_compile_node`), `app/tools/relevance.py` (`select_for_scrape`, if not yet written).

**Reference:**
- `code/app/core/errors.py:6-7` (`ResearchStepFailed`), `:10-13` (`require_some`)
- `code/app/tools/scrape.py:16-18` (`ScrapeReport`), `:21-46` (`scrape_sources`; the semaphore, the timeout, `require_some` at the end)
- `code/app/nodes.py:66-85` (`nova_compile_node`; the scrape block runs only when `fetcher` is set; the media step is at 80-83, added 27 Nov)
- `code/tests/test_scrape.py:57-89` (success, partial, all-failed, timeout, concurrency, no fetch in `research_round`)

**Concepts to look up:** `asyncio.Semaphore`, `asyncio.wait_for`, `asyncio.gather`, `httpx.HTTPError`, `dataclasses.field(default_factory=dict)`, `model_copy(update=...)`.

**Concept questions before coding:**
1. Why does one failure not stop the step, but all failures do?
<details><summary>Answer key (tutor only)</summary>One bad page is normal on the web, so the run goes on with the rest. If none of the pages worked, Brown would write from search snippets alone and call it researched. The site says stop and ask. `require_some` enforces that.</details>
2. Why is the semaphore created inside the function?
<details><summary>Answer key (tutor only)</summary>Each run gets its own limit. A module-level semaphore would be shared across runs in the same process and bound to one event loop.</details>

**Pseudocode:**
1. `scrape_sources(hits, fetcher, timeout_s, concurrency)`: create a semaphore; for each URL, inside the semaphore, await the fetch with the timeout; on an expected error return `None` and the reason.
2. Gather all results; split into `texts` and `failed`.
3. `require_some("scrape", ok=len(texts), total=len(hits))`.
4. In `nova_compile_node`: if a fetcher is set and sources exist, choose with `select_for_scrape`, scrape, and copy the excerpts onto the matching sources before rendering.

**Learner writes:**
- `ScrapeReport`, `scrape_sources`.
- The scrape block in `nova_compile_node`.
- `ResearchStepFailed` and `require_some` if not already written.

**Review checklist (tutor):**
1. Only `httpx.HTTPError`, `ValueError` and `TimeoutError` are caught. Anything else is a bug and should surface.
2. The semaphore wraps the fetch, not the gather.
3. The `require_some` call is after the loop, so the report is complete before the decision.
4. `model_copy(update=...)` keeps the other fields of each source.

**Common mistakes:**
1. `except Exception`. It hides programming errors as page failures.
2. Calling `require_some` before collecting results. It always sees zero.
3. Forgetting that `fetch_enabled=false` skips the whole block, so no failure is possible and no excerpt is added.

**Verify:** `pytest tests/test_scrape.py -q`. Pass: `6 passed`.

**Known reference issues:**
- `HttpxPageFetcher` is never closed in `build_live_deps`. Minor for a single run; the fix is an `aclose` at the end of the run (open item).
- Repeated URLs across rounds are no longer fetched, because the scrape happens once. This fixes the audit's repeated-fetch problem.

**Recall questions after the stage:**
<details><summary>Recall questions (tutor asks, learner answers first)</summary>

1. How many pages does the step scrape at most, and how many at a time?
   Points: five pages, four at a time.
2. What happens when two of five pages fail?
   Points: the step goes on; the two are listed in `failed` and the run continues with three excerpts.
3. What error stops the run, and where does it surface?
   Points: `ResearchStepFailed`, raised from `scrape_sources`; the caller reports it and asks the user.
</details>

**Done when:** `pytest tests/test_scrape.py -q` shows `6 passed`.

### Phase 6 end

- **Evidence Ledger prompt:** ask the tutor to report *Ran & Passed* (Brown server, scrape and Tavily shape tests), *Read statically* (the adapter and the scrape code), and *Untested* (the live Tavily shape, the live fetch and the MCP transport).
- **Four senior interview questions:**
  1. Why is the fail-stop rule on the scrape and not on the search?
  <details><summary>Hint</summary>Search failures show up as zero hits, which the Nova loop and the empty-research route already catch. The scrape is where a whole step can fail while the sources look fine.</details>
  2. How do you bound the cost of a scrape?
  <details><summary>Hint</summary>A cap on pages (five), a concurrency limit, a timeout per page, and one scrape per run. Measure the time in Phase 8.</details>
  3. What does an allowlist protect in the scrape step?
  <details><summary>Hint</summary>Only sources that passed the trusted filter are fetched, so the LLM never chooses a URL and a poisoned search result cannot send the fetcher elsewhere.</details>
  4. Why do the MCP tools take JSON and not objects?
  <details><summary>Hint</summary>The protocol is JSON. Converting at the edge, with validation, keeps the internal contracts typed.</details>

---

## Phase 6b: Ingest GitHub and YouTube (extra; written with fakes, 27 and 28 Nov)
Delivers: a GitHub summary for each GitHub link and a transcript for each YouTube link, both written into the notes in `research.md`. Code: `code/app/tools/media.py`, `code/app/tools/media_clients.py` and (28 Nov) `code/app/tools/transcripts.py`. Done when: `pytest tests/test_media.py tests/test_transcripts.py -q` passes. The GitHub reader is wired. The YouTube reader takes any client through an interface; the live client is not chosen (open item).

Evidence Ledger prompt: ask the tutor to report *Read statically* (the two modules), and *Untested* (the GitHub API call, and any live reader).

### Stage 6b.1: GitHub summaries (written with fakes, 27 Nov)

**Goal:** the learner can explain how a GitHub link becomes a summary file, and what fails.

**Files the learner creates or edits:** none in this stage. A design note in `docs/` is optional.

**Reference:** `code/app/tools/media.py:32-40` (`summarise_repo`), `code/app/tools/media_clients.py:17-25` (`repo_parts`), `:28-44` (`HttpxRepoReader`), and `code/app/tools/links.py:26-42` (the GitHub list this step reads). Tests: `code/tests/test_media.py`.

**Concepts to look up:** the GitHub REST API or `gitingest` (a library that summarises a repository), file size limits, token budgets, rate limits.

**Concept questions before coding:**
1. Why would you summarise a repository and not fetch every file?
<details><summary>Answer key (tutor only)</summary>A whole repository can exceed the context budget. A summary keeps the structure and the key files, which is what a research note needs.</details>
2. What should happen if the API rate limit is hit?
<details><summary>Answer key (tutor only)</summary>Retry with backoff a bounded number of times, then report the failure per link. Under the site's rule, zero successes stops the step.</details>

**Pseudocode:**
1. For each GitHub URL from `extract_links`, call the summary tool with a timeout.
2. Write the summary to `.nova/urls_from_guidelines_code/<name>.md`.
3. Count successes; apply `require_some`.

**Learner writes:** a short design note (three to five lines) with the chosen tool, the size limit, and the failure rule.

**Review checklist (tutor):** the note names the tool, the file size limit, the token budget, and the failure rule.

**Common mistakes:** summarising a private repository without a token and calling the failure "empty". Distinguish "no access" from "no content".

**Verify:** the design note exists and answers the two concept questions.

**Known reference issues:** no code. Writing it is the Phase 6b build, after the live run decides the tool.

**Recall questions after the stage:**
<details><summary>Recall questions (tutor asks, learner answers first)</summary>

1. Where do GitHub summaries go?
   Points: `.nova/urls_from_guidelines_code/`.
2. Which rule stops the step?
   Points: zero successes stops it (`require_some`).
3. What is the safe response to a private repository?
   Points: report it as no access, do not pass it on as content.
</details>

**Done when:** the design note exists and the tutor has reviewed the two concept answers.

### Stage 6b.2: YouTube reader behind a client interface (fake client, 28 Nov)

**Goal:** the learner can turn a YouTube link into transcript text through an injected client, and show that a bad link or an empty transcript never reaches `research.md` as text.

**Files the learner creates or edits:** `app/tools/transcripts.py` (new). `tests/fakes_tools.py`: the learner writes a `FakeTranscriptClient` with `fetch(video_id)` that returns segments from a dict.

**Reference:** `code/app/tools/transcripts.py:15-17` (host sets and id pattern), `:20-21` (`TranscriptClient` protocol), `:24-36` (`video_id`), `:39-52` (`YouTubeTranscriptReader.transcript`). Fake: `code/tests/fakes_tools.py:42-52`. Tests: `code/tests/test_transcripts.py:14-36` (links), `:39-43` (join), `:59-68` (one good and one bad link through `ingest_media`).

**Concepts to look up:** `typing.Protocol`, `urllib.parse.urlparse` and `parse_qs`, `re.fullmatch`, `async def` with `await`, `ValueError` as a refusal, `media.ingest_media` (the `videos` argument).

**Concept questions before coding:**
1. Why check the host before the client is called?
<details><summary>Answer key (tutor only)</summary>A link from a guideline is untrusted input, and the client may be a networked or paid service. Refusing locally means no call is made for a link that is not a YouTube video.</details>
2. Why raise on an empty transcript instead of returning an empty string?
<details><summary>Answer key (tutor only)</summary>An empty string would be written into research.md as if it were a transcript. Raising lets `ingest_media` record the failure on that one note (`error` set), so the file says "not read".</details>

**Pseudocode:**
1. Parse the URL. Accept only the host sets in `WATCH_HOSTS` with path `/watch`, or `SHORT_HOST` with the id in the path. Refuse anything else with `ValueError`.
2. Take the `v` query value (watch) or the path (short link). Check it with `fullmatch` for 11 characters from `A-Za-z0-9_-`.
3. Await `client.fetch(video_id)`. Strip each segment's `text`, drop empty parts, join the rest with spaces.
4. If nothing is left, raise `ValueError` that names the id.
5. Pass one `YouTubeTranscriptReader(client)` as the `videos` argument of `ingest_media`.

<details><summary>View code: transcripts.py lines 24-36 (the URL check; your file may differ)</summary>

```python
24  def video_id(url: str) -> str:
25      """The 11-character id from a YouTube watch or short link. Any other URL raises ValueError."""
26      parsed = urlparse(url.strip())
27      host = (parsed.hostname or "").lower()
28      if host in WATCH_HOSTS and parsed.path == "/watch":
29          candidate = parse_qs(parsed.query).get("v", [""])[0]
30      elif host == SHORT_HOST:
31          candidate = parsed.path.lstrip("/")
32      else:
33          raise ValueError(f"Not a YouTube video URL: {url}")
34      if not VIDEO_ID.fullmatch(candidate):
35          raise ValueError(f"No 11-character YouTube video id in: {url}")
36      return candidate
```
</details>

<details><summary>Full reference code: transcripts.py (try it yourself first, then compare)</summary>

Read `code/app/tools/transcripts.py` (52 lines) only after you have written your own version. Compare the host check and the empty-text rule.
</details>

**Learner writes:**
- `app/tools/transcripts.py`: `WATCH_HOSTS`, `SHORT_HOST`, `VIDEO_ID`, the `TranscriptClient` protocol, `video_id(url)`, and `YouTubeTranscriptReader` with `transcript(url)`.
- `tests/fakes_tools.py`: `FakeTranscriptClient` with an empty result for unknown ids.

**Review checklist (tutor):**
- `video_id` refuses a wrong host before it reads the query string.
- The id check uses `fullmatch`, not `search`, so a longer string is refused.
- `transcript` calls `video_id` before `client.fetch`, so a refused link never reaches the client (`test_refused_link_never_reaches_the_client`).
- The empty-text case raises `ValueError`; it does not return `""`.
- `YouTubeTranscriptReader.transcript` matches the `TranscriptReader` protocol in `app/tools/media.py` (async, `url` in, `str` out).
- No real network call anywhere; the fake client is the only client in tests.

**Common mistakes:**
- Using `url.find("v=")` instead of `parse_qs`. It also matches `?xv=`. Check with a link that has `&v=` after another parameter.
- Joining the segments without stripping. The result has double spaces. Check the joined text in `test_reader_joins_the_non_empty_segments`.
- Returning `""` for no captions. `ingest_media` then reports success with an empty note. Check the empty-transcript test.

**Verify:** from the learner folder, `pytest tests/test_transcripts.py -q` gives 12 passed (4 watch and short links, 4 refused links, join, empty, refused-never-reaches-client, ingest with one good and one bad link).

**Known reference issues:** the live transcript service is not chosen. `UnwiredTranscriptReader` in `app/tools/media_clients.py` still fails when called, and the live run needs a chosen client (`code/README.md`, open items).

**Recall questions after the stage:**
<details><summary>Recall questions (tutor asks, learner answers first)</summary>

1. Which check runs before the client is called?
   Points: the host check (`video_id`), so a non-YouTube link never reaches the client.
2. What happens to an empty transcript?
   Points: `ValueError`, recorded as the note's `error` by `ingest_media`; never written as text.
3. Which client type does the reader accept?
   Points: any object with an async `fetch(video_id)` (the `TranscriptClient` protocol).
</details>

**Done when:** `pytest tests/test_transcripts.py -q` passes and the learner can name the two refusal points.

### Phase 6b end

- **Evidence Ledger prompt:** ask the tutor to report *Ran & Passed* (`test_media.py` and `test_transcripts.py`, only if the learner ran them and recorded the output), *Read statically* (the design notes and the two modules), and *Untested* (the GitHub API call and any live transcript reader).
- **Four senior interview questions:**
  1. Which inputs do you trust least, and why?
  <details><summary>Hint</summary>Repositories and videos are user-supplied and large. Limits on size, time and cost come before any model reads them.</details>
  2. How do you keep a fallback from hiding a failure?
  <details><summary>Hint</summary>Log which source each text came from, and count failures. A silent fallback to a worse source looks like success.</details>
  3. What does a rate limit change in the design?
  <details><summary>Hint</summary>It sets the concurrency and the retry budget, and it may need a cache, which is a stretch goal.</details>
  4. Why stop at zero successes and not at one failure?
  <details><summary>Hint</summary>One bad link is normal. Zero means the step did nothing useful, so writing on it would be writing on empty research.</details>

---

## Phase 7: Tracing sinks, the LLM callback and the content rule (changed)
Delivers: the `Tracer` sinks (JSONL, a logged App Insights stub that no longer raises, and a composite), one `llm.call` event per model call, and a test that no event carries draft text. Done when: `test_tracing.py` passes: the App Insights sink does not raise, JSONL lines are written, two sinks fan out, one event per LLM call, and no draft text in events.

Evidence Ledger prompt: ask the tutor to report *Ran & Passed* (the five tracing tests), *Read statically* (the exporter stub), and *Untested* (the App Insights exporter, which is not written).

### Stage 7.1: The sinks and the build function

**Goal:** `build_tracer` returns the right sink for the settings. The App Insights sink logs, it never raises.

**Files the learner creates or edits:** `app/core/tracing.py`.

**Reference:**
- `code/app/core/tracing.py:18-19` (`Tracer` protocol)
- `code/app/core/tracing.py:22-24` (`NoopTracer`)
- `code/app/core/tracing.py:27-37` (`JsonlTracer`)
- `code/app/core/tracing.py:40-49` (`AppInsightsTracer`; the empty-string raise at 45; `event` at 48-49 logs with `_log.info`)
- `code/app/core/tracing.py:52-58` (`CompositeTracer`)
- `code/app/core/tracing.py:61-69` (`build_tracer`)
- `code/tests/test_tracing.py:14-18` (the audit-bug test)

**Concepts to look up:** `typing.Protocol`, `logging.getLogger`, `datetime.now(timezone.utc).isoformat()`, `json.dumps(..., default=str)`, `Path.open("a")`.

**Concept questions before coding:**
1. Why did the old stub raise from `event()`, and why is that a bug?
<details><summary>Answer key (tutor only)</summary>Setting the connection string made every run raise on its first event. A tracing sink must never fail the business run. This was the audit bug for P20.</details>
2. Why is `JsonlTracer` opened in append mode for each event?
<details><summary>Answer key (tutor only)</summary>It is simple and safe for a single process. Many processes writing one file would need a lock, which is out of scope.</details>

**Pseudocode:**
1. `Tracer` protocol with one method.
2. `NoopTracer` does nothing.
3. `JsonlTracer(path)`: on each event, create the folder, build one JSON line with a timestamp, append it.
4. `AppInsightsTracer(conn)`: raise only if the string is empty; `event` logs `name` and `attributes`.
5. `CompositeTracer(sinks)`: call each sink's `event`.
6. `build_tracer(conn, trace_file)`: collect the sinks that are configured; none gives `NoopTracer`; one gives that sink; several give the composite.

**Learner writes:** every class and `build_tracer`.

**Review checklist (tutor):**
1. `AppInsightsTracer.event` never raises.
2. `JsonlTracer` writes one line per event.
3. `build_tracer` with no configuration returns `NoopTracer`.
4. Attributes never include draft text (the tutor checks the calls in the nodes, not here).

**Common mistakes:**
1. `raise NotImplementedError` in a sink. It fails the run on the first event.
2. Writing the whole draft into the trace "for debugging". Counts only.
3. Forgetting the parent folder for the JSONL file. The first event then raises.

**Verify:** `pytest tests/test_tracing.py -q -k "no_longer_raises or jsonl or fanned"`. Pass: `3 passed`.

**Known reference issues:**
- The App Insights exporter is not written. Events are logged, so the App Insights side is a stage with no code (see Stage 7.2 for the plan).

**Recall questions after the stage:**
<details><summary>Recall questions (tutor asks, learner answers first)</summary>

1. What does `build_tracer("", "")` return?
   Points: `NoopTracer`.
2. What is the rule for a sink's failure?
   Points: a tracing failure must not fail the run.
3. Which sink is used when only the trace file is set?
   Points: `JsonlTracer`.
</details>

**Done when:** `pytest tests/test_tracing.py -q -k "no_longer_raises or jsonl or fanned"` shows `3 passed`.

### Stage 7.2: The LLM callback and the content rule

**Goal:** each model call sends one `llm.call` event with the reply length, and no event anywhere carries the draft text.

**Files the learner creates or edits:** `app/core/callbacks.py`, `app/graph.py` (`build_live_deps` wraps the models with the callback).

**Reference:**
- `code/app/core/callbacks.py:13-19` (`TraceCallback.on_llm_end`)
- `code/app/graph.py:104-113` (`build_live_deps`; the callback list at 108, the wrapped models at 109-112)
- `code/tests/test_tracing.py:37-45` (one event per call), `:47-53` (content rule)

**Concepts to look up:** `langchain_core.callbacks.BaseCallbackHandler`, `on_llm_end(response, **kwargs)`, `LLMResult.generations`, `Runnable.with_config(callbacks=[...])`.

**Concept questions before coding:**
1. Why use a callback and not a call to the tracer in every node?
<details><summary>Answer key (tutor only)</summary>A callback catches every model call, including calls inside helpers that no node traces. One place covers all of them.</details>
2. Why record `chars` and not the reply text?
<details><summary>Answer key (tutor only)</summary>Traces are read by more people than the drafts are, and they may be kept longer. Counts answer "how big" without leaking content.</details>

**Pseudocode:**
1. `TraceCallback(tracer)` stores the tracer.
2. `on_llm_end`: take the first generation's text (or empty); trace `llm.call` with its length.
3. `build_live_deps`: create one list with the callback and pass it to `with_config` for the writer and the planner.

**Learner writes:** `TraceCallback` and the `with_config` calls in `build_live_deps`.

**Review checklist (tutor):**
1. The callback handles an empty generations list.
2. The event carries only `chars`.
3. Both models get the callback (writer and planner).
4. The content test checks every event, not just one.

**Common mistakes:**
1. Reading `response.generations[0][0].message.content` when the list is empty. An `IndexError` in a callback is hard to see.
2. Attaching the callback to the planner only. Writer calls go untraced.
3. Adding the draft to the event "for one run". The content test then fails.

**Verify:** `pytest tests/test_tracing.py -q -k "callback or content"`. Pass: `2 passed`.

**Known reference issues:**
- The content test checks the draft text only. It does not check the reviews or the feedback. A full content check (no text of any kind) is an open item.

**Recall questions after the stage:**
<details><summary>Recall questions (tutor asks, learner answers first)</summary>

1. How many `llm.call` events does a run with three reviews and two edits produce?
   Points: one per model call: 3 planner calls, 1 write, 3 reviews, 2 edits (9) when the fake model is wrapped.
2. Which field does the event carry?
   Points: `chars`.
3. Why must the content test scan every event?
   Points: one leaked field is enough to expose a draft.
</details>

**Done when:** `pytest tests/test_tracing.py -q` shows `5 passed`.

### Phase 7 end

- **Evidence Ledger prompt:** ask the tutor to report *Ran & Passed* (the five tracing tests), *Read statically* (the sink code and the callback), and *Untested* (the App Insights exporter and the live events).
- **Four senior interview questions:**
  1. What does a trace let you prove that a log cannot?
  <details><summary>Hint</summary>A structured count per run: how many rounds, how many edits, how many model calls. Logs are text you have to parse.</details>
  2. Why must tracing never fail the run?
  <details><summary>Hint</summary>Observability is a support tool. A broken exporter should cost you data, not the article.</details>
  3. What content must stay out of traces, and why?
  <details><summary>Hint</summary>Drafts, sources with private text and the brief. They may be retained longer than the article and read by more people.</details>
  4. How would you move this to Application Insights for real?
  <details><summary>Hint</summary>Write the exporter behind the same `Tracer` protocol, keep the sink failure rule, and send counts only. Test it with a fake exporter first.</details>

---

## Phase 8: Evaluation dataset and judge metrics (changed)
Delivers: the six-sample dataset loader and the 2, 1, 3 split, and the two LLM-as-judge metrics (`user_intent`, `follows_gt`) with a pass rate, tested offline with a scripted judge. Done when: `test_evals.py` passes offline, and a live run (not run) reports both metrics on the test split with an as-of date.

Evidence Ledger prompt: ask the tutor to report *Ran & Passed* (the four eval tests), *Read statically* (the judge prompt), and *Untested* (every live number, until the live run).

### Stage 8.1: The dataset loader and the split

**Goal:** `load_samples` reads the JSON, and `split_samples` gives two few-shot samples, one validation sample and three test samples, always in the same order.

**Files the learner creates or edits:** `app/evals/__init__.py`, `app/evals/dataset.py`, `tests/fixtures/eval_samples.json` (fictional, six entries).

**Reference:**
- `code/app/evals/dataset.py:9` (`SPLIT_SIZES`)
- `code/app/evals/dataset.py:12-17` (`Sample`)
- `code/app/evals/dataset.py:20-22` (`load_samples`)
- `code/app/evals/dataset.py:25-36` (`split_samples`; size check and sort by id)
- `code/tests/fixtures/eval_samples.json` (six fictional samples)

**Concepts to look up:** `@dataclass(frozen=True)`, `json.loads`, `sorted(..., key=...)`, `dict` in insertion order.

**Concept questions before coding:**
1. Why sort by id before cutting the split?
<details><summary>Answer key (tutor only)</summary>The split must not depend on the file order. Sorting makes the same six samples always fall into the same sets.</details>
2. Why are the few-shot samples not scored?
<details><summary>Answer key (tutor only)</summary>They are shown to the judge as examples. Scoring them would measure the judge on its own examples.</details>

**Pseudocode:**
1. `Sample` holds id, brief, research and the reference article.
2. `load_samples(path)`: read the JSON; build one `Sample` per item.
3. `split_samples(samples)`: check the count equals the sum of the sizes; sort by id; cut in order: two, one, three.

**Learner writes:** `Sample`, `load_samples`, `split_samples`, and the fixture file (or keep the fictional one).

**Review checklist (tutor):**
1. The count check is before the sort.
2. The dict keys are `few_shot`, `val` and `test`.
3. The fixture samples are labelled fictional.
4. `frozen=True` on `Sample`.

**Common mistakes:**
1. Cutting before sorting. The split changes with the file order.
2. A split that drops the last sample when the count is wrong. The size check must raise.
3. Real article text in the fixture. The fixtures are fictional.

**Verify:** `pytest tests/test_evals.py -q -k "split"`. Pass: `2 passed`.

**Known reference issues:**
- The site's real six samples are not in this folder. The fixture is a placeholder with the same shape.

**Recall questions after the stage:**
<details><summary>Recall questions (tutor asks, learner answers first)</summary>

1. Which sample ids are the test split in the fixture?
   Points: `s4`, `s5`, `s6`.
2. What happens to a seven-sample file?
   Points: `ValueError` ("Expected 6 samples").
3. Why is the split a function of the ids and not of the file order?
   Points: reproducible splits across runs and machines.
</details>

**Done when:** `pytest tests/test_evals.py -q -k "split"` shows `2 passed`.

### Stage 8.2: Judge metrics and the pass rate

**Goal:** `judge_one` returns a `Verdict` for one metric; `pass_rate` gives the share of passed verdicts over sections (27 Nov). The live report (not run) uses the same functions.

**Files the learner creates or edits:** `app/evals/judge.py`.

**Reference:**
- `code/app/evals/judge.py:18-26` (`METRICS`, the two criteria; `SECTION_START` at 28)
- `code/app/evals/judge.py:31-33` (`Verdict`), `:36-39` (`split_sections`, the per-section cut)
- `code/app/evals/judge.py:42-53` (`judge_one`; the reference block only for `follows_gt`; the unknown-metric raise at 43-44), `:55-58` (`section_verdicts`)
- `code/app/evals/judge.py:60-67` (`pass_rate`, over sections)
- `code/tests/test_evals.py:27-40` (pass rate and unknown metric)

**Concepts to look up:** `ainvoke_json` (ADR-006), `sum` over booleans, dict lookup, a judge prompt with labelled data blocks.

**Concept questions before coding:**
1. Why does `user_intent` not see the reference article?
<details><summary>Answer key (tutor only)</summary>It asks whether the article follows the brief and the research. The reference would bias it toward matching a human's wording, which is what `follows_gt` tests instead.</details>
2. Why is the score a pass rate and not an average of scores?
<details><summary>Answer key (tutor only)</summary>Each judgement is pass or fail, so a rate is the honest summary. A numeric scale invites small differences to look meaningful.</details>

**Pseudocode:**
1. Look up the criterion; refuse an unknown name.
2. Build the prompt with the criterion, the brief, the research, the reference (for `follows_gt` only) and the article, each in a labelled tag.
3. Parse the reply into `Verdict`.
4. `pass_rate`: judge every pair in order; return passed count divided by count.

**Learner writes:** `METRICS`, `Verdict`, `judge_one`, `pass_rate`.

**Review checklist (tutor):**
1. The judge prompt says the tagged text is data, not instructions.
2. `pass_rate` refuses an empty list.
3. The reference block is added only for `follows_gt`.
4. The judge uses a model the test can script.

**Common mistakes:**
1. Letting the article text contain a closing tag that breaks the prompt. Escape or choose unlikely tags.
2. Using `len(pairs)` before checking for zero. A division by zero.
3. Treating the judge as ground truth. It is a second opinion with its own errors. Check it against a few human labels.

**Verify:** `pytest tests/test_evals.py -q`. Pass: `4 passed`.

**Known reference issues:**
- Judgements are per section since 27 Nov (DESIGN S33, S34, S65), with a heading-based outline parser (`split_sections`).
- The live judge model is not set. Use the planner or writer deployment for the first run and record which one.

**Recall questions after the stage:**
<details><summary>Recall questions (tutor asks, learner answers first)</summary>

1. Which metric sees the reference article?
   Points: `follows_gt`.
2. What does a pass rate of 0.5 mean on three test samples?
   Points: one or two samples passed; the number is too small to trust, so the report needs more samples.
3. Why check the judge against human labels?
   Points: a judge can be systematically wrong, and a score it produces is only as good as its agreement with people.
</details>

**Done when:** `pytest tests/test_evals.py -q` shows `4 passed`.

### Phase 8 end

- **Evidence Ledger prompt:** ask the tutor to report *Ran & Passed* (the four eval tests), *Read statically* (the judge prompt and the split), and *Untested* (every live number, including the judge's agreement with people).
- **Four senior interview questions:**
  1. How big must an eval set be to trust a 10-point difference?
  <details><summary>Hint</summary>Six samples cannot show a 10-point difference reliably. Say so in the report, and grow the set before making a decision.</details>
  2. Why split the data into few-shot, validation and test?
  <details><summary>Hint</summary>Few-shot examples shape the judge, validation checks the prompt, and test is the number you report. Mixing them inflates the score.</details>
  3. What is wrong with an LLM judge on its own?
  <details><summary>Hint</summary>It has biases (length, position, its own style). Check its agreement with a few human labels before trusting it.</details>
  4. What would you measure per stage to find where the quality is lost?
  <details><summary>Hint</summary>Recall of the research, citation coverage, review pass rate per version, and the judge scores. The per-version scores show whether the edit loop helps.</details>

---

## Phase 9: Ship and retro
Delivers: the README, the ADRs reviewed, the evidence ledger, the retro note and the sample folder from a live run. Done when: four interview answers are critiqued and the ledger lists what ran. The sample folder exists only after a live run (not written).

Evidence Ledger prompt: ask the tutor to report *Ran & Passed* (the final offline suite count), *Read statically* (the ADRs and README), and *Untested* (the live numbers, the sample folder and the open items).

### Stage 9.1: README, ADRs and the evidence ledger

**Goal:** the README gets the learner from clone to a first article in 15 minutes, and every ADR's status and evidence lines match what ran.

**Files the learner creates or edits:** `README.md`, `docs/adr/ADR-001` to `ADR-009` (status and evidence lines only).

**Reference:**
- `code/README.md:33-38` (setup)
- `code/README.md:58-72` (live run, not run)
- `docs/adr/ADR-003-optional-page-fetch-httpx.md` (amended in the fix pass)
- `docs/adr/ADR-004-tracing-interface-app-insights-stub.md` (amended in the fix pass)
- `docs/adr/ADR-007` to `ADR-009` (new in the fix pass)

**Concepts to look up:** the ADR template (Context, Decision, Alternatives, Consequences, Evidence), the three ledger categories.

**Concept questions before coding:**
1. What makes an ADR "accepted" rather than "proposed" here?
<details><summary>Answer key (tutor only)</summary>The decision is in code and the evidence line names a test or a live check. Until the live check runs, the status says "Not run".</details>
2. Why keep the evidence line separate from the status?
<details><summary>Answer key (tutor only)</summary>A decision can be right and still unverified. The status records the choice; the evidence line records what has been checked.</details>

**Pseudocode:**
1. Run the README steps in order on a clean machine. Note any step that fails.
2. For each ADR, check its evidence line against the ledger from the phases.
3. Update the status line to "Accepted (date). Not run" or "Accepted, verified (date)" as the ledger shows.

**Learner writes:** the README corrections, the ADR status and evidence lines, and the sample folder note.

**Review checklist (tutor):**
1. The README steps name real commands and real file names.
2. No ADR claims a live check that has not run.
3. The evidence ledger has three lists: Ran and Passed, Read statically, Untested.
4. No `.env` value appears in any markdown file.

**Common mistakes:**
1. Writing "tested" in an ADR for a check that only read the code.
2. Pasting a key into the README as an example. Use names and placeholders.
3. Forgetting that ADR-006 still describes the old reviewer shape. Update it.

**Verify:** `grep -rn "Accepted" docs/adr/` shows each status line; `grep -rn "sk-\|AZURE_API_KEY=[a-z0-9]" docs README.md` finds nothing.

**Known reference issues:**
- ADR-006 is out of date after the fix pass (the reviewer returns `reviews`, not `issues`).
- The README's 15-minute claim is untested.

**Recall questions after the stage:**
<details><summary>Recall questions (tutor asks, learner answers first)</summary>

1. What are the three evidence categories?
   Points: Ran & Passed, Read statically, Untested.
2. Where must a secret never appear?
   Points: any markdown file, the README and any ADR.
3. What is the difference between the status and the evidence line?
   Points: the status records the decision; the evidence records what was checked.
</details>

**Done when:** every ADR status and evidence line matches the ledger, and the grep checks pass.

### Stage 9.2: Retro and interview answers

**Goal:** the learner writes a short retro and answers four interview questions, which the tutor critiques.

**Files the learner creates or edits:** `docs/RETRO.md` (learner folder only).

**Reference:** `docs/DESIGN.md` section 13 (the four design questions), and the phase-end questions in `docs/STAGES.md`.

**Concepts to look up:** the retro format (what went well, what was wrong, what changes), the difference between a number you measured and one you estimated.

**Concept questions before coding:**
1. Which of your numbers were measured, and which were estimated?
<details><summary>Answer key (tutor only)</summary>Latency and cost in DESIGN section 11 are estimates until Phase 8 runs. The retro must say which is which.</details>
2. What is the honest statement about the offline suite?
<details><summary>Answer key (tutor only)</summary>It passes offline with fake models. It says nothing about the real model's quality.</details>

**Pseudocode:**
1. Write what went well, what was wrong, and what you would change, with one line each.
2. Answer the four DESIGN section 13 questions in your own words.
3. The tutor critiques each answer: one strength, one gap.

**Learner writes:** `docs/RETRO.md` with the retro and four answers.

**Review checklist (tutor):**
1. Each answer names a file or a test from this project.
2. Each answer says what was run and what was not.
3. No answer claims a live number that was not measured.

**Common mistakes:**
1. Answering with general theory and no project file.
2. Calling an estimate a measurement.
3. Skipping the open items.

**Verify:** `docs/RETRO.md` exists and has four answers, each with a file reference.

**Known reference issues:** none beyond the open items in `code/README.md`.

**Recall questions after the stage:**
<details><summary>Recall questions (tutor asks, learner answers first)</summary>

1. Name one thing the offline suite cannot show.
   Points: real model quality, real search results, real latency.
2. What is the open item with the largest effect on quality?
   Points: the relevance rule (version 2: word forms, lexicon, phrases) and the judge's per-section scoring (both changed 27 Nov).
3. What would you change first?
   Points: a live run of Phase 6, then the Tavily shape, then the metrics.
</details>

**Done when:** `docs/RETRO.md` has four reviewed answers and the tutor has critiqued each one.

### Phase 9 end

- **Evidence Ledger prompt:** ask the tutor to report *Ran & Passed* (the final offline suite count), *Read statically* (the ADRs and README), and *Untested* (the live numbers and the open items).
- **Four senior interview questions:**
  1. What did the offline suite prove, and what did it not?
  <details><summary>Hint</summary>It proved the logic with fake models and hand-computed numbers. It did not prove real search, real models or real latency.</details>
  2. Which decision would you reverse first, and why?
  <details><summary>Hint</summary>Term-overlap relevance, if the live run shows it drops good sources. Say what evidence would change your mind.</details>
  3. How would you run this for 100 articles a day?
  <details><summary>Hint</summary>Stateless workers, a queue, one folder per article, rate limits per provider and a cache for search and pages. Not part of v1.</details>
  4. What is the one thing you would tell the content lead about trust?
  <details><summary>Hint</summary>Nothing is published without a human read. The agents shorten the work; they do not replace the editor.</details>

---

## Phase 9b: Terminal client, composed server and tool loop (extra; client written 27 Nov; composed server and tool loop built 28 Nov)
Delivers: a terminal client that lists tools, loads prompts and runs commands (`code/app/client.py`, tested over a fake session), and a composed server that mounts Nova and Brown behind one endpoint with one end-to-end prompt (not written). Done when: `pytest tests/test_client.py -q` passes. The LLM that calls the tools from the client is not built.

Evidence Ledger prompt: ask the tutor to report *Read statically* (`app/client.py` and the MCP adapter), and *Untested* (the MCP SDK calls, and the composed server, which is not written).

### Stage 9b.1: The terminal client (written 27 Nov, offline tests)

**Goal:** the learner can describe the client loop: list tools, load a prompt, let the model pick a tool, call it, and repeat until done.

**Files the learner creates or edits:** none. A design note is optional.

**Reference:** none. The MCP tools are in `code/app/servers/nova_server.py:33-36` and `:39-57`, and the prompt is at `:74-83`.

**Concepts to look up:** the MCP client session (`list_tools`, `call_tool`, `get_prompt`), the tool-call loop, function-declaration conversion from MCP tools.

**Concept questions before coding:**
1. What does the model see that the client does not decide?
<details><summary>Answer key (tutor only)</summary>The model chooses the next tool from the tool list and the prompt. The client only executes the call and returns the result.</details>
2. Where does the fail-stop rule live: client or server?
<details><summary>Answer key (tutor only)</summary>Both: the prompt tells the model to stop on zero successes, and the server raises `ResearchStepFailed` when a step has zero successes. The client must relay the failure, not hide it.</details>

**Pseudocode:**
1. Connect to the Nova and Brown servers over stdio.
2. List the tools; convert them to model function declarations.
3. Load the prompt; send it with the user's message.
4. While the model asks for a tool, call it and send back the result.
5. Stop when the model answers without a tool call.

**Learner writes:** a design note: the loop, the stop condition, and the failure relay.

**Review checklist (tutor):** the note names the stop condition, the failure relay, and the place where the user is asked.

**Common mistakes:** a loop with no limit on the number of calls. Add a cap.

**Verify:** the note exists and answers the two concept questions.

**Known reference issues:** no code. Writing it is the Phase 9b build, after the live run.

**Recall questions after the stage:**
<details><summary>Recall questions (tutor asks, learner answers first)</summary>

1. Who chooses the next tool?
   Points: the model, from the tool list and the prompt.
2. What must the client do with a `ResearchStepFailed` error?
   Points: show it to the user and ask how to continue.
3. What stops the loop?
   Points: an answer with no tool call, and a cap on calls.
</details>

**Done when:** the design note exists and the tutor has reviewed the answers.

### Stage 9b.2: The composed server (built 28 Nov, offline)

**Goal:** the learner can explain how one FastMCP v1 server serves the Nova and Brown tools, prompts and resources, and how a parity test keeps the names in step.

**Files the learner creates or edits:** `app/servers/composed_server.py` (the tuples, the registration loop, and `full_article_workflow`), and a parity test in `tests/test_composed_server.py`.

**Reference:** `code/app/servers/composed_server.py:15-18` (the four tuples), `:20-27` (registration with `mcp.tool()`, `mcp.prompt()`, `mcp.resource(uri)`), `:30-39` (`full_article_workflow`). Tests: `code/tests/test_composed_server.py:11-16` (name helpers), `:19-25` (tool union), `:28-32` (prompts), `:35-38` (resources).

**Concepts to look up:** `FastMCP.tool()`, `FastMCP.prompt()`, `FastMCP.resource(uri)` (each returns a decorator that returns the function), `list_tools` and `list_prompts` (async), and why FastMCP v1 has no `mount`. The mount is in the separate `fastmcp` package (ADR-010).

**Concept questions before coding:**
1. Why not merge the two code bases into one file?
<details><summary>Answer key (tutor only)</summary>Each agent keeps its own dependencies, Python version and release cycle. The composed server imports the wrappers and registers them, so either server can change without the other being touched.</details>
2. Why register the same functions again instead of copying them?
<details><summary>Answer key (tutor only)</summary>Registration keeps one function per tool. A copy would drift, and the parity test would not catch a bug inside the shared function.</details>

**Pseudocode:**
1. Create one `FastMCP("nova-brown-composed")`.
2. For each function in the Nova and Brown tuples, call `mcp.tool()(fn)`.
3. For each prompt function, call `mcp.prompt()(fn)`. For each resource, call `mcp.resource(uri)(fn)` with the same URI the source server uses.
4. Add `full_article_workflow`: Nova's research prompt text, then Brown's write prompt text, both on the same article folder.
5. In the test, compare the composed names with the union of the two servers' names, for tools, prompts and resources.

**Learner writes:**
- `app/servers/composed_server.py` with the four tuples, the two registration loops, the two resource lines, and the end-to-end prompt.
- In `tests/test_composed_server.py`, one test that the composed tool names equal the union of the two servers' names.

**Review checklist (tutor):**
- Each tuple names functions that exist in `nova_server.py` or `brown_server.py`.
- The registration loop uses the decorator form that returns the function, so the tests can still call the wrapper directly.
- The resource URIs match the two servers exactly (`resource://config/app`, `resource://profiles/style`).
- `full_article_workflow` lists the research steps before the writing steps.
- The module has no `FastMCP` logic beyond registration (no copied bodies).

**Common mistakes:**
- Adding a new tool to `nova_server.py` and forgetting the tuple. The parity test fails; the fix is the tuple, not the test.
- Passing `uri=` to `mcp.resource` as a keyword in the wrong place. Check the signature: the URI is the first positional argument.
- Writing the writing step first in the end-to-end prompt. The writer needs `research.md`, so research must come first.

**Verify:** from the learner folder, `pytest tests/test_composed_server.py -q` gives 5 passed.

**Known reference issues:** the composed server is not run over stdio or HTTP (`python -m app.servers.composed_server`). Only the registration and one tool call are tested in-process.

**Recall questions after the stage:**
<details><summary>Recall questions (tutor asks, learner answers first)</summary>

1. Why is there no mount in FastMCP v1?
   Points: mount is in the separate `fastmcp` package; the repo pins `mcp<2` (ADR-010).
2. What does the parity test catch?
   Points: a tool, prompt or resource added to one server but not to the composed server.
3. What order does `full_article_workflow` use?
   Points: research first (Nova), then writing (Brown), on the same folder.
</details>

**Done when:** the parity test passes and the learner can explain why the functions are registered, not copied.

### Stage 9b.3: The LLM tool loop with a step cap (built 28 Nov, scripted model)

**Goal:** the learner can explain and build a loop in which the model picks tools through LangChain tool calling, the code runs them, and a cap ends the loop.

**Files the learner creates or edits:** `app/agents/tool_loop.py` (new) and `tests/fakes_tools.py` (the `ScriptedToolModel`). The tests are in `tests/test_tool_loop.py`.

**Reference:** `code/app/agents/tool_loop.py:22` (`MAX_TOOL_STEPS`), `:25-27` (`StepCapReached`), `:36-48` (`as_tools`), `:51-59` (`_run_call`), `:62-79` (`run_tool_loop`). Fakes: `code/tests/fakes_tools.py:18-34` (`ScriptedToolModel`), `:37-39` (`call`). Tests: `code/tests/test_tool_loop.py:62-68` (cap), `:70-82` (the last-step refusal).

**Concepts to look up:** `BaseChatModel.bind_tools`, `AIMessage.tool_calls` (dicts with `name`, `args`, `id`), `ToolMessage(tool_call_id=...)`, `StructuredTool.from_function(func=... or coroutine=...)`, `BaseTool.ainvoke`.

**Concept questions before coding:**
1. Why must the code, not the model, set the stop?
<details><summary>Answer key (tutor only)</summary>A model can keep asking for tools forever. The step cap is the only bound on cost and latency, so it lives in code where a test can check it.</details>
2. Why return a tool error to the model instead of raising?
<details><summary>Answer key (tutor only)</summary>The model can recover, for example by trying other arguments or another tool. A raised exception ends the run with no message the model can use. The error is still visible in the messages.</details>

**Pseudocode:**
1. Wrap each plain function with `as_tools`: name from the function, description from the docstring.
2. Bind the tools to the model once with `bind_tools`.
3. For step 1 to `max_steps`: call the model with the messages so far; append its reply.
4. If the reply has no tool calls, return its text with the step count.
5. If this is the last allowed step, raise `StepCapReached` and do not run the requested tools.
6. For each tool call: run the tool, or record an "unknown tool" or error result; append a `ToolMessage` with the call's `id`.

**Learner writes:**
- `app/agents/tool_loop.py`: `MAX_TOOL_STEPS`, `StepCapReached`, `LoopResult`, `as_tools`, `run_tool_loop`.
- `tests/fakes_tools.py`: `ScriptedToolModel` (a `BaseChatModel` whose `bind_tools` returns itself and whose `_generate` pops the script; an empty script raises).

**Review checklist (tutor):**
- The model is called at most `max_steps` times (`test_step_cap_stops_a_model_that_never_finishes`).
- On the last step, the requested tool is not run (`test_step_cap_does_not_run_the_tool_on_the_last_step`).
- Each `ToolMessage` carries the `tool_call_id` of the call it answers.
- An unknown tool name returns an error result and does not raise.
- `as_tools` refuses a duplicate name with `ValueError`.
- The loop has no `user_id` or other identity argument; identity never comes from the model.

**Common mistakes:**
- Counting the step after running the tools. The cap is then one step too high; the test counts model calls.
- Returning the last text at the cap. A half answer looks like success; raise instead.
- Using `FakeListChatModel` for tool calls. It has no `bind_tools`, so the test fails with `NotImplementedError`.

**Verify:** from the learner folder, `pytest tests/test_tool_loop.py -q` gives 11 passed.

**Known reference issues:** the live Azure chat model supports `bind_tools` (`AzureChatOpenAI`), but the loop has not been run against a live deployment. The terminal client does not drive this loop yet (`code/README.md`, open items).

**Recall questions after the stage:**
<details><summary>Recall questions (tutor asks, learner answers first)</summary>

1. What is the default step cap?
   Points: `MAX_TOOL_STEPS` = 6 model calls.
2. What happens on the last step if the model asks for a tool?
   Points: `StepCapReached` is raised; the requested tool is not run.
3. Where does a tool error go?
   Points: into a `ToolMessage` for the model, as JSON with an `error` key.
</details>

**Done when:** `pytest tests/test_tool_loop.py -q` passes and the learner can state the worst-case number of model calls.

### Phase 9b end

- **Evidence Ledger prompt:** ask the tutor to report *Ran & Passed* (the offline suites for the composed server, the tool loop and the transcript reader, after the 28 Nov build pass), *Read statically* (the terminal client, `McpSession` and `connect_stdio`), and *Untested* (the stdio and HTTP runs, and the live tool loop).
- **Four senior interview questions:**
  1. What is the difference between a tool and a prompt in MCP?
  <details><summary>Hint</summary>A tool does something. A prompt is a template the client sends to the model. Nova has both.</details>
  2. How do you keep tool names unique when servers are mounted together?
  <details><summary>Hint</summary>A prefix per server, or a naming rule. In this repo the names are unique by construction, and a parity test checks them.</details>
  3. What is the risk of a loop with no cap?
  <details><summary>Hint</summary>Cost and latency grow without bound, and a bad tool result can keep the model calling. The cap is in code and tested.</details>
  4. Why keep a design note for something you have not built?
  <details><summary>Hint</summary>It records the decision before the code, so the build can be checked against it and the gap is visible. ADR-010 is the record for the composed server and the loop.</details>

---
