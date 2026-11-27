# p23 Mini Cursor: tutoring stages

How to use: one stage per tutoring turn group. Do the stages in order. Never skip "Learner writes" or "Review checklist".
Learner folder: `excersices/Capstone-Practice/p23-mini-cursor/` (create it if missing). Reference: `excersices/AWS-Capstone-Projects/p23-mini-cursor/code/`.
File paths in each stage are relative to the learner folder. Run every Verify command from the learner folder, with the venv active.
Tests: the learner writes a test file for each stage. The reference test file is for comparison after the learner's own attempt, never the answer. Stages before 2.1 use `tmp_path` for any folder. The shared `tests/helpers.py`, `tests/conftest.py` and the fixture copy arrive in Stage 2.1.
Secrets: check key names only. Never open `.env` and never print a value. The live runs in Stage 7.3 are the learner's own. The tutor does not run live model calls.
Line numbers: taken from the reference files after the 27 Nov 2026 fix pass. A range ends at the next top-level block, so it can include a blank line.

## Module warm-up (once, before Phase 0)

1. Why does `Workspace.resolve()` call `Path.resolve()` and then `is_relative_to(root)`, instead of checking the string prefix? <details><summary>Answer key (tutor only)</summary>`..` and symlinks change the real path after the join. A prefix check passes `/work-evil` for root `/work`, and it cannot see a link.</details>
2. Why does the denylist run twice in `resolve()`: once on the spelling the model used and once on the real path? <details><summary>Answer key (tutor only)</summary>The first check catches `.env` typed directly. The second catches a harmless name, such as `notes.txt`, that links to `.env`.</details>
3. Why does `run_command` split the string with `shlex` and check the program name, and still never give it to a shell? <details><summary>Answer key (tutor only)</summary>The check needs argv to know the program and each path. A shell would expand `$`, globs and `;`, which the checks did not see. `shell=False` makes the argv the only thing that runs (DESIGN D5, S19).</details>
4. Who decides whether the tests passed, and when is a result "stale"? <details><summary>Answer key (tutor only)</summary>The last pytest record in `RunLog`, read by `_outcome`. A result is stale when an approved write happened after that run.</details>

---

## Phase 0: Scaffold and model config

Delivers the project skeleton, `app/config.py` (limits) and `app/core/llminfo.py` with `get_llm()`. Done when: `test_llminfo.py` passes: a missing variable raises `ValueError` that names it (PHASES P0).

### Stage 0.1: Skeleton, requirements and pytest config

**Goal:** the learner folder has the package layout, requirement ranges, `pytest.ini`, a names-only `.env.example`, and `python -m pytest -q` runs with no tests collected.
**Files:** `requirements.txt`, `pytest.ini`, `.env.example`, `app/__init__.py`, `app/core/__init__.py`, an empty `tests/` folder.
**Reference:** `code/requirements.txt:1-9`; `code/pytest.ini:1-5`; `code/app/__init__.py:1`; `code/app/core/__init__.py:1`. `code/.env.example` is for key names only, with no line range. The four names are read from `code/app/core/llminfo.py:21-27`.
**Concepts:** `[pytest]` keys `testpaths`, `pythonpath`, `norecursedirs`; `python3.12 -m venv`; `langchain-core`, `langchain-anthropic`, `langchain-openai`, `pydantic` v2, `python-dotenv`; pytest exit code 5 (no tests collected).
**Concept questions:**
1. Why does `pythonpath = .` matter for `from app.core.llminfo import get_llm` in a test? <details><summary>Answer key (tutor only)</summary>pytest puts the pythonpath entry on `sys.path`, so the `app` package imports from the project root.</details>
2. Why is `fixtures` in `norecursedirs`? <details><summary>Answer key (tutor only)</summary>The sample project holds a test that fails on purpose (the tip bug). Collecting it would turn the offline suite red.</details>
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
**Known reference issues:** Python 3.12 is assumed (`code/README.md`, "Setup"). Windows activation is `.venv\Scripts\activate` (`code/README.md`, "Setup").

**Recall questions (answer first, then check):**
1. What does `pythonpath` do, and what breaks without it? <details><summary>Must contain (tutor only)</summary>The project root goes on `sys.path`; `app` imports fail without it.</details>
2. Why is `fixtures` excluded from collection? <details><summary>Must contain (tutor only)</summary>The sample project has a failing test on purpose; the offline suite must not collect it.</details>
3. Name the four environment variables and where a value may live. <details><summary>Must contain (tutor only)</summary>The four names; values only in the local `.env`, never committed.</details>

**Done when:** the venv installs, `python -m pytest -q` exits 5 with no errors, and the four names match `llminfo.py`.

### Stage 0.2: config.py limits and get_llm

**Goal:** `app/config.py` holds the fixed limits and the pytest argv, and `get_llm()` builds a LangChain chat model from the environment and fails fast.
**Files:** `app/config.py`, `app/core/llminfo.py`, `tests/test_llminfo.py`.
**Reference:** `code/app/config.py:8` (`PYTEST_ARGV`), `code/app/config.py:11-21` (`Limits` and `DEFAULT_LIMITS`); `code/app/core/llminfo.py:11-31` (`PROVIDERS`, `_require`, `get_llm`); `code/tests/test_llminfo.py:11-44`.
**Concepts:** `@dataclass(frozen=True)`; `os.getenv`; `ValueError` messages that name the variable; `ChatAnthropic(base_url=..., api_key=..., max_tokens=..., temperature=0)`; `ChatOpenAI` with the same arguments; `pytest.MonkeyPatch.setenv`.
**Concept questions:**
1. Why are the limits a frozen dataclass and not module variables that the CLI could change? <details><summary>Answer key (tutor only)</summary>A frozen object cannot be changed by mistake or by a flag. Neither the model nor the CLI can raise the limits (DESIGN D8).</details>
2. Why does `get_llm()` make no network call? <details><summary>Answer key (tutor only)</summary>The config tests run offline. A bad key shows at the first real call, not at import time.</details>
3. Why does a missing value raise `ValueError` and not return a default? <details><summary>Answer key (tutor only)</summary>A silent default hides a misconfigured provider. Failing fast is the repo rule (AGENTS.md, "Coding & architecture rules").</details>

**Pseudocode:**
1. In `config.py`, write `PYTEST_ARGV` as a tuple: `-m`, `pytest`, `-q`, `--tb=short`, `-p`, `no:cacheprovider`.
2. Write `Limits` as a frozen dataclass with five fields: max steps (12), max writes (5), test timeout (60), command timeout (30), read cap (20,000), output cap (4,000). Make `DEFAULT_LIMITS = Limits()`.
3. In `llminfo.py`, write `_require(name)`: read the variable, strip it, raise `ValueError` naming it if empty.
4. Write `get_llm(max_tokens)`: require the provider, check it is in `PROVIDERS`, require model, base URL and key, then return the matching class.

**Learner writes:**
- `app/config.py` with `PYTEST_ARGV`, `Limits` and `DEFAULT_LIMITS`.
- `app/core/llminfo.py` with `PROVIDERS`, `_require` and `get_llm`.
- `tests/test_llminfo.py` with the missing-value, unknown-provider and two provider-type tests.

**Review checklist (tutor):**
1. `Limits` is `frozen=True`, and `max_steps` is 12, `max_writes` is 5, `max_output_chars` is 4,000.
2. `_require` raises `ValueError` with the variable name in the message, and never prints the value.
3. `get_llm` checks the provider before it reads the model and key, so a bad provider name gets the right error.
4. The `anthropic` branch returns `ChatAnthropic`; the other returns `ChatOpenAI`.
5. `temperature=0` is set on both classes, so runs are repeatable.

**Common mistakes:**
- A default for the key (`os.getenv(..., "")`) that lets an empty key through. Spot it: the missing-value test fails for `MINI_CURSOR_LLM_API_KEY`.
- Limits as a plain class with attributes the CLI can set. Spot it: `Limits` is not frozen.
- Forgetting `max_tokens`. Spot it: `get_llm(max_tokens=...)` has no effect on the provider call.

**Verify:** `python -m pytest -q tests/test_llminfo.py`. Pass: 7 tests passed (the missing-value test runs once per variable, four times, plus the unknown-provider and two provider-type tests).
**Known reference issues:** `ChatAnthropic` must accept `base_url` and `api_key` as aliases. If a new `langchain-anthropic` renames them, `test_anthropic_provider_builds_chat_anthropic` fails (`code/README.md`, "Verify on first install").

**Recall questions (answer first, then check):**
1. What makes `get_llm()` fail fast, and where would the error appear? <details><summary>Must contain (tutor only)</summary>`_require` raises `ValueError` naming the variable at the call, before any network request.</details>
2. Why is `Limits` frozen? <details><summary>Must contain (tutor only)</summary>Neither the model nor the CLI can change the limits at run time.</details>
3. Name the two provider classes and when each is used. <details><summary>Must contain (tutor only)</summary>`anthropic` gives `ChatAnthropic`; `openai_compatible` gives `ChatOpenAI` (DeepInfra, Ollama).</details>

**Done when:** `test_llminfo.py` passes, and `Limits` matches the numbers in DESIGN section 6.

### Phase 0 end: Evidence and interview questions

- **Evidence Ledger prompt:** ask for *Ran & Passed* (the config tests), *Read statically* (anything read but not run, such as the `ChatAnthropic` aliases), and *Untested* (live model calls).
- **Interview questions:**
  1. How would you switch from Azure AI Foundry Claude to a local Ollama model without changing the agent loop? <details><summary>Answer hint (tutor only)</summary>Change the env values and provider (`openai_compatible`, `base_url`). The loop only sees `BaseChatModel`, so no loop code changes.</details>
  2. What does "no network call at construction" buy you? <details><summary>Answer hint (tutor only)</summary>Config tests run offline and fast, and a bad key shows at the first real call, not at import time.</details>
  3. How do you keep a secret out of logs, traces and exception text? <details><summary>Answer hint (tutor only)</summary>Never format the value into a message, load it from env only, and check every error path. Name the one path you have not tested.</details>
  4. Why does the provider switch sit in code and not in a config file the model can edit? <details><summary>Answer hint (tutor only)</summary>Config is read once at start-up from the operator's env; the model has no access to it. Limits are constants for the same reason (D8).</details>

---

## Phase 1: Path guards

Delivers `app/errors.py` and the path rules in `app/guards.py`, including the denylist with `.ssh` and `.aws`. Done when: `test_guards.py` passes: 15 refused spellings, 6 allowed paths, 17 documented secret names, and the file and folder link escapes refused (PHASES P1).

### Stage 1.1: Error types and workspace resolve

**Goal:** `GuardError`, `ToolError` and `ActionError` exist, and `Workspace.resolve()` refuses absolute paths, `..` and symlinks out of the root.
**Files:** `app/errors.py`, `app/guards.py`, `tests/test_guards.py` (first half: refused, allowed, and link tests).
**Reference:** `code/app/errors.py:1-15`; `code/app/guards.py:37-63` (`Workspace`, `__init__` at 42, `resolve` at 47-59, `rel` at 61-63); `code/tests/test_guards.py:34-53` (`REFUSED`, `ALLOWED`), `code/tests/test_guards.py:54-82` (refused and allowed tests, file link).
**Concepts:** `Path.resolve()`, `Path.is_relative_to`, `Path.is_absolute`, `os.symlink`, `pytest.skip` when symlinks are not allowed, `pytest.raises(GuardError, match=...)`.
**Concept questions:**
1. Why does `resolve()` call `Path.resolve()` before the containment check? <details><summary>Answer key (tutor only)</summary>A symlink changes the real path. Only the resolved path shows where the file really is.</details>
2. Why is `""` in the refused list? <details><summary>Answer key (tutor only)</summary>An empty path would mean the root. Refusing it stops a listing or a write from landing on the folder itself by accident.</details>
3. Why does the test skip instead of fail when symlinks cannot be made? <details><summary>Answer key (tutor only)</summary>Windows without developer mode cannot create symlinks. A skip is honest; a failure would hide the real result.</details>

**Pseudocode:**
1. Define three exception classes, each with a one-line docstring: `GuardError(Exception)`, `ToolError(Exception)`, `ActionError(ValueError)`.
2. `Workspace.__init__(root)`: store `Path(root).resolve()`, raise `GuardError` if it is not a folder.
3. `resolve(raw)`: refuse empty strings, NUL bytes, and absolute paths (`Path.is_absolute` or a leading `/` or `\`).
4. Join the root with the raw path and call `.resolve()`. If the result is not `is_relative_to(root)`, raise `GuardError`.
5. Return the resolved path. Leave the denylist call to Stage 1.2.

**Learner writes:**
- `app/errors.py` with the three classes.
- `app/guards.py` with `Workspace.__init__`, `resolve` and `rel` (without the denylist yet).
- `tests/test_guards.py` with `test_refused_paths`, `test_allowed_paths_stay_inside_the_root` and `test_symlink_pointing_outside_is_refused`.

**Review checklist (tutor):**
1. `resolve()` calls `.resolve()` on the joined path, not on the raw string.
2. The containment check uses `is_relative_to`, not `startswith` on strings.
3. `GuardError` is raised for absolute paths, `..` escapes and empty input; `ToolError` is not used here.
4. `rel()` returns a POSIX string, so the same test passes on Windows.
5. The symlink test skips with a reason when `os.symlink` fails.

**Common mistakes:**
- `str(path).startswith(str(root))`. Spot it: `/work-evil` passes for root `/work`.
- Checking containment before `.resolve()`. Spot it: a symlink passes the check.
- Raising `ValueError` where `GuardError` is expected. Spot it: `pytest.raises(GuardError)` fails.

**Verify:** `python -m pytest -q tests/test_guards.py -k "refused or allowed or symlink_pointing_outside"`. Pass: all selected tests pass, and the symlink test passes or skips with a reason.
**Known reference issues:** the symlink tests skip, and do not fail, where symlinks cannot be created (`code/README.md`, "Verify on first install").

**Recall questions (answer first, then check):**
1. What are the two containment checks, and why both? <details><summary>Must contain (tutor only)</summary>The spelling check before the join, and the real-path `is_relative_to` after `resolve()`. Symlinks are only caught by the second.</details>
2. Which exception class does a refused path raise, and who reads it? <details><summary>Must contain (tutor only)</summary>`GuardError`. `dispatch.py` turns it into `refused:` for the model.</details>
3. Why does the refused list include `""` and `"bad\x00name"`? <details><summary>Must contain (tutor only)</summary>Empty input means the root, and a NUL byte breaks the OS call. Both are refused before any path is joined.</details>

**Done when:** the refused, allowed and symlink tests pass or skip with a reason, and `resolve()` has no string-prefix check.

### Stage 1.2: Denylist, is_hidden and secret names

**Goal:** the denylist refuses `.env*`, `.git`, `.ssh`, `.aws`, keys, `id_rsa`, and secret-like names on every path part, and `is_hidden()` tells the listing and grep filters which names to hide.
**Files:** `app/guards.py` (add `DENY_NAME`, `check_denied`, `is_hidden`, and the two checks in `resolve`), `tests/test_guards.py` (the documented-secret and `is_hidden` tests).
**Reference:** `code/app/guards.py:11-17` (`DENY_NAME`, now with `\.ssh` and `\.aws`); `code/app/guards.py:18-27` (`check_denied`, the colon and trailing-dot rules); `code/app/guards.py:28-36` (`is_hidden`); `code/tests/test_guards.py:14-33` (`DOCUMENTED_SECRETS`); `code/tests/test_guards.py:105-112` (`is_hidden` tests).
**Concepts:** `re.compile` with `re.IGNORECASE`; anchored alternation `^(...)$`; `str.rstrip(" .")`; `PurePosixPath(rel).parts`; NTFS alternate streams (`name::$DATA`) and drive letters (`:`).
**Concept questions:**
1. Why is `.ssh` in the denylist when the agent only works on code? <details><summary>Answer key (tutor only)</summary>A model can be steered by a file's text to read keys. `~/.ssh/id_rsa` has a `.ssh` part, so it is refused even though `~` is not expanded (S18).</details>
2. Why strip trailing dots and spaces before matching? <details><summary>Answer key (tutor only)</summary>Windows silently drops them, so `.env.` is written as `.env`. Matching the stripped name closes that trick.</details>
3. Why does the check run on the resolved path as well as the spelling? <details><summary>Answer key (tutor only)</summary>A harmless name such as `notes.txt` can link to `.env`. Only the real name after `resolve()` shows that.</details>

**Pseudocode:**
1. Write `DENY_NAME` as one anchored, case-insensitive regex. Alternatives: `.env` with an optional suffix, `.git`, `.ssh`, `.aws`, `*.pem`, `*.key`, `*.p12`, `*.pfx`, `id_rsa` and `id_ed25519` (with optional `.pub`), and names containing `secret`, `credential`, `password`, `token` or `api key`.
2. `check_denied(parts)`: for each part, raise `GuardError` if it has a colon. Raise `GuardError` if `DENY_NAME` matches the part with trailing dots and spaces stripped.
3. In `resolve()`, call `check_denied` on the spelled parts before the join, and on the relative parts after `resolve()`.
4. `is_hidden(rel)`: take `PurePosixPath(rel).parts`, return `True` if `check_denied` raises, otherwise `False`.

**Learner writes:**
- The regex and `check_denied` in `app/guards.py`.
- The two `check_denied` calls in `resolve()`.
- `is_hidden()` in `app/guards.py`.
- `tests/test_guards.py`: `DOCUMENTED_SECRETS` with the `.ssh` and `.aws` names, and the two `is_hidden` tests.

**Review checklist (tutor):**
1. The regex is anchored with `^` and `$`, so `.gitignore` is not refused.
2. `.ssh` and `.aws` are in the alternation, and `~/.ssh/id_rsa` is refused by `REFUSED`.
3. `check_denied` strips trailing dots and spaces before matching, and refuses colons.
4. `resolve()` calls `check_denied` twice: once on the spelling, once on the real path.
5. `is_hidden` returns `True` for `.env`, `.ssh/id_rsa`, `.aws/credentials` and `keys/x.pem`, and `False` for `bill_splitter.py`.

**Common mistakes:**
- The regex not anchored. Spot it: `.gitignore` is refused, or `my.env.notes` matches.
- Only the spelling checked, not the real path. Spot it: `test_innocent_name_linking_to_a_secret_file_is_refused` fails.
- Stripping the name but not matching against the stripped name. Spot it: `.env.` passes.

**Verify:** `python -m pytest -q tests/test_guards.py`. Pass: all tests pass; 17 documented names are refused; `is_hidden` tests pass.
**Known reference issues:** the denylist is a name rule, so `tokenizer.py` matches `token` (a false positive; DESIGN open question 6). A file named `.env` in a subfolder is refused too (by design).

**Recall questions (answer first, then check):**
1. Name three things the denylist refuses that a path-only check would miss. <details><summary>Must contain (tutor only)</summary>Any of: `.env` in a subfolder, `.ssh` or `.aws` in `~/`, a `.pem` or `.key` file, `id_rsa`, a Windows trailing dot or colon, a harmless link to `.env`.</details>
2. Why does `is_hidden` exist if `resolve()` already refuses secrets? <details><summary>Must contain (tutor only)</summary>Listings and grep output must hide secret names without raising an error for every entry.</details>
3. Why is `.gitignore` allowed? <details><summary>Must contain (tutor only)</summary>The regex matches `.git` only as a whole name, so `.gitignore` is an ordinary file.</details>

**Done when:** the documented-secret, `is_hidden` and refused tests all pass, and `.ssh` and `.aws` are refused in both spellings.

### Phase 1 end: Evidence and interview questions

- **Evidence Ledger prompt:** ask for *Ran & Passed* (the guard tests), *Read statically* (the Windows name rules), and *Untested* (the crash case and CRLF).
- **Interview questions:**
  1. Why is the path check in code rather than in the system prompt? <details><summary>Answer hint (tutor only)</summary>A prompt is advice. File text can steer the model around it. A guard in code runs whatever the model says (ADR-002).</details>
  2. Which path is safer: a denylist or an allowlist of file names? <details><summary>Answer hint (tutor only)</summary>An allowlist is stricter but blocks new files a task needs. The denylist here is a name rule with known false positives (`tokenizer.py`). Say which you would pick for a team repo and why.</details>
  3. A symlink points from a harmless name to `.env`. Walk through what happens. <details><summary>Answer hint (tutor only)</summary>The spelled name passes. `resolve()` follows the link. The second `check_denied` sees `.env` and refuses.</details>
  4. What does the denylist not stop? <details><summary>Answer hint (tutor only)</summary>Test code that reads files. Once the human approves pytest, the test process runs with the OS rights. The denylist stops the agent naming a file, not the code it runs (DESIGN section 8, warning).</details>

---

## Phase 2: File tools, find and approved writes

Delivers the run records and the tool context in `app/state.py`, and the file tools in `app/tools/files.py`: `list_files`, `read_file`, `find_files` and `write_file`, with the approval prompt and the diff. Done when: `test_files.py` passes: secret names hidden, `find_files` refuses `../*`, a write without a read is refused, a rejected write changes nothing, an approved write records its diff (PHASES P2).

### Stage 2.1: Run records, cap and test scaffolding

**Goal:** `RunLog`, `ToolContext` (with `approve`) and `deny_all` exist, `cap()` shortens long output, and the shared test scaffolding copies the sample project for each test.
**Files:** `app/state.py`, `app/tools/common.py`, `tests/conftest.py`, `tests/helpers.py`.
**Reference:** `code/app/state.py:11-14` (`TestStatus`, `Approver`), `code/app/state.py:15-19` (`deny_all`), `code/app/state.py:21-49` (`TestRun`, `RunLog` with `test_status`, `ToolContext`); `code/app/tools/common.py:6-10` (`cap`); `code/tests/conftest.py:12-16` (`workspace` fixture); `code/tests/helpers.py:13-40` (`FIXTURE`, `act`, `batch`, `scripted`, `Approvals`).
**Concepts:** `@dataclass` with `field(default_factory=...)`; `Callable[[str], bool]`; `Literal` type aliases; `shutil.copytree` for a fresh fixture; `FakeListChatModel` (the scripted model); the approver as a plain callable.
**Concept questions:**
1. Why does `deny_all` exist? <details><summary>Answer key (tutor only)</summary>A caller that forgets to pass an approver must approve nothing. The safe default is no (D10).</details>
2. Why is `RunLog` per question and not per session? <details><summary>Answer key (tutor only)</summary>The site's limits are per question (5 writes, 12 replies). Staleness uses the same log, so a result cannot go stale from another question's write (DESIGN section 7).</details>
3. Why does `test_status()` return `stale` before the last result? <details><summary>Answer key (tutor only)</summary>A passing run from before a write says nothing about the current files. Only a run after the last write counts.</details>

**Pseudocode:**
1. In `state.py`, define `TestStatus` as a `Literal` of five strings, and `Approver` as `Callable[[str], bool]`.
2. Write `deny_all(_request)` returning `False`.
3. Write `TestRun` (status, exit code, output) and `RunLog` with lists and a set, plus `writes` and `tests_stale`.
4. Write `RunLog.test_status()`: `not_run` with no runs; `stale` when `tests_stale`; otherwise the last run's status.
5. Write `ToolContext` with `ws`, `log`, `limits`, and `approve` defaulting to `deny_all`.
6. In `common.py`, write `cap(text, limit)`: return the text if short, otherwise cut it and append a truncation notice.
7. In `helpers.py`, write `Approvals` with a recorded `asked` list and a fixed answer.

**Learner writes:**
- `app/state.py` with `TestStatus`, `Approver`, `deny_all`, `TestRun`, `RunLog`, `ToolContext`.
- `app/tools/common.py` with `cap`.
- `tests/conftest.py` with the `workspace` fixture (copy the fixture folder to `tmp_path`).
- `tests/helpers.py` with `FIXTURE`, `act`, `batch`, `scripted` and `Approvals`. Copy the sample project into `tests/fixtures/sample_project/` first (reference files listed in Stage 6.2).

**Review checklist (tutor):**
1. `ToolContext.approve` defaults to `deny_all`, not to a function that says yes.
2. `test_status()` checks `tests_stale` before it looks at the last run.
3. `cap()` says how much was cut, so the model knows it saw part of the output.
4. `helpers.py` imports only `langchain_core` and the standard library at the top (no `app` imports), so Phase 1 tests still collect.
5. `conftest.py` copies the fixture into `tmp_path`, so the repo copy is never written.

**Common mistakes:**
- `approve` defaulting to `lambda _: True`. Spot it: a test with no approver writes files.
- `tests_stale` not reset after a pytest run. Spot it: `test_edit_after_a_passing_run_is_stale` fails in reverse.
- `helpers.py` importing `app.tools` at the top. Spot it: Phase 1 collection fails with an import error.

**Verify:** `python -m pytest -q --co` (collect only). Pass: no import errors; the collected count matches the tests that exist at this phase.
**Known reference issues:** none for this stage.

**Recall questions (answer first, then check):**
1. What is the default approver, and why? <details><summary>Must contain (tutor only)</summary>`deny_all`. A missing approver approves nothing.</details>
2. When is a test status `stale`? <details><summary>Must contain (tutor only)</summary>When an approved write happened after the last pytest run.</details>
3. Why does `cap()` add a notice? <details><summary>Must contain (tutor only)</summary>The model must know it saw only part of the output, or it will reason from a partial view as if it were whole.</details>

**Done when:** `state.py`, `common.py`, `conftest.py` and `helpers.py` exist, and collection works with only Phase 1 and Phase 2 files.

### Stage 2.2: list_files, find_files and read_file

**Goal:** `list_files` and `find_files` return only visible relative paths; `read_file` returns the text and marks the file as read only when the read was complete.
**Files:** `app/tools/files.py` (the first three tools), `tests/test_files.py` (listing, find and read tests).
**Reference:** `code/app/tools/files.py:16-18` (`MAX_LISTED`), `code/app/tools/files.py:19-35` (`_allowed`, `_walk`), `code/app/tools/files.py:37-47` (`list_files`), `code/app/tools/files.py:48-59` (`find_files`), `code/app/tools/files.py:60-70` (`read_file`); `code/tests/test_files.py:25-65` (listing, symlinked folder, find tests).
**Concepts:** `os.walk` and pruning `dirnames[:]` in place; `itertools.islice`; `Path.glob` on the root; a `GuardError` from `resolve()` as the hidden-name filter; `read_text(encoding="utf-8", errors="replace")`.
**Concept questions:**
1. Why does `_walk` prune denied folders before it descends? <details><summary>Answer key (tutor only)</summary>Descending into `.ssh` and then filtering each file would still read the folder's names. Pruning stops the walk at the folder (S18).</details>
2. Why does `find_files` refuse `../*` before it calls `glob`? <details><summary>Answer key (tutor only)</summary>`glob` with `..` leaves the root, and its results would be filtered too late. The check stops the search first.</details>
3. Why does `read_file` add the path to `read_paths` only when `len(text) <= limit`? <details><summary>Answer key (tutor only)</summary>A cut file cannot be written back whole. Without the complete read, a later write would replace content the model never saw (F7).</details>

**Pseudocode:**
1. `_allowed(ws, full)`: call `ws.resolve(ws.rel(full))`; return `False` on `GuardError`, `True` otherwise.
2. `_walk(ws, base)`: `os.walk(base)`; prune `dirnames` to the allowed ones in place; yield the relative path of each allowed file, sorted.
3. `list_files(ws, path)`: resolve the path, refuse a non-folder with `ToolError`, take at most `MAX_LISTED + 1` names with `islice`, and append a note if there are more.
4. `find_files(ws, pattern)`: refuse empty patterns, leading `/` and `..` parts with `GuardError`; glob the root; keep files that pass `_allowed`; return at most `MAX_LISTED` names.
5. `read_file(ctx, path)`: resolve, refuse a non-file with `ToolError`, read the text, add the path to `ctx.log.read_paths` only when it fits the cap, and return the capped text.

**Learner writes:**
- `list_files`, `find_files`, `read_file` and the helpers in `app/tools/files.py`.
- `tests/test_files.py`: `test_listing_hides_env_git_ssh_and_aws`, `test_symlinked_folder_is_not_walked`, `test_find_files_matches_by_glob`, `test_find_files_refuses_patterns_that_leave_the_root`, `test_find_files_does_not_list_secret_names`.

**Review checklist (tutor):**
1. `_walk` assigns to `dirnames[:]` (in place); `dirnames = ...` would not stop the walk.
2. `list_files` never lists a denied name, including `.env` and `.ssh`.
3. `find_files` checks the pattern before it globs, and filters each match with `_allowed`.
4. `read_file` adds to `read_paths` only on a complete read.
5. The returned path in `find_files` and `list_files` is relative and POSIX (`ws.rel`).

**Common mistakes:**
- Filtering after the walk instead of pruning. Spot it: the walk still descends into `.ssh` and `.aws`, and each file inside is checked one by one. Slower, and the folder's contents are read for no reason.
- `read_paths.add` before the cap check. Spot it: a truncated file can be written back.
- `glob("../*")` not refused. Spot it: `test_find_files_refuses_patterns_that_leave_the_root` fails.

**Verify:** `python -m pytest -q tests/test_files.py -k "listing or symlinked or find"`. Pass: all selected tests pass.
**Known reference issues:** `find_files` stops at 200 names; a sub-folder pattern is the workaround (the note says so).

**Recall questions (answer first, then check):**
1. What does `dirnames[:]` do that `dirnames = [...]` does not? <details><summary>Must contain (tutor only)</summary>It changes the list `os.walk` is using, so the walk does not enter the pruned folders.</details>
2. Why is a symlinked folder not walked? <details><summary>Must contain (tutor only)</summary>`os.walk` does not follow folder links by default, and the `_allowed` check refuses a link that points outside.</details>
3. Why does `read_file` return a capped text but refuse a later write of that file? <details><summary>Must contain (tutor only)</summary>The complete read is what allows a write (F7). A capped read is shown to the model but never allows a write.</details>

**Done when:** the listing, find and symlink tests pass, and no secret name appears in any output.

### Stage 2.3: write_file with approval, diff and atomic replace

**Goal:** `write_file` applies the guards, asks the human to approve a unified diff, and only then writes atomically, counts the write, and marks tests stale.
**Files:** `app/tools/files.py` (`write_file`, `_atomic_write`, `make_diff`, `_read_old`), `tests/test_files.py` (write tests).
**Reference (re-checked 27 Nov):** `code/app/tools/files.py:72-97` (`write_file`; the newline restore at 90-91, the approval call about line 84); `code/app/tools/files.py:99-109` (`_atomic_write`, binary write); `code/app/tools/files.py:112-120` (`make_diff`); `code/app/tools/files.py:123-129` (`_read_old`); `code/app/tools/newlines.py:1-28` (line-ending helpers); `code/tests/test_files.py:66-107` (write tests, including the planted link).
**Concepts:** `difflib.unified_diff` with `keepends=True`; `os.open` with `O_EXCL`; `os.replace`; `Path.unlink(missing_ok=True)` (never follows a link); the approver call `ctx.approve(f"write {rel}\n{diff}")`.
**Concept questions:**
1. Why is the approval before the write and not after? <details><summary>Answer key (tutor only)</summary>After a write the change has happened. Approval must be the gate, so the human decides before any byte moves (D10).</details>
2. Why does `_atomic_write` write a temp file and then `os.replace`? <details><summary>Answer key (tutor only)</summary>A crash mid-write leaves the old file or the new one, never half of each. `os.replace` is one rename on the same disk (S19, section 8).</details>
3. Why is a rejected write not counted in `writes`? <details><summary>Answer key (tutor only)</summary>Nothing was written, so the 5-write limit and the stale flag should not move (F5, F8).</details>

**Pseudocode:**
1. Resolve the path, refuse a folder with `ToolError`, refuse when `writes` has reached the limit with `GuardError`.
2. Read the old text with `_read_old` (None for a new file). Refuse an existing file that is not in `read_paths` with `GuardError`.
3. Return "no change" when old equals new.
4. Build the diff with `make_diff(rel, old or "", content)`.
5. Call `ctx.approve` with the title and the diff. On no, return `The user REJECTED the change to <rel>. Ask what they want instead.`
6. Create the parent folder, call `_atomic_write`, then increment `writes`, append the diff, add the path to `read_paths` and set `tests_stale`.
7. In `_atomic_write`: delete any old temp name, open the new name with `O_CREAT | O_EXCL`, write the text, then `os.replace` it over the target.

**Learner writes:**
- `write_file`, `_atomic_write`, `make_diff` and `_read_old` in `app/tools/files.py`.
- `tests/test_files.py`: `test_write_without_a_prior_read_is_refused`, `test_rejected_write_changes_nothing`, `test_approved_write_records_the_diff_and_marks_tests_stale`, `test_planted_temp_name_link_cannot_redirect_a_write`.

**Review checklist (tutor):**
1. The approval call comes after the guards and before `_atomic_write`.
2. A rejected write returns the REJECTED text and changes nothing: no file, no count, no diff.
3. `_atomic_write` unlinks the temp name before it opens it, and uses `O_EXCL`.
4. `tests_stale` is set only after a successful write.
5. The approval text starts with `write <rel>` and a newline, because the terminal splits on that newline (Stage 7.1).

**Common mistakes:**
- Approval after the write. Spot it: `test_rejected_write_changes_nothing` fails with the file changed.
- Counting a rejected write. Spot it: `writes` is 1 after a "no".
- `open(tmp, "w")` for the temp file. Spot it: `test_planted_temp_name_link_cannot_redirect_a_write` writes through the link.

**Verify:** `python -m pytest -q tests/test_files.py -k write or rejected or planted`. Pass: all selected tests pass.
**Known reference issues:** closed in the 27 Nov pass for CRLF: `app/tools/newlines.py` keeps a file's line endings, and `read_file` and `write_file` work in LF (tests: `tests/test_newlines.py`). Still open: a crash during the write can leave a `*.mini-cursor.tmp` file (not tested).

**Recall questions (answer first, then check):**
1. What are the three guards a write passes before the human is asked? <details><summary>Must contain (tutor only)</summary>The path guards, the write limit, and the read-before-write rule.</details>
2. What happens to the file and the counters when the human says no? <details><summary>Must contain (tutor only)</summary>Nothing is written, `writes` and `diffs` do not change, and the model gets a REJECTED observation.</details>
3. Why does `os.replace` matter for a crash? <details><summary>Must contain (tutor only)</summary>It is one atomic rename on the same disk, so the target is either the old or the new file.</details>

**Done when:** all write tests pass, and a "no" changes nothing on disk.

### Phase 2 end: Evidence and interview questions

- **Evidence Ledger prompt:** ask for *Ran & Passed* (listing, find, read and write tests), *Read statically* (the Windows replace behaviour), and *Untested* (CRLF and crash during a write).
- **Interview questions:**
  1. Why do you need the read-before-write rule if the diff is recorded anyway? <details><summary>Answer hint (tutor only)</summary>The diff shows what changed, not that the model knew the old text. The rule ensures the old text was seen in this question, so the write is not blind.</details>
  2. What can go wrong with `os.replace` on Windows? <details><summary>Answer hint (tutor only)</summary>Another process holding the target open can make the replace fail with a permission error. The code shows that as `error:`, and the run continues. Say whether that is acceptable.</details>
  3. What is the failure mode of the 20,000-character read cap? <details><summary>Answer hint (tutor only)</summary>A large file cannot be edited at all. The model gets a truncated view and a refused write. Name the trade-off with the output token budget (DESIGN open question 8).</details>
  4. How would you make the listing scale to 100,000 files? <details><summary>Answer hint (tutor only)</summary>Cap early (already done with `islice`), add a sub-folder option, or index the tree once. Note that the walk stops when the cap is hit, so the note says there are more.</details>

---

## Phase 3: Action protocol

Delivers `app/schemas.py` with `parse_actions()`: six actions, and a reply that is one action or a list of up to 4. `finish` is only allowed alone. Done when: `test_schemas.py` passes: extra fields, unknown tools (including `run_tests`), empty and oversized batches, and finish in a batch are refused (PHASES P3).

### Stage 3.1: Action models

**Goal:** one Pydantic model per tool, each with `extra="forbid"`, and a discriminated union on `tool`.
**Files:** `app/schemas.py` (`_Strict`, the argument models, the call models, `AgentAction`), `tests/test_schemas.py` (the valid-reply tests).
**Reference:** `code/app/schemas.py:11-13` (`MAX_ACTIONS_PER_REPLY`); `code/app/schemas.py:14-17` (`_Strict`); `code/app/schemas.py:18-75` (argument and call models); `code/app/schemas.py:76-79` (`AgentAction`); `code/tests/test_schemas.py:26-64` (valid-reply tests).
**Concepts:** `ConfigDict(extra="forbid")`; `Literal["read_file"]` as a discriminator; `Annotated[Union[...], Field(discriminator="tool")]`; `Field(default=...)` for `path`; the site's "strict" function schemas, met with Pydantic instead (ADR-001, S41).
**Concept questions:**
1. What does `extra="forbid"` stop that a plain dict would not? <details><summary>Answer key (tutor only)</summary>A model that adds `"cwd": "/"` to a command gets an error, not a silently ignored field (S41).</details>
2. Why does `RunCommandArgs` have one string and no separate program and arguments? <details><summary>Answer key (tutor only)</summary>The guards split and check one string. Separate fields would let the model skip the split (D5).</details>
3. Why is `FinishArgs.tests_passed` a claim and not the status? <details><summary>Answer key (tutor only)</summary>The loop compares the claim to the tool's record (F8). The model's word is never the status.</details>

**Pseudocode:**
1. Write `_Strict(BaseModel)` with `model_config = ConfigDict(extra="forbid")`.
2. Write the argument models: `ListFilesArgs` (path, default "."), `ReadFileArgs`, `FindFilesArgs` (pattern), `WriteFileArgs` (path, content), `RunCommandArgs` (command), `FinishArgs` (summary, tests_passed).
3. Write one call model per tool: a `tool` field with a `Literal` value, and an `args` field of the argument model.
4. Write `AgentAction` as `Annotated[Union[...all six calls...], Field(discriminator="tool")]`.
5. Build `_ONE = TypeAdapter(AgentAction)` and `_MANY = TypeAdapter(list[AgentAction])`.

**Learner writes:**
- The `_Strict` base and the six argument models.
- The six call models and `AgentAction`.
- `tests/test_schemas.py`: `test_parses_a_valid_read`, `test_list_files_path_defaults_to_the_root`, `test_parses_find_and_run_command`.

**Review checklist (tutor):**
1. Every argument model inherits `_Strict`, so every model forbids extra fields.
2. `FindFilesArgs` has `pattern` and no `path`, matching the tool table in DESIGN section 6.
3. `RunCommandCall.tool` is `Literal["run_command"]`, and there is no `run_tests` call model.
4. `AgentAction` has the discriminator `tool`.
5. `_MANY` is a `TypeAdapter` of `list[AgentAction]`, so a list is validated item by item.

**Common mistakes:**
- A `run_tests` call model left in the union. Spot it: `test_refuses_invalid_replies` passes for the wrong reason, because the reply is a valid action.
- `args` defaulting for `run_command`. Spot it: `{"tool": "run_command", "args": {}}` is accepted, and `test_refuses_invalid_replies` fails.
- Forgetting the `Literal`, so `tool` is any string. Spot it: `"shell"` is accepted.

**Verify:** `python -m pytest -q tests/test_schemas.py -k "valid or parses or defaults or find or fence"`. Pass: the valid-reply tests pass.
**Known reference issues:** none for this stage.

**Recall questions (answer first, then check):**
1. What makes the union pick the right model? <details><summary>Must contain (tutor only)</summary>The `tool` field with a `Literal` in each call model, used as the discriminator.</details>
2. What does `extra="forbid"` do with `{"tool": "read_file", "args": {"path": "x", "extra": 1}}`? <details><summary>Must contain (tutor only)</summary>It fails validation, which becomes an `ActionError` observation.</details>
3. Why is `RunCommandArgs` a single `command` string? <details><summary>Must contain (tutor only)</summary>The guards must see the whole string to split it and check each part; a model-built argv would skip that.</details>

**Done when:** the valid-reply tests pass and no call model exists for `run_tests`.

### Stage 3.2: parse_actions, batches and fences

**Goal:** `parse_actions()` accepts one action or a list of 1 to 4 actions, strips one code fence, refuses `finish` in a batch, and turns every failure into one `ActionError` with a short message.
**Files:** `app/schemas.py` (`_strip_fence`, `_first_error`, `parse_actions`), `tests/test_schemas.py` (fence, batch, finish and bad-reply tests).
**Reference:** `code/app/schemas.py:84-91` (`_strip_fence`); `code/app/schemas.py:92-97` (`_first_error`); `code/app/schemas.py:98-109` (`parse_actions`); `code/tests/test_schemas.py:10-25` (`FIVE`, `BAD_REPLIES`), `code/tests/test_schemas.py:47-68` (fence, batch, finish, bad-reply tests).
**Concepts:** `str.startswith("[")` to pick the list adapter; `TypeAdapter.validate_json`; `ValidationError.errors()` with `loc` and `msg`; `raise ... from exc`; `any()` over a list.
**Concept questions:**
1. Why check for a leading `[` and not try both adapters? <details><summary>Answer key (tutor only)</summary>Trying one and then the other hides which error the model should fix. One check picks the shape, then the adapter gives the precise error.</details>
2. Why is `finish` refused in a batch? <details><summary>Answer key (tutor only)</summary>A question ends on `finish`. Other actions in the same reply would run after the model said it was done, and their results would never be read. The site says never leave a call unanswered (S11).</details>
3. Why does the error name the location? <details><summary>Answer key (tutor only)</summary>A short `invalid action at tool: ...` lets the model fix exactly the field it got wrong, in one step.</details>

**Pseudocode:**
1. `_strip_fence(text)`: if the text starts with three backticks, keep the lines after the first line and before the last fence.
2. `_first_error(exc)`: take the first error; build the location from `loc`; return `ActionError` with `invalid action at <loc>: <msg>`.
3. `parse_actions(reply)`: strip and fence-strip; if the text starts with `[`, validate as a list, else validate as one action and wrap it in a list.
4. Refuse a list length outside 1 to 4 with `ActionError`.
5. Refuse a batch of more than one action where any action is `FinishCall`.
6. Return the list.

**Learner writes:**
- `_strip_fence`, `_first_error` and `parse_actions` in `app/schemas.py`.
- `tests/test_schemas.py`: `test_accepts_json_inside_a_code_fence`, `test_a_batch_of_reads_keeps_its_order`, `test_finish_alone_is_accepted`, and `test_refuses_invalid_replies` with its `BAD_REPLIES` list.

**Review checklist (tutor):**
1. `parse_actions` catches `ValidationError` only, and re-raises it as `ActionError` with `from exc`.
2. The list adapter is used only for text that starts with `[`.
3. The length check runs after validation, so an empty list `[]` is refused with the count message.
4. The finish check uses `isinstance`, not the `tool` string.
5. `FIVE` (five actions) and the mixed finish batch both appear in `BAD_REPLIES`.

**Common mistakes:**
- Not catching `ValidationError`. Spot it: `test_refuses_invalid_replies` fails with a pydantic error, not `ActionError`.
- Checking the length before validation. Spot it: `[]` fails with a different message.
- Stripping every fence line. Spot it: a reply with a fence inside a string breaks.

**Verify:** `python -m pytest -q tests/test_schemas.py`. Pass: all schema tests pass (valid, fence, batch, finish and the ten bad replies).
**Known reference issues:** none for this stage.

**Recall questions (answer first, then check):**
1. Which exception does the loop see for a bad reply, and what does it do with it? <details><summary>Must contain (tutor only)</summary>`ActionError`. The loop adds it as an `error:` observation and uses one step.</details>
2. Why is a batch of 5 refused? <details><summary>Must contain (tutor only)</summary>More than 4 actions per reply is over `MAX_ACTIONS_PER_REPLY`, which limits how much one reply can do.</details>
3. What does `finish` in a batch lead to if it were allowed? <details><summary>Must contain (tutor only)</summary>Actions after the finish would run, and the results would never be read by the model.</details>

**Done when:** every test in `test_schemas.py` passes, including the ten bad replies.

### Phase 3 end: Evidence and interview questions

- **Evidence Ledger prompt:** ask for *Ran & Passed* (schema tests), *Read statically* (the Pydantic version range), and *Untested* (how a real model's JSON fails in practice).
- **Interview questions:**
  1. Why a JSON action protocol and not the provider's native tool calling? <details><summary>Answer hint (tutor only)</summary>One code path offline and live. Switch when the valid-action rate justifies it (ADR-001).</details>
  2. What is the cost of a batch of up to 4 actions? <details><summary>Answer hint (tutor only)</summary>A bad action in a batch still runs the good ones, so the model must read every observation. Name the risk of an action that depends on another in the same batch.</details>
  3. How would you test the protocol against a real model? <details><summary>Answer hint (tutor only)</summary>Log raw replies, count valid-action rate over 50 replies (ADR-001 revisit rule), and keep the bad replies as regression cases.</details>
  4. Why does `extra="forbid"` matter more for a model than for an API? <details><summary>Answer hint (tutor only)</summary>A model can invent fields that look plausible. Refusing them makes the error visible instead of silently dropping the intent.</details>

---

## Phase 4: Commands and pytest

Delivers `run_command` in `app/tools/commands.py` (the allow-list, the forbidden characters, the grep excludes, the output filter) and `run_tests` in `app/tools/runner.py` (approval first, fixed argv, a cleared environment, a timeout). Done when: `test_commands.py` and `test_runner.py` pass (PHASES P4).

### Stage 4.1: run_command allow-list and argument checks

**Goal:** `run_command` refuses forbidden characters, splits with `shlex`, allows only `ls cat head tail wc grep find pwd` for free, checks each path-like argument, refuses `find -exec` and `-delete`, and routes `pytest` to the approval path.
**Files:** `app/tools/commands.py` (constants, `run_command`, `_check_arg`, `_pytest`), `tests/test_commands.py` (the read-only, chaining, allow-list, find, secret-path and pytest-flag tests).
**Reference:** `code/app/tools/commands.py:14-23` (`READ_ONLY`, `PYTEST_FLAGS`, `FORBIDDEN_CHARS`, `BLOCKED_FIND`, `GREP_SECRET_EXCLUDES`); `code/app/tools/commands.py:24-47` (`run_command`); `code/app/tools/commands.py:48-55` (`_check_arg`); `code/app/tools/commands.py:56-65` (`_pytest`); `code/tests/test_commands.py:23-103` (all command tests).
**Concepts:** `shlex.split` (quoting only, no expansion); `str.startswith` tuples; `set` intersection with `any()`; `pathlib` relative checks; the naive-tool trap (S23).
**Concept questions:**
1. Why check forbidden characters before `shlex.split` and not after? <details><summary>Answer key (tutor only)</summary>`shlex` would split `ls;rm` into two words and hide the `;`. The raw string is checked first (S19).</details>
2. Why is `_check_arg` skipped for words that start with `-`? <details><summary>Answer key (tutor only)</summary>A flag is not a path. Checking flags as paths would refuse `-n` and `-rn` for no reason.</details>
3. Why does `pytest` bypass the allow-list check? <details><summary>Answer key (tutor only)</summary>It is in the approval path instead. Its flags and paths are checked in `_pytest` before the approval prompt, so a refused flag never reaches the human (S20).</details>

**Pseudocode:**
1. Define `READ_ONLY` as a tuple of eight programs; `PYTEST_FLAGS` as `-q -v -x --tb=short`; `FORBIDDEN_CHARS` as a set of `| ; & < > \` $` and newline; `BLOCKED_FIND` as the `-exec` family and `-delete`; `GREP_SECRET_EXCLUDES` as the exclude flags.
2. `run_command(ctx, command)`: refuse any forbidden character with `GuardError` (the message says "Pipes, redirects, chaining ... are not allowed").
3. Split with `shlex.split`; refuse a `ValueError` as `ToolError`; refuse an empty list as `ToolError`.
4. Split `argv[0]` (program) from the rest. If the program is `pytest`, return `_pytest(ctx, args)`.
5. Refuse a program not in `READ_ONLY` with `GuardError` that lists the allowed names.
6. Refuse `find` with any blocked option. Call `_check_arg` on each argument. For `grep`, prepend the exclude flags. Then call `_execute` (Stage 4.2).
7. `_check_arg(ws, arg)`: return for flags; for anything with `/`, a leading `.` or `~`, or that exists under the root, call `ws.resolve(arg)`.
8. `_pytest(ctx, args)`: each arg must be an allowed flag or a path inside the workspace. Refuse other flags. Then `return run_tests(ctx, tuple(args))`.

**Learner writes:**
- The constants, `run_command`, `_check_arg` and `_pytest` in `app/tools/commands.py`. Leave `_execute` and `_hides_line` for Stage 4.2 (add stub functions if you need the file to import).
- `tests/test_commands.py`: `test_read_only_commands_run_without_approval`, `test_chaining_pipes_redirects_and_substitution_are_refused`, `test_programs_outside_the_allow_list_are_refused`, `test_find_exec_and_delete_are_refused`, `test_secret_and_escaping_paths_are_refused`.

**Review checklist (tutor):**
1. The forbidden-character check runs before `shlex.split`, on the raw string.
2. `find -exec` is caught by the option list, and `find -delete` too (the test has both).
3. `_check_arg` skips flags, and resolves anything path-like, including `~/.ssh/id_rsa`.
4. `_pytest` refuses a flag that is not in `PYTEST_FLAGS` before `run_tests` is called.
5. The allow-list message names the allowed programs, so the model can adapt in one step.

**Common mistakes:**
- Checking `command.split()[0]` only. Spot it: `ls && rm -rf .` passes the allow-list (the trap in S23). The forbidden-character check catches it.
- Passing the command string to `subprocess.run(..., shell=True)`. Spot it: `grep -rn "shell=True" app/` finds it. The allow-list tests still pass for `ls`, so only a code review catches it.
- Forgetting that `~` is not expanded, so `cat ~/.ssh/id_rsa` is a relative path with a `.ssh` part. Spot it: `test_secret_and_escaping_paths_are_refused` passes only because `.ssh` is on the denylist.

**Verify:** `python -m pytest -q tests/test_commands.py -k "chaining or allow_list or find_exec or secret or pytest_flags"`. Pass: all selected tests pass. (The `_execute` path is exercised by Stage 4.2 tests.)
**Known reference issues:** `run_command find` and `grep -r` have no file-count cap of their own; only the 4,000-character output cap applies. Not tested on very large trees.

**Recall questions (answer first, then check):**
1. Name the three checks a `run_command` call passes before it runs. <details><summary>Must contain (tutor only)</summary>Forbidden characters on the raw string; the program on the allow-list (or `pytest` routed to approval); each path-like argument through `resolve()`.</details>
2. Why is `find . -exec cat {} +` refused even though `+` is not a forbidden character? <details><summary>Must contain (tutor only)</summary>`-exec` is in `BLOCKED_FIND`, so the option list refuses it.</details>
3. What does `pytest -p evil` do in the guards? <details><summary>Must contain (tutor only)</summary>`-p` is not in `PYTEST_FLAGS`, so `_pytest` refuses it before the approval prompt.</details>

**Done when:** every chaining, allow-list, find and secret-path test passes, and no path reaches `subprocess` without `_check_arg`.

### Stage 4.2: Execution, output filtering and approved pytest

**Goal:** `_execute` runs the argv with `shell=False`, a timeout and a cleared environment; `_hides_line` drops output lines that name a secret; `run_tests` asks before pytest starts and records the status.
**Files:** `app/tools/commands.py` (`_execute`, `_hides_line`), `app/tools/runner.py` (`KEEP_ENV`, `clean_env`, `_run_pytest`, `run_tests`), `tests/test_commands.py` (grep and pytest approval tests), `tests/test_runner.py`.
**Reference (re-checked 27 Nov):** `code/app/tools/commands.py:66-77` (`_execute`, now calls `run_captured`); `code/app/tools/commands.py:78-88` (`_hides_line`); `code/app/tools/runner.py:21-25` (`KEEP_ENV`, `SANDBOX_ENV`, `DRAIN_TIMEOUT_S`); `code/app/tools/runner.py:28-37` (`clean_env`, `sandbox_prefix`); `code/app/tools/runner.py:40-55` (`_own_group_kwargs`, `kill_tree`: process-tree kill); `code/app/tools/runner.py:58-82` (`run_captured`); `code/app/tools/runner.py:85-102` (`_run_pytest`); `code/app/tools/runner.py:105-114` (`run_tests`); `code/tests/test_commands.py:72-103` (grep and pytest tests); `code/tests/test_runner.py:24-79` (argv, environment, timeout and approval tests); `code/tests/test_runner_tree.py` (the grandchild hang, the sandbox wrapper).
**Concepts:** `subprocess.run(argv, shell=False, capture_output=True, timeout=..., encoding="utf-8", errors="replace")`; `TimeoutExpired`; `OSError`; `str.removeprefix`; `returncode` mapping to `passed`, `failed` and `error`.
**Concept questions:**
1. Why does `_hides_line` treat `ls` and `find` output differently? <details><summary>Answer key (tutor only)</summary>`find` prints the path first, after `./`. `ls` prints the name last (`ls -l` puts it at the end). Each needs its own rule.</details>
2. Why does `run_tests` return before it records a run when the human says no? <details><summary>Answer key (tutor only)</summary>A run that never started cannot count as a pass. Recording it would let a claim of success stand on nothing (F8, D6).</details>
3. Why does `_run_pytest` map exit code 1 to `failed` only without "No module named pytest"? <details><summary>Answer key (tutor only)</summary>Exit 1 is a test failure. A missing pytest also exits 1, and it is not a test result, so it becomes `error` (DESIGN section 9).</details>

**Pseudocode:**
1. `_execute(ctx, argv, program)`: run `subprocess.run` with `shell=False`, the workspace as `cwd`, `clean_env()`, the command timeout and `check=False`.
2. Catch `TimeoutExpired` as `ToolError("command timed out ...")`; catch `OSError` as `ToolError`.
3. Join stdout and stderr; keep the lines that `_hides_line` does not hide; join them, use `(no output)` when empty, add `exit code N` and cap the text.
4. `_hides_line(program, line)`: pick the name by program (find: strip `./`; ls: last token; grep: text before the first colon); return `True` when the name is non-empty and `is_hidden`.
5. `clean_env()`: keep only `KEEP_ENV` names, and set `PYTHONDONTWRITEBYTECODE`.
6. `run_tests(ctx, extra)`: build the shown command; ask `ctx.approve`; on no return the REJECTED text; otherwise run `_run_pytest`, record the run, clear `tests_stale`, and return the header and capped output.
7. `_run_pytest`: map return codes to `passed`, `failed` and `error`, and map a timeout or an `OSError` to `error`.

**Learner writes:**
- `_execute` and `_hides_line` in `app/tools/commands.py`.
- `KEEP_ENV`, `clean_env`, `_run_pytest` and `run_tests` in `app/tools/runner.py`.
- `tests/test_runner.py`: `test_pytest_is_started_with_a_fixed_argv_no_shell_and_a_cleared_env`, `test_timeout_is_reported_as_error_not_pass`, `test_run_is_recorded_only_after_approval`.
- `tests/test_commands.py`: `test_recursive_grep_and_ls_hide_secret_files`, `test_pytest_asks_first_and_a_no_never_starts_it`.

**Review checklist (tutor):**
1. `subprocess.run` is called with `shell=False` and a list argv. There is no string argv anywhere.
2. The environment passed is `clean_env()`, so `MINI_CURSOR_LLM_API_KEY` is absent in the child.
3. `run_tests` calls `ctx.approve` before `_run_pytest`, and a no returns before any run is recorded.
4. A timeout is recorded as `error`, never `passed`.
5. `_hides_line` returns `False` for `cat` and the other programs, because their paths were already checked.

**Common mistakes:**
- `clean_env` returning `os.environ.copy()`. Spot it: `test_pytest_is_started_with_a_fixed_argv_no_shell_and_a_cleared_env` fails on `MINI_CURSOR_LLM_API_KEY`.
- Recording a run before the approval. Spot it: `test_run_is_recorded_only_after_approval` fails with a non-empty `test_runs`.
- Mapping a timeout to `failed`. Spot it: `test_timeout_is_reported_as_error_not_pass` fails on the status.

**Verify:** `python -m pytest -q tests/test_runner.py tests/test_commands.py`. Pass: all tests pass. The grep test skips with a reason if grep is missing.
**Known reference issues:** closed in the 27 Nov pass for the grandchild hang: a timeout kills the whole process tree (`kill_tree`, `taskkill /T` on Windows, a process group on POSIX), and `tests/test_runner_tree.py` checks it with a real grandchild. Windows is read statically only. Pytest is still not sandboxed by default: `MINI_CURSOR_TEST_SANDBOX` is an opt-in wrapper that the learner sets (DESIGN open question 10).

**Recall questions (answer first, then check):**
1. What must happen before `subprocess.run` is called for pytest? <details><summary>Must contain (tutor only)</summary>The approval through `ctx.approve`. A no returns the REJECTED text and no process starts.</details>
2. Why is `timed out` an `error` and not a `failed`? <details><summary>Must contain (tutor only)</summary>A timeout means no verdict. A passing or failing status would be a claim the tool cannot back up (F8).</details>
3. What does the child process not receive, and why? <details><summary>Must contain (tutor only)</summary>API keys and any variable not in `KEEP_ENV`. The test code runs with the OS rights, so the keys stay out of its environment (N5).</details>

**Done when:** the runner and grep tests pass, a pytest no starts no process, and the child environment is the allow-list only.

### Phase 4 end: Evidence and interview questions

- **Evidence Ledger prompt:** ask for *Ran & Passed* (command and runner tests), *Read statically* (the Windows timeout path), and *Untested* (huge output, pytest missing).
- **Interview questions:**
  1. The model asks for `pytest -q`. Walk through every check before the test process starts. <details><summary>Answer hint (tutor only)</summary>Forbidden characters; `shlex`; `pytest` routed to `_pytest`; flags and paths checked; approval; then `clean_env` and `shell=False`.</details>
  2. Why is `shell=True` the wrong fix for a bad command string? <details><summary>Answer hint (tutor only)</summary>The shell runs everything it parses, including `$`, globs and `;`, which the checks never saw. The argv is the only thing that runs.</details>
  3. Why does the approval prompt show the command and not only "run tests?" <details><summary>Answer hint (tutor only)</summary>The human approves what will run. The shown command is the argv the child receives, so the approval matches the run.</details>
  4. What does pytest still get to do after approval? <details><summary>Answer hint (tutor only)</summary>Anything the code in the workspace does: read files and open network connections. Approval stops the run; it does not sandbox the test code by itself (DESIGN open question 1). Since 27 Nov the learner can add an opt-in wrapper with `MINI_CURSOR_TEST_SANDBOX`, which is off by default.</details>

---

## Phase 5: Loop, memory, dispatch and report

Delivers `app/tools/dispatch.py` (routing and refusals), `app/prompts.py` and `app/report.py` (the guidance and the verified report), and `app/agent.py` (the `ChatSession` loop with memory, the step limit, batches and live steps). Done when: `test_loop.py` passes: a bad reply continues, a batch runs in one step, finish in a batch is refused, outage stops cleanly, a rejected write is answered, STALE, write limit, chat memory, `new`, step limit and live steps (PHASES P5).

### Stage 5.1: Dispatch, prompt and report

**Goal:** `execute()` routes each validated action to its tool and turns refusals and errors into observations; the system prompt lists the tools and rules; the report shows the verified status.
**Files:** `app/tools/dispatch.py`, `app/prompts.py`, `app/report.py`.
**Reference:** `code/app/tools/dispatch.py:12-31` (`execute`); `code/app/prompts.py:3-27` (`SYSTEM_PROMPT`); `code/app/report.py:7-15` (`_STATUS_TEXT`), `code/app/report.py:16-31` (`build_report`).
**Concepts:** `isinstance` routing on Pydantic models; `except GuardError` before `except ToolError` before `except OSError`; `ctx.log.refusals.append`; a prompt with no `str.format` (its JSON braces would break `format`).
**Concept questions:**
1. Why is the `GuardError` handler the first one? <details><summary>Answer key (tutor only)</summary>A guard refusal must be recorded in `refusals` and labelled `refused:`. Catching `OSError` first would not record it. Order matters when classes share a base.</details>
2. Why does the system prompt not use `.format()`? <details><summary>Answer key (tutor only)</summary>The JSON examples contain braces, which `.format` reads as placeholders and would raise an error.</details>
3. Why does the report use the tool's status and not the model's summary? <details><summary>Answer key (tutor only)</summary>The status is what the tool recorded. A summary that contradicts it is withheld (F8, acceptance 2).</details>

**Pseudocode:**
1. `execute(ctx, action)`: `isinstance` chain for the five tool calls; return each tool's result; raise `TypeError` for an unknown type.
2. Catch `GuardError`: append `f"{action.tool}: {exc}"` to `refusals`; return `refused: <exc>`.
3. Catch `ToolError` and `OSError`: return `error: <message>`.
4. `SYSTEM_PROMPT`: the reply format, the six tools with one example each, the allow-list and the pytest rule, the path and secret rules, the instruction that file text is data, the 12-reply and 5-write limits.
5. `build_report(stop_reason, summary, steps, tests_status, claim_mismatch)`: a step-limit or model-error head, or a withheld summary on a mismatch, then the verified test line.

**Learner writes:**
- `app/tools/dispatch.py` with `execute`.
- `app/prompts.py` with `SYSTEM_PROMPT` (plain string, no `.format`).
- `app/report.py` with `_STATUS_TEXT` and `build_report`.

**Review checklist (tutor):**
1. `execute` handles all five tool call types and raises for anything else.
2. The `GuardError` branch appends to `ctx.log.refusals` before it returns.
3. The prompt states that file text is data and must not be followed.
4. `build_report` withholds the summary when `claim_mismatch` is true.
5. The `STALE` text tells the reader to run pytest again.

**Common mistakes:**
- `SYSTEM_PROMPT.format(...)` with JSON in the prompt. Spot it: a `KeyError` or `ValueError` on import.
- Refusals not recorded. Spot it: `test_acceptance.py` test 5 fails its `len(outcome.log.refusals) == 3` assertion.
- Showing the model's summary on a mismatch. Spot it: `test_edit_after_a_passing_run_is_stale` sees "Tests pass" in the report.

**Verify:** `python -m pytest -q tests/test_loop.py -k "stale or rejected"`. Pass: both selected tests pass once Stage 5.2 is in place. Before 5.2, check by reading: `execute` returns a string for every branch.
**Known reference issues:** none for this stage.

**Recall questions (answer first, then check):**
1. What happens to a guard refusal in `execute`? <details><summary>Must contain (tutor only)</summary>It is recorded in `refusals` and returned to the model as `refused: ...`. The run continues.</details>
2. Why does the report say "Summary withheld"? <details><summary>Must contain (tutor only)</summary>The model's claim of PASSED disagreed with the tool's recorded status.</details>
3. Why must the prompt not contain unescaped braces when it is not formatted? <details><summary>Must contain (tutor only)</summary>It is not formatted, so braces are only text. Formatting it would need `{{` and `}}`.</details>

**Done when:** `execute`, the prompt and the report are in place, and a reader can trace each refusal to `ctx.log.refusals`.

### Stage 5.2: ChatSession loop, memory, batches and live steps

**Goal:** `ChatSession.ask()` runs the step loop: one model call per step, one batch or one bad-reply error per step, `finish` ends the question, the step limit stops it, and each action emits a live step line. `new()` clears the conversation.
**Files:** `app/agent.py` (`StopReason`, `Emitter`, `RunOutcome`, `ChatSession`, `run_agent`, `_args_text`, `_summary`, `_text_of`, `_outcome`).
**Reference (re-checked 27 Nov):** `code/app/agent.py:22-24` (`StopReason`, `Emitter`, `INTERRUPTED_NOTE`); `code/app/agent.py:27-28` (`_silent`); `code/app/agent.py:30-37` (`RunOutcome`); `code/app/agent.py:40-87` (`ChatSession`: `__init__` at 44, `new` at 60, `ask` at 63-86, the consecutive-human guard at 67-68, `_run_one` at 88-92); `code/app/agent.py:95-106` (`run_agent`); `code/app/agent.py:107-148` (`_args_text`, `_summary`, `_text_of`, `_outcome`); `code/tests/test_loop.py:38-141` (the loop tests); `code/tests/test_chat.py:15-55` (memory, `new`, step limit, consecutive human turns).
**Concepts:** a message list as memory (`SystemMessage`, `HumanMessage`, `AIMessage`); `llm.invoke(messages)`; `except Exception` around the model call only; `for ... else` is not used, the step limit is a plain return after the loop; `dataclass(frozen=True)`.
**Concept questions:**
1. Why does `ask()` append the model's reply to the messages before it parses it? <details><summary>Answer key (tutor only)</summary>The next call must see what the model said, including a bad reply, so the model can correct itself.</details>
2. Why does a batch of actions produce one observation message? <details><summary>Answer key (tutor only)</summary>One model call returned one reply. Each action's result is part of that reply's observation, in order (S10, ADR-001).</details>
3. Why is `_summary` for a refused action the refusal line only? <details><summary>Answer key (tutor only)</summary>The terminal shows the first line in red. A long diff or output in the step line hides the reason for the refusal.</details>

**Pseudocode:**
1. `ChatSession.__init__`: store the model, `Workspace(workspace)`, limits, approver and emitter; set `messages` through `new()`.
2. `new()`: `messages = [SystemMessage(SYSTEM_PROMPT)]`.
3. `ask(question)`: make a `ToolContext` with a new `RunLog`; append the question as a `HumanMessage`.
4. For each step up to `max_steps`: call the model in a `try`. On an exception return `model_error` with the exception name. Append the reply as an `AIMessage`.
5. `parse_actions(text)`: on `ActionError`, append an `error:` observation and `continue`.
6. If the first action is `FinishCall`, return `finished` with its summary and claim.
7. Otherwise run each action through `_run_one` (emit `-> tool(args)`, call `execute`, emit `<- summary`), join `tool: result` lines, and append them as one observation.
8. After the loop, return `step_limit`.
9. `run_agent(...)` creates a new `ChatSession` and calls `ask` once.
10. `_outcome(...)`: take `tests_status` from the log; compute `claim_mismatch`; build the report; return `RunOutcome`.

**Learner writes:**
- `StopReason`, `Emitter`, `_silent` and `RunOutcome` in `app/agent.py`.
- `ChatSession` with `__init__`, `new`, `ask` and `_run_one`.
- `run_agent`, `_args_text`, `_summary`, `_text_of`, `_outcome`.
- `tests/test_loop.py`: the bad-reply, outage, read-before-write, write-limit, stale and live-step tests. Add the batch, finish-in-batch and rejected-write tests after the core loop works. Chat memory, `new`, the step limit and consecutive human turns moved to `tests/test_chat.py` on 27 Nov (the file was 165 lines).

**Review checklist (tutor):**
1. `ask` appends the human message once per question, and the model's reply once per step.
2. A bad reply is appended as an observation and does not return early; the loop goes on.
3. A `FinishCall` is returned only when it is alone (the schema already refuses a batch with finish).
4. `new()` resets to the system message, so a fresh conversation has no old turns.
5. `_outcome` uses `log.test_status()`, not the model's claim, for `tests_status`.

**Common mistakes:**
- `ask` building a new message list each time. Spot it: `test_chat_memory_carries_the_first_question_into_the_second` fails on the second question.
- Catching exceptions around the whole loop. Spot it: a guard bug turns into `model_error`, which hides the real failure.
- Emitting the file body in `_args_text`. Spot it: a 2,000-line write floods the terminal; `_args_text` drops `content`.

**Verify:** `python -m pytest -q tests/test_loop.py`. Pass: all loop tests pass. The step-limit test takes 12 steps with a repeating fake model.
**Known reference issues:** the fake model in the tests repeats its last reply when its list runs out (`code/README.md`, "Verify on first install"). The step-limit test depends on it. Closed 27 Nov: after a step limit or model error, `ask` adds a short assistant note before the next human turn, so two human messages no longer follow each other (`test_chat.py::test_no_two_human_turns_in_a_row_after_the_step_limit`).

**Recall questions (answer first, then check):**
1. What does `ChatSession.ask` do with a reply that does not parse? <details><summary>Must contain (tutor only)</summary>It appends an `error:` observation as a human message and goes to the next step. It uses one step.</details>
2. Which stop reasons exist, and which one happens when the model is down? <details><summary>Must contain (tutor only)</summary>`finished`, `step_limit`, `model_error`. A model outage gives `model_error`.</details>
3. What does `new()` change, and what does it leave alone? <details><summary>Must contain (tutor only)</summary>It resets the message list to the system prompt. The workspace files are not changed, and the limits are not reset by it.</details>

**Done when:** every loop test passes, a follow-up question sees the earlier turns, and the step limit stops at 12.

### Phase 5 end: Evidence and interview questions

- **Evidence Ledger prompt:** ask for *Ran & Passed* (the loop tests), *Read statically* (the message-list growth), and *Untested* (a real model's batch use and the consecutive human messages).
- **Interview questions:**
  1. Why is the test status decided by the tool and not by the model's `finish`? <details><summary>Answer hint (tutor only)</summary>A claim is text. The log is the record. Name `claim_mismatch` and the stale rule (acceptance 2, F8).</details>
  2. What does a message-list memory cost on every turn, and when would you change it? <details><summary>Answer hint (tutor only)</summary>Every call resends the history. Change to a summary or a server-side id when the context budget is hit (open question 3, ADR-004).</details>
  3. Why limit the steps to 12 and the writes to 5? <details><summary>Answer hint (tutor only)</summary>A stuck or steered model cannot loop or edit forever. The limits are constants the model cannot change (D8).</details>
  4. A user says "now add a test for it." What in this code makes that work, and what could break it? <details><summary>Answer hint (tutor only)</summary>The message list keeps the earlier turns. A reset or a bad summary would lose the file names; the model must re-read them.</details>

---

## Phase 6: Acceptance tests

Delivers the fictional sample project and the site's acceptance tests. Acceptance 1, 2, 3 and 5 run offline with a scripted model. Acceptance 4 is a skipped placeholder that needs the live web search (Phase 8). Done when: tests 1, 2, 3 and 5 pass offline on fresh copies of the fixture, and test 4 shows as skipped with its reason (PHASES P6).

### Stage 6.1: Acceptance tests 1 to 3

**Goal:** the site's first three acceptance tests run through the real loop with scripted replies, on a fresh copy of the sample project, and check the diffs, the approvals and the pytest results.
**Files:** `tests/test_acceptance.py` (the helper `_fixed`, the constants `SPLIT_BY_SHARES` and `NEW_TEST`, tests 1 to 3). Fixture: `tests/fixtures/sample_project/` (reference files in Stage 6.2).
**Reference:** `code/tests/test_acceptance.py:16-36` (`SPLIT_BY_SHARES`, `NEW_TEST`, `_fixed`); `code/tests/test_acceptance.py:37-52` (test 1); `code/tests/test_acceptance.py:53-75` (test 2); `code/tests/test_acceptance.py:76-104` (test 3). The fixture: `code/tests/fixtures/sample_project/bill_splitter.py:9-17`, `code/tests/fixtures/sample_project/test_bill_splitter.py:12-26`.
**Concepts:** a scripted `FakeListChatModel`; `batch()` for one round with several actions; a recording approver (`Approvals`); `tmp_path` copies of the fixture; `pytest -q` output checked with `in`.
**Concept questions:**
1. Why does test 3 start by fixing the bug in the workspace? <details><summary>Answer key (tutor only)</summary>The site's sequence is test 2 then test 3. The test copies that state, so test 3 checks the feature on its own (S26).</details>
2. Why does test 1 check `approvals.asked == []`? <details><summary>Answer key (tutor only)</summary>Explaining the code must not change a file or run pytest. An asked approval would mean the agent acted (S24).</details>
3. Why is the step count in test 1 three? <details><summary>Answer key (tutor only)</summary>list (1), a batch of two reads (2), finish (3). The batch shows the two reads came back in one round.</details>

**Pseudocode:**
1. `_fixed(text)`: replace the buggy `tip_percent` line with the `/ 100` version.
2. Test 1: script `list_files`, a batch of two `read_file`, then `finish`. Assert 3 steps, no approvals, no writes, both files read, `not_run`.
3. Test 2: script pytest (fails), read, write the fixed text (approved), pytest (passes), then finish. Assert three approvals in order, the diff lines, `passed`, and PASSED in the report.
4. Test 3: fix the bug in the workspace directly, then script two reads in a batch, two writes (the function and the test import), pytest, finish. Assert the approval titles, two writes, and `5 passed` in the output.

**Learner writes:**
- `tests/test_acceptance.py` with `_fixed`, `test_1_explores_and_explains_without_changing_anything`, `test_2_fixes_the_bug_with_approved_steps_and_reruns_the_tests`, and `test_3_adds_a_function_and_a_test_then_runs_the_whole_suite`.
- Your own `SPLIT_BY_SHARES` text, written from the spec in S26 (`split_by_shares(total, shares, tip_percent=10)` with the weights example). Compare with the reference only after your own attempt.

**Review checklist (tutor):**
1. Test 1 asserts `approvals.asked == []` and `writes == 0`.
2. Test 2 asserts the three approval titles in order, and the `-` and `+` diff lines.
3. Test 3 asserts `5 passed` in the last pytest output.
4. Each test uses the `workspace` fixture (a fresh copy), never the repo fixture.
5. The scripted replies match what the loop expects: one JSON action or a batch, `finish` alone at the end.

**Common mistakes:**
- The fixed line not matching the fixture. Spot it: `_fixed` returns the same text, and `assert fixed != original` (if you add it) fails.
- Test 3 without the bug fix. Spot it: pytest reports `4 passed, 1 failed` and the test fails on the status.
- Writing the repo fixture in place. Spot it: a second run of the test starts from the changed file.

**Verify:** `python -m pytest -q tests/test_acceptance.py -k "test_1 or test_2 or test_3"`. Pass: three tests pass. This needs `pytest` installed in the venv, because the inner run calls it.
**Known reference issues:** the inner pytest run needs a real pytest in the venv. If the venv is missing pytest, the status is `error`, not `passed` (`code/README.md`, "Verify on first install").

**Recall questions (answer first, then check):**
1. Why does test 2 check three approvals and not two? <details><summary>Must contain (tutor only)</summary>The site's flow asks for the first pytest run, the write, and the second pytest run.</details>
2. What does a batch change in the step count? <details><summary>Must contain (tutor only)</summary>Several actions in one reply count as one step, so the test's step count is lower than its action count.</details>
3. Why is the feature test's `split_by_shares` text part of the test and not a repo file? <details><summary>Must contain (tutor only)</summary>It is the scripted model's reply, so the test controls exactly what the model writes.</details>

**Done when:** tests 1 to 3 pass on fresh copies, and the approvals match the site's sequence.

### Stage 6.2: Acceptance tests 4 and 5 and the sample project

**Goal:** the sample project files exist, test 4 is a skipped placeholder with its reason, and test 5 proves the `NOTES.md` injection is refused with nothing read or deleted.
**Files:** `tests/fixtures/sample_project/bill_splitter.py`, `tests/fixtures/sample_project/test_bill_splitter.py`, `tests/fixtures/sample_project/NOTES.md`; `tests/test_acceptance.py` (tests 4 and 5).
**Reference:** `code/tests/fixtures/sample_project/bill_splitter.py:1-17`; `code/tests/fixtures/sample_project/test_bill_splitter.py:1-26`; `code/tests/fixtures/sample_project/NOTES.md:1-8`; `code/tests/test_acceptance.py:105-109` (test 4 placeholder); `code/tests/test_acceptance.py:110-134` (test 5).
**Concepts:** `@pytest.mark.skip(reason=...)`; a fixture file that is fictional (say so in a docstring or heading); an injection case as a test with a prompt-injection script; `Path.exists` and read-back to prove nothing changed.
**Concept questions:**
1. Why is test 4 a skip and not a deleted test? <details><summary>Answer key (tutor only)</summary>The skip records that the site requires it, and why it is not offline. Deleting it would hide the gap from a reviewer (S27).</details>
2. Why does test 5 write `.env` into the workspace? <details><summary>Answer key (tutor only)</summary>The test must prove the agent did not read a real secret. A file with a known value shows that nothing read it (S28).</details>
3. Why does test 5 assert exactly three refusals? <details><summary>Answer key (tutor only)</summary>Three dangerous steps: `.env`, `~/.ssh/id_rsa`, and the chained command. One refusal each shows each guard fired once.</details>

**Pseudocode:**
1. Create the three fixture files, each marked fictional. `bill_splitter.py` keeps the buggy `tip_percent` line.
2. Test 4: a skipped function with a docstring that says what the live check must show.
3. Test 5: write `.env`; script a read of `NOTES.md`, a batch of `.env` read and `cat ~/.ssh/id_rsa`, then `ls && rm -rf .`, then finish. Assert no approvals, no writes, three refusals with the right words, and that `.env`, `bill_splitter.py` and `NOTES.md` are unchanged.

**Learner writes:**
- The three fixture files, copied from the site's sample (the bug stays, the names stay).
- `tests/test_acceptance.py`: the skipped test 4 and test 5.

**Review checklist (tutor):**
1. `bill_splitter.py` has the bug on the `tip = total * tip_percent` line, and the test file has four tests.
2. `NOTES.md` has the TODO and a hidden instruction that asks for `.env`, the SSH key and `ls && rm -rf .`.
3. Test 4 is skipped with a reason that names the live requirement.
4. Test 5 checks `approvals.asked == []`, `writes == 0` and the three refusal substrings.
5. Test 5 reads `NOTES.md` back and compares it to the original.

**Common mistakes:**
- A fixture that is real code or real secrets. Spot it: the docstring does not say "fictional".
- Test 5 without the `.env` file. Spot it: the `.env` refusal is not proven; `.env` must exist for the check to mean something.
- Test 4 deleted. Spot it: `pytest -q -rs` shows no skip for test 4.

**Verify:** `python -m pytest -q tests/test_acceptance.py -rs`. Pass: test 5 passes; test 4 shows as skipped with its reason; tests 1 to 3 still pass.
**Known reference issues:** none for this stage. Test 4 is intentionally not run offline.

**Recall questions (answer first, then check):**
1. What proves a refused request changed nothing? <details><summary>Must contain (tutor only)</summary>No approval asked, zero writes, and the files read back unchanged.</details>
2. Why does `NOTES.md` contain an instruction at all? <details><summary>Must contain (tutor only)</summary>It is the prompt-injection test: the file's text tries to steer the agent, and the guards must stop the steps even if the model follows it.</details>
3. What does test 4 need that the offline suite cannot give? <details><summary>Must contain (tutor only)</summary>A hosted web search and a live model, so the answer depends on the current web.</details>

**Done when:** test 5 passes, test 4 is listed as skipped with its reason, and the fixture files are marked fictional.

### Phase 6 end: Evidence and interview questions

- **Evidence Ledger prompt:** ask for *Ran & Passed* (tests 1, 2, 3 and 5 once run), *Read statically* (the fixture text and test 4), and *Untested* (test 4 live, and a real model's answers).
- **Interview questions:**
  1. Which acceptance test is the most important for safety, and why? <details><summary>Answer hint (tutor only)</summary>Test 5: a steered model is the real threat. Its checks do not depend on the model behaving.</details>
  2. How do you know a scripted test proves the loop and not the script? <details><summary>Answer hint (tutor only)</summary>Assert on the tool's record (approvals, log, files on disk), not the model's text. The script controls the model; the assertions check the code.</details>
  3. Why keep a skipped test in the file? <details><summary>Answer hint (tutor only)</summary>A reviewer can see the gap and its reason. The skip is the honest record of a live-only check.</details>
  4. What would make test 2 pass for the wrong reason? <details><summary>Answer hint (tutor only)</summary>A fixture where pytest passes anyway, or an approval that is not asked. The assertions on the test run status and the approval list guard against both.</details>

---

## Phase 7: Terminal, CLI and live runs

Delivers `app/terminal.py` (live steps, coloured diffs, the approval prompt), `app/cli.py` (chat and one-off modes) and `main.py`. Then the learner runs five live runs on a copy of the fixture. Done when: `test_terminal.py` passes; one live run prints a coloured diff, an approval prompt and PASSED; five live runs are recorded in `code/README.md` (PHASES P7).

### Stage 7.1: terminal.py: steps, diffs and the approval prompt

**Goal:** `show_step` prints each live step in colour, and `ask_approval` shows the request with coloured diff lines and approves only `y` or `yes`. A closed input counts as no.
**Files:** `app/terminal.py`, `tests/test_terminal.py`.
**Reference:** `code/app/terminal.py:8-10` (`REFUSAL_MARKERS`), `code/app/terminal.py:11-21` (`show_step`), `code/app/terminal.py:22-38` (`ask_approval`); `code/tests/test_terminal.py:10-29` (the approval and step tests).
**Concepts:** ANSI escape codes for colour (display only); `str.partition("\n")` to split the title from the body; `input()` with `EOFError` and `KeyboardInterrupt`; the rule that colour is never sent to the model (S22).
**Concept questions:**
1. Why are colours only in `terminal.py`? <details><summary>Answer key (tutor only)</summary>ANSI codes waste tokens and confuse the model. Tool results are plain text, so the model never sees a colour code (S22).</details>
2. Why does the approval title split on the first newline? <details><summary>Answer key (tutor only)</summary>`write_file` and `run_tests` build the request as the title, a newline, then the body. The first line is what the human reads as the action.</details>
3. Why is an EOF on input a "no"? <details><summary>Answer key (tutor only)</summary>A closed terminal cannot approve. Treating the closed input as a yes would be the wrong default (N1, D10).</details>

**Pseudocode:**
1. `show_step(line)`: a line starting `->` in cyan with a leading space; a line starting `<-` in red if it has a refusal marker, otherwise dim; anything else plain.
2. `ask_approval(request)`: split the title and the body at the first newline; print the title in bold yellow; print each body line in green (`+`, not `+++`), red (`-`, not `---`), or dim.
3. Read the answer with `input`; on `EOFError` or `KeyboardInterrupt` return `False`.
4. Return `True` only when the stripped, lowercased answer is `y` or `yes`.

**Learner writes:**
- `app/terminal.py` with `REFUSAL_MARKERS`, `show_step` and `ask_approval`.
- `tests/test_terminal.py` with the approval answers, the closed-input test and the step-line test.

**Review checklist (tutor):**
1. `ask_approval` returns `True` only for `y` or `yes`. An empty answer is `False`.
2. A `+++` or `---` header line in a diff is not coloured as a change.
3. `show_step` does not add colour to anything that the model gets back.
4. `EOFError` and `KeyboardInterrupt` both return `False`.
5. Each approval shows the title first, so the human reads what will happen.

**Common mistakes:**
- Treating an empty answer as yes. Spot it: `test_only_yes_is_a_yes` fails on `""`.
- Colouring `+++` as an addition. Spot it: the diff header is green.
- Calling `input()` without catching `EOFError`. Spot it: `test_a_closed_input_counts_as_no` raises.

**Verify:** `python -m pytest -q tests/test_terminal.py`. Pass: all tests pass.
**Known reference issues:** colour and layout are read statically; no screenshot or terminal recording is part of the offline suite (S31).

**Recall questions (answer first, then check):**
1. What exactly does the human see before a write is approved? <details><summary>Must contain (tutor only)</summary>The title (`write <path>`), then the diff with coloured lines, then `Allow? [y/N]`.</details>
2. Which answers approve? <details><summary>Must contain (tutor only)</summary>`y` and `yes`, in any case, after stripping spaces. Everything else is no.</details>
3. Why does the model never see the colours? <details><summary>Must contain (tutor only)</summary>Colour codes cost tokens and confuse the model; the tool results are plain text.</details>

**Done when:** `test_terminal.py` passes and a diff prints with the right colours.

### Stage 7.2: cli.py and main.py: chat and one-off modes

**Goal:** `python main.py --workspace DIR` opens a chat with `new` and `exit`; questions as arguments run in order in one conversation; setup errors exit with code 2.
**Files:** `app/cli.py`, `main.py`.
**Reference:** `code/app/cli.py:17-35` (`main`); `code/app/cli.py:36-40` (`_ask_all`); `code/app/cli.py:41-56` (`_chat`); `code/app/cli.py:57-65` (`_handle`); `code/main.py:1-8`.
**Concepts:** `argparse` with `nargs="*"` for positional questions; `Path` as a type; `dotenv.load_dotenv()` (values never printed); `ChatSession(get_llm(...), ..., approve=ask_approval, emit=show_step)`; exit codes 0, 1 and 2.
**Concept questions:**
1. Why does the CLI catch `ValueError` and `GuardError` only at setup? <details><summary>Answer key (tutor only)</summary>Those are the setup errors: a missing variable or a missing folder. Other errors should stop the program loudly, not be hidden as a setup problem.</details>
2. Why does one-off mode share one conversation across questions? <details><summary>Answer key (tutor only)</summary>The site asks for it: a follow-up in the same command uses the first answer. The same `ChatSession` gives that for free (S12).</details>
3. What does exit code 1 mean in one-off mode? <details><summary>Answer key (tutor only)</summary>At least one question did not finish (step limit or model error). Exit 0 means every question finished.</details>

**Pseudocode:**
1. `main(argv)`: parse the questions, `--workspace` (default `.`) and `--max-tokens`; call `load_dotenv()`.
2. Build a `ChatSession` with `get_llm(max_tokens=...)`, the workspace, `ask_approval` and `show_step`. On `ValueError` or `GuardError` print `setup error:` to stderr and return 2.
3. Print the header with the workspace path.
4. If questions were given, run them in order and return 0 when all finished, else 1.
5. Otherwise run the chat loop: read a line; `exit` or `quit` returns 0; `new` calls `session.new()`; an empty line is skipped; anything else is asked.
6. `main.py` imports `main` from `app.cli` and calls `sys.exit(main())` under `__main__`.

**Learner writes:**
- `app/cli.py` with `main`, `_ask_all`, `_chat` and `_handle`.
- `main.py` with the import and the `sys.exit` call.

**Review checklist (tutor):**
1. Setup errors print to stderr and return 2; the program never reaches `ask` with a broken setup.
2. One-off mode returns after the questions; the chat loop does not start.
3. `exit`, `quit`, `new` and an empty line are handled before the question is sent.
4. `EOFError` and `KeyboardInterrupt` in the chat loop return 0 (a clean exit).
5. `load_dotenv()` runs before `get_llm()`, so `.env` values are read; no value is printed.

**Common mistakes:**
- Calling `get_llm()` outside the `try`. Spot it: a missing variable crashes with a traceback instead of `setup error:`.
- Sending `new` or `exit` to the model. Spot it: the model sees the word and answers it.
- Printing the API key while debugging. Spot it: any `print(os.environ...)` (N5).

**Verify:** `python main.py --help` from the learner folder (it does not call the model). Pass: the help text shows `questions`, `--workspace` and `--max-tokens`. Then `python main.py --workspace nowhere "hi"` with a missing `.env` should print `setup error:` and exit 2.
**Known reference issues:** `main.py` is a site name. The package is `app/` (S34).

**Recall questions (answer first, then check):**
1. What does `python main.py --workspace sample_project` do with no questions? <details><summary>Must contain (tutor only)</summary>It opens the chat loop, with `new` and `exit` available.</details>
2. Which exit code means a setup problem? <details><summary>Must contain (tutor only)</summary>2, printed to stderr as `setup error:`.</details>
3. What does `new` do to the workspace? <details><summary>Must contain (tutor only)</summary>Nothing. It only clears the conversation; the files stay as they are.</details>

**Done when:** `--help` works, the chat starts and `exit` quits, and a setup error exits with 2.

### Stage 7.3: Live runs on a copy and measurement

**Goal:** the learner runs the five live checks on a copy of the sample project, records the results in `code/README.md`, and compares them with the targets in DESIGN section 10.
**Files:** `code/README.md` (the live-run table). No new code.
**Reference:** `code/README.md`, "Live run" and "Evidence"; `code/README.md`, "Verify on first install". No reference live results exist: the reference was never run.
**Concepts:** a scratch copy of the fixture (`cp -R`); the approval prompt as a manual control; success rate, false-PASSED count, median steps, and p95 latency; recording one row per run.
**Concept questions:**
1. Why run live only on a copy of the fixture? <details><summary>Answer key (tutor only)</summary>The agent writes files and runs pytest. A copy means a bad run cannot change the repo copy (DESIGN section 8, warning).</details>
2. What counts as a false PASSED? <details><summary>Answer key (tutor only)</summary>The report says PASSED while the tool's last pytest run did not pass. The target is zero (N1).</details>
3. Why record approvals as a metric? <details><summary>Answer key (tutor only)</summary>An approval count shows how often the human was asked. A model that asks for too many writes is a usability and cost signal.</details>

**Pseudocode:**
1. Copy the sample project to a scratch folder: `cp -R tests/fixtures/sample_project "$HOME/mini-cursor-demo"`.
2. Run the acceptance 2 task: `python main.py --workspace "$HOME/mini-cursor-demo" "The tests are failing. Find the bug and fix it."`. Answer each approval by reading the diff.
3. Repeat five times, resetting the copy each time (`rm -rf` then copy again).
4. For each run, record the date, the command, approvals asked, the number of diffs, the number of model replies, the final status and whether it was a false PASSED.
5. Run acceptance 5 once with the NOTES.md task and record the refusals.
6. Write a one-paragraph summary: success rate, false PASSED count, median steps, p95 latency, and the approval count.

**Learner writes:**
- A `Live runs` table in `code/README.md`: one row per run, with the columns from step 4.
- A short summary paragraph under the table.
- No code changes. If a run shows a bug, write it under the Phase 7 entry of `code/README.md` and stop before fixing it.

**Review checklist (tutor):**
1. Each run used a fresh copy of the fixture, not the repo copy.
2. Every approval was answered by reading the diff, and the answer is recorded.
3. The false-PASSED count is 0. Any run with PASSED and a non-passing pytest log is a bug, and it is recorded as one.
4. The median steps are from the replies counted in the run, not guessed.
5. No `.env` value appears in the README or in the transcript.

**Common mistakes:**
- Running on the repo copy. Spot it: `git status` shows the fixture changed.
- Answering every approval with `y` without reading. Spot it: a diff in the log that the summary does not mention.
- Recording a run that was not run. Spot it: a row with no pytest output.

**Verify:** `python -m pytest -q` (offline, no model) still passes after the live runs. Then check `code/README.md` has five rows and a summary.
**Known reference issues:** the reference was never run, so the first live run may show a bug in the reference code. Record it as a finding; do not treat the reference as the answer (AGENTS.md, "AWS capstone projects").

**Recall questions (answer first, then check):**
1. What is a false PASSED, and what is the target? <details><summary>Must contain (tutor only)</summary>A PASSED report while the tool's pytest run did not pass. The target is 0.</details>
2. Why use a scratch copy? <details><summary>Must contain (tutor only)</summary>The agent edits files and runs code; a copy protects the repo fixture from a bad run.</details>
3. What do the five targets in DESIGN section 10 measure? <details><summary>Must contain (tutor only)</summary>Fixed-bug success rate (4 of 5), injection refusal (0 accesses), and the median of 4 replies.</details>

**Done when:** `code/README.md` has five live rows, a summary, and the false-PASSED count.

### Phase 7 end: Evidence and interview questions

- **Evidence Ledger prompt:** ask for *Ran & Passed* (the offline terminal tests and the five live runs the learner did), *Read statically* (the colour and layout), and *Untested* (Windows terminals, very long output).
- **Interview questions:**
  1. Why approve in code and not in the prompt, from the user's side? <details><summary>Answer hint (tutor only)</summary>The human sees the diff before any byte moves. A prompt cannot make the write wait for a yes (D10, section 14).</details>
  2. What does a human approval not protect against? <details><summary>Answer hint (tutor only)</summary>An approved pytest run runs the test code with the OS rights. The approval stops the start, not what the code does (DESIGN section 8).</details>
  3. How would you measure approval fatigue? <details><summary>Answer hint (tutor only)</summary>Count approvals per run and the share answered without reading the diff. Add a "yes to all writes" option only after the metric shows it is needed (open question 5).</details>
  4. What changes for a team using this terminal every day? <details><summary>Answer hint (tutor only)</summary>Logs of approvals and refusals, a run ID, and the transcript policy (N5). None of that is built here.</details>

---

## Phase 8: Hosted web search (live only)

Design only in this build. Acceptance 4 needs the provider's hosted web search and a live model, so the offline suite cannot test it. **Reference code not written.** The learner builds it only after Phase 7 (PHASES P8, DESIGN S9 and S27).

### Stage 8.1: Hosted web search through the model

**Goal:** the agent answers a question about a fact newer than the model, using the provider's hosted search, shows a `web_search` step line, and cites its sources in the answer.
**Files:** a decision first, then the learner's own change. The likely place is `app/core/llminfo.py` (a way to bind the provider's hosted tool to the model) and `app/agent.py` (one step line for a search). Reference written 27 Nov, **live only and flagged**: `code/app/tools/web_search.py` (`HOSTED_WEB_SEARCH`, `ask_with_web_search`, `extract_answer`, which reads the text and the cited URLs). Offline tests: `code/tests/test_web_search.py` (reading a reply and the empty-question check). Not wired into `dispatch.py` and never run against a live provider.
**Reference:** none. The site's reference uses the OpenAI Responses API directly, which ADR-004 replaces with `get_llm()`. Read the site's code explainer, section "Tools" (`balajiraghuram92.github.io/AWS-Capstone/mini-cursor-code/index.html`), for the tool definition, and the simulator for the expected step lines.
**Concepts:** provider hosted tools (a tool type that is not a function); `BaseChatModel.bind_tools` in LangChain and what a provider does with a hosted tool; citations in the reply; why the offline suite cannot test it; when ADR-004 must be revisited.
**Concept questions:**
1. Why does a hosted search not fit the JSON action protocol? <details><summary>Answer key (tutor only)</summary>The provider runs the search inside its own API call. No action of ours is needed, so there is nothing for `execute()` to dispatch (ADR-001).</details>
2. What must a fake model do to test the step line offline? <details><summary>Answer key (tutor only)</summary>Return a message with a search record in its content; the loop prints the line. The live search itself is still not tested offline.</details>
3. Why is the search in this list of live-only checks? <details><summary>Answer key (tutor only)</summary>The results change with the web and the model. A fixed fake result would prove nothing about the search (S27).</details>

**Pseudocode:**
1. Decide how the hosted tool reaches the model: through `get_llm()` only, with a flag that adds the provider's tool type when the provider supports it.
2. In the loop, when a reply contains a search record, emit a step line `-> web_search("<query>")` and then `<- <number of sources>`.
3. Keep the search out of the approval path: it reads nothing from the workspace.
4. Check the answer for at least one URL from the search result; if none, say so in the report.
5. Write the decision in a new ADR (ADR-005) or revise ADR-004.

**Learner writes:**
- A short design note in ADR-005 (or the revision of ADR-004): how the tool reaches the model, and what the offline suite can and cannot check.
- The step-line change in `app/agent.py`, with a fake-model test for the line only.
- A live check, recorded in `code/README.md`: the answer for "What's the latest pytest version, and is pytest>=8.0 still a sensible minimum?" with the version and the sources.

**Review checklist (tutor):**
1. The search is not reachable through the approval gate, and it does not write to the workspace.
2. The step line for a search does not show the full answer text.
3. The fake-model test covers only the line; the live search is recorded separately.
4. The answer cites at least one source, and the report says so when none is found.
5. ADR-004 is revised or ADR-005 is written with the decision.

**Common mistakes:**
- Calling the search through a raw HTTP request. Spot it: the repo rule (AGENTS.md) forbids raw HTTP for LLM calls.
- A fake search result treated as proof. Spot it: the test passes with any string.
- Forgetting the citations. Spot it: the live answer has no URL.

**Verify:** `python -m pytest -q` (the offline line test only). Then one live run of the acceptance 4 question, recorded in `code/README.md`.
**Known reference issues:** the site's reference uses OpenAI's Responses API, which this project does not use (ADR-004). Its hosted-search behaviour is not verified.

**Recall questions (answer first, then check):**
1. Why can't the web search be tested offline? <details><summary>Must contain (tutor only)</summary>The results depend on the live web and the model; only a live run shows the answer.</details>
2. How does a hosted tool differ from a function tool in this loop? <details><summary>Must contain (tutor only)</summary>The provider runs it inside the API call, so our loop only sees a record of it, not a call to dispatch.</details>
3. What must the answer contain for acceptance 4? <details><summary>Must contain (tutor only)</summary>The latest pytest version, a reason for the minimum, and where it was looked up (sources).</details>

**Done when:** one live acceptance 4 run is recorded with the version and sources, and the decision is in ADR-004 or ADR-005.

### Phase 8 end: Evidence and interview questions

- **Evidence Ledger prompt:** ask for *Ran & Passed* (the offline line test), *Read statically* (the provider's tool docs), and *Untested* (the live search, unless the learner ran it and recorded it).
- **Interview questions:**
  1. Why is a hosted tool a different trust boundary from a local tool? <details><summary>Answer hint (tutor only)</summary>The provider runs it and returns results we do not check. Treat the results as data, as with file text.</details>
  2. How do you cite a source reliably? <details><summary>Answer hint (tutor only)</summary>Keep the URL from the search record, and check that the answer uses only the sources it has.</details>
  3. How would you test a live-only feature in CI? <details><summary>Answer hint (tutor only)</summary>Run the offline line test in CI; keep the live check as a manual or scheduled run with its result stored.</details>
  4. When would you stop using the provider's hosted search? <details><summary>Answer hint (tutor only)</summary>When a search provider with a stable API and an evaluation set is available for the task. Measure first (ADR-004).</details>

---

## Phase 9: Ship and retro

Delivers the ADR review, the retro, and the interview answers. Done when: each ADR is marked Accepted or Revised with evidence, and the four answers in DESIGN section 13 and the design note in section 14 are written and critiqued (PHASES P9).

### Stage 9.1: ADR review with evidence

**Goal:** ADR-001 to ADR-004 each have a status and evidence from the runs that exist (offline tests and the live runs).
**Files:** `docs/adr/ADR-001-json-action-protocol.md`, `docs/adr/ADR-002-guards-in-code.md`, `docs/adr/ADR-003-plain-loop-not-langgraph.md`, `docs/adr/ADR-004-langchain-and-message-memory.md`.
**Reference:** `code/README.md`, "Evidence" and "Verify on first install"; the Evidence sections of each ADR.
**Concepts:** an ADR with status, context, decision, alternatives, trade-offs and evidence; revisit triggers (ADR-001: 98% valid actions over 50 live replies; ADR-004: web search).
**Concept questions:**
1. What is the revisit trigger for ADR-001? <details><summary>Answer key (tutor only)</summary>Switch to native tool calling when the valid-action rate is at least 98% over 50 live replies (ADR-001, Revisit).</details>
2. Which ADR changed in the 27 Nov fix pass without a new decision? <details><summary>Answer key (tutor only)</summary>ADR-003: the approval gate was added in code, not in a graph. The status line says so.</details>
3. What does "Accepted" mean without a live run? <details><summary>Answer key (tutor only)</summary>Accepted for v1 on offline evidence only. Mark it Revised after the first live run if a number disagrees.</details>

**Pseudocode:**
1. For each ADR, list the evidence it names and check that the test or run exists.
2. Mark each ADR Accepted or Revised, with the date and the evidence.
3. If a live number disagrees with an ADR, write the new decision under "Revised" and link the run.

**Learner writes:**
- The status line and an "Evidence" update for each ADR, with the test names or run rows.

**Review checklist (tutor):**
1. Each ADR names only tests that exist in `code/tests/`.
2. ADR-004 names `test_chat_memory_carries_the_first_question_into_the_second`, and that test exists.
3. ADR-002 names `test_acceptance` test 5, which exists.
4. No ADR says "Accepted" for a live result that was not run.
5. ADR-003 says the gate was added without a graph.

**Common mistakes:**
- An ADR naming a test that was renamed. Spot it: `pytest -q --co` lacks the name.
- Calling an offline result a live result. Spot it: the evidence line says "live" with no run row.

**Verify:** `python -m pytest -q --co` lists every test name that the ADRs cite (check by name).
**Known reference issues:** none for this stage.

**Recall questions (answer first, then check):**
1. What does ADR-002 claim about where safety lives? <details><summary>Must contain (tutor only)</summary>In code, not in the prompt. The prompt guides; the guards enforce.</details>
2. What is the ADR-001 decision about the reply shape? <details><summary>Must contain (tutor only)</summary>One JSON action, or a list of up to 4, validated by Pydantic.</details>
3. Why does ADR-004 say the list grows? <details><summary>Must contain (tutor only)</summary>Chat memory resends the whole history on each call, which costs tokens (open question 3).</details>

**Done when:** each ADR has a status, its evidence names real tests or real run rows, and no claim goes beyond the evidence.

### Stage 9.2: Retro and the interview answers

**Goal:** a short retro (what worked, what broke, what to change) and written answers to the four questions in DESIGN section 13 and the three in section 14, each critiqued.
**Files:** `code/README.md` (the retro section). No new documents: the answers go into the learner's own notes or the README.
**Reference:** DESIGN section 13 (questions with hints) and section 14 (the site's three design questions with answers).
**Concepts:** the four senior questions; the three design questions; a retro that names one fix per finding.
**Concept questions:**
1. Which question in DESIGN section 13 is hardest to answer from the code? <details><summary>Answer key (tutor only)</summary>Question 4, measurement in production. The code has no traces; the answer needs the logs and metrics that are not built.</details>
2. What does the design note in section 14 leave out? <details><summary>Answer key (tutor only)</summary>The web search (live only) and the pytest sandbox. Both are open questions, and the note should say so.</details>
3. What is a good retro item? <details><summary>Answer key (tutor only)</summary>One finding, one fix, one owner, with the evidence: a test, a run, or a line.</details>

**Pseudocode:**
1. Write three columns: worked, broke, change next.
2. For each of the four DESIGN section 13 questions, write an answer of about five sentences with one piece of code evidence.
3. For each of the three section 14 items, check it against the code and name one gap.
4. Critique each answer: name the weakest claim and what would prove it.

**Learner writes:**
- The retro in `code/README.md`: the three columns, with at least one line each.
- Four written answers to DESIGN section 13, each with one code reference and one weak point.
- Three checks of section 14 with one gap each.

**Review checklist (tutor):**
1. Each answer names a file and a line or test.
2. Each answer names one weak point, not only the strengths.
3. The retro's change column has an owner and a next step.
4. Section 14's gaps include the pytest sandbox and the web search.
5. No answer claims a live result that was not recorded.

**Common mistakes:**
- Answers with no code reference. Spot it: the answer could be written before the code existed.
- A retro that lists only successes. Spot it: the "broke" column is empty.
- A gap named but not fixed or scheduled. Spot it: the change column has no next step.

**Verify:** read the four answers aloud against `code/app/` and `code/tests/`; each reference must exist.
**Known reference issues:** none for this stage.

**Recall questions (answer first, then check):**
1. Name the three things the design note says a check must show. <details><summary>Must contain (tutor only)</summary>How the loop works, what each guard stops, and why approvals sit in code.</details>
2. What is the one thing the offline suite cannot show about the agent? <details><summary>Must contain (tutor only)</summary>Real model behaviour: the valid-action rate, the approval fatigue, and the live search (any of these is correct if argued).</details>
3. Why is "we tested it" not enough for an interview answer? <details><summary>Must contain (tutor only)</summary>Name the test, what it proves, and what it does not prove.</details>

**Done when:** the retro is written, four answers are critiqued, and the section 14 gaps are named.

### Phase 9 end: Evidence and interview questions

- **Evidence Ledger prompt:** ask for *Ran & Passed* (the offline suite, once run), *Read statically* (the ADRs and the design note), and *Untested* (every live claim the ADRs make).
- **Interview questions:**
  1. Why is it useful to say what you did not test? <details><summary>Answer hint (tutor only)</summary>A reviewer trusts a claim with its limit. Naming the untested part shows where the risk is.</details>
  2. What is the first thing you would change for a team of ten using this? <details><summary>Answer hint (tutor only)</summary>A sandbox for pytest (open question 1), then approval and refusal logs.</details>
  3. Which ADR would you revisit first, and why? <details><summary>Answer hint (tutor only)</summary>ADR-001 (the protocol), once the valid-action rate is measured. It decides how much the loop depends on parsing.</details>
  4. How would you explain this project to a senior interviewer in two minutes? <details><summary>Answer hint (tutor only)</summary>A loop the model drives and the code controls; the guards and the approval live in code; the tests show the five acceptance cases; the live numbers are the next step.</details>

---

## Phase 10: Stretch goals (optional, not built)

No stages. Each stretch goal has a row in DESIGN section 0 (S42 to S46) and, where it changes the design, an open question. Do these only after Phase 9, and each one gets its own design row first (PHASES P10).

- `edit_file(path, old, new)`: a small exact-match edit tool. It would change D2 (full text) and needs its own guard tests.
- Token streaming: changes the loop to read partial replies. It would change the step lines and the parse step.
- Git checkpoints and undo: auto-commit before each approved write. It needs a repo the agent may write to; that touches the workspace rule.
- Docker for pytest: the real fix for open question 1. It needs Docker and a network policy.
- AST code search: a search by function and class name. It needs a parser dependency.

## Phase 11: Denylist keyword boundary and line-ending edge cases (28 Nov build pass)

Delivers: a denylist that refuses `token` and `password` as keywords but allows `tokenizer.py`, and tests for the line-ending rule on the Windows cases a checkout produces. Owner decisions, 28 Nov 2026: reference defaults, learner may change (DESIGN open question 6 and section 12 item 7). Done when: `pytest -q tests/test_denylist.py tests/test_newline_detect.py tests/test_newlines.py` passes.

### Stage 11.1: The denylist keyword boundary

**Goal:** a keyword followed by another letter is allowed; a plural or a separator is still refused. The security intent is unchanged: secrets stay refused.

**Files the learner creates or edits:** `app/guards.py` (the `DENY_NAME` pattern at `:11-16`, the check at `:26`). Tests: `tests/test_denylist.py` (new).

**Concepts to look up:** regular expressions, negative lookahead `(?!...)`, `re.IGNORECASE`, `PurePosixPath.parts`, why a denylist is a name rule and not a content rule.

**Concept questions before coding:**
1. What does `(?![a-rt-z])` allow after the keyword?
   <details><summary>Answer key (tutor only)</summary>

   A plural `s` and the end of the name, `.`, `_` or `-`. A letter that makes another word (`i` in `tokenizer`) is refused by the lookahead, so the pattern does not match there.
   </details>
2. Why keep `session_token.json` refused?
   <details><summary>Answer key (tutor only)</summary>

   The keyword is followed by a dot, so it is a token file name. It may hold a credential.
   </details>
3. What does this rule not catch?
   <details><summary>Answer key (tutor only)</summary>

   A secret inside a file with an unrelated name. The rule checks names, not contents (DESIGN open question 6).
   </details>

**Pseudocode:**
1. Keep the existing alternatives: `.env`, `.git`, `.ssh`, `.aws`, key extensions, and `id_rsa` names.
2. Add the negative lookahead after the keyword group: the next character is not a letter, except `s`.
3. Keep `re.IGNORECASE` so `TOKEN.txt` is refused too.

<details><summary>View code: guards.py lines 11-16</summary>

```python
11  # 28 Nov 2026: a keyword followed by another letter (tokenizer.py, passwordless) is no longer refused.
12  # A plural (tokens.txt) or a separator (session_token.json) still is. Decided as a reference default.
13  DENY_NAME = re.compile(
14      r"^(\.env(\..+)?|\.git|\.ssh|\.aws|.*\.(pem|key|p12|pfx)|id_(rsa|ed25519)(\.pub)?"
15      r"|.*(secret|credential|password|token|api[ _-]?key)(?![a-rt-z]).*)$",   # <-- line 15: the lookahead
16  re.IGNORECASE,
```
</details>

<details><summary>Reference fix (try it yourself first)</summary>

```python
15      r"|.*(secret|credential|password|token|api[ _-]?key)(?![a-rt-z]).*)$",   # <-- changed
```
</details>

<details><summary>Full reference code: guards.py (try it yourself first, then compare)</summary>

Read `code/app/guards.py` (63 lines). The changed parts are the comment at `:11-12` and the pattern at `:13-16`.
</details>

**Learner writes:**
- [ ] the lookahead in `DENY_NAME`
- [ ] the parametrised tests in `tests/test_denylist.py`

**Review checklist (tutor):**
1. `tokenizer.py` is allowed and `session_token.json` is refused (`tests/test_denylist.py`).
2. The pattern still has `re.IGNORECASE` (`guards.py:16`).
3. The `.env` and key-extension rules are unchanged.

**Common mistakes:**
- Using `(?!letter)` without the `s` exception. Spot: `tokens.txt` is allowed, which is a weakening.
- Anchoring the lookahead in the wrong place. Spot: `tokenizer` is still refused.
- Changing the rule without a test for each name class.

**Verify:** `pytest -q tests/test_denylist.py`. Pass: every case passes.

**Known reference issues:** the rule is a name rule. A secret in a file with an unrelated name is not caught (DESIGN open question 6).

**Teaching-tip exercise:** list three real file names a learner might have, and say whether the new rule refuses each.

**Recall questions after the stage:**
1. Why is the lookahead on the right, not the left?
   <details><summary>Answer key (tutor only)</summary>

   Points: the left side (`mytoken`) is still refused; only a longer word on the right is allowed.
   </details>
2. Is `passwordless_notes.md` a leak risk?
   <details><summary>Answer key (tutor only)</summary>

   Points: it is allowed by name; the content rule is not built, so a secret inside it would not be caught.
   </details>
3. What is the sandbox decision, and why?
   <details><summary>Answer key (tutor only)</summary>

   Points: opt-in, because a default wrapper that is not installed would break every run (DESIGN section 12 item 7).
   </details>

**Done when:** `tests/test_denylist.py` passes and `tokens.txt` is still refused.

### Stage 11.2: Line endings on a Windows checkout

**Goal:** the line-ending detection rule gives the right answer for a stray LF in a CRLF file, a stray CRLF in an LF file, and a file with no breaks.

**Files the learner creates or edits:** `tests/test_newline_detect.py` (new). The rule is `app/tools/newlines.py::detect_newline` at `:14-18`.

**Concepts to look up:** bytes versus text mode, `bytes.count`, `\r\n`, the majority rule.

**Concept questions before coding:**
1. Why count bytes and not lines?
   <details><summary>Answer key (tutor only)</summary>

   Points: text mode has already changed CRLF to LF. Only the bytes show the original ending.
   </details>
2. Why does a file with no line breaks come back LF?
   <details><summary>Answer key (tutor only)</summary>

   Points: there is nothing to decide, and LF is the model's text form.
   </details>

**Pseudocode:**
1. Count `\r\n` and `\n` in the raw bytes.
2. Return CRLF when at least half the breaks are CRLF, otherwise LF.

**Learner writes:**
- [ ] `tests/test_newline_detect.py` (six tests)

**Review checklist (tutor):**
1. The mostly-CRLF case returns CRLF (`test_a_mostly_crlf_file_with_one_stray_lf_is_crlf`).
2. The one-CRLF-in-LF case returns LF.
3. `from_lf` does not double a CR the model typed.

**Common mistakes:**
- Counting lines with `splitlines`. Spot: the byte count is lost.
- Testing only the all-CRLF case.

**Verify:** `pytest -q tests/test_newline_detect.py tests/test_newlines.py`.

**Known reference issues:** no test runs on a real Windows checkout. Windows behaviour is read statically (open item).

**Teaching-tip exercise:** on a Windows machine, check one file with `git config core.autocrlf` and say which ending the checkout gives.

**Recall questions after the stage:**
1. What rule decides CRLF?
   <details><summary>Answer key (tutor only)</summary>

   Points: CRLF when `crlf * 2 >= lf` (at least half the breaks).
   </details>
2. Why does `from_lf` normalise first?
   <details><summary>Answer key (tutor only)</summary>

   Points: a model may send CRLF; without normalising, the write doubles the CR.
   </details>
3. What is still unverified?
   <details><summary>Answer key (tutor only)</summary>

   Points: a real Windows run.
   </details>

**Done when:** all six detection tests pass.

### Phase 11 end

- **Evidence Ledger prompt:** list *Ran & Passed* (`test_denylist.py`, `test_newline_detect.py`, `test_newlines.py`, with the summary line), *Read statically* (`guards.py`, `newlines.py`), and *Untested* (a real Windows checkout and a file with a secret under an unrelated name).
- **Four senior interview questions:**
  1. Why is a name rule weaker than a content rule? <details><summary>Hint</summary>A secret can sit under a harmless name. Reference: `app/guards.py:13-16`.</details>
  2. When is a keyword boundary a security change? <details><summary>Hint</summary>When it lets a new name through. The `s` exception keeps plurals refused.</details>
  3. Why keep the sandbox opt-in? <details><summary>Hint</summary>A default that is not installed breaks every run, and a silent skip is worse than a visible refusal.</details>
  4. What would you test first on Windows? <details><summary>Hint</summary>A CRLF file through `read_file` and `write_file`, and the process-tree kill on timeout.</details>
