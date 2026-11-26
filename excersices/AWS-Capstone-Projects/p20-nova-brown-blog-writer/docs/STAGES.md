# P20 Nova + Brown blog writer: tutoring stages

How to use: one stage per tutoring turn group. Do the stages in order. Never skip "Learner writes" or "Review checklist".
Learner folder: `excersices/Capstone-Practice/p20-nova-brown-blog-writer/`. Reference: `excersices/AWS-Capstone-Projects/p20-nova-brown-blog-writer/code/`.
Path rule: a learner file is the reference path with the `code/` prefix removed. For example `code/app/config.py` becomes `app/config.py` in the learner folder. Run every verify command from the learner folder, inside a `.venv` after `pip install -r requirements.txt`.
Secrets: the learner copies `.env.example` to `.env` and fills it. The tutor never reads `.env` and never types a key.
Status of the reference: never run. Every line range below was read from the real file on 26 Nov 2026. Where a stage says "Known reference issue", the issue is real in the file as written.

## Module warm-up (once, before Phase 1)
Ask these four questions first. Let the learner answer before you teach Phase 1.

1. Why does `load_settings()` raise on an empty `TRUSTED_DOMAINS` instead of returning an empty allowlist?
<details><summary>Answer key (tutor only)</summary>An empty allowlist silently drops every hit, so the run ends with `no_sources` and no clear cause. Failing at startup makes the misconfiguration visible before any search or LLM call. Reference: `code/app/config.py:43-44`.</details>

2. Why does the allowlist check use `host == domain or host.endswith("." + domain)` and not `domain in url`?
<details><summary>Answer key (tutor only)</summary>Substring matching lets `evil-trusted-labs.example` pass for `trusted-labs.example`. The dot boundary means a subdomain must end in `.trusted-labs.example`. Reference: `code/app/tools/trusted.py:19`.</details>

3. Where is Brown's edit cap enforced, and why not in the prompt?
<details><summary>Answer key (tutor only)</summary>In the routing function `route_after_review`, which checks `state.get("edits", 0) >= MAX_EDITS`. A model can ignore a prompt, but code cannot be ignored, so the cap holds whatever the model returns. Reference: `code/app/graph.py:36-40`.</details>

4. Why do the tool functions take `search`, `llm` and `today` as arguments instead of building them inside?
<details><summary>Answer key (tutor only)</summary>Injection lets tests pass a fake search, a scripted LLM and a fixed date, so runs are deterministic. The same function also runs behind MCP and in-process. Reference: `code/app/tools/research.py:13-23` and `code/app/tools/writing.py:36-42`.</details>

---

## Phase 0: Scaffold and config (extra)
Delivers: settings from env names, `get_llm` and `parse_json_model`, and the style-guide loader. Done when: `test_config.py` shows that an empty `TRUSTED_DOMAINS`, a missing `AZURE_API_KEY` and a missing style guide each raise `ValueError`.

Evidence Ledger prompt: at the end of Phase 0, ask the tutor to report *Ran & Passed*, *Read statically* and *Untested*.

### Stage 0.1: Settings and env names

**Goal:** `app/config.py` defines the constants and `Settings`, and `load_settings()` fails fast on an empty allowlist.

**Files the learner creates or edits:** `app/config.py`, `.env.example` (variable names and placeholder text only), `app/__init__.py` (docstring only).

**Reference:**
- `code/app/config.py:14-15` (NOVA_ROUNDS, MAX_EDITS as constants)
- `code/app/config.py:20-21` (`_env` helper)
- `code/app/config.py:24-31` (`Settings` frozen dataclass)
- `code/app/config.py:38-52` (`load_settings`, with the raise at 43-44)
- `code/.env.example:1-16` (names only; the learner copies the shape, never a real value)

**Concepts to look up:** `dataclasses.dataclass(frozen=True)`, `dataclasses.field(repr=False)`, `os.getenv`, `str.strip`, `str.lower`, `frozenset`, `dotenv.load_dotenv`, `ValueError`.

**Concept questions before coding:**
1. Why is `Settings` frozen?
<details><summary>Answer key (tutor only)</summary>Settings are read once at startup. A frozen object stops any node from changing a limit at runtime.</details>
2. What does `load_dotenv` do with a variable that is already exported in the shell?
<details><summary>Answer key (tutor only)</summary>It does not override it, so the shell value wins. The reference calls `load_dotenv` with the default, which is the same behaviour.</details>
3. Why is `appinsights_connection` declared with `repr=False`?
<details><summary>Answer key (tutor only)</summary>A printed or logged dataclass would otherwise show the connection string in a traceback or log line.</details>

**Pseudocode:**
1. Define `NOVA_ROUNDS = 3` and `MAX_EDITS = 2` as plain constants. Do not read them from the environment.
2. Write `_env(name, default="")` that returns `os.getenv(name)` or the default, stripped.
3. Write a frozen dataclass `Settings` with defaults: max age 365 days, max results 5, empty frozenset allowlist, fetch off, provider `tavily`, empty connection string.
4. In `load_settings()`: call `load_dotenv` on the `.env` next to `app/`. Split `TRUSTED_DOMAINS` on commas, strip, lowercase, drop blanks. If the set is empty, raise `ValueError` that names `TRUSTED_DOMAINS` and does not print any value. Return `Settings` with `int(...)` for the two numeric variables and a lowercase `== "true"` style check for `FETCH_ENABLED`.

**Learner writes:**
- `NOVA_ROUNDS` and `MAX_EDITS` constants.
- `_env` helper.
- `Settings` dataclass with six fields.
- `load_settings()` with the empty-allowlist raise.
- `.env.example` with the same variable names and placeholder values.

**Review checklist (tutor):**
1. `NOVA_ROUNDS` and `MAX_EDITS` are constants, not environment reads.
2. The `ValueError` message names `TRUSTED_DOMAINS` and never prints its value.
3. Domain parsing strips, lowercases and drops blanks, so `"a, ,B"` gives two domains.
4. `FETCH_ENABLED` is true only for `1`, `true`, `yes` or `on`, so `"false"` and `""` both leave fetch off.
5. The connection-string field has `repr=False`.
6. `Settings` is `frozen=True`.
7. `.env.example` has names and placeholders only, with no real key.

**Common mistakes:**
1. `bool(os.getenv("FETCH_ENABLED"))`. The string `"false"` is truthy, so fetch turns on. Spot it in any truthiness check on a string.
2. No `.strip()` on env values. A trailing space in `TRUSTED_DOMAINS` makes every host fail to match.
3. Reading env values before calling `load_dotenv`. The values come back empty on a machine without exported variables.

**Verify:** after stage 0.2 is done, from the learner folder run `pytest tests/test_config.py -q -k empty_allowlist`. Pass: `1 passed`.

**Known reference issues:**
- `code/tests/test_config.py:10` and `code/tests/test_trusted_filter.py:8` import from `app/search/tavily.py` at module top. That module imports `langchain_tavily` at line 9. The whole test file fails to collect until `langchain-tavily` is installed and `extract_results` exists. Stage 0.2 covers the second part.

**Recall questions after the stage:**
<details><summary>Recall questions (tutor asks, learner answers first)</summary>

1. Which two values are constants rather than env settings, and why?
   Points: `NOVA_ROUNDS=3` and `MAX_EDITS=2`; the limits are routing rules, so env vars must not raise them.
2. What goes wrong if the empty-allowlist check is missing?
   Points: every hit is dropped silently, the run ends `no_sources`, and nothing names the cause.
3. What belongs in `.env.example`, and what never does?
   Points: variable names and placeholders in, real values and `.env` out; `.env` is never committed.
</details>

**Done when:** `load_settings()` with an empty `TRUSTED_DOMAINS` raises `ValueError` naming the variable, and the `.env.example` names match `code/.env.example`.

### Stage 0.2: LLM helper, JSON parser, style guide and the first tavily helper

**Goal:** `get_llm` fails fast on missing Azure settings, `parse_json_model` reads plain or fenced JSON, `load_style_guide` fails on a missing file, and `Review` exists so `test_config.py` can import.

**Files the learner creates or edits:** `app/core/llminfo.py`, `app/config.py` (add `style_guide_path` and `load_style_guide`), `app/core/schemas.py` (`Review` only for now), `app/core/__init__.py` (docstring), `app/search/tavily.py` (`extract_results` only), `app/search/__init__.py` (docstring).

**Reference:**
- `code/app/core/llminfo.py:23-42` (`get_llm`, raise at 28-32)
- `code/app/core/llminfo.py:45-52` (`parse_json_model`)
- `code/app/core/llminfo.py:55-57` (`ainvoke_json`)
- `code/app/config.py:34-35` (`style_guide_path`), `code/app/config.py:55-61` (`load_style_guide`)
- `code/app/core/schemas.py:44-46` (`Review`)
- `code/app/search/tavily.py:14-22` (`extract_results`)
- `code/tests/test_config.py:19-39` (the three Phase 0 tests and the fence test)

**Concepts to look up:** `langchain_openai.AzureChatOpenAI` (`azure_endpoint`, `azure_deployment`, `api_version`, `max_tokens`, `timeout`, `max_retries`), `pydantic.BaseModel.model_validate_json`, `pydantic.ValidationError` (a subclass of `ValueError`), `str.removeprefix`, `langchain_core.messages.HumanMessage`, `BaseChatModel.ainvoke`.

**Concept questions before coding:**
1. Why does `get_llm` build the client inside the function and not at import time?
<details><summary>Answer key (tutor only)</summary>The function reads env at call time, so tests can set variables first, and a missing setting raises before any network call.</details>
2. Why can one `except ValueError` cover both bad JSON and a wrong shape?
<details><summary>Answer key (tutor only)</summary>Pydantic's `ValidationError` subclasses `ValueError`, so one handler covers both.</details>
3. Why does `max_retries=2` sit in `get_llm`, while the parser does no retry?
<details><summary>Answer key (tutor only)</summary>Retries at the client handle transport failures such as timeouts and rate limits. A bad reply is a logic failure, and ADR-006 chose to fail the run rather than retry the same prompt.</details>

**Pseudocode:**
1. `_env(name)` returns the stripped env value or `""`.
2. `get_llm(max_tokens=500, timeout=60.0)`: read endpoint (strip the trailing `/`), key, deployment, and the API version with a default. If any of the three required values is empty, raise `ValueError` listing the variable names only. Return `AzureChatOpenAI` with the arguments above and `temperature=0.2`.
3. `parse_json_model(text, model_cls)`: strip whitespace. If it starts with three backticks, strip the backticks and a leading `json`. Call `model_validate_json`. Catch `ValueError` and re-raise with the class name in the message.
4. `ainvoke_json(llm, prompt, model_cls)`: `await llm.ainvoke([HumanMessage(...)])`, then parse `str(reply.content)`.
5. `style_guide_path()` reads `STYLE_GUIDE_PATH`. `load_style_guide(path)` raises on an empty path or a path that is not a file, then reads it as UTF-8.

**Learner writes:**
- `_env`, `get_llm`, `parse_json_model`, `ainvoke_json` in `app/core/llminfo.py`.
- `style_guide_path`, `load_style_guide` in `app/config.py`.
- `Review` model with `passed: bool` and `issues: list[str]` (default empty).
- `extract_results(payload)` in `app/search/tavily.py`, accepting a JSON string, a dict with `results`, or a list, and raising `ValueError` otherwise.

**Review checklist (tutor):**
1. `get_llm` raises before constructing any client when any of the three required values is empty. The message names variables, not values.
2. The API version has a default when the env value is blank.
3. `parse_json_model` includes the model class name in its error, because the test matches `"Review"`.
4. `ainvoke_json` calls `llm.ainvoke`. No `httpx` or `requests` appears in LLM code (AGENTS rule).
5. `load_style_guide` raises `ValueError` for an empty path and for a path that is not a file.
6. No hardcoded fallback reply exists anywhere in the module.

**Common mistakes:**
1. Returning a default model or a canned reply when settings are blank. This is the silent fallback that AGENTS forbids. Spot it as any `return` before the `raise`.
2. `json.loads` followed by `model_validate`. It works but loses pydantic's error. Use `model_validate_json`.
3. `except Exception` in the parser. It hides real bugs. Catch `ValueError` only.

**Verify:** from the learner folder, after installing requirements, run `pytest tests/test_config.py -q -k "empty_allowlist or missing_azure or missing_style or bad_json or fenced"`. Pass: `5 passed`. The Tavily shape test in the same file passes after stage 6.1.

**Known reference issues:**
- `code/tests/test_config.py:10` imports `extract_results` at module top. The module does not exist in its final form until stage 6.1, so the file cannot collect until `extract_results` is written here. This stage writes it so the import works.
- `code/app/core/llminfo.py:23` sets `max_tokens` through the caller. `code/app/graph.py:90` and `code/app/servers/brown_server.py:22` pass `1600`. A 1,200-word article is close to that limit, so a long draft can be cut off mid-sentence. Check `finish_reason` in the first live run.

**Recall questions after the stage:**
<details><summary>Recall questions (tutor asks, learner answers first)</summary>

1. What does `parse_json_model` do with a reply wrapped in a code fence?
   Points: strips the backticks and a leading `json`, then validates; a wrong shape or bad JSON raises `ValueError`.
2. Why is a missing `AZURE_API_KEY` a `ValueError` and not a default?
   Points: fail fast, no silent fallback, the message names the variable and never the value.
3. Where does `max_tokens` get set and why does it matter for drafts?
   Points: the caller passes it to `get_llm`; too small a cap truncates a long article and the citation check may still pass.
</details>

**Done when:** `pytest tests/test_config.py -q -k "empty_allowlist or missing_azure or missing_style or bad_json or fenced"` shows `5 passed`.

### Phase 0 end

- **Evidence Ledger prompt:** ask the tutor to report *Ran & Passed* (the five config tests), *Read statically* (the `get_llm` error path, if not run), and *Untested* (the live Azure call).
- **Senior interview questions:**
  1. Why fail fast at startup rather than at the first LLM call?
  <details><summary>Answer hint</summary>A startup failure is a deploy error. A first-request failure becomes a user error and may hide until traffic arrives.</details>
  2. How would you rotate the Azure key without a redeploy?
  <details><summary>Answer hint</summary>Use a managed secret store that injects the value at start, such as Key Vault references in App Service. Look up the current Azure guidance and name only the mechanism.</details>
  3. Why keep the chat model behind a helper name?
  <details><summary>Answer hint</summary>ADR-001: callers keep `get_llm`, so a provider swap changes one file.</details>
  4. Why are `max_tokens` and `timeout` set per call?
  <details><summary>Answer hint</summary>They bound cost and latency per call. The run makes nine LLM calls, so a per-call timeout sets the worst case for the whole article.</details>

---

## Phase 1: Trusted-source filter (extra)
Delivers: the allowlist and freshness filter as pure functions. Done when: `test_trusted_filter.py` passes for exact, subdomain, lookalike, boundary age and undated hits.

Evidence Ledger prompt: ask the tutor to report *Ran & Passed* (the filter tests), *Read statically* (the function bodies) and *Untested* (live Tavily dates).

### Stage 1.1: Contracts and the host check

**Goal:** `SearchHit`, `DroppedHit` and `FilterResult` exist, and `host_allowed` and `parse_day` pass the allowlist tests.

**Files the learner creates or edits:** `app/core/schemas.py` (add `SearchHit`, `DroppedHit`, `FilterResult`), `app/tools/trusted.py` (`parse_day`, `host_allowed`).

**Reference:**
- `code/app/core/schemas.py:11-16` (`SearchHit`), `code/app/core/schemas.py:23-30` (`DroppedHit`, `FilterResult`)
- `code/app/tools/trusted.py:11-19` (`parse_day`, `host_allowed`)
- `code/tests/test_trusted_filter.py:29-34` (the subdomain and lookalike test)

**Concepts to look up:** `urllib.parse.urlparse`, `ParseResult.hostname`, `str.lower`, `frozenset`, `datetime.date.fromisoformat`, `datetime.date.today`, pydantic `date | None`.

**Concept questions before coding:**
1. Why compare `hostname` and not the whole URL string?
<details><summary>Answer key (tutor only)</summary>The raw string includes the scheme, port and path. `hostname` is the normalized host, lowercased by `urlparse`.</details>
2. Why do you need both `host == domain` and `host.endswith("." + domain)`?
<details><summary>Answer key (tutor only)</summary>The first accepts the exact domain. The second accepts subdomains only on a dot boundary.</details>
3. Why does `parse_day(None)` return `date.today()` instead of storing a date?
<details><summary>Answer key (tutor only)</summary>The clock is read once, at the boundary. Tools and tests pass a fixed day, which makes the results repeatable.</details>

**Pseudocode:**
1. `SearchHit`: `url`, `title` (default `""`), `snippet` (default `""`), `published` (`date | None`, default `None`), `excerpt` (default `""`).
2. `DroppedHit`: `url`, `reason`. `FilterResult`: `kept` list and `dropped` list, both default empty.
3. `parse_day(value)`: if a value is given, `date.fromisoformat(value)`; else `date.today()`.
4. `host_allowed(url, allowlist)`: take `urlparse(url).hostname` or `""`, lowercase it, return true if any allowlisted domain matches exactly or as a dot-boundary suffix.

**Learner writes:**
- `SearchHit`, `DroppedHit`, `FilterResult` classes.
- `parse_day(value: str | None) -> date`.
- `host_allowed(url: str, allowlist: frozenset[str]) -> bool`.

**Review checklist (tutor):**
1. `published` is typed `date | None`, not `str`.
2. `host_allowed` lowercases the hostname before comparing.
3. A URL with no host returns `False`, not an exception.
4. `x.evil-trusted-labs.example` and `evil-trusted-labs.example` both return `False` for `trusted-labs.example`.
5. `trusted.py` does no I/O and reads no clock except through `parse_day`.
6. `FilterResult` default lists are per-instance (`Field(default_factory=list)`).

**Common mistakes:**
1. `domain in url`. A lookalike domain passes. Spot any `in` test on the URL string.
2. `urlparse(url).hostname.lower()` without the `or ""`. A URL with no host raises `AttributeError`.
3. Mutable default `kept: list = []`. All instances share one list. Spot a bare `[]` default.

**Verify:** `pytest tests/test_trusted_filter.py::test_subdomain_passes_but_lookalike_domains_do_not -q`. Pass: `1 passed`. The file also imports `to_hit` at line 8, so stage 1.2 must be done before the file collects.

**Known reference issues:**
- `code/tests/test_trusted_filter.py:8` imports both `extract_results` and `to_hit` from `app/search/tavily.py`. Stage 1.2 adds `to_hit`, which is the pure part of the Tavily module, so the file collects before Phase 6.

**Recall questions after the stage:**
<details><summary>Recall questions (tutor asks, learner answers first)</summary>

1. Why compare `hostname` and not the raw URL?
   Points: the raw string includes scheme, port and path; `hostname` is the normalized host.
2. Which URL does the dot boundary reject?
   Points: `evil-trusted-labs.example` for `trusted-labs.example`, because there is no dot before `trusted-labs`.
3. Why does `parse_day` accept a string?
   Points: the tool functions take dates as ISO strings over MCP; the boundary converts them once.
</details>

**Done when:** the subdomain-and-lookalike test passes.

### Stage 1.2: Freshness, drop reasons and the Tavily date helper

**Goal:** `filter_trusted` returns kept hits and dropped hits with reasons, and `to_hit` maps a Tavily item to a `SearchHit` with `published=None` when the date is missing.

**Files the learner creates or edits:** `app/tools/trusted.py` (`filter_trusted`), `app/search/tavily.py` (add `to_hit`; this is the pure part, with no network code).

**Reference:**
- `code/app/tools/trusted.py:22-40` (`filter_trusted`; reasons at lines 33, 35 and 37)
- `code/app/search/tavily.py:25-33` (`to_hit`; date parse at line 32)
- `code/tests/test_trusted_filter.py:13-26` (kept and dropped reasons), `:37-47` (boundary), `:50-66` (undated)

**Concepts to look up:** `datetime.timedelta`, `date - timedelta(days=...)`, the `<` and `>` comparison on `date`, `FilterResult`, `dict.get`, `str` slicing.

**Concept questions before coding:**
1. Why is the domain check before the date check?
<details><summary>Answer key (tutor only)</summary>It is the cheapest deterministic rejection and gives the clearest reason. Each drop records exactly one reason.</details>
2. Is the freshness boundary inclusive at 365 days?
<details><summary>Answer key (tutor only)</summary>Yes. The cutoff is `today - 365 days` and the test is `published < cutoff`, so a hit exactly 365 days old is kept.</details>
3. Why is `today` an argument and not `date.today()` inside `filter_trusted`?
<details><summary>Answer key (tutor only)</summary>The boundary tests and the future-date test need a fixed day. An inner clock read would make them flaky at midnight.</details>

**Pseudocode:**
1. `filter_trusted(hits, allowlist, max_age_days, today)`: compute `cutoff` once, before the loop.
2. For each hit in order: if the host is not allowed, drop with reason "domain not on allowlist". Else if `published` is None, drop with "no published date". Else if it is before the cutoff or after today, drop with "outside freshness window". Else keep.
3. Return `FilterResult(kept=..., dropped=...)`.
4. `to_hit(item)`: `url` and `title` from the dict, `content` as `snippet`, `published_date` as the date. Treat a missing or empty value as `None`. Slice the string to 10 characters before `date.fromisoformat`.

**Learner writes:**
- `filter_trusted` with the cutoff computed once and the three drop reasons.
- `to_hit(item: dict) -> SearchHit`.

**Review checklist (tutor):**
1. The cutoff is computed once, outside the loop.
2. A future-dated hit (after `today`) is dropped with "outside freshness window".
3. The three reason strings match the test strings exactly.
4. Every dropped URL appears in `dropped` with a reason.
5. `to_hit` maps `""` and a missing `published_date` to `None` and does not raise.
6. `filter_trusted` never reads the clock.

**Common mistakes:**
1. Using `<=` for the cutoff. The 365-day boundary hit is then dropped, and the boundary test fails.
2. Forgetting the future-date check. The `future-outlook` test fails with a kept hit.
3. Calling `date.fromisoformat` on a full timestamp without the `[:10]` slice. `"2026-11-10T00:00:00Z"` raises.

**Verify:** `pytest tests/test_trusted_filter.py -q`. Pass: `4 passed`.

**Known reference issues:**
- `code/app/search/tavily.py:32` calls `date.fromisoformat` on whatever string Tavily sends. A non-ISO string such as `"Nov 10 2026"` raises `ValueError` and fails the whole run. The DESIGN and README do not mention this. Wrap the parse, drop the hit with reason "unreadable date", and count it.

**Recall questions after the stage:**
<details><summary>Recall questions (tutor asks, learner answers first)</summary>

1. What are the three drop reasons and their order of checking?
   Points: domain not on allowlist, then no published date, then outside freshness window.
2. Is the 365-day boundary kept or dropped?
   Points: kept, because the check is strict `<` against the cutoff.
3. What does `to_hit` return for an empty `published_date`?
   Points: `published=None`, so the filter drops it with "no published date".
</details>

**Done when:** `pytest tests/test_trusted_filter.py -q` shows `4 passed`.

### Phase 1 end

- **Evidence Ledger prompt:** ask the tutor to report *Ran & Passed* (4 filter tests), *Read statically* (`to_hit` non-ISO date gap), and *Untested* (live Tavily dates).
- **Senior interview questions:**
  1. Why does the trusted-source filter run before the LLM sees the hits, and what does it not protect against?
  <details><summary>Answer hint</summary>It is a deterministic, cheap, testable gate. It does not stop injected text inside an allowed page. Labelled blocks and reviewer checks help, but are not a full fix (DESIGN section 13, Q1).</details>
  2. If Tavily stops returning dates, what does the run do, and how would you detect it in production?
  <details><summary>Answer hint</summary>Every hit is dropped as "no published date", the run ends `no_sources`, and nothing is written. Detect it with a metric on the dropped-reason counts per round.</details>
  3. Why an allowlist and not an LLM that judges source trust?
  <details><summary>Answer hint</summary>An allowlist is repeatable and testable at its boundary. An LLM judge varies between runs and adds cost to every hit.</details>
  4. How would you choose `MAX_SOURCE_AGE_DAYS` for a new topic?
  <details><summary>Answer hint</summary>A fast-moving topic needs a short window. DESIGN open question 4 proposes a per-brief setting. Measure the drop rate per window before you change it.</details>

---

## Phase 2: Nova tools and MCP server (extra)
Delivers: the research round as a plain function, Protocols for search and fetch, and the Nova FastMCP server with two wrapper tools. Done when: the Nova wrapper output equals the plain function output for `research_round` and `trusted_source_filter`, and each wrapper stays a coroutine or plain function.

Evidence Ledger prompt: ask the tutor to report *Ran & Passed* (the two `python -c` checks), *Read statically* (the wrapper bodies), and *Untested* (the stdio transport).

### Stage 2.1: research_round and the SearchClient and PageFetcher Protocols

**Goal:** `research_round` searches once, filters, fetches only kept hits when a fetcher is given, and returns a `ResearchRoundResult`.

**Files the learner creates or edits:** `app/search/base.py` (`SearchClient` Protocol), `app/fetch.py` (`PageFetcher` Protocol only; the httpx adapter comes in stage 6.3), `app/tools/research.py` (`research_round`), `app/core/schemas.py` (add `ResearchRoundResult`).

**Reference:**
- `code/app/search/base.py:10-11` (`SearchClient`)
- `code/app/fetch.py:13-14` (`PageFetcher`)
- `code/app/tools/research.py:13-36` (`research_round`; blank-query guard at 24-25; fetch at 29-30)
- `code/app/core/schemas.py:33-37` (`ResearchRoundResult`)

**Concepts to look up:** `typing.Protocol`, `async def` inside a Protocol, keyword-only parameters (the `*` marker), `BaseModel.model_copy(update=...)`, `ValueError`.

**Concept questions before coding:**
1. Why a `Protocol` and not an abstract base class?
<details><summary>Answer key (tutor only)</summary>Structural typing. `FakeSearch` in the tests needs no inheritance, only the same `search` method.</details>
2. Why fetch only the kept hits?
<details><summary>Answer key (tutor only)</summary>The trust decision happens before any network fetch. This limits cost and stops the LLM or a stray URL from choosing what is fetched (DESIGN section 8).</details>
3. Why is everything after `*` keyword-only?
<details><summary>Answer key (tutor only)</summary>A call site cannot swap `allowlist` and `max_age_days` by position, which would be a silent bug.</details>

**Pseudocode:**
1. `SearchClient`: `async def search(self, query, max_results) -> list[SearchHit]`. `PageFetcher`: `async def fetch_text(self, url) -> str`.
2. `research_round(query, round_no, search, *, allowlist, max_age_days, today, max_results=5, fetcher=None)`.
3. Raise `ValueError` if the query is blank, before any search call.
4. `hits = await search.search(query, max_results)`. Then `filter_trusted(...)`.
5. If a fetcher is given, rebuild each kept hit with `model_copy(update={"excerpt": ...})` after an await. Keep the original hits unchanged.
6. Return `ResearchRoundResult` with `dropped` as a count.

**Learner writes:**
- `SearchClient` and `PageFetcher` Protocols.
- `ResearchRoundResult` model.
- `research_round` with the blank guard and the optional fetch.

**Review checklist (tutor):**
1. A blank query raises `ValueError` before `search.search` is called.
2. The fetch loop runs over `filtered.kept`, not `hits`.
3. `dropped` is an `int` count, not a list.
4. `research.py` does not import FastMCP or Tavily.
5. Both Protocol methods are `async def`.
6. The module does not mutate a `SearchHit` in place.

**Common mistakes:**
1. Fetching `hits` instead of `filtered.kept`. The "only kept hits" test then fails. Spot the loop variable.
2. Setting `hit.excerpt = ...` directly. Use `model_copy(update=...)`.
3. Forgetting `await` on `search.search(...)`. A coroutine object reaches `filter_trusted` and fails there.

**Verify:** `python -c "from app.tools.research import research_round; print('import ok')"`. Pass: `import ok`. The behavioural test `test_research_round_fetches_only_kept_hits` cannot run until `app/graph.py` exists in stage 3.2.

**Known reference issues:**
- `code/tests/test_nova_rounds.py:10` imports `run_blog` from `app.graph` at module top. The file cannot collect until `graph.py` exists, so the fetch test waits for stage 3.2 or later.
- `code/tests/fakes.py:10-14` imports `app.state`, which imports `app.fetch` and `app.search.base`. Write those files before the fakes import.

**Recall questions after the stage:**
<details><summary>Recall questions (tutor asks, learner answers first)</summary>

1. Why does `research_round` return `dropped` as an int?
   Points: the caller needs counts for the trace; the dropped list stays inside `filter_trusted`.
2. What happens if the query is blank?
   Points: `ValueError` before any search, so no provider call is billed.
3. Why use `model_copy` for the excerpt?
   Points: the hit is a Pydantic object shared across callers; copying avoids a hidden in-place change.
</details>

**Done when:** the import check prints `import ok` and the module has no FastMCP or Tavily import.

### Stage 2.2: Nova FastMCP server

**Goal:** `nova_server.py` registers `research_round` and `trusted_source_filter` as MCP tools, each a thin wrapper over the plain function.

**Files the learner creates or edits:** `app/servers/nova_server.py`, `app/servers/__init__.py` (docstring).

**Reference:**
- `code/app/servers/nova_server.py:20` (`FastMCP("nova-research")`)
- `code/app/servers/nova_server.py:23-28` (`_search`, `_settings`)
- `code/app/servers/nova_server.py:31-49` (`research_round` wrapper; settings loaded at line 39)
- `code/app/servers/nova_server.py:52-63` (`trusted_source_filter` wrapper)
- `code/app/servers/nova_server.py:66-67` (stdio entry point)
- `code/tests/test_mcp_wrappers.py:37-43` (decorated functions stay plain), `:46-77` (Nova wrapper parity)

**Concepts to look up:** `mcp.server.fastmcp.FastMCP`, `@mcp.tool()`, `mcp.run(transport="stdio")`, `mcp.list_tools()` (async), `BaseModel.model_dump(mode="json")`, `SearchHit.model_validate`, `inspect.iscoroutinefunction`.

**Concept questions before coding:**
1. Why does the wrapper return `model_dump(mode="json")`?
<details><summary>Answer key (tutor only)</summary>MCP results must be JSON-safe. `date` values become ISO strings, which a plain `model_dump()` would leave as Python objects.</details>
2. Why are `_search()` and `_settings()` separate helpers?
<details><summary>Answer key (tutor only)</summary>Tests replace them with `monkeypatch.setattr`, so the wrapper stays thin and offline.</details>
3. Who can call a stdio MCP server?
<details><summary>Answer key (tutor only)</summary>Only the process that started it. There is no network listener (DESIGN section 8).</details>

**Pseudocode:**
1. `mcp = FastMCP("nova-research")`.
2. `_search()` returns `get_search_client()`. `_settings()` returns `load_settings()`. Call `_settings()` before `_search()` so `.env` loads first.
3. `research_round(query, round_no, max_results=5, today=None)`: build settings, call the plain function with `parse_day(today)`, return `model_dump(mode="json")`.
4. `trusted_source_filter(hits, today=None)`: validate each dict into `SearchHit`, call `filter_trusted`, return the dump.
5. Under `__main__`, run the server over stdio.

**Learner writes:**
- `mcp = FastMCP("nova-research")` and the two helpers.
- Two `@mcp.tool()` functions with the names above, each under 10 lines.
- The `__main__` block.

**Review checklist (tutor):**
1. Each wrapper contains only dependency building and a call to `app/tools/`.
2. Both wrappers return `model_dump(mode="json")`.
3. The `research_round` wrapper passes no fetcher, matching its docstring.
4. `_settings()` is called before `_search()`.
5. The tool names are exactly `research_round` and `trusted_source_filter`.
6. The entry point uses `transport="stdio"`.

**Common mistakes:**
1. Filter logic inside the wrapper. The wrapper then drifts from the plain function, and the parity test catches it later. Spot any `if` in the wrapper body.
2. Forgetting `mode="json"`. A `date` in the result breaks MCP serialization.
3. A sync `def` for a tool that the test awaits. Keep `research_round` as `async def`.

**Verify:** from the learner folder:
- `python -c "import inspect; from app.servers import nova_server as n; print(inspect.iscoroutinefunction(n.research_round))"` prints `True`.
- `python -c "import asyncio; from app.servers import nova_server as n; print(sorted(t.name for t in asyncio.run(n.mcp.list_tools())))"` prints `['research_round', 'trusted_source_filter']`.

**Known reference issues:**
- `code/app/servers/nova_server.py:31` and `:52` rely on `FastMCP.tool()` returning the original function. The README lists this as "verify on first install" because it was written from memory. The first check above tests it.
- `code/tests/test_mcp_wrappers.py:8` imports `brown_server` as well as `nova_server`. The whole file cannot collect until stage 6.2 writes the Brown server, so run the two `python -c` checks instead until then.

**Recall questions after the stage:**
<details><summary>Recall questions (tutor asks, learner answers first)</summary>

1. Why does the wrapper call `_settings()` before `_search()`?
   Points: `load_settings()` runs `load_dotenv`; `get_search_client()` reads the key from the environment afterward.
2. What does `model_dump(mode="json")` change compared with `model_dump()`?
   Points: `date` becomes an ISO string; other values stay JSON-safe.
3. What would happen if the wrapper contained the dedupe logic?
   Points: the wrapper and the plain function drift; the parity test fails or passes wrongly.
</details>

**Done when:** both `python -c` checks print the expected output.

### Phase 2 end

- **Evidence Ledger prompt:** ask the tutor to report *Ran & Passed* (the two MCP checks), *Read statically* (wrapper parity), and *Untested* (the stdio server started by a client).
- **Senior interview questions:**
  1. Why expose tools through MCP if the orchestrator calls them in-process in v1?
  <details><summary>Answer hint</summary>One set of tool functions, two front doors: MCP for other agents, direct calls for the graph. The cost is a wrapper layer to keep in sync, which the parity test guards (DESIGN section 13, Q3).</details>
  2. How would you authenticate an MCP client if the server moved from stdio to HTTP?
  <details><summary>Answer hint</summary>Put an identity check at the transport layer (for example a token validated per request). Never let a tool argument carry the user id.</details>
  3. What is the blast radius if a tool wrapper accepted `user_id` from the model?
  <details><summary>Answer hint</summary>The model can pick any user's data. AGENTS requires `user_id` from the request only, so the tool signature must not expose it.</details>
  4. How would you version the MCP tool schema without breaking existing callers?
  <details><summary>Answer hint</summary>Add optional arguments only, or register a new tool name for a breaking change, and keep the old one until callers move.</details>

---

## Phase 3: Nova three-round loop
Delivers: the query planner, the Nova node that merges sources, and the routing that stops after three rounds. Done when: exactly three searches and three `nova.round` events happen, duplicate URLs merge, and a bad planner reply raises.

Evidence Ledger prompt: ask the tutor to report *Ran & Passed* (throwaway checks), *Read statically* (routing), and *Untested* (the live planner reply).

### Stage 3.1: Planner, state and the Nova node

**Goal:** `plan_query` returns one query from a JSON reply, `merge_sources` dedupes by URL and numbers ids, and `nova_round_node` runs one round and returns a partial state.

**Files the learner creates or edits:** `app/agents/nova.py`, `app/state.py`, `app/nodes.py` (`merge_sources`, `nova_round_node`).

**Reference:**
- `code/app/agents/nova.py:11-15` (`ROUND_ANGLES`), `code/app/agents/nova.py:18-33` (`plan_query`; prompt at 25-31)
- `code/app/state.py:18-29` (`BlogState`), `code/app/state.py:32-40` (`Deps`)
- `code/app/nodes.py:18-27` (`merge_sources`), `code/app/nodes.py:30-52` (`nova_round_node`; trace at 46-49)

**Concepts to look up:** `TypedDict(total=False)`, `dataclasses.dataclass` with `field(default_factory=...)`, `langchain_core.language_models.BaseChatModel`, the closure factory pattern (a function that returns an async node), `dict` unpacking.

**Concept questions before coding:**
1. Why does each node factory close over `Deps` instead of reading module globals?
<details><summary>Answer key (tutor only)</summary>The same graph can then be built with fake search, fake LLM and a fake tracer. Tests depend on this.</details>
2. Why are earlier queries passed in the prompt, and labelled as data?
<details><summary>Answer key (tutor only)</summary>The planner should not repeat a query. Labelling the list as data stops text inside it from acting as instructions.</details>
3. Why key the merge by URL and not by title?
<details><summary>Answer key (tutor only)</summary>The same page can have different titles in two rounds. A URL is the identity the citation id refers to.</details>

**Pseudocode:**
1. `ROUND_ANGLES` maps round 1, 2, 3 to three angles (background, recent data, expert guidance).
2. `plan_query(topic, brief, round_no, prior_queries, llm)`: build a prompt that requires JSON only with a `query` key, the round number, the angle, the topic, the brief and the prior queries labelled as data. Call `ainvoke_json` with `QueryPlan` and return `.query`.
3. `merge_sources(existing, hits)`: start from a copy of `existing`, skip any URL already seen, and append each new hit as a `TrustedSource` with id `S{n}`.
4. `nova_round_node(deps)` returns an async node. Inside: round number is `rounds_done + 1`; plan a query; call `research_round` with settings from `deps`; merge; emit `nova.round` with counts only; return `rounds_done`, `queries` extended, `sources`.
5. `BlogState` is a TypedDict with the fields in reference lines 18-29. `Deps` is a dataclass with `search`, `llm`, `settings`, `style_guide`, `tracer` (default `NoopTracer`), `fetcher` (default `None`), `today` (default `date.today`).

**Learner writes:**
- `ROUND_ANGLES` dict.
- `plan_query` with the JSON-only prompt.
- `BlogState` and `Deps`.
- `merge_sources` and `nova_round_node`.

**Review checklist (tutor):**
1. The planner prompt demands JSON only and shows the exact key.
2. Prior queries appear under a label that says data, not instructions.
3. `merge_sources` numbers ids from `len(merged) + 1` and skips seen URLs.
4. `nova_round_node` returns a partial dict and does not mutate `state` in place.
5. The `nova.round` attributes are counts and ids only, with no snippets and no brief text (ADR-004).
6. `round_no` uses `state.get("rounds_done", 0) + 1`.

**Common mistakes:**
1. Passing a `TrustedSource` into `merge_sources`. `**hit.model_dump()` then includes `id`, and the call fails with "got multiple values for keyword argument 'id'". Spot the `**` call site.
2. `state["sources"].append(...)`. This mutates the input. Build a new list.
3. Putting the brief or a snippet into trace attributes. That is a content leak (ADR-004).

**Verify:** a throwaway script outside the repo that calls `plan_query` with `FakeListChatModel(responses=['{"query": "basin rainfall reports"}'])` and prints the result. Pass: prints `basin rainfall reports`. Then give it `"not json"` and expect `ValueError`.

**Known reference issues:**
- `code/tests/test_nova_rounds.py` drives the whole graph through `run_blog`. The full pass waits for stage 4.2. Until then, verify with the throwaway script.

**Recall questions after the stage:**
<details><summary>Recall questions (tutor asks, learner answers first)</summary>

1. Why does `nova_round_node` return a dict and not the whole state?
   Points: LangGraph merges partial updates; returning everything risks overwriting fields from parallel branches.
2. What key does the planner reply need?
   Points: `{"query": "..."}`, validated by `QueryPlan` with length 3 to 200.
3. What happens to the run when the planner reply is not JSON?
   Points: `ValueError` from `parse_json_model`, no retry (ADR-006), the run stops before any search.
</details>

**Done when:** the throwaway script returns the query for a good reply and raises for a bad one, and `merge_sources` gives `S1` and `S2` for two distinct URLs and skips a repeat.

### Stage 3.2: Routing and a Nova-only graph

**Goal:** a compiled LangGraph runs the Nova node until three rounds, then routes to `citation_check` when there are no sources, and to `brown_write` otherwise.

**Files the learner creates or edits:** `app/graph.py` (`route_after_nova`, a Nova-only `build_nova_graph(deps)` for now, and `run_blog` in stage 4.2).

**Reference:**
- `code/app/graph.py:28-33` (`route_after_nova`)
- `code/app/graph.py:43-57` (`build_blog_graph`, the full shape; the learner builds the Nova part first)
- `code/app/graph.py:60-82` (`run_blog` and the initial state, used in stage 4.2)

**Concepts to look up:** `langgraph.graph.StateGraph`, `langgraph.graph.START`, `langgraph.graph.END`, `add_node`, `add_edge`, `add_conditional_edges`, `typing.Literal` as a return type, `compile()`, `ainvoke`.

**Concept questions before coding:**
1. Where does the Nova loop stop?
<details><summary>Answer key (tutor only)</summary>In `route_after_nova`, which checks `rounds_done < NOVA_ROUNDS`. The LLM plays no part in the stop decision.</details>
2. What happens if no source is found after round 3?
<details><summary>Answer key (tutor only)</summary>The route goes to `citation_check`, which sets status `no_sources`. Brown never writes, so no write or review cost is spent.</details>
3. Why annotate the route's return type with `Literal`?
<details><summary>Answer key (tutor only)</summary>The reader and the type checker see only the valid targets. A typo in a target name is then easier to catch.</details>

**Pseudocode:**
1. `route_after_nova(state)`: if `rounds_done` is below `NOVA_ROUNDS`, return `"nova_round"`. If there are no sources, return `"citation_check"`. Otherwise return `"brown_write"`.
2. `build_nova_graph(deps)`: `StateGraph(BlogState)`, add `nova_round`, add the edge from `START` to `nova_round`, add conditional edges from `nova_round` using the route. For this stage, map `brown_write` and `citation_check` to `END` in the conditional map, with a `TODO` comment that stage 4.2 removes.
3. Compile and return the graph.
4. For the throwaway check, call `ainvoke` with the initial state: `topic`, `brief`, `rounds_done=0`, `queries=[]`, `sources=[]`, `edits=0`, `feedback=""`.

**Learner writes:**
- `route_after_nova` with the `Literal` return type.
- `build_nova_graph(deps)` with the temporary `END` mapping, marked `TODO`.

**Review checklist (tutor):**
1. The loop test uses `rounds_done`, not `len(queries)`.
2. The initial state sets `rounds_done=0` and `sources=[]`.
3. The `Literal` names match the node names exactly.
4. The routing function calls no LLM.
5. The temporary `END` mapping has a `TODO` comment.

**Common mistakes:**
1. `>` instead of `<`. The loop then runs two or four times. The throwaway check shows the wrong search count.
2. A node name typo in `add_conditional_edges`. LangGraph reports an error at compile time, so run the build first.
3. Routing on `len(queries)`. A failed plan that adds no query would never stop the loop.

**Verify:** a throwaway script with the learner's own fake search (returns the seven fixture hits) and a scripted planner for three replies. Pass: exactly 3 search calls and a final state with `rounds_done == 3`. The full test `test_nova_stops_after_three_rounds_and_dedupes_sources` runs in stage 4.2 with `pytest tests/test_nova_rounds.py -q`.

**Known reference issues:**
- `code/tests/fakes.py:17-33` gives the fixture-based test data. The fixture file `tests/fixtures/search_hits.json` has seven hits: two kept (indexes 0 and 5), and five dropped for old date, lookalike host, no date, unlisted host and future date.

**Recall questions after the stage:**
<details><summary>Recall questions (tutor asks, learner answers first)</summary>

1. What does the route return after round 3 with sources present?
   Points: `"brown_write"`.
2. Why does the initial state set `sources` to an empty list?
   Points: `merge_sources` and the route read it; a missing key would need a `.get` default everywhere.
3. What does `ainvoke` return?
   Points: the final state dict; `run_blog` reads it in stage 4.2.
</details>

**Done when:** the throwaway check shows exactly three searches, three planner calls and the route to `END` through the Nova-only graph.

### Phase 3 end

- **Evidence Ledger prompt:** ask the tutor to report *Ran & Passed* (the throwaway checks), *Read statically* (routing), and *Untested* (live planner replies, which may add prose around the JSON).
- **Senior interview questions:**
  1. How do you prove the Nova loop stops, and what is its worst-case cost?
  <details><summary>Answer hint</summary>Counters in state, the route rule, and a test that counts searches. Worst case is three searches and three planner calls (DESIGN section 13, Q2, the Nova half).</details>
  2. Why not let the planner decide when to stop?
  <details><summary>Answer hint</summary>The model can keep searching forever or stop early. A counter in state bounds both cost and latency whatever the model does.</details>
  3. What happens to the run if the planner fails in round 2?
  <details><summary>Answer hint</summary>The run fails with `ValueError` and returns no partial article (ADR-006). The tradeoff is a failed run instead of a weaker one; name it.</details>
  4. Why dedupe by URL and not by domain?
  <details><summary>Answer hint</summary>Two articles on one domain are two sources. Deduping by domain would throw away valid evidence.</details>

---

## Phase 4: Brown write, review and edit loop
Delivers: Brown's writer and reviewer tools, the three Brown nodes, the edit cap in routing, and `run_blog`. Done when: `test_brown_review_loop.py` shows 3 writes, 3 reviews and 2 edits with status `needs_work`, and the Nova test file passes.

Evidence Ledger prompt: ask the tutor to report *Ran & Passed* (`test_brown_review_loop.py`, `test_nova_rounds.py`), *Read statically* (the prompt wording) and *Untested* (live writer length).

### Stage 4.1: write_draft and review_draft

**Goal:** `write_draft` returns a non-empty draft text with sources labelled as data, and `review_draft` returns a parsed `Review`.

**Files the learner creates or edits:** `app/tools/writing.py`.

**Reference:**
- `code/app/tools/writing.py:14-19` (`WRITER_RULES`), `:21-26` (`REVIEWER_RULES`)
- `code/app/tools/writing.py:29-33` (`format_sources`)
- `code/app/tools/writing.py:36-53` (`write_draft`; empty-draft raise at 51-52)
- `code/app/tools/writing.py:56-66` (`review_draft`)

**Concepts to look up:** `langchain_core.messages.HumanMessage`, `BaseChatModel.ainvoke`, `AIMessage.content`, `str.strip`, `app.core.llminfo.ainvoke_json`.

**Concept questions before coding:**
1. Why wrap sources in `<sources>` and tell the model they are data?
<details><summary>Answer key (tutor only)</summary>To reduce prompt injection from search snippets. The labels help but are not a full defence, because injected text inside an allowed page can still be read (DESIGN section 8).</details>
2. Why does `write_draft` raise on an empty reply?
<details><summary>Answer key (tutor only)</summary>An empty draft would travel down the graph and fail later with an unclear status. Failing at the writer names the cause.</details>
3. Why does the writer return text and the reviewer return JSON?
<details><summary>Answer key (tutor only)</summary>The writer's output is the article, so text is right. The reviewer's output drives routing, so it must be parsed (ADR-006).</details>

**Pseudocode:**
1. `WRITER_RULES` and `REVIEWER_RULES` are module strings. The writer must cite as `[S1]` using only listed ids. The reviewer must reply JSON with `passed` and `issues`.
2. `format_sources(sources)`: one block per source with id, title, url, published date, snippet, then excerpt if present.
3. `write_draft(brief, style_guide, sources, llm, feedback="")`: add a "REVIEW ISSUES TO FIX" block only when feedback is non-empty. Wrap sources in `<sources>`. Ask for 800 to 1,200 words of markdown. Call `ainvoke`, take `str(reply.content).strip()`, raise `ValueError` if empty, return it.
4. `review_draft(draft, style_guide, sources, llm)`: build the reviewer prompt with the style guide, sources and the draft inside `<draft>`. Return `ainvoke_json(..., Review)`.

**Learner writes:**
- `WRITER_RULES` and `REVIEWER_RULES` strings.
- `format_sources`.
- `write_draft` with the feedback block and the empty raise.
- `review_draft` using `ainvoke_json`.

**Review checklist (tutor):**
1. The feedback block appears only when feedback is non-empty.
2. The reviewer wraps the draft in `<draft>` and the sources in `<sources>`.
3. `review_draft` uses `ainvoke_json`, so bad JSON raises.
4. `write_draft` raises `ValueError` on empty text.
5. `format_sources` adds the excerpt only when it is present.
6. No `httpx` or `requests` appears in the module.

**Common mistakes:**
1. Not passing `feedback` into the prompt on the edit call. The writer then rewrites the same draft. Spot the `feedback=` argument at the call site in the node.
2. Using `reply` instead of `reply.content`. The result is an object, not text.
3. Placing sources outside the `<sources>` block. The data label then covers nothing.

**Verify:** a throwaway check with `FakeListChatModel(responses=["Some cited text [S1]."])` for `write_draft` (prints the text), and `responses=['{"passed": false, "issues": ["x"]}']` for `review_draft` (prints `passed=False`). Then give a bad reviewer reply and expect `ValueError`.

**Known reference issues:**
- `code/app/graph.py:90` and `code/app/servers/brown_server.py:22` set `max_tokens=1600`. A draft of 1,200 words can exceed that. Check `finish_reason` in the first live run, and do not trust a draft that ends mid-sentence.

**Recall questions after the stage:**
<details><summary>Recall questions (tutor asks, learner answers first)</summary>

1. When does the feedback block appear in the writer prompt?
   Points: only on an edit, when the reviewer returned issues.
2. What does `ainvoke_json` do with a fenced reply?
   Points: `parse_json_model` strips the fence, then validates into `Review`.
3. What does `format_sources` put in each block?
   Points: id, title, url, published date, snippet, and the excerpt when present.
</details>

**Done when:** the throwaway checks return the text and the parsed review, and the empty and bad-JSON cases raise.

### Stage 4.2: Brown nodes, the edit cap and run_blog

**Goal:** the graph runs write, review, edit and citation-check nodes, stops at two edits, and `run_blog` returns an `ArticleResult`.

**Files the learner creates or edits:** `app/nodes.py` (brown nodes), `app/graph.py` (`route_after_review`, full `build_blog_graph`, `run_blog`; remove the stage 3.2 temporary `END` mapping), `app/core/schemas.py` (add `CitationReport` and `ArticleResult`).

**Reference:**
- `code/app/nodes.py:55-64` (`brown_write_node`), `:67-78` (`brown_review_node`), `:81-87` (`brown_edit_node`)
- `code/app/graph.py:36-40` (`route_after_review`), `:43-57` (`build_blog_graph`), `:60-82` (`run_blog`)
- `code/app/core/schemas.py:49-52` (`CitationReport`), `:55-63` (`ArticleResult`)

**Concepts to look up:** `StateGraph.add_conditional_edges`, `Literal`, counters in state, `dict.get` with a default, `ArticleResult` (pydantic model).

**Concept questions before coding:**
1. Where is the edit cap enforced?
<details><summary>Answer key (tutor only)</summary>In `route_after_review`: if the review passed or `edits >= MAX_EDITS`, route to `citation_check`. The check is code, not prompt.</details>
2. Why does `brown_edit` only count, and not rewrite?
<details><summary>Answer key (tutor only)</summary>The rewrite happens in `brown_write`, which reads `feedback`. The edit node records the attempt and routes back, so the count is in one place.</details>
3. What is the worst-case count for one run?
<details><summary>Answer key (tutor only)</summary>Three writes, three reviews, two edits, and nine LLM calls in total with the three planner calls (DESIGN section 11).</details>

**Pseudocode:**
1. `route_after_review(state)`: if `state["review"].passed` or `edits >= MAX_EDITS`, return `"citation_check"`. Else return `"brown_edit"`.
2. `brown_write_node(deps)`: call `write_draft` with brief, style guide, sources, LLM and `feedback`. Trace `brown.write` with the edit count and character count only. Return `draft`.
3. `brown_review_node(deps)`: call `review_draft`. Trace `brown.review` with counts. Return `review` and `feedback` = issues joined by newlines.
4. `brown_edit_node(deps)`: increment `edits`, trace `brown.edit`, return `edits`.
5. `build_blog_graph(deps)`: add the five nodes. Edges: `START` to `nova_round`; conditional from `nova_round`; `brown_write` to `brown_review`; conditional from `brown_review`; `brown_edit` to `brown_write`; `citation_check` to `END`.
6. `run_blog(deps, topic, brief)`: build the graph, call `ainvoke` with the initial state, and build an `ArticleResult` from the final state with `.get` defaults.

**Learner writes:**
- The three Brown nodes and `route_after_review`.
- The full `build_blog_graph` with the temporary `END` mapping removed.
- `run_blog`.
- `CitationReport` and `ArticleResult`.

**Review checklist (tutor):**
1. The edit counter increments only in `brown_edit`.
2. `route_after_review` reads `review.passed`, not the draft text.
3. The stage 3.2 temporary `END` mapping is gone.
4. `run_blog` maps every `ArticleResult` field from state with defaults.
5. Trace attributes never include draft text.
6. `brown_edit` routes back to `brown_write`, not to `brown_review`.

**Common mistakes:**
1. `edits > MAX_EDITS`. This is an off-by-one, and the run makes three edits. The loop test counts `brown.edit` events and fails.
2. Incrementing `edits` in the review node. The count then includes passing reviews.
3. Forgetting the `brown_edit` to `brown_write` edge. The run ends after the first edit.

**Verify:** from the learner folder:
- `pytest tests/test_brown_review_loop.py -q` prints `2 passed`.
- `pytest tests/test_nova_rounds.py -q` prints `4 passed`.

**Known reference issues:**
- none beyond the graph-level note in stage 3.2. `test_nova_keeps_going_when_a_round_finds_no_trusted_hits` expects zero `brown.write` events, which only holds when the route after Nova goes to `citation_check`.

**Recall questions after the stage:**
<details><summary>Recall questions (tutor asks, learner answers first)</summary>

1. After the second edit and a failing review, where does the route go?
   Points: `citation_check`, with status `needs_work` from the final review.
2. What does `feedback` hold after a passing review?
   Points: an empty string, because the join of no issues is `""`.
3. How many LLM calls does the worst-case run make?
   Points: nine: three planner calls, three writes, three reviews.
</details>

**Done when:** `test_brown_review_loop.py` prints `2 passed` and `test_nova_rounds.py` prints `4 passed`.

### Phase 4 end

- **Evidence Ledger prompt:** ask the tutor to report *Ran & Passed* (6 tests across the two files), *Read statically* (prompt rules), and *Untested* (writer quality, which is a live check).
- **Senior interview questions:**
  1. How do you prove the Brown loop stops, and what is the worst-case cost?
  <details><summary>Answer hint</summary>Counters in state, the route rule, and a counting-tracer test. Worst case is three writes, three reviews and two edits (DESIGN section 13, Q2, the Brown half).</details>
  2. What is a sensible stop rule for an edit loop when the reviewer is also an LLM?
  <details><summary>Answer hint</summary>A hard cap on attempts, plus a status that records the failure. Do not treat a capped run as a pass.</details>
  3. How would you find out that the reviewer is too strict?
  <details><summary>Answer hint</summary>Sample passing and failing reviews, label them by hand, and measure the false-fail rate. Track `needs_work` on the eval set.</details>
  4. Why store the feedback in state and not in the chat history?
  <details><summary>Answer hint</summary>State is explicit and bounded. A growing message history adds cost on every call and is harder to test.</details>

---

## Phase 5: Citation check and result (extra)
Delivers: the citation regex and check, the `citation_check` node and the four statuses. Done when: `test_citations.py` passes (five tests, including the graph test).

Evidence Ledger prompt: ask the tutor to report *Ran & Passed* (the citation tests), *Read statically* (the regex), and *Untested* (live citation habits of the model).

### Stage 5.1: Citation regex and check

**Goal:** `check_citations` returns a `CitationReport` with 1-based indexes of uncited body paragraphs and any unknown ids.

**Files the learner creates or edits:** `app/tools/citations.py`.

**Reference:**
- `code/app/tools/citations.py:12` (`CITE_RE`)
- `code/app/tools/citations.py:15-18` (`split_body_paragraphs`)
- `code/app/tools/citations.py:21-33` (`check_citations`)
- `code/tests/test_citations.py:23-43` (clean, uncited, unknown, headings and empty)

**Concepts to look up:** `re.compile`, `re.split`, `re.findall`, `str.lstrip`, `str.startswith`, `set`, `sorted`.

**Concept questions before coding:**
1. Why are headings excluded from the body paragraphs?
<details><summary>Answer key (tutor only)</summary>A heading makes no claim, so requiring a citation would fail every article.</details>
2. Why does an empty draft fail the check?
<details><summary>Answer key (tutor only)</summary>Fail closed. No body paragraphs means nothing was written, so the report must not say ok.</details>
3. Why is the check given the set of valid ids?
<details><summary>Answer key (tutor only)</summary>The valid ids come from the Nova state. The LLM never decides which ids are real (DESIGN section 8).</details>

**Pseudocode:**
1. `CITE_RE` matches a single bracketed id: `[S` followed by digits and `]`, capturing the id.
2. `split_body_paragraphs(draft)`: split on blank lines, strip each block, drop empty blocks and blocks that start with `#`.
3. `check_citations(draft, source_ids)`: get the body paragraphs. If none, return `ok=False`.
4. For each paragraph, numbered from 1: find all ids. Add any id not in `source_ids` to the unknown set. If no id in the paragraph is valid, record its number.
5. Return `CitationReport(ok=not uncited and not unknown, uncited_paragraphs=..., unknown_ids=sorted(...))`.

**Learner writes:**
- `CITE_RE`.
- `split_body_paragraphs`.
- `check_citations` returning `CitationReport`.

**Review checklist (tutor):**
1. Paragraph indexes are 1-based and count body paragraphs only, so headings are removed before numbering.
2. An unknown id is reported even when the same paragraph also has a valid id.
3. An empty draft returns `ok=False`.
4. `unknown_ids` is sorted, so output is stable.
5. The module does no I/O and calls no LLM.
6. The regex accepts only `S` followed by digits.

**Common mistakes:**
1. Numbering before removing headings. The indexes then point at the wrong paragraph. The test with `# Title` catches it.
2. Stopping at the first valid id, which hides an unknown id in the same paragraph.
3. `[S1, S2]` inside one bracket. `CITE_RE` matches only `[S1]`, so this paragraph counts as uncited. The model may write this form, so check it in live runs.

**Verify:** `pytest tests/test_citations.py -q -k "not graph"`. Pass: `4 passed`. The file imports `app.graph` at line 7, so it cannot collect until `graph.py` exists (stage 4.2).

**Known reference issues:**
- `code/tests/test_citations.py:7` imports `app.graph`. The four pure tests cannot run before stage 4.2 is done.
- `code/app/tools/citations.py:12` matches only `[S1]` form. `[S1][S2]` works because each tag is found separately. `[S1, S2]` does not match and is reported as uncited. The reference does not mention this. Decide whether to accept the list form, and if so, extend the regex and add a test.

**Recall questions after the stage:**
<details><summary>Recall questions (tutor asks, learner answers first)</summary>

1. What does `split_body_paragraphs("# Title\n\nBody [S1].")` return?
   Points: `["Body [S1]."]`, the heading is dropped.
2. Why is an unknown id a failure even when a valid id is present?
   Points: the citation points to a source the run never found, so it cannot be checked.
3. What does the report return for an empty draft?
   Points: `ok=False`, with no paragraph indexes.
</details>

**Done when:** the four pure citation tests pass.

### Stage 5.2: citation_check node and ArticleResult

**Goal:** the `citation_check` node sets one of the four statuses, in the right order, and `ArticleResult` holds the result.

**Files the learner creates or edits:** `app/nodes.py` (`citation_check_node`), `app/core/schemas.py` (confirm `ArticleResult`), `app/graph.py` (confirm the edges from stage 4.2).

**Reference:**
- `code/app/nodes.py:90-108` (`citation_check_node`; status logic at 94-104)
- `code/app/core/schemas.py:55-63` (`ArticleResult`; status literal at 56)
- `code/tests/test_citations.py:46-53` (graph test: review passes, citation fails)

**Concepts to look up:** `typing.Literal` for status, `CitationReport(ok=False)`, `state.get`, the tracer event with a status field.

**Concept questions before coding:**
1. Why is `citation_failed` checked before `passed`?
<details><summary>Answer key (tutor only)</summary>A reviewer pass does not prove citations are valid. A draft with a bad citation must never be marked passed.</details>
2. Why is the no-sources case decided before the citation check?
<details><summary>Answer key (tutor only)</summary>With no sources nothing can be cited, so the check has nothing valid to compare against.</details>
3. What is the difference between `needs_work` and `citation_failed`?
<details><summary>Answer key (tutor only)</summary>`needs_work` means citations are fine but the reviewer still failed after the edit cap. `citation_failed` means a paragraph is uncited or a citation is unknown.</details>

**Pseudocode:**
1. Read `sources` and `draft` from state with defaults.
2. If there are no sources, set status `no_sources` and a `CitationReport(ok=False)`.
3. Else run `check_citations(draft, {s.id for s in sources})`. If not ok, status `citation_failed`. Else if `review` exists and passed, status `passed`. Else `needs_work`.
4. Trace `citation.check` with `ok`, `status` and the source count. No draft text.
5. Return `citations` and `status`.

**Learner writes:**
- `citation_check_node(deps)`.
- `ArticleResult` with the status literal, `draft`, `edits`, `review`, `citations`, `sources`, `rounds` and `queries`, with defaults.

**Review checklist (tutor):**
1. The status order is `no_sources`, then `citation_failed`, then `passed`, then `needs_work`.
2. The trace carries counts and status only.
3. `review` is read with `state.get`, so a missing review does not raise.
4. The `status` literal lists exactly the four statuses.
5. No branch skips `citation_check` before `END`.

**Common mistakes:**
1. Returning `passed` when the review passed but citations failed. Spot the `elif` order.
2. Reading `state["review"]` in the no-sources path, where no review exists. Use `.get`.
3. Forgetting that `ArticleResult.review` keeps only the final review. This matters for the metric in Phase 8.

**Verify:** `pytest tests/test_citations.py -q`. Pass: `5 passed`.

**Known reference issues:**
- `code/app/core/schemas.py:55-63`: `ArticleResult` keeps only the final review. The style-pass-before-first-edit metric in Phase 8 needs the first `brown.review` event. The reference has no such field.

**Recall questions after the stage:**
<details><summary>Recall questions (tutor asks, learner answers first)</summary>

1. Which status comes out when the review passes and a citation is unknown?
   Points: `citation_failed`.
2. Which status when there are no sources?
   Points: `no_sources`, and Brown never wrote.
3. Which status when citations are fine and the review failed after two edits?
   Points: `needs_work`.
</details>

**Done when:** `pytest tests/test_citations.py -q` prints `5 passed`.

### Phase 5 end

- **Evidence Ledger prompt:** ask the tutor to report *Ran & Passed* (five citation tests), *Read statically* (regex edge cases), and *Untested* (the model's live citation format).
- **Senior interview questions:**
  1. The editor reports that an article cites a real site that says the opposite. What fails, and where do you fix it?
  <details><summary>Answer hint</summary>The citation check tests presence, not truth. Fix the reviewer prompt and the allowlist, and add a live faithfulness eval that compares each claim with its excerpt (DESIGN section 13, Q4).</details>
  2. Why is citation presence a weak proof of faithfulness?
  <details><summary>Answer hint</summary>A tag can sit on a claim the source never made. Only a claim-to-excerpt comparison, by a rubric or a judge, tests that.</details>
  3. How do you handle the model writing `[S1, S2]` instead of `[S1][S2]`?
  <details><summary>Answer hint</summary>Name the choice: extend the regex and test it, or reject the form and say so in the reviewer prompt. Do not leave it to chance.</details>
  4. Where do you put a deterministic gate and where do you use an LLM judge?
  <details><summary>Answer hint</summary>Deterministic for structure and boundaries (ids, domains, counts). An LLM judge only for meaning, scored against a rubric and checked by hand.</details>

---

## Phase 6: Brown server, live search and optional fetch (extra)
Delivers: the Tavily client and factory, the Brown FastMCP server, and the optional httpx fetch. Done when: `test_config.py` and `test_mcp_wrappers.py` pass offline, and one live Tavily call and one live fetch return data.

Evidence Ledger prompt: ask the tutor to report *Ran & Passed* (the offline wrapper and config tests), *Read statically* (the adapter), and *Untested* (the live Tavily shape and the live fetch).

### Stage 6.1: Tavily client and factory

**Goal:** `TavilySearchClient.search` returns a list of `SearchHit`, and `get_search_client` fails fast on an unknown provider or a missing key.

**Files the learner creates or edits:** `app/search/tavily.py` (add the client class; `extract_results` and `to_hit` are already there), `app/search/factory.py`.

**Reference:**
- `code/app/search/tavily.py:36-42` (`TavilySearchClient`; `ainvoke` at line 41)
- `code/app/search/factory.py:10-18` (`get_search_client`; key check at 14-15; deferred import at 16)
- `code/tests/test_config.py:42-48` (the shape test, which now passes)

**Concepts to look up:** `langchain_tavily.TavilySearch`, `BaseTool.ainvoke` with a dict, `os.getenv`, the factory pattern, a deferred (function-level) import.

**Concept questions before coding:**
1. Why is the `TavilySearch` import inside the factory?
<details><summary>Answer key (tutor only)</summary>Code that only needs `SearchClient` can import `base.py` without the SDK installed. The reference does a deferred import in the factory, but `tavily.py` imports `langchain_tavily` at line 9, so the deferral only helps if `tavily.py` itself is not imported.</details>
2. Why does the adapter accept three result shapes and raise on others?
<details><summary>Answer key (tutor only)</summary>The return shape of `TavilySearch` called with a dict is unverified (ADR-002). A loud failure beats an empty result.</details>
3. Why does the key check live in the factory?
<details><summary>Answer key (tutor only)</summary>The factory is the one place that chooses a provider, so it can name the missing variable before any object exists.</details>

**Pseudocode:**
1. `TavilySearchClient.__init__`: build `TavilySearch()`.
2. `search(query, max_results)`: `payload = await self._tool.ainvoke({"query": query, "max_results": max_results})`. Return `[to_hit(item) for item in extract_results(payload)]`.
3. `get_search_client()`: read the provider (default `tavily`, lowercased). If not `tavily`, raise `ValueError` listing supported providers. If the key is missing, raise `ValueError` naming `TAVILY_API_KEY`. Import the client inside the function and return it.

**Learner writes:**
- `TavilySearchClient` with `__init__` and `search`.
- `get_search_client()`.

**Review checklist (tutor):**
1. The factory rejects an unknown provider and lists the supported ones.
2. The key error names `TAVILY_API_KEY` and never shows its value.
3. `search` returns `list[SearchHit]`, never a raw dict.
4. `max_results` is passed through.
5. Only `tavily.py` imports `TavilySearch`.
6. Live code is not in any pytest test.

**Common mistakes:**
1. Calling a sync `.invoke` inside `async def search`. It blocks the event loop. Use `ainvoke`.
2. Assuming the reply is always a dict. `extract_results` handles three shapes; check the one you get in the live call.
3. Reading the key in the client `__init__` instead of the factory. The error then comes later and names no provider.

**Verify:** `pytest tests/test_config.py -q`. Pass: `6 passed`. Live check, not pytest, with `TAVILY_API_KEY` set in `.env` and network on: a 5-line script that prints `type(payload)` and the keys of the first item. Record the shape in the ADR-002 evidence line.

**Known reference issues:**
- `code/app/search/tavily.py:40-42` assumes the `ainvoke` return shape. ADR-002 and the README list this as unverified. The live check above resolves it.
- `code/app/search/tavily.py:41` does not wrap Tavily errors. DESIGN section 9 promises a clear `ValueError`, but a network or auth error raises the SDK's own exception. Decide whether to wrap it.
- `code/tests/test_config.py` does not contain a test named `test_tavily_shape`. ADR-002, PHASES P6 and the README all name it as the live check, but no file defines it. The live script above fills that gap; name it in your ledger.
- `code/app/search/factory.py` reads env directly and does not call `load_dotenv`. It works only because `load_settings()` runs first. The same is true for the Brown server (stage 6.2).

**Recall questions after the stage:**
<details><summary>Recall questions (tutor asks, learner answers first)</summary>

1. Why use `ainvoke` and not `invoke` in `search`?
   Points: `search` is async; a sync call blocks the event loop.
2. What does the factory do with `SEARCH_PROVIDER=bing`?
   Points: raises `ValueError` listing the supported providers.
3. What must the live check print, and why?
   Points: the payload type and the first item's keys, so the shape decision in ADR-002 is backed by evidence.
</details>

**Done when:** `pytest tests/test_config.py -q` prints `6 passed`, and the live script shows a shape that `extract_results` accepts.

### Stage 6.2: Brown MCP server and wrapper tests

**Goal:** `brown_server.py` registers `write_draft` and `review_draft`, each a thin wrapper that returns a JSON-safe result, and the Brown cases of `test_mcp_wrappers.py` pass.

**Files the learner creates or edits:** `app/servers/brown_server.py`, `tests/test_mcp_wrappers.py` (Brown cases; the Nova cases come from stage 2.2).

**Reference:**
- `code/app/servers/brown_server.py:18` (`FastMCP("brown-writer")`)
- `code/app/servers/brown_server.py:21-26` (`_llm`, `_style_guide`)
- `code/app/servers/brown_server.py:29-39` (`write_draft`; returns `{"draft": text}`)
- `code/app/servers/brown_server.py:42-51` (`review_draft`; returns the dump)
- `code/app/servers/brown_server.py:54-55` (stdio entry point)
- `code/tests/test_mcp_wrappers.py:32-34`, `:41-42`, `:80-112` (Brown registration, decorator check, write and review parity)

**Concepts to look up:** FastMCP tool signatures with `dict[str, Any]`, `TrustedSource.model_validate`, `monkeypatch.setattr` on module functions, `dict` return from a tool.

**Concept questions before coding:**
1. Why are `_llm` and `_style_guide` functions and not module-level objects?
<details><summary>Answer key (tutor only)</summary>They build per call from the environment, so they are testable with `monkeypatch` and nothing reads the env at import.</details>
2. Why does `write_draft` return `{"draft": text}` and not a bare string?
<details><summary>Answer key (tutor only)</summary>An MCP tool result is a JSON object. The wrapper's shape is the contract; the parity test checks it.</details>
3. What stops the model from inventing a source id?
<details><summary>Answer key (tutor only)</summary>The citation check in the orchestrator compares ids with Nova's list, so an invented id fails there. The server does not decide validity (DESIGN section 8).</details>

**Pseudocode:**
1. `mcp = FastMCP("brown-writer")`.
2. `_llm()` returns `get_llm(max_tokens=1600)`. `_style_guide()` returns `load_style_guide(style_guide_path())`.
3. `write_draft(brief, sources, feedback="")`: validate each source dict into `TrustedSource`, await `writing.write_draft(...)`, return `{"draft": text}`.
4. `review_draft(draft, sources)`: validate sources, await `writing.review_draft(...)`, return `review.model_dump(mode="json")`.
5. Under `__main__`, run stdio.
6. Add the Brown cases to `tests/test_mcp_wrappers.py`.

**Learner writes:**
- `brown_server.py` with both tools, the two helpers and the entry point.
- Brown test cases in `tests/test_mcp_wrappers.py`, copied in shape from the reference.

**Review checklist (tutor):**
1. Both tools validate sources into `TrustedSource` before calling `writing`.
2. `_llm()` and `_style_guide()` run inside each call, not at import.
3. `write_draft` returns a dict with key `draft`.
4. `review_draft` returns `model_dump(mode="json")`.
5. Tool names are `write_draft` and `review_draft`.
6. The module loads `.env` before it reads env values (see the common mistake below).

**Common mistakes:**
1. The Brown server reads no `.env`. `load_dotenv` runs only in `config.load_settings()`, and the Brown server never calls it. Started by an MCP client with values only in `.env`, the first call fails with "STYLE_GUIDE_PATH is not set". Verify it: set the variables only in `.env`, start `python -m app.servers.brown_server`, and call `write_draft`. Fix: add a `load_env()` helper in `config.py` that calls `load_dotenv` only, and call it at the top of the Brown server and the Nova server.
2. Returning the draft string instead of `{"draft": ...}`. The parity test expects the dict.
3. Calling `get_llm()` at import time. The env may not be loaded, and the import then fails.

**Verify:** `pytest tests/test_mcp_wrappers.py -q`. Pass: `7 passed`. Then `python -c "import asyncio; from app.servers import brown_server as b; print(sorted(t.name for t in asyncio.run(b.mcp.list_tools())))"` prints `['review_draft', 'write_draft']`.

**Known reference issues:**
- `code/app/servers/brown_server.py` never loads `.env`. `code/app/config.py:39` calls `load_dotenv` only inside `load_settings()`, and `load_style_guide` and `get_llm` read `os.getenv` directly. Not in the reference README. Verified by reading the code; confirm by running it.
- `code/app/servers/brown_server.py:29` and `:42` rely on the same FastMCP decorator assumption as stage 2.2.
- `code/tests/test_mcp_wrappers.py:8` imports both servers at once, so the Nova cases also wait for this stage.

**Recall questions after the stage:**
<details><summary>Recall questions (tutor asks, learner answers first)</summary>

1. Why does the Brown server build the LLM inside `_llm()`?
   Points: env is read at call time; tests replace `_llm` with a scripted fake.
2. What does the parity test for `write_draft` compare?
   Points: the wrapper dict `{"draft": ...}` with the direct function's string wrapped the same way.
3. What is the Brown server's `.env` problem and how do you prove it?
   Points: `load_dotenv` is not called on that path; start the server with values only in `.env` and call a tool.
</details>

**Done when:** `pytest tests/test_mcp_wrappers.py -q` prints `7 passed`, and the tool list shows both Brown tools.

### Stage 6.3: Optional page fetch with httpx

**Goal:** `HttpxPageFetcher` fetches one allowlisted URL with no redirects, text content only, and a size cap. It is wired in only when `FETCH_ENABLED` is true.

**Files the learner creates or edits:** `app/fetch.py` (add `HttpxPageFetcher`), `app/graph.py` (`build_live_deps` fetcher line), `app/config.py` (confirm `fetch_enabled`).

**Reference:**
- `code/app/fetch.py:17-24` (`HttpxPageFetcher.__init__`), `:26-32` (`fetch_text`; content-type check at 30-31), `:34-35` (`aclose`)
- `code/app/config.py:29` and `:49` (`fetch_enabled`)
- `code/app/graph.py:94` (fetcher only when enabled)
- `code/app/tools/research.py:29-30` (fetch on kept hits only)
- `code/tests/test_nova_rounds.py:69-86` (fetch only kept hits)

**Concepts to look up:** `httpx.AsyncClient(timeout=..., follow_redirects=False, headers=...)`, `Response.raise_for_status`, `Response.headers.get`, `AsyncClient.aclose`, string slicing for the size cap.

**Concept questions before coding:**
1. Why `follow_redirects=False`?
<details><summary>Answer key (tutor only)</summary>A redirect can send the fetch to a host that is not on the allowlist. The allowlist check ran only on the original URL.</details>
2. Why only text content?
<details><summary>Answer key (tutor only)</summary>Binary responses cannot become useful excerpts. Limiting to text also limits what reaches the prompt.</details>
3. Why is fetch off by default?
<details><summary>Answer key (tutor only)</summary>Latency and untrusted text. DESIGN section 11 excludes it from the latency budget for that reason.</details>

**Pseudocode:**
1. `__init__(timeout_s=10.0, max_chars=4000)`: build the client with the timeout, no redirects, and a User-Agent header. Store `max_chars`.
2. `fetch_text(url)`: GET the URL. Raise on an error status. Read the content type. If it lacks `text/`, raise `ValueError` with the type. Return the text sliced to `max_chars`.
3. `aclose()`: close the client.
4. In `build_live_deps`: pass `HttpxPageFetcher()` only when `settings.fetch_enabled` is true, otherwise `None`.

**Learner writes:**
- `HttpxPageFetcher` with `__init__`, `fetch_text` and `aclose`.
- The conditional fetcher in `build_live_deps`.

**Review checklist (tutor):**
1. Redirects are not followed.
2. The content-type check runs before the body is returned.
3. The text is capped at `max_chars`.
4. Fetch runs only inside `research_round`, on kept hits.
5. A timeout is set on the client.
6. `aclose` exists and is called somewhere (the reference never calls it, see below).

**Common mistakes:**
1. Fetching every hit instead of the kept ones. The "only kept hits" test fails.
2. Using `requests`. AGENTS allows `httpx` for non-LLM REST calls. Use `httpx`.
3. Forgetting that the fetch repeats for the same URL in later rounds. This adds latency up to 15 fetches (see below).

**Verify:** `pytest tests/test_nova_rounds.py::test_research_round_fetches_only_kept_hits -q`. Pass: `1 passed`. Live, not pytest: set `FETCH_ENABLED=true` in `.env`, fetch one allowlisted URL, and print the first 200 characters of the excerpt.

**Known reference issues:**
- `code/app/nodes.py:43` passes the fetcher on every round. `research_round` fetches all kept hits from that round's search, and the same URL can come back in round 2 or 3. The reference README lists this as an open issue, and DESIGN section 11 counts up to 15 fetches in the worst case.
- `code/app/graph.py:94` builds `HttpxPageFetcher` and nothing closes it. The reference README lists this too. Close it in `run_blog` with `try` and `finally`, or at server shutdown.

**Recall questions after the stage:**
<details><summary>Recall questions (tutor asks, learner answers first)</summary>

1. Why does a redirect matter for the allowlist?
   Points: the allowlist check ran on the original host only; a redirect can reach any host.
2. What does `fetch_text` do with a PDF response?
   Points: raises `ValueError`, because the content type lacks `text/`.
3. When is the fetcher built in `build_live_deps`?
   Points: only when `FETCH_ENABLED` is true.
</details>

**Done when:** the fetch test prints `1 passed`, and a live fetch of one allowlisted URL returns text.

### Phase 6 end

- **Evidence Ledger prompt:** ask the tutor to report *Ran & Passed* (config and wrapper tests, fetch test), *Read statically* (the adapter and the factory), and *Untested* (live Tavily shape, live fetch, and the Brown `.env` problem until fixed).
- **Senior interview questions:**
  1. A search provider returns a new reply shape on Monday. What does the run do, and what do you change?
  <details><summary>Answer hint</summary>`extract_results` raises, and the run fails loudly rather than returning empty sources. Change the adapter and add the shape to its test. Quantify the risk in DESIGN section 12, Q1.</details>
  2. What is SSRF, and how does the fetch design reduce it?
  <details><summary>Answer hint</summary>Server-side request forgery: the server fetches a URL chosen by an attacker. The design fetches only allowlisted hits, does not follow redirects, and takes text only.</details>
  3. Why use MCP over stdio, and what does the transport hide?
  <details><summary>Answer hint</summary>Stdio needs no listener, so only the parent process can call the server. It hides process lifecycle and framing, which you must still test.</details>
  4. How would you pin dependencies after the first live run?
  <details><summary>Answer hint</summary>Pin exact versions in `requirements.txt` only after a live pass, as the file's own header says, and record the versions in the ledger.</details>

---

## Phase 7: Tracing adapter (extra)
Delivers: the real `AppInsightsTracer` exporter that replaces the stub, and event wiring that carries counts and ids only. Done when: the offline suite is still green, and one live run shows `nova.round` and `brown.review` events in App Insights.

Evidence Ledger prompt: ask the tutor to report *Ran & Passed* (the offline suite and the content-rule test), *Read statically* (the exporter setup), and *Untested* (the live App Insights event).

### Stage 7.1: Tracer protocol and the real exporter

**Goal:** `AppInsightsTracer.event` sends a span event with an allowlisted set of attributes, and the exporter is configured once.

**Files the learner creates or edits:** `app/core/tracing.py`.

**Reference:**
- `code/app/core/tracing.py:11-12` (`Tracer` Protocol)
- `code/app/core/tracing.py:15-17` (`NoopTracer`)
- `code/app/core/tracing.py:20-29` (`AppInsightsTracer`; stub body at line 29 raises `NotImplementedError`)
- `code/app/core/tracing.py:32-33` (`build_tracer`)

Note: the reference has no exporter. There is nothing to copy for this stage, only the stub's shape.

**Concepts to look up:** `typing.Protocol`, `azure.monitor.opentelemetry.configure_azure_monitor` (look up the current signature and the connection-string argument), `opentelemetry.trace.get_tracer`, a span's `add_event` (look up the current signature), an attribute allowlist.

**Concept questions before coding:**
1. Why a `Protocol` here?
<details><summary>Answer key (tutor only)</summary>The graph calls one method. The SDK stays in one file, so changing the backend changes one file (ADR-004).</details>
2. Why does the stub raise instead of logging?
<details><summary>Answer key (tutor only)</summary>A configured but unfinished run must not look like a success. The stub fails on the first event, on purpose.</details>
3. Which attributes are safe to send?
<details><summary>Answer key (tutor only)</summary>Ids, counts, status and URLs. Never draft text, the brief, or a snippet (ADR-004, DESIGN section 7).</details>

**Pseudocode:**
1. Keep the connection-string check in `AppInsightsTracer.__init__`. Store the string without printing it.
2. Configure the exporter once in `__init__` with the connection string (look up the current `configure_azure_monitor` call), then get a tracer.
3. In `event(name, attrs)`: keep only keys on an allowlist (for example `round`, `kept`, `dropped`, `total_sources`, `edit`, `edits`, `chars`, `passed`, `issues`, `ok`, `status`, `sources`). Start a span or add an event with the filtered attributes. Do not raise for a normal event.
4. `build_tracer` is unchanged: a blank string gives `NoopTracer`.

**Learner writes:**
- The exporter setup in `AppInsightsTracer.__init__`.
- The filtered `event` method.

**Review checklist (tutor):**
1. The connection string is not in any error message or `repr`.
2. `event` does not raise for a normal event.
3. Attributes pass through an allowlist, so the brief and draft cannot leak.
4. `NoopTracer` is still the default when the env value is empty.
5. The exporter is configured once, not in `event`.
6. Offline tests use `RecordingTracer`, never the exporter.

**Common mistakes:**
1. Configuring the exporter inside `event`. Each event then creates a new exporter. Spot any SDK setup call outside `__init__`.
2. Putting the connection string into an exception message.
3. Sending `attrs` without filtering. A later change to a node could then send draft text.

**Verify:** `pytest -q` from the learner folder, with no live keys set. Pass: the offline suite is still green. Live, not pytest: set `APPLICATIONINSIGHTS_CONNECTION_STRING` in `.env`, run one `run_blog` with the fake LLM, and look for the events in App Insights.

**Known reference issues:**
- `code/app/core/tracing.py:29` raises `NotImplementedError` on the first event whenever the connection string is set. A live run with App Insights configured fails at the first node until this stage is done. This is intended by ADR-004, not a bug.
- The reference has no exporter code, so Phase 7 has no reference implementation to compare against.

**Recall questions after the stage:**
<details><summary>Recall questions (tutor asks, learner answers first)</summary>

1. Why does `NoopTracer` exist?
   Points: it is the default, so tests and local runs need no App Insights.
2. Why filter attributes instead of trusting each node?
   Points: one allowlist guards every node; a future change cannot leak content.
3. Why does the exporter get configured in `__init__`?
   Points: configuring it per event creates repeated exporters and wastes resources.
</details>

**Done when:** the offline suite is green, and the live event appears in App Insights.

### Stage 7.2: Event wiring and the content rule

**Goal:** each node emits one named event with counts and ids, and a test proves that no event carries draft text.

**Files the learner creates or edits:** `app/nodes.py` (confirm the event calls), `tests/test_tracing.py` (new file, the learner writes it).

**Reference:**
- `code/app/nodes.py:46-49` (`nova.round`), `:61` (`brown.write`), `:72-75` (`brown.review`), `:84` (`brown.edit`), `:105` (`citation.check`)
- `code/tests/fakes.py:72-80` (`RecordingTracer` with `count`)

**Concepts to look up:** `RecordingTracer.events` and `count`, event names as strings, `dict` copies in the recorder.

**Concept questions before coding:**
1. Why count events in tests instead of reading logs?
<details><summary>Answer key (tutor only)</summary>Event counts prove the loop bounds from outside the code, without parsing text.</details>
2. Why send `chars` for a draft and not the text?
<details><summary>Answer key (tutor only)</summary>A length is enough to debug, and the text may carry sensitive or copyrighted content.</details>
3. Which event proves the edit cap in production?
<details><summary>Answer key (tutor only)</summary>`brown.edit`, with its `edits` attribute, which the cap limits to two.</details>

**Pseudocode:**
1. For each node, confirm exactly one event with the fixed name from the reference list.
2. Confirm each attribute is a count, an id, a status or a boolean.
3. Write `tests/test_tracing.py` with one test: build deps with `make_deps` from the learner's fakes, run one full loop with a `RecordingTracer`, then walk every recorded attribute value and assert that none is longer than 200 characters and none equals the draft text.
4. A second test: each event name appears at least once in a full run.

**Learner writes:**
- The confirmed event calls in `nodes.py`.
- `tests/test_tracing.py` with the two tests above.

**Review checklist (tutor):**
1. Each node emits exactly one event.
2. `brown.write` uses `chars`, not text.
3. `citation.check` includes `status`.
4. The content-rule test checks every attribute value, not just one key.
5. The event names match the names used in the Phase 3 to 5 tests exactly.

**Common mistakes:**
1. A typo in an event name. The `count` call returns 0 and no test fails loudly. Compare the names against the reference.
2. Emitting `nova.round` before `merge_sources`, so the `total_sources` count is stale.
3. An f-string that logs the brief into an attribute.

**Verify:** `pytest tests/test_tracing.py -q` then `pytest -q`. Pass: the tracing file passes and the whole offline suite is green.

**Known reference issues:**
- `code/app/core/schemas.py:59` (`ArticleResult.review`) keeps only the final review, because `code/app/graph.py:73-79` builds it from the final state. The per-edit style check needs the `brown.review` events, so keep the `passed` attribute on those events.

**Recall questions after the stage:**
<details><summary>Recall questions (tutor asks, learner answers first)</summary>

1. Which event carries the number of kept sources?
   Points: `nova.round`, with `kept` and `total_sources`.
2. What does the content-rule test check?
   Points: that no attribute value holds draft text or exceeds the length limit.
3. Why use `RecordingTracer.count` in the loop tests?
   Points: the counts prove the loop bounds from the outside.
</details>

**Done when:** `pytest tests/test_tracing.py -q` passes and no event carries draft text.

### Phase 7 end

- **Evidence Ledger prompt:** ask the tutor to report *Ran & Passed* (offline suite and tracing tests), *Read statically* (the exporter setup), and *Untested* (the App Insights events, live).
- **Senior interview questions:**
  1. What do you log about an LLM call, and what must you never log?
  <details><summary>Answer hint</summary>Log ids, counts, status and durations. Never log prompts, drafts, the brief or any secret (ADR-004).</details>
  2. How would you sample traces for 1,000 articles a day?
  <details><summary>Answer hint</summary>Head-based sampling at the exporter, with all error traces kept. Name the rate and the cost it saves. Look up the sampler option in the SDK.</details>
  3. How do you tie a trace to an article without storing the article?
  <details><summary>Answer hint</summary>Attach a run id, not the content. The article stays in the run's state and the trace points to the run.</details>
  4. Why App Insights here and not Opik?
  <details><summary>Answer hint</summary>ADR-004: the learner's Azure priority. The `Tracer` protocol keeps either backend possible.</details>

---

## Phase 8: Live evals (extra)
Delivers: ten fictional briefs, an eval runner, and a metrics table with measured numbers. Done when: the report shows citation coverage, trusted-source precision, the style-pass count against the target of 8 of 10, p95 latency and cost per article, with the as-of date.

Evidence Ledger prompt: ask the tutor to report *Ran & Passed* (the offline runner check and the metric functions), *Read statically* (the rubric), and *Untested* (every live number until the live run is done).

### Stage 8.1: Fictional briefs and the eval runner

**Goal:** ten fictional brief files exist, and a runner calls `run_blog` on each one and writes one JSON record per brief.

**Files the learner creates or edits:** `tests/fixtures/briefs/` (ten brief files, the learner writes them, each labelled fictional), `eval_run.py` (at the learner folder root).

**Reference:**
- `code/tests/fixtures/brief.md:1-6` (the brief format and the fictional label)
- `code/README.md:48-58` (the live-run snippet to adapt)
- `code/app/graph.py:85-95` (`build_live_deps`, called once by the runner)

The reference has no runner and only one brief. Everything in this stage is new.

**Concepts to look up:** `asyncio.run`, `time.perf_counter`, `json.dumps`, `pathlib.Path.glob`, `ArticleResult` fields.

**Concept questions before coding:**
1. Why is ten briefs too few for a stable p95?
<details><summary>Answer key (tutor only)</summary>A 95th percentile from ten samples is the second-slowest run. A few slow runs move it a lot. Use thirty or more for a stable tail.</details>
2. Why label each brief fictional inside the file?
<details><summary>Answer key (tutor only)</summary>No real company, person or confidential data goes into the eval set, and the label survives if the file is copied.</details>
3. Why time each `run_blog` call and not each LLM call?
<details><summary>Answer key (tutor only)</summary>The DESIGN target is end-to-end latency per article, so the runner measures the whole call.</details>

**Pseudocode:**
1. Write ten brief files, each with a fictional topic, a short brief, and a line saying it is fictional.
2. `eval_run.py`: an async `main()`. Call `build_live_deps()` once. Glob the brief files in sorted order.
3. For each file: start a `perf_counter`, `await run_blog(deps, topic, brief)`, stop the timer. Append a record with the file name, status, edits, source count, rounds and latency.
4. On an exception for one brief, record the error text and continue. Count the failures at the end.
5. Write the records to a JSON file under a results folder, and print the count only.

**Learner writes:**
- Ten brief files under `tests/fixtures/briefs/`.
- `eval_run.py` with the steps above.

**Review checklist (tutor):**
1. Each brief says it is fictional inside the file.
2. `build_live_deps()` runs once, outside the loop.
3. Latency is measured around `run_blog` only.
4. Records are written to a JSON file, not only printed.
5. A failed brief is recorded and counted, not skipped silently.
6. No API key is printed.

**Common mistakes:**
1. `time.time()` for latency. The wall clock can jump. Use `perf_counter`.
2. Running all ten briefs concurrently and then blaming the model for latency. DESIGN section 11 assumes sequential runs.
3. Swallowing the exception without recording it. The metrics then look better than the run was.

**Verify:** offline first. With `FakeListChatModel` and the reference fake search (or the learner's copy), run the runner and check that ten records are written. Then live: `python eval_run.py` with keys in `.env`. Pass: ten records and a failure count.

**Known reference issues:**
- The reference has no eval runner and only one brief. The PHASES P8 row says ten briefs are written in Phase 8, so this is new work.
- `code/app/graph.py:90` and `code/app/servers/brown_server.py:22` set `max_tokens=1600`. Record `finish_reason` or the draft's last character in each record, so a cut-off draft shows up in the eval.

**Recall questions after the stage:**
<details><summary>Recall questions (tutor asks, learner answers first)</summary>

1. Why call `build_live_deps()` once?
   Points: it builds clients and loads settings; once per run is enough and avoids repeated env reads.
2. Why keep failed briefs in the results?
   Points: a silent skip hides failures and inflates the metrics.
3. Which timer do you use and why?
   Points: `perf_counter`, a monotonic clock that does not jump.
</details>

**Done when:** ten brief files exist and the offline run writes ten records.

### Stage 8.2: Metrics and the report

**Goal:** the runner computes citation coverage, trusted-source precision, style pass before the first edit, p95 latency and cost per article, and writes them into a metrics table.

**Files the learner creates or edits:** `eval_run.py` (metric functions), `README.md` (metrics table with the as-of date).

**Reference:**
- `code/app/tools/citations.py:15-33` (`split_body_paragraphs`, `check_citations`, for coverage)
- `code/app/tools/trusted.py:16-19` (`host_allowed`, for precision)
- `code/app/core/tracing.py:11-17` (the Tracer protocol and `NoopTracer`, to record `brown.review` events)
- `excersices/AWS-Capstone-Projects/p20-nova-brown-blog-writer/docs/DESIGN.md` section 10 (metric list) and section 2 (targets)

**Concepts to look up:** the sorted-index p95 formula (`ceil(0.95 * n) - 1`), `math.ceil`, `AIMessage.usage_metadata` (look up the field names for input and output tokens), the current Azure price sheet for the deployed model.

**Concept questions before coding:**
1. Why is trusted precision a metric if the filter is deterministic?
<details><summary>Answer key (tutor only)</summary>It guards against regressions: a config change, a new adapter or a shape change can let an untrusted host through. It should read 100%, and anything less is a bug.</details>
2. What is the difference between citation coverage and faithfulness?
<details><summary>Answer key (tutor only)</summary>Coverage checks that a valid tag is present. Faithfulness checks that the claim matches the source (DESIGN section 12, Q4). Only the second is a quality measure.</details>
3. Why report p95 and not the average?
<details><summary>Answer key (tutor only)</summary>The user waits for the slow tail, and the target is p95 under 60 seconds.</details>

**Pseudocode:**
1. Coverage: for each draft, count body paragraphs that have a valid id, divided by all body paragraphs. Use the citation functions.
2. Trusted precision: for each run, count sources whose host passes `host_allowed`, divided by all sources.
3. Style pass before first edit: from the recorded `brown.review` events, take the first review per run and count the runs where it passed. Do not use `ArticleResult.review`, which is the final review.
4. p95: sort the latencies, take index `ceil(0.95 * n) - 1`.
5. Cost: multiply input and output tokens from the model response by the price per token for the deployed model, and print the price date.
6. Write a table with measured value, target and status beside each metric.

**Learner writes:**
- Metric functions in `eval_run.py`.
- The metrics table in `README.md`, with measured numbers and the as-of date.

**Review checklist (tutor):**
1. The p95 index works for fewer than 20 runs and does not crash.
2. The style pass uses the first `brown.review` event, not the last.
3. Cost uses token counts from the model response, not a word-count estimate, and states the price and its date.
4. Coverage uses body paragraphs as the denominator.
5. The table labels each number as measured or estimate.
6. Each measured value sits next to its target.

**Common mistakes:**
1. Averaging the latencies and calling the result p95.
2. Using `ArticleResult.review` for the first-pass style count. It holds the final review only.
3. Quoting the DESIGN section 11 estimate as a measurement. Mark it "estimate" until the live run replaces it.

**Verify:** offline: feed three hand-made records into the metric functions and check the numbers by hand. Live: `python eval_run.py`, then read the metrics table. Pass: all five numbers are present with the date, and the target sits beside each.

**Known reference issues:**
- DESIGN section 11 estimates about 40 to 77 seconds per article, and the p95 target is 60 seconds. The live number may miss the target. Report the miss and do not change the target to fit.
- `code/app/nodes.py:43` and `code/app/graph.py:94` affect latency when fetch is on, because the fetch repeats across rounds (stage 6.3).

**Recall questions after the stage:**
<details><summary>Recall questions (tutor asks, learner answers first)</summary>

1. Which review does the style-pass count use, and why?
   Points: the first `brown.review` per run, because the target is "passes before the first edit".
2. How do you compute the p95 index?
   Points: sort, then take `ceil(0.95 * n) - 1`.
3. What does trusted precision of 100% prove?
   Points: every source passed the host check; it does not prove the sources are accurate.
</details>

**Done when:** the README metrics table holds measured values for all five metrics, with the as-of date.

### Phase 8 end

- **Evidence Ledger prompt:** ask the tutor to report *Ran & Passed* (offline metric checks), *Read statically* (the rubric), and *Untested* (every live number, until the live run).
- **Senior interview questions:**
  1. The p95 is 72 seconds against a 60-second target. What do you change first?
  <details><summary>Answer hint</summary>Measure per step first. The rounds depend on each other, so you cannot parallelize them. Options: a shorter writer output, a smaller planner prompt, and keeping fetch off. Name the one you would try first and why.</details>
  2. How do you know the style rubric is not drifting between runs?
  <details><summary>Answer hint</summary>Fix a golden set, score it on each prompt change, and compare the scores with the last run. A change without a score is a guess.</details>
  3. Why measure the style pass before the first edit?
  <details><summary>Answer hint</summary>It shows whether the writer gets it right unaided. A high pass after edits can hide a weak writer that the edit loop papers over.</details>
  4. What is a golden set, and how do you refresh it?
  <details><summary>Answer hint</summary>A fixed set of briefs with reviewed reference outputs. Refresh it when the style guide or the sources change, and version it so old scores stay comparable.</details>

---

## Phase 9: Ship and retro
Delivers: a final README with setup, tests, known limits and the evidence ledger, ADRs checked against the code, and a retro note. Done when: four interview questions are answered and critiqued, and the ledger lists what ran.

Evidence Ledger prompt: ask the tutor to report *Ran & Passed* (the final offline suite count), *Read statically* (the ADRs), and *Untested* (the live numbers and any open item).

### Stage 9.1: README, ADRs and the evidence ledger

**Goal:** the README describes what was run and what was not, and each ADR's evidence line matches a real test or a real live step.

**Files the learner creates or edits:** `README.md`, `docs/adr/ADR-001-azure-chat-model-via-get-llm.md` to `ADR-006` (status and evidence lines only).

**Reference:**
- `code/README.md:66-72` (known limits), `:74-79` (verify on first install), `:81-85` (evidence ledger), `:87-102` (review pass and open issues)
- `excersices/AWS-Capstone-Projects/p20-nova-brown-blog-writer/docs/adr/` ADR-001 to ADR-006 (each has a Status line and an Evidence line; read them for the wording)

**Concepts to look up:** the ADR template (Context, Decision, Alternatives, Consequences, Evidence), the three ledger categories.

**Concept questions before coding:**
1. What is the difference between "read statically" and "ran and passed"?
<details><summary>Answer key (tutor only)</summary>Reading code shows the intent. Only a run shows behaviour. A claim about behaviour needs a run to count as evidence.</details>
2. Why keep the "verify on first install" list?
<details><summary>Answer key (tutor only)</summary>Names written from memory must be checked before anyone trusts them. Removing the list hides the risk.</details>
3. When is an ADR out of date?
<details><summary>Answer key (tutor only)</summary>When the code no longer follows its decision and the status still says accepted. ADR-004's stub status changes once Phase 7 lands.</details>

**Pseudocode:**
1. List each ADR, its decision and its evidence line.
2. For each evidence line, check that the named test exists and that the live step ran. Update the status and the line.
3. Write the README sections: setup, offline tests with the passing count, known limits (every item from this file's known-issue lists that still applies), and the ledger with three lists.
4. Search the markdown files for real values of secret variables and keep only placeholders.

**Learner writes:**
- The README sections above.
- Updated Status and Evidence lines in the ADRs that changed.

**Review checklist (tutor):**
1. The ledger lists each claim under exactly one of the three categories.
2. Every ADR evidence line names a test that exists, or a live step that ran.
3. No ADR says accepted for an approach the code no longer uses.
4. Known limits include the reference issues that remain (for example the fetch repeat and the `[S1, S2]` form).
5. No real secret value appears in any markdown file.
6. The top-level open items for P20 (Tavily shapes and import paths from memory) stay in the README.

**Common mistakes:**
1. Writing "tested" for a live step that never ran.
2. Dropping the fetch-repeat issue because it is annoying.
3. Pasting a key into the setup section. Keep names and placeholders only.

**Verify:** from the learner folder, `pytest -q` and record the count in the README. Then run `grep -rn "AZURE_API_KEY=" --include="*.md" .` and check that each hit shows a placeholder only.

**Known reference issues:**
- `code/README.md` "Review pass" says the Tavily shape and the FastMCP decorator are "not read from source". Keep that wording until the live check is done.
- `excersices/AWS-Capstone-Projects/README.md` open items for P20 say the Tavily reply shape and the LangGraph and langchain-tavily import paths come from memory. Keep that in the learner README.

**Recall questions after the stage:**
<details><summary>Recall questions (tutor asks, learner answers first)</summary>

1. Which ledger category does an unrun live check belong to?
   Points: *Untested*.
2. What must an ADR's evidence line name?
   Points: a test that exists, or a live step that ran.
3. Why check the markdown for secret values?
   Points: documentation is committed and shared; a real key there is a leak.
</details>

**Done when:** the README and the ADR evidence lines match what actually ran.

### Stage 9.2: Retro and interview answers

**Goal:** a short retro note answers the four senior interview questions, with each answer critiqued against the code.

**Files the learner creates or edits:** `docs/RETRO.md` (the learner writes it).

**Reference:**
- `excersices/AWS-Capstone-Projects/p20-nova-brown-blog-writer/docs/DESIGN.md:208-217` (the four senior questions with hints, to answer in the learner's own words)

**Concepts to look up:** retro format (what worked, what broke, what changes, the numbers), a critique with a file and a function.

**Concept questions before coding:**
1. Which number surprised you, and why?
<details><summary>Answer key (tutor only)</summary>Any honest number with a reason. Accept a surprise that the learner can explain from the code.</details>
2. What would you cut to reach the 60-second target?
<details><summary>Answer key (tutor only)</summary>A specific step with its measured cost, for example writer tokens or fetch. A vague answer means the metrics were not read.</details>
3. Which ADR would you reverse?
<details><summary>Answer key (tutor only)</summary>Any honest choice with a reason. For example ADR-006 if the planner fails often in live runs.</details>

**Pseudocode:**
1. Answer the four DESIGN section 13 questions in your own words, without looking at the hints.
2. For each answer, name one file and one function that prove it.
3. For each answer, write one weakness you found.
4. Add a "what ran" section that repeats the ledger counts.

**Learner writes:**
- `docs/RETRO.md` with four answers, each with a file and function reference and a one-line critique.
- A short "what ran" section.

**Review checklist (tutor):**
1. Each answer names a file and a function.
2. Each answer says what was not run.
3. Each critique names one real weakness.
4. No answer claims production readiness without a live run.
5. The numbers match the eval report from stage 8.2.

**Common mistakes:**
1. Answering from the design doc and not from the code.
2. Hiding the untested Tavily shape.
3. Claiming faithfulness from citation presence alone.

**Verify:** `grep -c "^## " docs/RETRO.md` shows at least five headings (four answers and what ran). Read each answer against the ledger.

**Known reference issues:**
- none beyond those already listed in the ledger for this project.

**Recall questions after the stage:**
<details><summary>Recall questions (tutor asks, learner answers first)</summary>

1. What must each retro answer name?
   Points: a file and a function, and what was not run.
2. What is the difference between an answer and a critique?
   Points: the answer says what the code does; the critique names where it fails.
3. Why must the numbers match the eval report?
   Points: a retro that disagrees with the measured numbers is not evidence.
</details>

**Done when:** `docs/RETRO.md` has four reviewed answers and the tutor has critiqued each one.

### Phase 9 end

- **Evidence Ledger prompt:** ask the tutor to report *Ran & Passed* (final offline suite), *Read statically* (ADRs and README), and *Untested* (the live numbers and the open items).
- **Senior interview questions:**
  1. Walk the ledger: which claim in your README is the weakest?
  <details><summary>Answer hint</summary>Name the claim that rests on a live step not yet run, usually the Tavily shape or the p95. Say what run would settle it.</details>
  2. The content lead says the tone is off. Do you change the prompt, the style guide or the reviewer?
  <details><summary>Answer hint</summary>Find out which one is wrong by checking the style-pass metric and a sample of drafts first. Change the rule that caused it, then re-run the golden set.</details>
  3. What would you need before this runs without a human edit?
  <details><summary>Answer hint</summary>A passing style rate over the golden set, a faithfulness eval, a measured p95 under target, and a named owner for the allowlist.</details>
  4. How would you move search from Tavily to Azure AI Search without touching the graph?
  <details><summary>Answer hint</summary>Add one adapter that implements `SearchClient`, switch it in the factory, and keep `to_hit`-style normalization in the adapter. The graph only sees `SearchHit` (ADR-002, DESIGN D2).</details>

---
