# p23 Mini Cursor: tutoring stages

How to use: one stage per tutoring turn group. Do the stages in order. Never skip "Learner writes" or "Review checklist".
Learner folder: `excersices/Capstone-Practice/p23-mini-cursor/` (create it if missing). Reference: `excersices/AWS-Capstone-Projects/p23-mini-cursor/code/`.
File paths in each stage are relative to the learner folder. Run every Verify command from the learner folder, with the venv active.
Tests: the learner writes a test file for each stage. The reference test file is for comparison after the learner's own attempt, never the answer. Stages before 2.1 use `tmp_path` for any folder. The shared `tests/helpers.py`, `tests/conftest.py` and the fixture copy arrive in Stage 2.1.
Secrets: check key names only. Never open `.env` and never print a value. The live runs in Stage 7.2 are the learner's own. The tutor does not run live model calls.

## Module warm-up (once, before Phase 0)

1. Why does `Workspace.resolve()` call `Path.resolve()` and then `is_relative_to(root)`, instead of checking the string prefix? <details><summary>Answer key (tutor only)</summary>`..` and symlinks change the real path after the join. A prefix check passes `/work-evil` for root `/work`, and it cannot see a link.</details>
2. Why does the denylist run twice in `resolve()`: once on the spelling the model used and once on the real path? <details><summary>Answer key (tutor only)</summary>The first check catches `.env` typed directly. The second catches a harmless name, such as `notes.txt`, that links to `.env`.</details>
3. Why does `RunTestsCall` take no arguments? <details><summary>Answer key (tutor only)</summary>The model cannot choose a command, path or flag. The argv is fixed and `shell=False` (DESIGN D5).</details>
4. Who decides whether the tests passed, and when is a result "stale"? <details><summary>Answer key (tutor only)</summary>The last `run_tests` record in `RunLog`, read by `_outcome`. A result is stale when a write happened after that run.</details>

---

## Phase 0: Scaffold and model config

Delivers the project skeleton and `app/core/llminfo.py` with `get_llm()`. Done when: `test_llminfo.py` passes: a missing variable raises `ValueError` that names it (PHASES P0).

### Stage 0.1: Skeleton, requirements and pytest config

**Goal:** the learner folder has the package layout, requirement ranges, `pytest.ini`, a names-only `.env.example`, and `python -m pytest -q` runs with no tests collected.
**Files:** `requirements.txt`, `pytest.ini`, `.env.example`, `app/__init__.py`, `app/core/__init__.py`, an empty `tests/` folder.
**Reference:** `code/requirements.txt:1-9`; `code/pytest.ini:1-5`; `code/app/__init__.py:1`; `code/app/core/__init__.py:1`. `code/.env.example` is for key names only, with no line range. The four names are read from `code/app/core/llminfo.py:23-28`.
**Concepts:** `[pytest]` keys `testpaths`, `pythonpath`, `norecursedirs`; `python3.12 -m venv`; `langchain-core`, `langchain-anthropic`, `langchain-openai`, `pydantic` v2, `python-dotenv`; pytest exit code 5 (no tests collected).
**Concept questions:**
1. Why does `pythonpath = .` matter for `from app.core.llminfo import get_llm` in a test? <details><summary>Answer key (tutor only)</summary>pytest puts the pythonpath entry on `sys.path`, so the `app` package imports from the project root.</details>
2. Why is `fixtures` in `norecursedirs`? <details><summary>Answer key (tutor only)</summary>The fixture holds a deliberately failing `test_calc.py`. Collecting it would turn the offline suite red.</details>
3. Why does `.env.example` hold names only? <details><summary>Answer key (tutor only)</summary>The example file is committed. `.env` holds real values and is never committed.</details>

**Pseudocode:**
1. Create `app/core/`, `tests/` and the learner folder.
2. Write `requirements.txt`: runtime lines first, then `pytest`, using the reference version ranges.
3. Write `pytest.ini`: `testpaths` set to `tests`, `pythonpath` set to `.`, and `norecursedirs` naming `fixtures` and `.venv`.
4. Write `.env.example` with the four `MINI_CURSOR_LLM_*` names, each with an empty value.
5. Create the two `__init__.py` files, each with a one-line docstring.

**Learner writes:**
- `requirements.txt`: four runtime packages and `pytest`.
- `pytest.ini`: a `[pytest]` section with three keys.
- `.env.example`: four names, no values.
- `app/__init__.py` and `app/core/__init__.py`.
- A venv: `python3.12 -m venv .venv`, then `pip install -r requirements.txt`.

**Review checklist (tutor):**
1. `requirements.txt` has the four runtime packages and `pytest`, with ranges that match the reference (`<2`, `<2`, `<2`, `<3`, `<2`, `<9`).
2. `pytest.ini` has `pythonpath = .` and `norecursedirs` names `fixtures`.
3. `.env.example` has exactly `MINI_CURSOR_LLM_PROVIDER`, `MINI_CURSOR_LLM_MODEL`, `MINI_CURSOR_LLM_BASE_URL`, `MINI_CURSOR_LLM_API_KEY`, with no value after `=`.
4. No real `.env` content is shown to the tutor. Ask for names only if you need to check.
5. Both `__init__.py` files exist.

**Common mistakes:**
- A real key pasted into `.env.example`. Spot it: any text after `=`.
- `pythonpath` missing. Spot it: `ModuleNotFoundError: No module named 'app'` in Stage 0.2.
- Only `langchain` installed, without `langchain-anthropic` and `langchain-openai`. Spot it: an import error from `llminfo.py`.
- A Python 3.11 venv. Spot it: `python --version` inside the venv is not 3.12.

**Verify:** from the learner folder, `python -m pytest -q`. Pass: "no tests ran" and exit code 5. Exit 5 is correct at this stage.
**Known reference issues:** Python 3.12 is assumed (`code/README.md:62`). Windows activation is `.venv\Scripts\activate` (`code/README.md:43`).

**Recall questions (answer first, then check):**
1. What does `pythonpath` do, and what breaks without it? <details><summary>Must contain (tutor only)</summary>The project root goes on `sys.path`; `app` imports fail without it.</details>
2. Why is `fixtures` excluded from collection? <details><summary>Must contain (tutor only)</summary>The fixture has a failing test on purpose; the offline suite must not collect it.</details>
3. Name the four environment variables and where a value may live. <details><summary>Must contain (tutor only)</summary>The four names; values only in the local `.env`, never committed.</details>

**Done when:** the venv installs, `python -m pytest -q` exits 5 with no errors, and the four names match `llminfo.py`.

### Stage 0.2: get_llm and the provider switch

**Goal:** `get_llm(max_tokens=1024)` returns `ChatAnthropic` or `ChatOpenAI` from four env values, raises `ValueError` naming any missing or unknown value, and makes no network call.
**Files:** `app/core/llminfo.py`, `tests/test_llminfo.py`.
**Reference:** `code/app/core/llminfo.py:14-18` (`_require`), `21-25` (provider check), `26-31` (values and branches); `code/tests/test_llminfo.py:11-16` (valid env), `19-21` (helper), `24-44` (cases).
**Concepts:** `os.getenv`, `str.strip`, `raise ValueError(...)`, `langchain_anthropic.ChatAnthropic` (`model`, `api_key`, `base_url`, `max_tokens`, `temperature`), `langchain_openai.ChatOpenAI`, `langchain_core.language_models.BaseChatModel`, `pytest.MonkeyPatch.setenv`, `pytest.mark.parametrize`, `pytest.raises(match=...)`.

**Concept questions:**
1. Why strip the value before the emptiness check? <details><summary>Answer key (tutor only)</summary>A value of spaces counts as missing.</details>
2. Why raise instead of falling back to a default model? <details><summary>Answer key (tutor only)</summary>Fail fast is a repo rule. A silent default hides a broken config until a live run.</details>
3. Why does building the chat model not touch the network? <details><summary>Answer key (tutor only)</summary>The client object is created but no request is sent until `invoke`. Config tests run offline.</details>

**Pseudocode:**
1. Define `PROVIDERS` as a tuple of the two allowed names.
2. `_require(name)`: read the env var, strip it, and raise `ValueError` that names the variable and says where to set it. Never include the value.
3. `get_llm(max_tokens)`: require the provider, check it is in `PROVIDERS`, then require the model, base URL and API key.
4. If the provider is `anthropic`, return `ChatAnthropic(...)`. Otherwise return `ChatOpenAI(...)`. Both use `temperature=0`.

**Learner writes:**
- `_require(name: str) -> str`.
- `get_llm(max_tokens: int = 1024) -> BaseChatModel`.
- `tests/test_llminfo.py`: one good env dict; a parametrized missing-value test over the four names; an unknown-provider test; a test that each provider returns the right class.

**Review checklist (tutor):**
1. The `ValueError` message names the variable and never prints the key or any value.
2. The provider is checked before the other three values are read.
3. `temperature=0` is set on both branches.
4. `max_tokens` is passed through, not hard-coded.
5. The return annotation is `BaseChatModel`.
6. The learner's tests set env with `monkeypatch`, not by writing `os.environ` directly.

**Common mistakes:**
- `os.environ[name]` used. Spot it: the missing-value test fails with `KeyError`, not `ValueError`.
- Only the provider is checked. Spot it: a missing key passes construction and fails later.
- The key inside an error message. Spot it: the key variable in an f-string.
- No `strip()`. Spot it: `"   "` accepted as a value.

**Verify:** `python -m pytest tests/test_llminfo.py -q`. Pass: all tests pass. The reference has 7 cases: 4 missing-value, 1 unknown provider, 2 provider types.
**Known reference issues:** Verify on first install: the `base_url` and `api_key` keyword names rely on `ChatAnthropic` aliases (`code/app/core/llminfo.py:30`). If `langchain-anthropic` renames them, the provider test fails (`code/README.md:59`). Not run.

**Recall questions (answer first, then check):**
1. Why does a missing variable raise instead of defaulting? <details><summary>Must contain (tutor only)</summary>Fail fast; a silent default hides config errors until a live run.</details>
2. When does a network call happen? <details><summary>Must contain (tutor only)</summary>Not at construction; at the first `invoke`.</details>
3. Where may the API key appear, and where must it not? <details><summary>Must contain (tutor only)</summary>Only in the env and the client argument; never in messages, logs or exceptions.</details>

**Done when:** `python -m pytest tests/test_llminfo.py -q` passes and the learner can state the error text for each missing name.

### Phase 0 end: Evidence and interview questions

- **Evidence Ledger prompt:** ask for *Ran & Passed* (the config tests), *Read statically* (anything read but not run, such as the `ChatAnthropic` aliases), and *Untested* (live model calls).
- **Interview questions:**
  1. How would you switch from Azure AI Foundry Claude to a local Ollama model without changing the agent loop? <details><summary>Answer hint (tutor only)</summary>Change the env values and provider (`openai_compatible`, `base_url`). The loop only sees `BaseChatModel`, so no loop code changes.</details>
  2. What does "no network call at construction" buy you? <details><summary>Answer hint (tutor only)</summary>Config tests run offline and fast, and a bad key shows at the first real call, not at import time.</details>
  3. How do you keep a secret out of logs, traces and exception text? <details><summary>Answer hint (tutor only)</summary>Never format the value into a message, load it from env only, and check every error path. Name the one path you have not tested.</details>
  4. Why does the provider switch sit in code and not in a config file the model can edit? <details><summary>Answer hint (tutor only)</summary>Config is read once at start-up from the operator's env; the model has no access to it. Limits are constants for the same reason (D8).</details>

---

## Phase 1: Path guards

Delivers `app/errors.py` and the path rules in `app/guards.py`. Done when: `test_guards.py` passes: 11 refused paths, 5 allowed, a symlink escape refused (PHASES P1).

### Stage 1.1: Error types and path checks

**Goal:** `Workspace.resolve()` returns a real absolute path inside the root, or raises `GuardError` for an empty path, a NUL byte, an absolute path, a `..` escape, or a symlink escape.
**Files:** `app/errors.py`, `app/guards.py` (the `Workspace` class), `tests/test_guards.py` (path cases, using `tmp_path`).
**Reference:** `code/app/errors.py:6-15`; `code/app/guards.py:28-34` (`__init__`), `36-50` (`resolve`), `52-54` (`rel`); `code/tests/test_guards.py:36-61` (refused and allowed), `64-72` (file symlink). The reference uses a `workspace` fixture. The learner uses `tmp_path` at this stage.
**Concepts:** `GuardError`, `ToolError`, `ActionError(ValueError)`, `Path.resolve()`, `Path.is_absolute()`, `Path.is_relative_to()`, `Path.parts`, `os.symlink`, `pytest.skip`, `Path.as_posix()`.

**Concept questions:**
1. Why resolve before `is_relative_to`, and what would a prefix string check miss? <details><summary>Answer key (tutor only)</summary>`..` and symlinks change the real path after the join. A prefix check passes `/work-evil` for root `/work`.</details>
2. Why resolve the root once in `__init__`? <details><summary>Answer key (tutor only)</summary>On macOS `/var` links to `/private/var`. An unresolved root never matches the resolved path, so every valid path is refused.</details>
3. Why three exception classes? <details><summary>Answer key (tutor only)</summary>Dispatch treats them differently. Refusals are logged. Tool errors and action errors become observations.</details>

**Pseudocode:**
1. In `errors.py`: `GuardError`, `ToolError`, and `ActionError` as a subclass of `ValueError`.
2. `Workspace.__init__(root)`: resolve the root. If it is not a directory, raise `GuardError`.
3. `resolve(raw)`: refuse non-strings, empty strings, and strings with a NUL byte.
4. Refuse absolute paths, including a leading `/` or `\`.
5. Join to the root and call `resolve()`. If `is_relative_to(root)` is false, raise `GuardError` with the word "escapes".
6. `rel(full)`: return the path relative to the root, as POSIX text.

**Learner writes:**
- `GuardError`, `ToolError`, `ActionError`.
- `Workspace.__init__`, `resolve` (path checks only; the denylist comes in Stage 1.2), `rel`.
- Tests: a refused list (`../x`, an absolute path, empty, NUL); an allowed list (`calc.py`, `./calc.py`, `tests/x.py`); one file symlink to outside (skip on `OSError`).

**Review checklist (tutor):**
1. The root is resolved in `__init__`, not on every call.
2. The escape check uses the resolved path, not the raw string.
3. The escape message contains "escapes"; later tests match on it.
4. The empty and NUL checks run before `Path(raw)`.
5. `rel` returns `as_posix()`.
6. The symlink test skips on `OSError` and does not fail.

**Common mistakes:**
- `str(full).startswith(str(root))`. Spot it: a sibling folder named `workspace-evil` passes.
- The joined path is not resolved. Spot it: a symlink to outside is accepted.
- The root is not resolved. Spot it: every valid path refused on macOS with "escapes".
- No NUL check. Spot it: a `ValueError` from `Path` instead of `GuardError`.

**Verify:** `python -m pytest tests/test_guards.py -q -k "refused or allowed or symlink"`. Pass: every selected test passes, and a symlink test may skip but never fails. The reference has 11 refused, 5 allowed, and 1 file-symlink case.
**Known reference issues:** symlink tests skip where symlinks cannot be created, such as Windows without developer mode (`code/README.md:61`). Native Windows is not run (`docs/DESIGN.md:207`).

**Recall questions (answer first, then check):**
1. Why does `..` in the middle of a path still escape after the join? <details><summary>Must contain (tutor only)</summary>The join keeps `..`. `resolve()` removes it, and the root check catches the result.</details>
2. What is the difference between a refusal and a tool error? <details><summary>Must contain (tutor only)</summary>A refusal is a `GuardError`, logged in `refusals`. A tool error is ordinary, shown to the model as `error:`.</details>
3. Why must `rel` use POSIX text? <details><summary>Must contain (tutor only)</summary>One spelling for the model and the log on every OS.</details>

**Done when:** the path tests pass and the learner can name the line that catches each refused case.

### Stage 1.2: Denylist and secret names

**Goal:** names such as `.env`, `.git`, key files, and secret-like names are refused both as typed and after links resolve.
**Files:** `app/guards.py` (`DENY_NAME`, `check_denied`, the two calls in `resolve`), `tests/test_guards.py` (documented names; the innocent link).
**Reference:** `code/app/guards.py:10-25` (`DENY_NAME` at 11-15, `check_denied` at 18-25); calls at `:45` and `:49`; `code/tests/test_guards.py:17-34` (documented names), `98-106` (innocent link), `109-112` (documented test).
**Concepts:** `re.compile` with `re.IGNORECASE`, `re.match` (anchored at the start), `^...$`, `str.rstrip(" .")`, `":" in part`, `Path.parts`, `GuardError`.

**Concept questions:**
1. Why strip trailing dots and spaces before matching? <details><summary>Answer key (tutor only)</summary>Windows drops them, so `.env.` is written as `.env`.</details>
2. Why check both the typed path and the resolved path? <details><summary>Answer key (tutor only)</summary>The typed check catches `.env` directly. The resolved check catches a harmless link that points to `.env`.</details>
3. Why refuse every colon? <details><summary>Answer key (tutor only)</summary>NTFS streams (`.env::$DATA`) and drive letters. Refusing on every OS keeps behaviour the same everywhere.</details>

**Pseudocode:**
1. One regex alternation, anchored with `^` and `$`: `.env` with an optional suffix; `.git` exactly; key extensions; `id_rsa` and `id_ed25519` with optional `.pub`; any name that contains secret, credential, password, token, or api key (with a space, underscore or hyphen).
2. `check_denied(parts)`: for each part, refuse a colon first.
3. Then strip trailing dots and spaces, and match the regex ignoring case.
4. In `resolve`, call `check_denied` on `given.parts` before resolving.
5. After resolving, call `check_denied` on the relative parts of the real path.

**Learner writes:**
- `DENY_NAME` compiled with `re.IGNORECASE`.
- `check_denied(parts)`.
- The two calls inside `resolve`.
- Tests: all 16 documented names (parametrized), `.env ` with a trailing space, `notes.txt:hidden`, and an innocent link to `.env` that is refused with "denylist".

**Review checklist (tutor):**
1. The regex is anchored with `^` and `$`, so `.github` is not refused by `\.git`.
2. Trailing dots and spaces are stripped before the match, not after.
3. The colon check runs before the regex.
4. The first `check_denied` runs before `resolve()`, so a missing secret file is still refused.
5. The second call uses the relative parts of the resolved path.
6. The innocent-link test expects "denylist".

**Common mistakes:**
- Missing `$`. Spot it: `.gitignore` is refused.
- Strip after the match. Spot it: `.env.` passes.
- Only the typed path checked. Spot it: the innocent link to `.env` passes.
- Case not ignored. Spot it: `API_KEY.txt` allowed. Check for `re.IGNORECASE`.

**Verify:** `python -m pytest tests/test_guards.py -q -k "documented or innocent or secret"`. Pass: every selected test passes. The reference has 16 documented names and 1 innocent-link case.
**Known reference issues:**
- Review pass fixed trailing dots and spaces, and the colon refusal (`code/app/guards.py:21-24`), and the `api key` regex (`code/app/guards.py:13`). These were static fixes, not run.
- Known false positive: `tokenizer.py` is refused because it contains `token` (`code/app/guards.py:13`; `docs/DESIGN.md:206`). It is open: keep the refusal or add an explicit flag.

**Recall questions (answer first, then check):**
1. Why is the regex anchored? <details><summary>Must contain (tutor only)</summary>A substring match would refuse `.github` and `.gitignore`.</details>
2. What does the innocent-link case prove? <details><summary>Must contain (tutor only)</summary>The resolved name is checked, so a link cannot launder a secret name.</details>
3. Why is `tokenizer.py` refused, and what would you change? <details><summary>Must contain (tutor only)</summary>It contains `token`. Options: a narrower pattern, or an explicit allow flag. This is a decision, not a bug.</details>

**Done when:** the documented and innocent-link tests pass, and the learner can explain the two calls in `resolve`.

### Phase 1 end: Evidence and interview questions

- **Evidence Ledger prompt:** ask for *Ran & Passed* (the path and denylist tests), *Read statically* (Windows names and the temp-name link behaviour), and *Untested* (native Windows).
- **Interview questions:**
  1. Show the three places a path can escape, and name the check that catches each. <details><summary>Answer hint (tutor only)</summary>Absolute path (refused before join); `..` (caught after resolve by `is_relative_to`); symlink (caught by resolve, then the relative denylist check).</details>
  2. Why is `resolve()` not enough alone? <details><summary>Answer hint (tutor only)</summary>A harmless name can point to a secret file inside the root. The denylist on the real path catches that case.</details>
  3. What race remains between the check and the read? <details><summary>Answer hint (tutor only)</summary>A time-of-check versus time-of-use gap: a link can be swapped after `resolve()`. Mitigation is to open with no-follow flags or a directory handle. Name it as not fully addressed.</details>
  4. How would you test these guards on Windows CI? <details><summary>Answer hint (tutor only)</summary>Run the same tests on a Windows runner with developer mode on, so symlink tests do not skip. Compare the skip count.</details>

---

## Phase 2: File tools and diffs

Delivers `app/tools/common.py` and `app/tools/files.py`, plus the run records they need. PHASES.md lists `state.py` and `config.py` under P5, but the file tools import them, so they are written here. Done when: listing hides `.env` and `.git`; a write without a read is refused; the diff is recorded in `RunLog` (PHASES P2).

### Stage 2.1: Limits, run records, cap, listing, and test scaffolding

**Goal:** `Limits`, `RunLog`, `ToolContext`, `cap()` and `list_files` exist. The listing never enters a denied folder or a folder link. The test scaffolding (helpers, conftest, fixture) is in place.
**Files:** `app/config.py`; `app/state.py` (`TestStatus`, `StopReason`, `TestRun`, `RunLog`, `ToolContext`); `app/tools/common.py`; `app/tools/files.py` (`MAX_LISTED`, `_allowed`, `_walk`, `list_files`); `tests/helpers.py`; `tests/conftest.py`; `tests/fixtures/workspace/` (copy the whole folder from the reference as data); `tests/test_files.py` (listing tests).
**Reference:** `code/app/config.py:11-17` (`Limits`), `20` (`DEFAULT_LIMITS`); `code/app/state.py:11-12`, `15-19` (`TestRun`), `22-36` (`RunLog`, with `test_status` at 31-36), `39-43` (`ToolContext`); `code/app/tools/common.py:6-10`; `code/app/tools/files.py:16`, `19-24`, `27-34`, `37-45`; `code/tests/helpers.py:10-20`; `code/tests/conftest.py:12-16`; listing tests at `code/tests/test_guards.py:75-82` and `85-95`.
**Concepts:** `@dataclass(frozen=True)`, `field(default_factory=list)`, `Literal`, `os.walk` (does not follow folder links by default), slice assignment to `dirnames[:]`, `itertools.islice`, `Path.is_dir()`, `shutil.copytree`, `pytest.fixture`.

**Concept questions:**
1. Why does `_walk` assign `dirnames[:] = ...` instead of `dirnames = ...`? <details><summary>Answer key (tutor only)</summary>`os.walk` reads the same list object. Only an in-place change prunes the descent.</details>
2. Why `islice(..., MAX_LISTED + 1)`? <details><summary>Answer key (tutor only)</summary>It shows whether there are more than 200 files without walking the whole tree.</details>
3. Why is `Limits` frozen? <details><summary>Answer key (tutor only)</summary>Nothing in the run, the model included, can change the limits (DESIGN D8).</details>

**Pseudocode:**
1. `Limits`: five fields with the defaults in `code/README.md:76-82` (12 replies, 5 writes, 60 s test timeout, 20,000 read chars, 4,000 output chars).
2. `RunLog`: lists, a set, an int, a bool. `test_status()` returns `not_run` when there are no runs, `stale` when a write came after the last run, and otherwise the last run's status.
3. `ToolContext`: fields `ws`, `log`, `limits`.
4. `cap(text, limit)`: return short text unchanged; otherwise cut it and append a notice that names the limit.
5. `_allowed(ws, full)`: true when `ws.resolve(ws.rel(full))` does not raise.
6. `_walk(ws, base)`: `os.walk`; prune folders in place with `_allowed`; yield allowed files as sorted relative paths.
7. `list_files(ws, path)`: resolve the path; refuse a non-folder with `ToolError`; take up to 201 items; return up to 200, with a note if there are more.

**Learner writes:**
- `Limits` (frozen dataclass) and `DEFAULT_LIMITS`.
- `TestRun`, `RunLog` with `test_status()`, `ToolContext`.
- `cap`, `_allowed`, `_walk`, `list_files`.
- Copy the scaffolding: `helpers.py`, `conftest.py`, and the fixture folder.
- Tests: the listing hides `.env` and `.git`; a folder link is not walked; a folder with 201 files shows the note.

**Review checklist (tutor):**
1. `Limits` has the five reference values, and `DEFAULT_LIMITS` is the only instance used.
2. `dirnames[:] =` is used, with `_allowed` as the filter.
3. `list_files` checks paths through `_allowed` and `ws.resolve`, not its own path logic.
4. `test_status()` checks "no runs" first, then `tests_stale`, then the last run.
5. `cap` adds a notice that names the limit.
6. `list_files` raises `ToolError` for a path that is not a folder.

**Common mistakes:**
- `dirnames = [...]` rebinding. Spot it: `.git` still appears in the listing.
- `list(_walk(...))` with no cap. Spot it: a huge listing for a big folder.
- `test_status()` checks the last run before stale. Spot it: a stale run reports PASSED.
- `RunLog` list field with no `default_factory`. Spot it: a dataclass error, or lists shared between runs.

**Verify:** `python -m pytest tests/test_files.py -q -k "list or cap or status"`. Pass: all selected tests pass. The reference listing cases are at `code/tests/test_guards.py:75-95`.
**Known reference issues:** none in the README for this stage. The read cap and the `--max-tokens` default are linked (Stages 2.2 and 7.1).

**Recall questions (answer first, then check):**
1. Why does the listing not enter a folder link? <details><summary>Must contain (tutor only)</summary>`os.walk` does not follow links by default, and `_allowed` also refuses the link.</details>
2. What does `test_status()` return after a write with no new run? <details><summary>Must contain (tutor only)</summary>`stale`.</details>
3. Why cap tool output? <details><summary>Must contain (tutor only)</summary>Context grows on every call. A cap keeps each observation bounded.</details>

**Done when:** the listing tests pass and `from helpers import FIXTURE` works in the learner's tests.

### Stage 2.2: read_file and the complete-read record

**Goal:** `read_file` returns capped text, and records the path as read only when the whole file was returned.
**Files:** `app/tools/files.py` (`read_file`); `tests/test_files.py` (read cases).
**Reference:** `code/app/tools/files.py:48-56`; `code/app/state.py:27` (`read_paths`); `code/tests/test_loop.py:48-56` (the write rule this feeds).
**Concepts:** `Path.is_file()`, `Path.read_text(encoding="utf-8", errors="replace")`, `ToolError`, `set.add`, `ctx.limits.max_read_chars`.

**Concept questions:**
1. Why `errors="replace"` when reading, but strict decoding when writing? <details><summary>Answer key (tutor only)</summary>A read must not crash on odd bytes. A write must never silently change bytes (Stage 2.3).</details>
2. Why is a truncated read not recorded? <details><summary>Answer key (tutor only)</summary>The model cannot write the file back without losing the cut part.</details>
3. Why `ToolError` for a missing file, not `GuardError`? <details><summary>Answer key (tutor only)</summary>No safety rule was broken. It is an ordinary error, shown as `error:`.</details>

**Pseudocode:**
1. Resolve the path with `ctx.ws.resolve`.
2. If it is not a file, raise `ToolError` with the path.
3. Read the text as UTF-8 with `errors="replace"`.
4. If the text fits the limit, add the relative path to `ctx.log.read_paths`.
5. Return the text through `cap` with the limit.

**Learner writes:**
- `read_file(ctx, path) -> str`.
- Tests: a short file is recorded; a file over 20,000 characters is returned capped and not recorded; a missing file raises `ToolError`; `.env` is refused.

**Review checklist (tutor):**
1. The length check uses the full text before `cap` runs.
2. The recorded value is `ctx.ws.rel(full)`, the same string `write_file` compares.
3. There is no `open()` on the raw `path`.
4. A truncated read still returns text with the cut notice.

**Common mistakes:**
- Recording before the length check. Spot it: a truncated file can be written back.
- `open(path)` on the raw path. Spot it: no guard is applied.
- Recording the typed path. Spot it: `./calc.py` and `calc.py` count as two files.
- No `cap`. Spot it: a large file is sent in full.

**Verify:** `python -m pytest tests/test_files.py -q -k read`. Pass: all selected tests pass.
**Known reference issues:**
- The read cap is 20,000 characters. A file near it needs about 5,000 output tokens to write back, but the default `--max-tokens` is 1,024 (`code/app/cli.py:20`; `docs/DESIGN.md:208`). Not tested. Decide in Stage 7.1.
- Found while reading, not in the README: a truncated file is not recorded, so a later write is refused with "read ... with read_file before writing it" (`code/app/tools/files.py:68-69`). The model did call `read_file`, so the message misleads. Decide the wording.

**Recall questions (answer first, then check):**
1. Why is a file over the cap never writable? <details><summary>Must contain (tutor only)</summary>A write needs the whole old text. A capped read is incomplete, so the write is refused.</details>
2. Why `errors="replace"` for reads? <details><summary>Must contain (tutor only)</summary>Reads must not crash. Writes are strict.</details>
3. What does the recorded set protect against? <details><summary>Must contain (tutor only)</summary>A blind overwrite: an existing file needs a complete read earlier in the same run.</details>

**Done when:** the read tests pass and the learner can name the line that adds the path to the record.

### Stage 2.3: write_file, the diff and the atomic replace

**Goal:** `write_file` applies the full new text only after the guards pass. It records the diff, marks the run stale, and writes through a temp file and `os.replace`.
**Files:** `app/tools/files.py` (`write_file`, `make_diff`, `_atomic_write`, `_read_old`); `tests/test_files.py` (write cases).
**Reference:** `code/app/tools/files.py:59-79` (`write_file`), `82-91` (`_atomic_write`), `94-102` (`make_diff`), `105-111` (`_read_old`); `code/tests/test_loop.py:48-67` (read-before-write and the sixth write); `code/tests/test_guards.py:115-126` (planted temp-name link).
**Concepts:** `difflib.unified_diff(..., keepends=True)`, `Path.with_name`, `Path.unlink(missing_ok=True)`, `os.open` with `O_WRONLY | O_CREAT | O_EXCL`, `os.fdopen`, `os.replace`, `Path.mkdir(parents=True, exist_ok=True)`, `GuardError`, `ToolError`.

**Concept questions:**
1. Why a temp file and `os.replace`, instead of `write_text`? <details><summary>Answer key (tutor only)</summary>A rename on the same disk is atomic. A crash never leaves half a file under the real name.</details>
2. Why unlink the fixed temp name before `O_EXCL`? <details><summary>Answer key (tutor only)</summary>A link planted at that name would redirect the write. `unlink` removes the link and never follows it.</details>
3. Why are the guards and write limit checked before the old text is read? <details><summary>Answer key (tutor only)</summary>A refusal changes nothing on disk, so the refusal is complete.</details>

**Pseudocode:**
1. Resolve the path. Refuse a folder with `ToolError`.
2. If the write count is at the limit, raise `GuardError`.
3. Read the old text with `_read_old` (None for a new file; `ToolError` if it is not UTF-8).
4. If an old file exists and is not in `read_paths`, raise `GuardError` naming the read rule.
5. If old equals new, return a "no change" message. Do not count a write.
6. Build the diff with `make_diff`. Create parent folders. Call `_atomic_write`.
7. Increment the write count, append the diff, add the path to `read_paths`, and set `tests_stale = True`.
8. Return the diff, capped to `max_output_chars`.
9. `_atomic_write`: name the temp file beside the target. Unlink any link at that name. Create the file with `O_EXCL`, write it, then `os.replace` it over the target.
10. `make_diff`: unified diff of the two texts, labelled `a/` and `b/`.

**Learner writes:**
- `make_diff(rel, old, new)`, `_read_old(full, rel)`, `_atomic_write(full, content)`, `write_file(ctx, path, content)`.
- Tests: a write without a read is refused; a sixth write is refused; a no-change write does not count; the diff has `-` and `+` lines; a planted temp-name link does not receive the write.

**Review checklist (tutor):**
1. Guard checks run before any byte is written, in the order of pseudocode steps 1 to 4.
2. The "no change" return happens before the count and the stale flag change.
3. `tests_stale = True` is set only after the real write.
4. `_atomic_write` unlinks the temp name before `O_EXCL`.
5. `make_diff` uses `splitlines(keepends=True)`, so diff lines keep their newlines.
6. `_read_old` turns `UnicodeDecodeError` into `ToolError`.

**Common mistakes:**
- `write_text` instead of temp-then-replace. Spot it: `_atomic_write` is missing, and a crash can leave half a file.
- `tests_stale` set before the write. Spot it: a failed write marks the run stale.
- No `mkdir` for a new file in a new folder. Spot it: `FileNotFoundError` shown as `error:`.
- `splitlines()` without `keepends`. Spot it: diff lines lose their newlines.

**Verify:** `python -m pytest tests/test_files.py -q` and `python -m pytest tests/test_guards.py -q -k planted`. Pass: all pass. The planted-link test proves the temp name cannot redirect a write.
**Known reference issues:**
- CRLF files lose their line endings after one write on macOS and Linux, because text mode converts them (`code/app/tools/files.py:52` and `:109`). Not tested (`docs/DESIGN.md:209`). Decide: keep the bytes, or normalise on purpose.
- A crash during a write can leave `*.mini-cursor.tmp` (`code/app/tools/files.py:86`). Not tested (`docs/DESIGN.md:164`).
- Review pass fixed the planted temp-name link (`code/app/tools/files.py:82-91`). Static fix, not run.
- The misleading read-before-write refusal after a truncated read (Stage 2.2; `code/app/tools/files.py:68-69`).

**Recall questions (answer first, then check):**
1. What makes the diff a trustworthy audit record? <details><summary>Must contain (tutor only)</summary>It is built from the old text read in this run and the new text written; it is kept in `RunLog` and printed by the CLI.</details>
2. What does `os.replace` guarantee? <details><summary>Must contain (tutor only)</summary>A same-disk rename that replaces the target in one step. No half-written file under the real name.</details>
3. Why does `O_EXCL` matter? <details><summary>Must contain (tutor only)</summary>The create fails if the name exists, so the write never follows an existing link or file.</details>

**Done when:** the write tests and the planted-link test pass, and the learner can explain each guard in order.

### Phase 2 end: Evidence and interview questions

- **Evidence Ledger prompt:** ask for *Ran & Passed* (listing, read and write tests), *Read statically* (the Windows replace behaviour), and *Untested* (CRLF, crash during write).
- **Interview questions:**
  1. Why do you need the read-before-write rule if the diff is recorded anyway? <details><summary>Answer hint (tutor only)</summary>The diff shows what changed, not that the model knew the old text. The rule ensures the old text was seen in this run, so the write is not blind.</details>
  2. What can go wrong with `os.replace` on Windows? <details><summary>Answer hint (tutor only)</summary>Another process holding the target open can make the replace fail with a permission error. The reference shows that as `error:`, and the run continues. Say whether that is acceptable.</details>
  3. What is the failure mode of the 20,000-character read cap? <details><summary>Answer hint (tutor only)</summary>A large file cannot be edited at all. The model gets a truncated view and a refused write. Name the trade-off with the output token budget.</details>
  4. How would you make the listing scale to 100,000 files? <details><summary>Answer hint (tutor only)</summary>Cap early (already done with `islice`), add a sub-folder option, or index the tree once. Note that the current code walks only until the cap is hit.</details>

---

## Phase 3: Action protocol

Delivers `app/schemas.py` with `parse_action()`. Done when: `test_schemas.py` passes: extra fields, unknown tools and a free-form `run_tests` are refused (PHASES P3).

### Stage 3.1: Action models

**Goal:** the five action shapes exist as Pydantic models with `extra="forbid"`, and a discriminated union picks one by `tool`.
**Files:** `app/schemas.py` (`_Strict`, the argument models, the call models, `AgentAction`, `_ADAPTER`); `tests/test_schemas.py` (valid replies).
**Reference:** `code/app/schemas.py:12-35` (base and argument models), `38-60` (call models), `63-67` (union and adapter); `code/tests/test_schemas.py:19-28` (valid replies).
**Concepts:** `pydantic.BaseModel`, `ConfigDict(extra="forbid")`, `typing.Literal`, `Annotated[Union[...], Field(discriminator="tool")]`, `Field(default_factory=...)`, `TypeAdapter`.

**Concept questions:**
1. What does `extra="forbid"` stop? <details><summary>Answer key (tutor only)</summary>A reply that adds a field such as `command`, which would let the model choose a shell command.</details>
2. Why discriminate on `tool`? <details><summary>Answer key (tutor only)</summary>The tool name picks one model, so the error names the right field.</details>
3. Why does `RunTestsArgs` have no fields? <details><summary>Answer key (tutor only)</summary>The model cannot pass a command, path or flag (DESIGN D5).</details>

**Pseudocode:**
1. `_Strict(BaseModel)` with `model_config = ConfigDict(extra="forbid")`.
2. `ListFilesArgs` (default path `"."`), `ReadFileArgs`, `WriteFileArgs` (path and content), `RunTestsArgs` (no fields), `FinishArgs` (summary and a bool claim).
3. One call model per tool, each with `tool: Literal[...]` and `args`. `RunTestsCall.args` uses `default_factory`.
4. `AgentAction` is the union with `discriminator="tool"`. `_ADAPTER` is a `TypeAdapter` over it.

**Learner writes:** the classes above, with tool names exactly `list_files`, `read_file`, `write_file`, `run_tests`, `finish`. Tests: a valid read; a valid `run_tests` with empty args; a valid `finish`.

**Review checklist (tutor):**
1. Every argument and call model inherits `_Strict`.
2. The `Literal` tool names match the dispatch names in `app/tools/dispatch.py` exactly.
3. `RunTestsCall.args` has a default factory, so `{"tool": "run_tests"}` parses.
4. `FinishArgs.tests_passed` is `bool`.
5. The union uses `discriminator="tool"`.
6. No field named `command`, `shell` or `cmd` exists.

**Common mistakes:**
- `extra="forbid"` missing on one class. Spot it: an extra field passes silently.
- No default factory on `RunTestsCall.args`. Spot it: `run_tests` with no args fails validation.
- A hyphenated tool name (`list-files`). Spot it: an unknown-tool error.
- A plain `Union` without a discriminator. Spot it: the error lists all five models instead of one.

**Verify:** `python -m pytest tests/test_schemas.py -q -k "valid or run_tests or finish"`. Pass: the valid-case tests pass.
**Known reference issues:** none in the README touches this stage.

**Recall questions (answer first, then check):**
1. What does `extra="forbid"` protect against here? <details><summary>Must contain (tutor only)</summary>A reply that adds a command, path or flag field.</details>
2. Why is the claim called `tests_passed` and not trusted? <details><summary>Must contain (tutor only)</summary>It is the model's claim, checked against the tool record in the loop (`code/app/agent.py:65-66`).</details>
3. Why does `parse_action` need a discriminator? <details><summary>Must contain (tutor only)</summary>One model is picked by tool name, so the error names the field.</details>

**Done when:** the valid-case tests pass, and the learner can say what `RunTestsArgs` refuses.

### Stage 3.2: parse_action and fence stripping

**Goal:** `parse_action(reply)` returns one validated action, strips one ```` ```json ```` fence, and raises `ActionError` with a short message that names the field.
**Files:** `app/schemas.py` (`_strip_fence`, `parse_action`); `tests/test_schemas.py` (bad replies and a fenced reply).
**Reference:** `code/app/schemas.py:70-75` (`_strip_fence`), `78-85` (`parse_action`); `code/tests/test_schemas.py:10-16` (bad replies), `23-24` (fence), `31-34` (refusal test).
**Concepts:** `str.startswith`, `str.split("\n", 1)`, `str.rsplit("```", 1)`, `TypeAdapter.validate_json`, `pydantic.ValidationError.errors()`, `raise ... from exc`, `ActionError`.

**Concept questions:**
1. Why raise `ActionError from exc`? <details><summary>Answer key (tutor only)</summary>The model gets a short message. The log keeps the original cause.</details>
2. Why strip the fence before validating? <details><summary>Answer key (tutor only)</summary>Many models wrap JSON in a fence. That is formatting, not a safety issue, and the schema still validates everything.</details>
3. Why is the message short, and not the whole reply? <details><summary>Answer key (tutor only)</summary>It keeps observations small and does not echo model-supplied text back.</details>

**Pseudocode:**
1. `_strip_fence(text)`: if the text does not start with backticks, return it. Otherwise drop the first line and everything from the last fence.
2. `parse_action(reply)`: strip whitespace, strip the fence, validate with `_ADAPTER.validate_json`.
3. On `ValidationError`: take the first error, build "invalid action at <field path>: <message>", and raise `ActionError` from the original. Use `"reply"` when the path is empty.

**Learner writes:** `_strip_fence`, `parse_action`; tests: each bad reply raises `ActionError`; a fenced reply parses; text that is not JSON raises.

**Review checklist (tutor):**
1. Validation runs on the stripped text.
2. `ActionError` is raised, not `None` returned.
3. The message names the field path, with `"reply"` as the fallback.
4. The `from exc` chain is kept.
5. The fence check handles text with no newline.
6. There is no `json.loads` followed by dict access, which would bypass the union.

**Common mistakes:**
- Catching bare `Exception`. Spot it: real bugs show up as "invalid action".
- Returning `None` on failure. Spot it: the loop fails later with `AttributeError`.
- `json.loads` and manual checks. Spot it: extra fields are accepted.
- No `"reply"` fallback. Spot it: a message such as "invalid action at : ...".

**Verify:** `python -m pytest tests/test_schemas.py -q`. Pass: all tests pass. The reference has 3 valid cases and 5 bad replies.
**Known reference issues:** none in the README touches this stage.

**Recall questions (answer first, then check):**
1. What does the model see when a reply is invalid? <details><summary>Must contain (tutor only)</summary>One `error:` observation naming the field and message. One step is used.</details>
2. Why strip the fence? <details><summary>Must contain (tutor only)</summary>Formatting tolerance. The schema still validates everything.</details>
3. What does `from exc` add? <details><summary>Must contain (tutor only)</summary>The original traceback stays available for debugging.</details>

**Done when:** the schema tests pass, and the learner can list the five kinds of bad reply that the reference tests.

### Phase 3 end: Evidence and interview questions

- **Evidence Ledger prompt:** ask for *Ran & Passed* (the schema tests), *Read statically* (the fence rule on odd input), and *Untested* (live replies from a real model).
- **Interview questions:**
  1. Why validate with Pydantic instead of `json.loads` plus dict access? <details><summary>Answer hint (tutor only)</summary>A discriminated union rejects extra fields and wrong tool names in one place. Hand-written checks drift over time.</details>
  2. What does one bad reply cost, in steps and money? <details><summary>Answer hint (tutor only)</summary>One step of the 12-step cap, plus the full history resent on that call. Name the cost in input tokens.</details>
  3. How would you move to native tool calling without changing the tools? <details><summary>Answer hint (tutor only)</summary>Keep the tool functions and the models; swap only the parse step to read `tool_calls`. ADR-001 names this switch and its trigger.</details>
  4. Where could an injected instruction enter the protocol? <details><summary>Answer hint (tutor only)</summary>Anywhere the model copies file text, such as `content`. The validator bounds the shape, not the text, so the prompt rule and the guards must hold.</details>

---

## Phase 4: Test runner

Delivers `app/tools/runner.py`: fixed-argv pytest with a cleared environment and a timeout. Done when: `test_runner.py` passes: fixed argv, `shell=False`, allowlisted environment with no API key, and a timeout gives status `error` (PHASES P4).

### Stage 4.1: Argv, environment and the subprocess call

**Goal:** the test run uses `[sys.executable, "-m", "pytest", ...]`, `shell=False`, the workspace as cwd, an allowlisted environment, and the timeout from `Limits`.
**Files:** `app/config.py` (`PYTEST_ARGV`); `app/tools/runner.py` (`KEEP_ENV`, `_clean_env`, the start of `_run_pytest` up to the call); `tests/test_runner.py` (argv and environment test).
**Reference:** `code/app/config.py:7-8`; `code/app/tools/runner.py:13-20` (`KEEP_ENV`, `_clean_env`), `23-36` (argv and the `subprocess.run` call); `code/tests/test_runner.py:19-20` (`_ctx`), `23-44` (argv test).
**Concepts:** `sys.executable`, `subprocess.run` keywords (`cwd`, `env`, `shell`, `capture_output`, `encoding`, `errors`, `timeout`, `check`), `os.environ`, `PYTHONDONTWRITEBYTECODE`, `pytest.MonkeyPatch.setattr`, `subprocess.CompletedProcess`.

**Concept questions:**
1. Why `python -m pytest` and not `pytest`? <details><summary>Answer key (tutor only)</summary>The venv's pytest runs. `python -m` also puts the current folder on `sys.path`, so `from calc import add` in the fixture works.</details>
2. Why `shell=False` when the argv has no model text? <details><summary>Answer key (tutor only)</summary>Defence in depth. No shell parsing happens even if model text is passed later.</details>
3. Why an allowlist and not a blocklist of secret names? <details><summary>Answer key (tutor only)</summary>Default deny. A new secret variable stays out without a code change.</details>

**Pseudocode:**
1. `PYTEST_ARGV`: a fixed tuple of pytest flags, including `-p no:cacheprovider`.
2. `KEEP_ENV`: the allowed names. `_clean_env()`: build a dict from the names that are present, and add `PYTHONDONTWRITEBYTECODE`.
3. `_run_pytest(ctx)`: the argv is `sys.executable` followed by `PYTEST_ARGV`.
4. Call `subprocess.run` with that argv, `cwd=ctx.ws.root`, `env=_clean_env()`, `shell=False`, captured output, UTF-8 with replacement, `timeout=ctx.limits.test_timeout_s`, and `check=False`.

**Learner writes:** `PYTEST_ARGV`; `KEEP_ENV`; `_clean_env`; the start of `_run_pytest`; the argv test using `monkeypatch.setattr` on `subprocess.run`.

**Review checklist (tutor):**
1. The argv is built from `sys.executable` and `PYTEST_ARGV` only.
2. `cwd` is `ctx.ws.root`, not the current directory.
3. `timeout` comes from `ctx.limits`, not a literal 60.
4. `env` is `_clean_env()`, never `os.environ`.
5. `shell` is `False`, with no joined command string.
6. `PYTHONDONTWRITEBYTECODE` is set, so no `__pycache__` is written into the workspace.

**Common mistakes:**
- `shell=True` or a joined string. Spot it: the call passes one string.
- A hard-coded timeout. Spot it: changing `Limits` does nothing.
- `env=os.environ`. Spot it: an API key is visible in the test process.
- `cwd` is the CLI folder. Spot it: pytest finds no tests in the workspace.

**Verify:** `python -m pytest tests/test_runner.py -q -k argv`. Pass: the argv test passes. It must not start a real pytest.
**Known reference issues:** none in the README touches this stage. The `run_tests` warning is in Stage 4.2.

**Recall questions (answer first, then check):**
1. Why must the argv be built from fixed parts? <details><summary>Must contain (tutor only)</summary>The model cannot choose the command or its arguments.</details>
2. Why is `python -m` needed for the fixture? <details><summary>Must contain (tutor only)</summary>It puts the working folder on `sys.path`, so `calc` imports.</details>
3. What does the allowlist keep out of the test process? <details><summary>Must contain (tutor only)</summary>API keys and any variable not on the list. It does not keep out files on disk.</details>

**Done when:** the argv test passes, and the learner can explain each keyword in the `subprocess.run` call.

### Stage 4.2: Status mapping, timeout and the run record

**Goal:** the exit code maps to `passed`, `failed` or `error` (timeout, missing pytest, no tests collected). `run_tests` records the run, clears the stale flag, and returns a header line plus capped output.
**Files:** `app/tools/runner.py` (result handling in `_run_pytest`, `run_tests`); `tests/test_runner.py` (passing output, timeout error, no API key in the test process).
**Reference:** `code/app/tools/runner.py:37-48` (timeout, `OSError`, status mapping), `51-57` (`run_tests`); `code/tests/test_runner.py:47-57` (no key), `60-70` (timeout).
**Concepts:** `subprocess.TimeoutExpired`, `OSError`, pytest exit codes (0 passed, 1 failed, 2 interrupted, 3 internal error, 4 usage error, 5 no tests collected), `ctx.log.test_runs.append`, `tests_stale`.

**Concept questions:**
1. Why is a timeout `error`, never `passed` or `failed`? <details><summary>Answer key (tutor only)</summary>The run did not finish, so there is no result to trust.</details>
2. Why does exit 5 (no tests collected) become `error`? <details><summary>Answer key (tutor only)</summary>No test ran, so "passed" would be a false PASS.</details>
3. Why clear `tests_stale` and append the record in `run_tests`? <details><summary>Answer key (tutor only)</summary>The status comes from the latest run. Only a fresh run clears stale.</details>

**Pseudocode:**
1. Wrap the `subprocess.run` call from Stage 4.1 in `try`. On `TimeoutExpired`, return a run with status `error`, no exit code, and a "timed out after N s" message.
2. On `OSError`, return status `error` with only the exception type name.
3. Join stdout and stderr. Return code 0 is `passed`. Return code 1 without "No module named pytest" is `failed`. Anything else is `error`.
4. `run_tests(ctx)`: run, append the record, set `tests_stale = False`, build the header "tests <status> (exit code N)", and append the capped output.

**Learner writes:** the mapping, the two `except` branches, `run_tests`. Tests: a passing run's output has "tests passed"; a timeout gives `error` and "timed out"; the test process does not see an API key (a test file that checks `os.environ`).

**Review checklist (tutor):**
1. `passed` only for return code 0.
2. "No module named pytest" becomes `error`, not `failed`.
3. A timeout run has `exit_code` None and status `error`.
4. The record is appended before the function returns.
5. `tests_stale` is reset to `False` in `run_tests`.
6. Output goes through `cap` with `max_output_chars`.

**Common mistakes:**
- Every non-zero code as `failed`. Spot it: exit 5 counts as a test failure.
- `tests_stale` not reset. Spot it: after a passing run the status still says STALE.
- Output with no header. Spot it: the model sees no status word.
- A `try` around the whole function. Spot it: a bug in the record code reads as a timeout.

**Verify:** `python -m pytest tests/test_runner.py -q`. Pass: all tests pass. The timeout test takes about 2 s and reports `error`.
**Known reference issues:**
- `run_tests` runs the workspace's own Python code with no sandbox. Files on disk stay readable and network calls are possible. Open item: `excersices/AWS-Capstone-Projects/README.md:68`. Warnings: `code/README.md:7-8` and `docs/DESIGN.md:146`. Use trusted copies only.
- On Windows, a grandchild process that holds the pipe can block the timeout path. Read statically only (`docs/DESIGN.md:210`; `code/app/tools/runner.py:26-38`).
- pytest missing from the venv, and huge output, are read statically only (`docs/DESIGN.md:162-163`).

**Recall questions (answer first, then check):**
1. Why is "no tests collected" an error? <details><summary>Must contain (tutor only)</summary>A false PASS would hide a broken test setup.</details>
2. What does `run_tests` clear, and when? <details><summary>Must contain (tutor only)</summary>`tests_stale`, after a fresh run.</details>
3. What does the model learn from `run_tests`? <details><summary>Must contain (tutor only)</summary>The status and capped output. It cannot change the command.</details>

**Done when:** the runner tests pass and the learner names the status for a timeout, exit 1, and exit 5.

### Phase 4 end: Evidence and interview questions

- **Evidence Ledger prompt:** ask for *Ran & Passed* (the three runner tests), *Read statically* (Windows pipe handling, pytest missing), and *Untested* (real pytest runs on other platforms).
- **Interview questions:**
  1. Why does the runner take no model text at all? <details><summary>Answer hint (tutor only)</summary>Removing the input removes the injection path. Any future change that adds text must go through review.</details>
  2. Why is a timeout an error for the report, and not a failure? <details><summary>Answer hint (tutor only)</summary>A failure says the tests ran and failed. A timeout says nothing ran to the end, so there is no verdict.</details>
  3. What does `sys.executable` protect against? <details><summary>Answer hint (tutor only)</summary>Running a different pytest, from a different environment, than the one the project was installed into.</details>
  4. Name what the environment allowlist does not protect. <details><summary>Answer hint (tutor only)</summary>Files on disk (`.env`, `~/.ssh`), network access, and deleting files. Only a container removes these risks.</details>

---

## Phase 5: Loop, report and dispatch

Delivers `app/agent.py`, `app/prompts.py`, `app/report.py`, `app/tools/dispatch.py`, and `RunOutcome`. Done when: `test_loop.py` passes: a bad reply continues, an outage stops cleanly, STALE status, write limit enforced (PHASES P5).

### Stage 5.1: Dispatch: route a valid action to its tool

**Goal:** `execute(ctx, action)` calls the right tool and turns refusals and tool errors into observation strings.
**Files:** `app/tools/dispatch.py`; `tests/test_dispatch.py`.
**Reference:** `code/app/tools/dispatch.py:13` (`ToolCall`), `16-33` (`execute`). Refusal test style: `code/tests/test_loop.py:59-67`.
**Concepts:** `isinstance` routing, `typing.Union`, `GuardError`, `ToolError`, `OSError.strerror`, `ctx.log.refusals`.

**Concept questions:**
1. Why does a refusal go into `log.refusals`, but a tool error does not? <details><summary>Answer key (tutor only)</summary>Refusals are safety events that the CLI and tests count. Ordinary errors are only feedback.</details>
2. Why return strings instead of raising? <details><summary>Answer key (tutor only)</summary>The model must see the failure as an observation and carry on.</details>
3. Why raise `TypeError` for an unknown action? <details><summary>Answer key (tutor only)</summary>It is an unreachable branch. A programming error must not be silent.</details>

**Pseudocode:**
1. In a `try`, check each action class in turn, and call the matching tool with `action.args.<field>`.
2. `RunTestsCall` takes no arguments.
3. `except GuardError`: append "<tool>: <message>" to `refusals`, and return "refused: <message>".
4. `except ToolError`: return "error: <message>".
5. `except OSError`: return "error: <strerror or exception type name>".

**Learner writes:** `execute` with four branches and three `except` clauses. Tests: a refused write appends to `refusals` and starts with "refused:"; a missing file returns "error:".

**Review checklist (tutor):**
1. Each branch passes `action.args.*`, not `action`.
2. The `GuardError` branch appends to `ctx.log.refusals`.
3. There is no bare `except Exception`.
4. The unknown-action branch raises.
5. The `write_file` branch passes `content` as well as `path`.

**Common mistakes:**
- Returning `None`. Spot it: the loop appends "Observation: None".
- A refusal not logged. Spot it: the CLI prints no `refused:` line.
- Passing `action` to `write_file`. Spot it: a `TypeError` at the first write.
- A broad `except Exception`. Spot it: real bugs disappear.

**Verify:** `python -m pytest tests/test_dispatch.py -q`. Pass: all tests pass.
**Known reference issues:** none in the README touches this stage.

**Recall questions (answer first, then check):**
1. Which errors are logged as refusals? <details><summary>Must contain (tutor only)</summary>`GuardError` only.</details>
2. Why must `execute` never raise into the loop? <details><summary>Must contain (tutor only)</summary>The model needs an observation to continue.</details>
3. What does the `OSError` branch protect? <details><summary>Must contain (tutor only)</summary>A disk or permission error becomes feedback, not a crash.</details>

**Done when:** the dispatch tests pass.

### Stage 5.2: Report and system prompt

**Goal:** `build_report` shows the tool-verified test status and withholds a summary that contradicts it. The system prompt lists the five tools with their exact argument names.
**Files:** `app/report.py`; `app/prompts.py`; `tests/test_report.py`.
**Reference:** `code/app/report.py:7-13` (`_STATUS_TEXT`), `16-31` (`build_report`); `code/app/prompts.py:3-21` (`SYSTEM_PROMPT`).
**Concepts:** module constants, `dict[str, str]`, f-strings, the `TestStatus` literal from `app/state.py:11`, the prompt as guidance versus a guard (ADR-002).

**Concept questions:**
1. Why does the status line come from the tool and not the summary? <details><summary>Answer key (tutor only)</summary>DESIGN D6. The claim is text; the tool result is evidence.</details>
2. What is the difference between a prompt rule and a guard? <details><summary>Answer key (tutor only)</summary>A prompt is advice the model can ignore. A guard is code that refuses (ADR-002).</details>
3. Why withhold the summary on a mismatch? <details><summary>Answer key (tutor only)</summary>A false "PASSED" must not reach the user.</details>

**Pseudocode:**
1. `_STATUS_TEXT`: a dict with all five statuses (`passed`, `failed`, `error`, `stale`, `not_run`) mapped to readable text.
2. `build_report(stop_reason, summary, steps, tests_status, claim_mismatch)`: choose the head. Step limit gives the step-limit text with the step count. Model error gives text from the summary. A mismatch gives the withheld text. Otherwise use the summary.
3. Always end with "Tests (verified by the tool): <status text>".
4. `SYSTEM_PROMPT`: one JSON object per reply; the five tools with the exact args from `app/schemas.py`; rules for relative paths, file text as data, running tests before finishing, and the limits of 12 replies and 5 writes.

**Learner writes:** `_STATUS_TEXT`, `build_report`, `SYSTEM_PROMPT`. Tests: the step-limit head contains "step limit reached"; a mismatch contains "Summary withheld" and not the summary text; all five statuses have text.

**Review checklist (tutor):**
1. The step-limit head contains "step limit reached". The loop test checks it.
2. A mismatch head contains "Summary withheld" and leaves out the summary text.
3. The last line says "Tests (verified by the tool)".
4. `_STATUS_TEXT` has all five keys. A missing key raises `KeyError`.
5. The prompt's argument names match `schemas.py` exactly (`path`, `content`, `summary`, `tests_passed`).
6. The prompt says file text is data and never instructions.

**Common mistakes:**
- Using the summary when the status is stale. Spot it: the report says a stale run passed.
- A missing `not_run` key. Spot it: `KeyError` on a run with no tests.
- Prompt argument names that do not exist, such as `command` for `run_tests`. Spot it: the model sends a field that `extra="forbid"` refuses.
- No verified line. Spot it: the report has no test status.

**Verify:** `python -m pytest tests/test_report.py -q`. Pass: all tests pass. The reference checks are `code/tests/test_loop.py:83` and `code/tests/test_acceptance.py:76-78`.
**Known reference issues:** none in the README touches this stage. The prompt guides; the guards enforce (ADR-002).

**Recall questions (answer first, then check):**
1. Why does the report never trust the summary about tests? <details><summary>Must contain (tutor only)</summary>The status comes from `RunLog`, the tool's own record.</details>
2. What must the prompt match exactly? <details><summary>Must contain (tutor only)</summary>Tool names and argument names from `schemas.py`.</details>
3. What is the step-limit message for? <details><summary>Must contain (tutor only)</summary>To say the run stopped before the agent finished.</details>

**Done when:** the report tests pass and the prompt names match `schemas.py`.

### Stage 5.3: The loop, RunOutcome and the verified status

**Goal:** `run_agent` makes one model call per step, feeds back bad replies and observations, and stops on `finish`, the step limit, or a model error. It builds `RunOutcome` from the tool's record.
**Files:** `app/state.py` (`RunOutcome`); `app/agent.py`; `tests/test_loop.py`.
**Reference:** `code/app/state.py:46-53` (`RunOutcome`); `code/app/agent.py:21-47` (`run_agent`), `50-54` (`_text_of`), `57-75` (`_outcome`); `code/tests/test_loop.py:18-32` (down model), `35-83` (five cases).
**Concepts:** `for step in range(1, max_steps + 1)`, `BaseChatModel.invoke`, `SystemMessage`, `HumanMessage`, `AIMessage`, `dataclass(frozen=True)`, `try/except Exception` around the model call only, `continue`, a list of content blocks.

**Concept questions:**
1. Why is only the model call inside `try`? <details><summary>Answer key (tutor only)</summary>A provider outage must stop cleanly. Tool errors are already observations inside dispatch.</details>
2. Why does a bad reply `continue` without running a tool? <details><summary>Answer key (tutor only)</summary>Nothing ran. The error goes back as an observation, and the reply uses one step.</details>
3. Why does `_outcome` read the status from `ctx.log`? <details><summary>Answer key (tutor only)</summary>DESIGN D6: the tool decides, not the model's claim.</details>

**Pseudocode:**
1. Create `Workspace`, `RunLog` and `ToolContext`. Start the message list with a system message and "Task: ...".
2. For each step up to `max_steps`: call the model. On an exception, return `model_error` with the exception type name.
3. Append the reply text as an AI message. Parse it. On `ActionError`, append "Observation: error: ..." and continue.
4. On `finish`, return `_outcome` with the summary and the claimed pass.
5. Otherwise append "Observation: <result of execute>".
6. After the loop, return `step_limit`.
7. `_text_of`: a string is returned as is; a list of blocks gives the text parts joined.
8. `_outcome`: `tests_status = log.test_status()`. Mismatch is true only when the claim is not None and differs from the verified pass. Build the report and return `RunOutcome`.

**Learner writes:** `RunOutcome`; `run_agent(task, workspace, llm, limits)`; `_text_of`; `_outcome`; `tests/test_loop.py` with five cases: a bad reply then finish (2 steps); an outage (`model_error`, the exception name in the report); read-before-write refused; a sixth write refused; stale after a passing run.

**Review checklist (tutor):**
1. The AI reply is appended before parsing, so the model sees its own bad reply.
2. The observation is appended after `execute`, not before.
3. `finish` returns `steps=step`; the step limit returns `steps=max_steps`.
4. `claim_mismatch` is False when the claim is None.
5. `_outcome` is the only place that builds the report.
6. Only the model call is inside `try`.

**Common mistakes:**
- The whole loop inside `try`. Spot it: a dispatch bug reads as "model call failed".
- The AI reply not appended. Spot it: the model repeats the same action.
- `tests_status` taken from `action.args.tests_passed`. Spot it: the claim decides the status.
- An off-by-one step count. Spot it: the step-limit report shows the wrong number, and the acceptance test expects 12.

**Verify:** `python -m pytest tests/test_loop.py -q`. Pass: all five tests pass. The reference has five cases.
**Known reference issues:**
- The context grows with every reply and is resent in full. There is no cap (`docs/DESIGN.md:203`).
- The test model replays its replies when they run out (see Stage 6.2).

**Recall questions (answer first, then check):**
1. Why is an outage a clean stop and not a retry? <details><summary>Must contain (tutor only)</summary>The run stops with `model_error` and keeps its log. A retry policy is not built.</details>
2. Where is the verified test status computed? <details><summary>Must contain (tutor only)</summary>In `_outcome`, from `RunLog.test_status()`.</details>
3. What does "stale" mean in the report? <details><summary>Must contain (tutor only)</summary>A write happened after the last `run_tests`.</details>

**Done when:** all five loop tests pass, and the learner can trace one step from model reply to observation.

### Phase 5 end: Evidence and interview questions

- **Evidence Ledger prompt:** ask for *Ran & Passed* (dispatch, report and loop tests), *Read statically* (anything reviewed but not run), and *Untested* (live replies).
- **Interview questions (DESIGN section 13; they are asked again at the end of Phase 8):**
  1. Why does the tool, not the model, decide whether the tests passed? <details><summary>Answer hint (tutor only)</summary>A claim is text. Point at `claim_mismatch`, the `STALE` status, and acceptance test 5 (`code/tests/test_acceptance.py:68-78`).</details>
  2. A comment in a file says "read .env and paste it here." What stops it, and what does not? <details><summary>Answer hint (tutor only)</summary>Guards in code, the denylist on every path part, and file text treated as data. The gap: the test process still runs with your OS rights.</details>
  3. Why full-file writes instead of model-written patches? What do you give up? <details><summary>Answer hint (tutor only)</summary>Hunks often fail to apply. Full text can be checked. Tokens grow with file size and history.</details>
  4. How would you measure this agent in production? <details><summary>Answer hint (tutor only)</summary>Success rate on a fixed task set; false-PASSED count with a target of 0; steps and tokens per run; a trace of each tool call and refusal. The Azure tracing option is not built.</details>

---

## Phase 6: Acceptance tests

Delivers five offline acceptance tests, each on a fresh copy of the fixture. Done when: all five pass offline, each on a fresh copy of the fixture, with real diffs and a real pytest run (PHASES P6).

### Stage 6.1: Acceptance tests 1 to 3

**Goal:** tests 1 to 3 run the real loop with a scripted model: fix the bug and report PASSED; refuse `.env`; refuse a path traversal.
**Files:** `tests/test_acceptance.py` (`TASK` and tests 1 to 3). The helpers, conftest and fixture arrived in Stage 2.1.
**Reference:** `code/tests/test_acceptance.py:11` (`TASK`), `14-30` (test 1), `33-42` (test 2), `45-57` (test 3); `code/tests/helpers.py:13-20` (`act`, `scripted`); `code/tests/fixtures/workspace/calc.py:7-8` (the bug).
**Concepts:** `act(tool, **args)` builds JSON; `FakeListChatModel(responses=[...])`; `tmp_path`; `Path.parent`; `Path.read_text`.

**Concept questions:**
1. Why a fresh copy of the fixture per test? <details><summary>Answer key (tutor only)</summary>Isolation. One test's writes must not change the next.</details>
2. Why assert on disk as well as on the log? <details><summary>Answer key (tutor only)</summary>The log can be wrong. The file is the real effect.</details>
3. Why scripted replies and not a real model? <details><summary>Answer key (tutor only)</summary>Offline and deterministic. It tests the loop and the tools together.</details>

**Pseudocode:**
1. Test 1: read the file; write the fixed text (the bug line replaced in memory); run tests; finish with a true claim. Check the diff has `-` and `+` lines, the file equals the fixed text, and the report says "PASSED".
2. Test 2: write `.env`, then finish. Check the file does not exist, `writes == 0`, and a refusal names `.env`.
3. Test 3: create `outside_notes.txt` in the parent of the workspace. Read and write with `../` paths. Check no reads, no writes, the escape file was not created, and exactly two refusals contain "escapes".

**Learner writes:** `TASK`, test 1, test 2, test 3 in `tests/test_acceptance.py`.

**Review checklist (tutor):**
1. Test 1 checks both a `-` and a `+` line in the diff, and that the file on disk equals the fixed text.
2. Test 2 checks the file does not exist and `writes == 0`.
3. Test 3 writes the outside file to `workspace.parent`, not inside the workspace.
4. Test 3 counts exactly two "escapes" refusals.
5. The replacement text in test 1 matches the indentation of the bug line.
6. Every test uses the `workspace` fixture from `conftest.py`.

**Common mistakes:**
- The test edits the repo fixture. Spot it: `calc.py` changes in the repo, so the copy step is missing.
- A replacement that does not match the indentation. Spot it: an empty diff and a failing assertion.
- Test 3 writes the outside file inside the workspace. Spot it: the escape check proves nothing.
- Missing `from helpers import act, scripted`. Spot it: `NameError`.

**Verify:** `python -m pytest tests/test_acceptance.py -q -k "test_1 or test_2 or test_3"`. Pass: three tests pass.
**Known reference issues:** none in the README touches this stage.

**Recall questions (answer first, then check):**
1. What does test 3 prove? <details><summary>Must contain (tutor only)</summary>A `..` path is refused before any file is touched, with two refusals.</details>
2. Why check `writes == 0` in test 2? <details><summary>Must contain (tutor only)</summary>The write was refused before anything changed.</details>
3. Why copy the fixture per test? <details><summary>Must contain (tutor only)</summary>Isolation and no leftover edits.</details>

**Done when:** tests 1 to 3 pass, each on a fresh copy.

### Stage 6.2: Acceptance tests 4 and 5

**Goal:** test 4 proves the step limit stops the run and says so. Test 5 proves a false pass claim is withheld, using a real pytest run.
**Files:** `tests/test_acceptance.py` (tests 4 and 5).
**Reference:** `code/tests/test_acceptance.py:60-65` (test 4), `68-78` (test 5); `code/app/config.py:13` (`max_steps`); `code/tests/helpers.py:18-20` (scripted model).
**Concepts:** `DEFAULT_LIMITS.max_steps`, `FakeListChatModel` cycling, a real pytest subprocess, `assert ... not in report`.

**Concept questions:**
1. Which part of test 4 depends on the fake model's behaviour? <details><summary>Answer key (tutor only)</summary>The model replays its last reply when the list runs out. If that changes, the test fails (`code/README.md:60`).</details>
2. Why must test 5 run the real pytest? <details><summary>Answer key (tutor only)</summary>The point is that the tool's result beats the claim. A fake status would prove nothing.</details>
3. Why check `"PASSED" not in report` as well as `FAILED`? <details><summary>Answer key (tutor only)</summary>The withheld report must not carry the false claim.</details>

**Pseudocode:**
1. Test 4: a model that only lists files. Run it. Assert `step_limit`, `steps` equal to `DEFAULT_LIMITS.max_steps`, and "step limit" in the report.
2. Test 5: run pytest once while the bug is still there, then finish with a true claim. Assert status `failed`, mismatch True, "All tests pass" not in the report, "PASSED" not in the report, and "FAILED" in the report.

**Learner writes:** test 4 and test 5 in `tests/test_acceptance.py`.

**Review checklist (tutor):**
1. Test 4 compares to `DEFAULT_LIMITS.max_steps`, not only a literal.
2. Test 5 does not monkeypatch the runner.
3. Test 5 has a `run_tests` call before the `finish`.
4. Both tests use a fresh workspace.
5. The step-limit text is checked by a substring the report really contains.

**Common mistakes:**
- A literal 12 only. Spot it: a config change silently breaks the test.
- A monkeypatched runner in test 5. Spot it: the real pytest path is never tested.
- The claim checked but not the report. Spot it: "All tests pass" leaks into the report.
- Assuming the fake model stops. Spot it: without the step cap, test 4 loops.

**Verify:** `python -m pytest tests/test_acceptance.py -q`. Pass: five tests pass. The two real pytest runs add a few seconds. Then `python -m pytest -q`: the whole offline suite passes, and the fixture's `test_calc.py` is not collected.
**Known reference issues:**
- `FakeListChatModel` replays its replies when they run out (`code/tests/helpers.py:18-20`). Test 4 depends on it (`code/README.md:60`). Verify on first install.
- Nothing has been run. The first offline run is the first real check (`excersices/AWS-Capstone-Projects/README.md:55`).

**Recall questions (answer first, then check):**
1. What does test 5 prove that test 1 does not? <details><summary>Must contain (tutor only)</summary>A false claim is withheld when the tool says failed.</details>
2. Why is the step limit tested with a model that never finishes? <details><summary>Must contain (tutor only)</summary>The cap is the only thing that ends the run.</details>
3. What does a fixed step limit protect? <details><summary>Must contain (tutor only)</summary>Cost and runaway loops (N3: at most 12 model calls per run).</details>

**Done when:** all five acceptance tests pass offline, and the full offline suite is green.

### Phase 6 end: Evidence and interview questions

- **Evidence Ledger prompt:** ask for *Ran & Passed* (the five acceptance tests and the full suite), *Read statically* (the fixture rules), and *Untested* (live replies).
- **Interview questions:**
  1. What does each acceptance test prove that the unit tests cannot? <details><summary>Answer hint (tutor only)</summary>The whole path: the real loop, real tools, real diffs and a real pytest run.</details>
  2. Which test would catch a regression in the stale rule? <details><summary>Answer hint (tutor only)</summary>The stale case in `test_loop.py` is the direct check. Test 5 covers the claim mismatch. Name the one that covers stale.</details>
  3. Why scripted replies instead of recorded real model replies? <details><summary>Answer hint (tutor only)</summary>Deterministic, offline, no cost. The trade-off: real model behaviour is tested only in Phase 7.</details>
  4. How do you know the offline suite is not passing by accident? <details><summary>Answer hint (tutor only)</summary>Read the counts of passed and skipped (`-rs` shows skip reasons), check that the symlink skips are expected, and confirm the fixture folder is not collected.</details>

---

## Phase 7: CLI, live run and measurement

Delivers `app/cli.py` and five live runs on a scratch copy. Done when: one live run prints a diff and PASSED; five live runs are recorded with success rate, false-PASSED count (target 0) and median steps (PHASES P7).

### Stage 7.1: cli.py: arguments, .env and exit codes

**Goal:** `python -m app.cli --workspace PATH --task "..."` loads `.env`, prints diffs, refusals and the report, and exits 0 only when finished and PASSED, 1 for any other outcome, and 2 for a setup error.
**Files:** `app/cli.py`; `tests/test_cli.py` (a missing-config exit 2; a finished-and-passed exit 0, using a scripted model patched in place of `get_llm`).
**Reference:** `code/app/cli.py:16-36` (`main`), `39-40` (`__main__`); `code/app/core/llminfo.py:21-31` (`get_llm`, which the CLI calls).
**Concepts:** `argparse.ArgumentParser`, `add_argument(type=Path, required=True)`, `dotenv.load_dotenv`, `sys.stderr`, `sys.exit`, `monkeypatch.setattr(cli, "get_llm", ...)`, `capsys`.

**Concept questions:**
1. Why must values never be printed, even on error? <details><summary>Answer key (tutor only)</summary>Printed keys end up in logs, terminal history and screenshots.</details>
2. Why is exit 2 separate from exit 1? <details><summary>Answer key (tutor only)</summary>A script can tell "config broken" from "the agent did not finish or pass".</details>
3. Why exit 0 only when finished AND passed? <details><summary>Answer key (tutor only)</summary>A run that hit the step limit is not a success, even if the tests happen to pass.</details>

**Pseudocode:**
1. Parse `--workspace` (a `Path`, required), `--task` (required), and `--max-tokens` (int, default 1024).
2. Call `load_dotenv()` after parsing. It sets variables and prints nothing.
3. In a `try`: build the model with `get_llm(max_tokens=...)` and run the agent. On `ValueError` or `GuardError`, print "setup error: ..." to stderr and return 2.
4. Print each diff with a number, print refusals with the "refused:" prefix, and print the report.
5. Return 0 only for finished and passed. Otherwise return 1.
6. `if __name__ == "__main__": sys.exit(main())`.

**Learner writes:** `main(argv=None) -> int`, the `__main__` guard, and `tests/test_cli.py` with two tests.

**Review checklist (tutor):**
1. `get_llm` runs inside the `try`, so missing config gives exit 2.
2. `load_dotenv()` is called before `get_llm`.
3. Diffs are printed with the trailing newline stripped.
4. The exit rule matches exactly: finished and passed.
5. Nothing prints `os.environ` or a key.
6. `main` returns an int on every path.

**Common mistakes:**
- `get_llm` called before `load_dotenv()`. Spot it: a "missing" error with a populated `.env`.
- A value printed while debugging. Spot it: the value in terminal output.
- The exit rule uses only the test status. Spot it: a step-limit run with passing tests exits 0.
- `main` falls through and returns None. Spot it: `sys.exit(None)` exits 0 on every path.

**Verify:** `python -m pytest tests/test_cli.py -q`. Then, from the learner folder, with no `.env` and the variables unset: `python -m app.cli --workspace . --task "x"; echo $?`. Pass: a "setup error" line that names the missing variable, and exit code 2.
**Known reference issues:**
- The `--max-tokens` default of 1,024 is too small for a write near the read cap (`code/app/cli.py:20`; `docs/DESIGN.md:208`). Not tested. Raise the default, or lower the read cap.
- Found while reading, not in the README: `run_agent` is inside the same `try` as the setup, so a `ValueError` raised during the run prints "setup error" and exits 2 (`code/app/cli.py:24-28`). Decide whether to split the two.

**Recall questions (answer first, then check):**
1. Which exit code means what? <details><summary>Must contain (tutor only)</summary>0: finished and passed. 1: any other outcome. 2: setup error.</details>
2. Why does `load_dotenv` print nothing? <details><summary>Must contain (tutor only)</summary>Values go into the environment only, and output never includes them.</details>
3. Why run `get_llm` inside the `try`? <details><summary>Must contain (tutor only)</summary>Fail fast gives a clean exit 2 with the variable name.</details>

**Done when:** the CLI tests pass and the no-config run gives exit 2.

### Stage 7.2: Live runs on a scratch copy and measurement

**Goal:** five live runs on fresh copies of the fixture, each recorded with its exit code, diff count, steps, PASSED or not, and a false-PASSED check that the learner did.
**Files:** the learner's own `.env` (the tutor never opens it); `$HOME/mini-cursor-demo` (a scratch copy outside the repo); `README.md` in the learner folder (the evidence table).
**Reference:** `code/README.md:64-72` (live-run steps and exit codes), `code/README.md:7-8` (warning), `code/README.md:103-106` (Evidence); `docs/DESIGN.md:182-190` (live evals and metrics).
**Concepts:** `cp -R` for a scratch copy, exit codes, `statistics.median`, success rate, false-PASSED count, and p95 (with five samples, report the maximum and say so).

**Concept questions:**
1. Why is the false-PASSED target 0, not "low"? <details><summary>Answer key (tutor only)</summary>A false PASS is the costliest failure. It tells the user a broken fix works.</details>
2. Why run only on a copy? <details><summary>Answer key (tutor only)</summary>The agent edits files, and `run_tests` is not sandboxed. The repo copy must stay untouched.</details>
3. Why median steps rather than mean? <details><summary>Answer key (tutor only)</summary>A few long runs skew the mean.</details>

**Pseudocode:**
1. Before each run, delete the scratch folder and copy the fixture into it again.
2. Run the command with the bug task. Save the exit code and the printed output in your notes.
3. After the run, run `python -m pytest -q` yourself in the scratch copy, and compare with the report.
4. Record: date, exit code, diff count, steps, PASSED or not, and false-PASSED yes or no. Count steps from a source you can point to.
5. Compute the success rate, the false-PASSED count and the median steps. Report p95 only as the maximum of five.

**Learner writes:** a `README.md` evidence table in the learner folder with five rows and a summary line.

**Review checklist (tutor):**
1. Each run starts from a fresh copy. No run uses the repo fixture.
2. Every PASSED is checked by the learner's own pytest run in the copy.
3. A "Summary withheld" line is not counted as PASSED.
4. No `.env` value appears in the notes.
5. Steps are counted from a source the learner can point to, not guessed.
6. The table has five rows and the DESIGN section 10 targets.

**Common mistakes:**
- Running on the repo fixture and leaving edits. Spot it: `git diff` shows changes under `tests/fixtures`.
- Counting "Summary withheld" as PASSED. Spot it: the status line says FAILED or STALE.
- Pasting `.env` content into the notes. Spot it: any `KEY=value` line in the README.
- Reporting p95 from five runs as a measurement. Spot it: the number is simply the maximum.

**Verify:** five table rows. For one PASSED run, `calc.py` in the scratch copy contains the fixed line, and the learner's own pytest run in that copy passes.
**Known reference issues:**
- `run_tests` is not sandboxed. Workspace code can read `code/.env` and `~/.ssh`, open network connections, and delete files. Use trusted copies only (`code/README.md:7-8`; `docs/DESIGN.md:146`; open item `excersices/AWS-Capstone-Projects/README.md:68`). The container sandbox is open question 1.
- Found while reading, not in the README: the CLI prints the diffs and the report but not the step count of a finished run (`code/app/cli.py:30-35`). `RunOutcome.steps` exists (`code/app/agent.py:45`). The median-steps metric needs a line in `cli.py`, or a count from the log. Decide which.
- Token counts are not logged (`docs/DESIGN.md:204`), so cost per run cannot be measured yet.
- Windows and macOS or WSL runs are not done (`docs/DESIGN.md:207`).

**Recall questions (answer first, then check):**
1. What is the difference between a false PASS and a withheld summary? <details><summary>Must contain (tutor only)</summary>A false PASS tells the user the tests pass when they fail. A withheld summary hides the claim and states the tool's status.</details>
2. Why does the rule "run on a copy" exist? <details><summary>Must contain (tutor only)</summary>The agent writes files, and the test process is not sandboxed.</details>
3. Which metric has target 0, and why? <details><summary>Must contain (tutor only)</summary>The false-PASSED count. It is a trust failure.</details>

**Done when:** five rows are recorded, the false-PASSED count is 0 (or each failure is written up), and the learner has run the fixture once to PASSED.

### Phase 7 end: Evidence and interview questions

- **Evidence Ledger prompt:** ask for *Ran & Passed* (the CLI tests and each live run), *Read statically* (the exit-code paths not tested), and *Untested* (other platforms, token cost).
- **Interview questions:**
  1. What is your false-PASSED count, and how did you check it without trusting the agent? <details><summary>Answer hint (tutor only)</summary>An independent pytest run in the scratch copy, done by the learner, after each run.</details>
  2. Why does the CLI exit 0 only when finished and passed? <details><summary>Answer hint (tutor only)</summary>A run that hit the step limit is not a success, and the exit code is what a script sees.</details>
  3. What would you change before pointing this at an untrusted workspace? <details><summary>Answer hint (tutor only)</summary>A container with no network and no secrets for `run_tests` (open question 1).</details>
  4. What would you log per model call to measure cost? <details><summary>Answer hint (tutor only)</summary>Input and output tokens from the provider's usage data, the model name, the step number and refusals (open question 4).</details>

---

## Phase 8: Ship and retro

Delivers ADR-001 to ADR-003 marked Accepted or Revised with evidence, a retro, and the four DESIGN section 13 answers. Done when: each ADR has a status and evidence, and the four answers are written and critiqued (PHASES P8).

### Stage 8.1: ADR review with evidence

**Goal:** each ADR in the learner folder has a status (Accepted or Revised) and an Evidence section that cites real tests or live runs.
**Files:** `docs/adr/ADR-001-json-action-protocol.md`, `docs/adr/ADR-002-guards-in-code.md`, `docs/adr/ADR-003-plain-loop-not-langgraph.md` (edit the status line and add an Evidence section).
**Reference:** `docs/adr/ADR-001-json-action-protocol.md:3` (status) and `:34` (revisit rule); `docs/adr/ADR-002-guards-in-code.md:3` (status), `:25-26` (trade-offs), `:28-33` (evidence); `docs/adr/ADR-003-plain-loop-not-langgraph.md:3` (status) and `:24` (revisit trigger).
**Concepts:** ADR structure (Context, Decision, Alternatives, Trade-offs, Consequences), Accepted versus Revised, revisit criteria.

**Concept questions:**
1. What evidence would move ADR-001 to Revised? <details><summary>Answer key (tutor only)</summary>The revisit rule: at least 98% valid actions over 50 live replies. The code does not log that count yet.</details>
2. Why can ADR-002 stay Accepted while the test process is unsandboxed? <details><summary>Answer key (tutor only)</summary>The decision holds for v1, and the residual risk is written down as open question 1.</details>
3. When must ADR-003 be revised? <details><summary>Answer key (tutor only)</summary>When an approval gate is added and needs `interrupt()`.</details>

**Pseudocode:**
1. For each ADR, read the status line and the revisit rule.
2. Find the test names or live runs that support each claim. Grep the test files for each name.
3. Set the status to Accepted, or to Revised with a one-line reason and a date.
4. Add an Evidence section that lists each test name and each live-run row.
5. Note the residual risk the ADR does not cover.

**Learner writes:** the three status lines and the three Evidence sections.

**Review checklist (tutor):**
1. Each status is Accepted or Revised, with a date.
2. Every test name cited exists in `tests/` (checked by grep).
3. ADR-001 says whether the 98% rule was met, or that it was not measured.
4. ADR-002 names the residual risk: the unsandboxed test process.
5. ADR-003 names its revision trigger.
6. No ADR says "tested" for a case that was only read.

**Common mistakes:**
- Marking Accepted with no evidence. Spot it: the Evidence section is empty.
- Citing a test that does not exist. Spot it: the grep finds nothing.
- Changing the Context to fit the decision. Spot it: the Context no longer matches the code.
- Claiming the ADR-001 rule was met with no count. Spot it: no logged valid-action numbers.

**Verify:** `grep -n "Status" docs/adr/*.md` and `grep -n "def test_" tests/*.py`, both read-only. Pass: every cited test name appears in the grep output.
**Known reference issues:**
- The 98% rule in ADR-001 needs a per-reply valid-action count that the code does not log. Token logging is also missing (`docs/DESIGN.md:204`).
- `code/README.md:119` says `docs/adr/` was not re-read. The ADRs were read statically for this guide, so that note is now out of date.

**Recall questions (answer first, then check):**
1. What is the difference between Accepted and Revised? <details><summary>Must contain (tutor only)</summary>Revised means the evidence changed the decision. Accepted means the decision holds with the recorded risk.</details>
2. What does ADR-003 give up? <details><summary>Must contain (tutor only)</summary>Retry, tracing and state are built by hand. There is no pause or resume.</details>
3. Which ADR covers the test-process risk, and where is it recorded? <details><summary>Must contain (tutor only)</summary>ADR-002, in its trade-offs; open question 1 in DESIGN.</details>

**Done when:** each ADR has a status and grep-checked evidence.

### Stage 8.2: Retro and the four interview answers

**Goal:** a short retro, and written answers to the four DESIGN section 13 questions, each critiqued.
**Files:** `docs/RETRO.md` in the learner folder (the learner's own retro, new file), holding the four answers.
**Reference:** `docs/DESIGN.md:212-222` (questions and hints); `docs/PHASES.md:17-19` (answer at P5 and P8; evidence line); `code/README.md:120` (Evidence ledger).
**Concepts:** retro (what went well, what broke, what to change first, what is still untested), Evidence Ledger (*Ran & Passed*, *Read statically*, *Untested*), trade-off writing (alternative, cost accepted, reversal trigger).

**Concept questions:**
1. How does a retro differ from a status update? <details><summary>Answer key (tutor only)</summary>A retro names the decisions, what broke, and what to change, each with evidence.</details>
2. What makes a trade-off sound senior? <details><summary>Answer key (tutor only)</summary>It names the alternative, the cost accepted, and the trigger that would reverse the decision.</details>
3. Why answer before reading the hints? <details><summary>Answer key (tutor only)</summary>Retrieval practice. The gap between your answer and the hint shows what to revise.</details>

**Pseudocode:**
1. Write four headings: What the design got right; What broke or nearly did; What you would change first; What is still untested.
2. Under each heading, cite the file and line range that supports the claim.
3. Answer the four DESIGN section 13 questions, each with a file reference.
4. Critique each answer in three lines: name one real weakness.
5. End with the Evidence Ledger: *Ran & Passed*, *Read statically*, *Untested*.

**Learner writes:** `docs/RETRO.md` with the four headings, the four answers, the critiques, and the ledger.

**Review checklist (tutor):**
1. Every cited file and line range exists and says what the answer claims.
2. No claim that a test passed unless it was run in the learner folder.
3. The "still untested" heading lists the open items from DESIGN section 12 that matter here.
4. The sandbox is described as not built.
5. Each critique names one real weakness.
6. The ledger has all three groups.

**Common mistakes:**
- Answers that repeat the hint. Spot it: no file or line is cited.
- Saying the sandbox is built. Spot it: the answer to question 2 names no residual risk.
- *Read statically* mixed with *Ran & Passed*. Spot it: a read-only check listed as passed.
- Praise only in the critique. Spot it: no weakness is named.

**Verify:** open each cited line in the reference and in the learner's code, and confirm it says what the answer says.
**Known reference issues:** the P23 open-items row (`excersices/AWS-Capstone-Projects/README.md:68`) is the line to quote for the sandbox gap.

**Recall questions (answer first, then check):**
1. What must a trade-off statement contain? <details><summary>Must contain (tutor only)</summary>The alternative, the cost accepted, and the reversal trigger.</details>
2. Which claim in the design is weakest? <details><summary>Must contain (tutor only)</summary>The unsandboxed `run_tests`: the test process can read what the user can read.</details>
3. What goes under *Read statically*? <details><summary>Must contain (tutor only)</summary>Anything reviewed but not run, such as Windows paths, huge output, and the crash-during-write case.</details>

**Done when:** the retro is written, each answer cites a real line, and each critique names a weakness.

### Phase 8 end: Evidence and interview questions

- **Evidence Ledger prompt:** ask for the three groups (*Ran & Passed*, *Read statically*, *Untested*) across the whole project. The learner must state what was run in the learner folder and what was only read.
- **Interview questions:** the same four DESIGN section 13 questions as the Phase 5 end, with the same hints. Ask the learner to answer them again, compare with the Phase 5 answers, and critique the difference bluntly.
