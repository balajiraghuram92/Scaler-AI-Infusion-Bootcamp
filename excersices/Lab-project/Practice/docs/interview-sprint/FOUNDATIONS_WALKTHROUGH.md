# Foundations walkthrough: `issue_intel` and `localizer` (non-AI part)

What each script does, what it outputs, what it depends on, and which Python libraries it uses and why.
Built 9 Dec 2026, commit `8fcce51`. 86 offline tests (32 + 54). Synthetic names only.

---

## Part 1: `api/bots/issue_intel/` (backporting automation)

### The one-sentence story
A fix lands on `main`. For each older release branch, the system finds where the same function lives there (even if it was renamed or moved), proves the bug exists on that branch, applies the fix, proves the bug is gone, and stops for a human to approve.

### Dependency map (who imports whom)

```
repo_fixture.py ──uses──► gitops.GIT_IDENTITY          (test data only)

branch_select.py      (no project imports: pure function)
ast_map.py            (no project imports: pure function)
schemas.py            (no project imports: Pydantic models)
gitops.py             (no project imports: wraps the git and pytest CLIs)
          │
          ▼
backport.py  ◄── ast_map, gitops, schemas      (the engine)
          │
          ▼
state.py  ──►  graph.py  ◄── backport, branch_select, gitops, schemas   (LangGraph wrapper)

mcp_servers/jira_server.py   ◄── fixtures/jira.json    (standalone; used by II2 triage later)
mcp_servers/slack_server.py  ◄── fixtures/slack.json
```

The bottom layer (`branch_select`, `ast_map`, `schemas`, `gitops`) is pure or I/O-only and has no project imports, so each piece is unit-tested alone. `backport.py` composes them, and `graph.py` only orchestrates.

### Script by script

| Script | What it does | Input → Output | Python libs and why |
|---|---|---|---|
| `repo_fixture.py` | Builds a real throwaway git repo for tests: `main` has the fix commit "ACME-123: round once on the total" plus its regression test. `release/2022.3` has the same layout (the fix cherry-picks cleanly). `release/2021.3` has the function **renamed** to `calc_invoice_total` and **moved** to `acme_engine/legacy/billing_legacy.py` (the fix conflicts). | `root: Path` → `AcmeRepo` (paths + fix sha) | `subprocess` (drive real `git`; a real repo beats a mock because cherry-pick conflicts are real), `dataclasses` (small immutable result), `pathlib`, `os` |
| `gitops.py` | A thin, typed wrapper over the `git` and `pytest` CLIs: `run_git`, `list_branches`, `read_python_files(ref)` (reads files at a branch without checking out), `start_work_branch` (`checkout -B backport/ACME-123-<version>`), `cherry_pick` (`-x` so the commit message records the source sha), `abort_cherry_pick`, `commit_all`, `branch_diff`, `show_patch`, `run_tests(*paths)` with a 60 s timeout. | git args → `CompletedProcess`; `cherry_pick` → `CherryPickResult(status="clean"/"conflict", conflicted_files)`; `run_tests` → `TestRun(passed, returncode, output_tail)` | `subprocess` with `capture_output`, `text`, `timeout` (a hung test can't hang the agent), `sys.executable` (runs pytest with the same interpreter), `typing.Literal` (status can only be "clean" or "conflict"), frozen `dataclasses` |
| `branch_select.py` | Picks which release branches get the backport: the branch must exist, be in the affected versions, and not be end-of-life. Newest first. `main` is never a target. Accepts `2022.3` or `release/2022.3`. **PATCH-POINT II1-a** (line 26). | `(affected_versions, branches, eol)` → `["release/2022.3", "release/2021.3"]` | Stdlib only. Sorts by a tuple of ints (`_version_key`) so `2021.10 > 2021.9`; a string sort would get this wrong |
| `ast_map.py` | Finds the **counterpart** of the fixed function on an old branch. Step 1: exact name match (score 1.0). Step 2: if none, **structural match**. Each function's AST has names, constants, annotations and docstrings erased (`_Normaliser`), leaving only its shape. The shapes are compared with `difflib.SequenceMatcher`, and the best match at or above `SIMILARITY_THRESHOLD = 0.6` wins. **PATCH-POINT II1-b** (line 13). | `(fn_name, fn_source, {path: source})` → `Match(path, name, lineno, score, reason)` or `None` | `ast` (parse, `NodeTransformer`, `dump`; matches by structure, which survives renames), `difflib` (similarity ratio of the normalised dumps), `copy.deepcopy` (the transformer mutates nodes, so it works on a copy), `hashlib` (`shape_hash` for fast exact-shape checks), `textwrap.dedent` (parses an indented snippet) |
| `schemas.py` | The result contracts. `BackportOutcome` is `clean`, `adapted` or `needs_human`. `BranchResult` holds the outcome, reason, diff, `tests_passed`, `bug_reproduced` and `regression_passes`. `PRRecord` is one PR-style record awaiting the code owner. | → Pydantic models, serialised with `model_dump(mode="json")` for LangGraph state | `pydantic` (validation plus JSON-safe dumps for the checkpointer and the API), `enum.StrEnum` (outcomes serialise as plain strings) |
| `backport.py` | **The engine.** Once per fix: `locate_fixed_function` reads the fix's `-U0` diff hunk headers (regex) and finds which function's pre-fix lines were touched; `added_test_source` extracts the test functions the fix added; `show_patch` gets the patch. Then, per branch, `_backport_one`: 1) work branch → 2) `find_counterpart` → 3) `port_regression_test` (rewrites the import path and function name) → 4) run the test **before** the fix, which **must fail** or the result is `needs_human` ("did not reproduce") → 5) cherry-pick, or on conflict abort and call the **adapter** → 6) `_finish`: commit the ported test, run it alone (must pass), run the full suite, classify. | `(repo, fix_sha, targets, adapter)` → `list[BranchResult]` | `ast` (find the touched function, extract test functions, `get_source_segment`, `ast.parse` as a fail-fast check on the rewritten test), `re` (hunk headers `@@ -a,b +`), `collections.abc.Callable` (the adapter is an injected function, so the fake and the LLM are swappable), `pathlib` |
| `state.py` | `BackportState` TypedDict: repo_path, fix_sha, affected_versions, eol, targets, results, pr_records, approval. | the graph's state schema | `typing.TypedDict` with `total=False` (what LangGraph expects; keys fill in as nodes run) |
| `graph.py` | `build_backport_graph(adapter, checkpointer)`: `START → select_branches → backport_each → approval → END`. `approval` builds the PR records (pure computation) and then calls `interrupt()`, so the run pauses until a human resumes it with a decision. No side effects sit above the interrupt, because the node re-runs from the top on resume. | state → final state with `results`, `pr_records`, `approval` | `langgraph` (`StateGraph`, `START/END`, `interrupt`, `BaseCheckpointSaver`; a pause/resume needs a checkpointer: `MemorySaver` in tests, Postgres later) |
| `mcp_servers/jira_server.py` | A read-only dummy Jira over MCP: `search_issues(query)` and `get_issue(key)`, reading `fixtures/jira.json`. | tool calls → issue dicts | `mcp.server.fastmcp.FastMCP` (`@mcp.tool()` turns a typed function into an MCP tool with a JSON schema), `json` |
| `mcp_servers/slack_server.py` | A read-only dummy Slack: `search_messages(query)` and `get_thread(id)`. | tool calls → message dicts | same as above |

### What runs end to end (on the fixture)
- `release/2022.3`: the counterpart is found by exact name → the bug reproduces → the cherry-pick is clean → the regression passes → the suite is green → **clean**.
- `release/2021.3`: there is no exact name, so the structural match finds `legacy/billing_legacy.py::calc_invoice_total` → the bug reproduces → the cherry-pick **conflicts** → the adapter runs → the regression passes → **adapted**. If the adapter declines or returns the file unchanged, the result is **needs_human**.
- Then `interrupt()` stops with one PR record per branch.

### Honest limits (say these before an interviewer finds them)
- `port_regression_test` renames `compute_invoice_total` with a hard-coded regex. That's fixture-specific; the real system would rename from the `Match`.
- Only the **first** changed function is backported.
- The adapter in tests is a deterministic fake. The LLM adapter is **II1-c, not built yet**.
- `commit_all` uses `git add -A`, but only inside the throwaway fixture repo.
- The graph nodes are synchronous; that's fine for a CLI or prototype, but they'd need `asyncio.to_thread` inside FastAPI.

---

## Part 2: `api/bots/localizer/` (3-pass localization)

### The one-sentence story
An English UI string is masked so machine translation can't break placeholders or tags. Pass 1 is the Azure Translator draft plus 12 rule-based validators. Pass 2 is a small model scoring 1–5. Pass 3 is a big batch model scoring 1–5. Any validator error caps a score at 2, and nothing counts as done until pass 3 has scored it.

### Dependency map

```
hashing.py  ◄── models.py                     (source_hash on each SourceString)
syntax.py   ◄── masking.py, validators.py, translator_client.py
models.py   ◄── validators, scoring, batching, pipeline
scoring.py  ◄── batching.py (BatchScorer), pipeline.py (DraftScanner)
masking.py, validators.py, translator_client.py, batching.py
          │
          ▼
pipeline.py   (composes all of the above)
calibration.py, exporters.py   (standalone; used after the pipeline runs)
```

### Script by script

| Script | What it does | Input → Output | Python libs and why |
|---|---|---|---|
| `hashing.py` | `source_hash` = sha256 of the **NFC-normalised** text; `is_stale` checks whether a translation was made from an older source. | text → hex digest; `(hash, current)` → bool | `hashlib`, `unicodedata.normalize("NFC")` (the same visible text in two Unicode forms must hash the same) |
| `models.py` | All the data shapes. `ItemState` (new → mt_done → scanned → batch_pending → scored → approved / returned / needs_human), `Issue` (code, severity error/warning), `SourceString` (key, text, max_length, source_hash), `Draft`, `ScanResult`, `PassResult`, `BatchItem`, `ItemResult` (the mutable per-string state), `Glossary`, `GoldenItem`/`GoldenSet`, plus fixture loaders. | JSON fixtures → validated models | `pydantic` (`BaseModel`, `Field`, `ConfigDict(frozen=True)` for immutable issues, `model_validator` to fill in `source_hash`), `enum.StrEnum`, `typing.Literal`, `json`, `pathlib` |
| `syntax.py` | Low-level parsing helpers: the HTML tag regex, ICU heads (`{count, plural, ...}`), brace balance and matching, `parse_icu`, `check_icu`, `icu_depth` (nesting level), `visible_text` (text without tags or ICU). | string → spans, args, depth, errors | `re` (compiled patterns), `dataclasses` (`IcuArg`), `collections.abc.Iterator`. Hand-written instead of an ICU library so there's no native dependency and each error message is exact |
| `masking.py` | `mask` turns each placeholder, tag or ICU block into `<span class="notranslate" id="m0">…</span>` and escapes the rest as HTML. `unmask` puts the originals back and raises `MaskParityError` if any id is **missing, duplicated or unknown** after MT. **PATCH-POINT LZ1-a** (line 108). | text → `(masked_html, {"m0": raw, …})`; translated html → text | `html.escape/unescape` (MT runs in HTML mode, so the text must be valid HTML), `re`, `collections.Counter` (detects duplicate ids) |
| `translator_client.py` | `AzureTranslatorClient` calls `POST {endpoint}/translate?api-version=3.0&to=ja&textType=html`. `from_env` fails fast, naming any missing `AZURE_TRANSLATOR_*` variables. Locale map: `ja-JP→ja`, `zh-CN→zh-Hans`. `build_request` lets tests check the request without sending it. `FakeTranslator` is the offline version. `needs_human_skip` sends nested ICU (depth ≥ 2) straight to a human. | masked html + locale → translated html | `httpx` (a plain REST call to a **non-LLM** service is allowed by the repo rules; `build_request` and `send` are split, and an injectable `httpx.Client` makes it testable), `typing.Protocol` (`Translator` interface: Azure and fake are swappable), `os` |
| `validators.py` | Twelve checks, each `(source, target, locale, glossary) → Issue | None`. V001 placeholders, V002 tags, V003 ICU syntax, V004 plural categories, V005 encoding/mojibake, V006 length vs `max_length`, V007 empty, V008 untranslated, V009 numbers, V010 do-not-translate terms, V011 edge whitespace (warning), V012 newlines (warning). `validate` runs them all. `cap_score` returns at most 2 if any **error** exists. **PATCH-POINT LZ1-b** (line 181). | → `list[Issue]`; `(score, issues)` → capped score | `re`, `collections.Counter` (multiset compare: "{0} {0}" must keep both), `Callable`/`Iterable` (the checks are a list of functions, so adding V013 is one line) |
| `scoring.py` | The interfaces for the AI passes: `DraftScanner.scan()` (pass 2) and `BatchScorer.score_many()` (pass 3), plus deterministic fakes. **PATCH-POINT LZ2-a** (line 9): the LLM judge rubric goes here. | → `ScanResult(score, issues, correction)`; → `{key: score}` | `typing.Protocol` (structural typing: the LLM class only needs the same method, with no inheritance), `hashlib` (the fake's scores are stable across runs) |
| `batching.py` | `word_count` counts Latin text by whitespace and **CJK by characters / 2, rounded up**. `chunk_by_words` packs greedily up to `max_words`, then rebalances a short last chunk to reach `min_words`. `SimulatedBatchQueue` mimics a Global Batch job: submit → poll (validating → in_progress → completed) → collect. | items → `list[list[BatchItem]]`; job id → status → scores | `dataclasses` (`_Job`), `enum.StrEnum` (`BatchStatus`), `Protocol` (`BatchQueue`, so the real Azure Batch client drops in), `collections.abc.Sequence` |
| `pipeline.py` | `run_pipeline`: pass 1 masks, translates, unmasks and validates every string (a parity error → needs_human with issue `M001`). Pass 2 scans and caps. Pass 3 chunks, submits, polls (max 100), collects and caps, raising if a key comes back without a score. `is_done` is true only when a pass-3 score exists; it **does not trust the state field**. `approve` and `return_item` refuse items that aren't done, and a return needs a reason. `group_by_score` builds the review queue, lowest score first. `stale_keys` flags drafts whose source changed. | catalog + locale + injected translator/scanner/queue → `list[ItemResult]` | Stdlib only, plus the project modules. Every external dependency is injected (dependency injection), so the whole pipeline runs offline in tests |
| `calibration.py` | `agreement` (exact and within-1 match rates) and `cohens_kappa` (quadratic-weighted on the 1–5 scale) between the LLM judge and a human linguist. **PATCH-POINT LZ2-b** (line 27). | two score lists → floats | Pure Python, no numpy or sklearn: it's 20 lines and the maths is visible. Quadratic weighting means being 4 points off costs far more than 1 point off |
| `exporters.py` | `to_xliff12` writes the CAT-tool interchange format with `xml:space="preserve"`. `to_csv` adds a leading `'` to any cell starting with `= + - @`, so Excel can't run it as a formula. | `list[ExportUnit]` → XML string / CSV string | `xml.etree.ElementTree` (correct escaping and namespaces instead of string building), `csv` + `io.StringIO`, `pydantic` |

### Fixtures
- `catalog_en-US.json`: 40 UI strings with placeholders, tags, ICU plurals and length limits.
- `glossary.json`: do-not-translate terms.
- `golden_ja-JP.json`, `golden_zh-CN.json`: 36 items each. 30 can be caught by validators (7 of them are flawed). **6 are semantic errors** (`validator_catchable: false`), and a test proves the validators **miss** them. That's the evidence for why an LLM judge is needed on top of the rules.

### Honest limits
- No live Azure Translator call has been made yet; only `build_request` is tested.
- The pass-2 and pass-3 scorers are fakes. The LLM rubric is **LZ2-a, not built yet**.
- State lives in memory, with no Postgres persistence yet, and there's no human-review `interrupt()` yet (LZ2).

---

## Python library cheat-sheet (for "which libs did you use and why?")

| Library | Where | Why this one |
|---|---|---|
| `ast` | ast_map, backport | Match code by **structure**, so it survives renames and moves; extract and rewrite test functions safely |
| `difflib` | ast_map | Stdlib similarity ratio over normalised AST dumps; no ML needed for "is this the same function?" |
| `subprocess` | gitops, repo_fixture | Drive the real `git` and `pytest` with timeouts; real conflicts instead of mocked ones |
| `re` | backport, syntax, masking, validators | Diff hunk headers, tags, ICU heads, numbers |
| `hashlib` | ast_map, hashing, scoring | Shape hashes, source-version pinning, stable fake scores |
| `unicodedata` | hashing | NFC normalisation before hashing |
| `html` | masking | MT runs in HTML mode, so escape and unescape around the notranslate spans |
| `collections.Counter` | masking, validators | Multiset comparison (duplicate ids, repeated placeholders) |
| `xml.etree.ElementTree`, `csv` | exporters | Correct XLIFF and CSV output; formula-injection guard |
| `dataclasses`, `enum.StrEnum`, `typing.Protocol/Literal/TypedDict` | everywhere | Immutable results, string enums, swappable interfaces, LangGraph state |
| `pydantic` | schemas, models, exporters | Validated contracts that dump cleanly to JSON for checkpoints and APIs |
| `httpx` | translator_client | REST to a non-LLM service; `build_request` makes it testable without the network |
| `langgraph` | graph | State machine plus `interrupt()` for human approval, resumable through a checkpointer |
| `mcp` (`FastMCP`) | mcp_servers | Exposes Jira and Slack as standard tools any agent can call |
| `pytest` | tests | 86 offline tests with fakes and a real temp git repo |

LLM libraries (`langchain-*` via `core/llminfo.py`) aren't used yet. They arrive with II1-c (hunk adapter), II2 (multi-agent) and LZ2-a (judge).
