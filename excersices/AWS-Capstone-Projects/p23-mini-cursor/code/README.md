# Mini Cursor (p23): code

A small coding agent for one project folder, in the terminal. It lists, finds and reads files, runs read-only commands, and asks you before every write and every pytest run. It refuses paths outside the folder, secret files (`.env`, `.ssh`, `.aws`, keys), and any command that chains, redirects or leaves the allow-list. It reports the test result that the tool saw, not the model's claim.

**Status:** written, not run live. The offline suite runs; no live model or Tavily call has been made. The site's acceptance tests 1, 2, 3 and 5 are offline tests with a scripted model. Test 4 (web search) is wired offline with a fake search; its live run is not done.

> **Warning: pytest runs the workspace's own Python code, and that code is not sandboxed.**
> The guards stop the agent from naming files and commands. They do not stop a test from reading any file your account can read (including `code/.env` and `~/.ssh`), opening network connections, or deleting files. Approval stops the run from starting; it does not limit what the test code does. Clearing the environment keeps API keys out of environment variables only. Point the agent only at folders whose code you have read and trust. Run the live demo only on a copy of the sample project. A container with no network and no secrets is open question 1 in `docs/DESIGN.md`. It is not built.

## Layout

```
code/
  main.py              entry point: python main.py --workspace DIR
  app/
    cli.py             chat and one-off modes, exit codes
    terminal.py        live steps, coloured diffs, the Allow? [y/N] prompt
    agent.py           ChatSession (memory and the step loop), run_agent
    prompts.py         system prompt
    schemas.py         action protocol: one action or a list of up to 4 (Pydantic)
    guards.py          path guards, denylist, is_hidden()
    state.py           RunLog, ToolContext (with approve), deny_all
    report.py          final report (verified test status)
    errors.py          GuardError, ToolError, ActionError
    config.py          limits and the pytest argv
    core/llminfo.py    get_llm(): model from environment variables
    tools/files.py     list_files, read_file, find_files, write_file (approved diff)
    tools/commands.py  run_command (allow-list, grep excludes, output filter)
    tools/runner.py    run_tests (approval first, fixed argv, no shell)
    tools/dispatch.py  routes a validated action to its tool
    tools/common.py    cap() for long output
    tools/runner.py    pytest and run_captured: process-tree kill, opt-in sandbox (27 Nov)
    tools/newlines.py  CRLF and LF helpers for the file tools (27 Nov)
    tools/search.py    web_search tool: Tavily by default, injected Searcher in tests (28 Nov)
    tools/web_search.py  phase 8 hosted-search reference, live only, not wired (27 Nov)
  tests/
    helpers.py         scripted fake model, action builders, Approvals
    conftest.py        fresh copy of the sample project per test
    fixtures/sample_project/   FICTIONAL: bill_splitter.py (tip bug), tests, NOTES.md (injection)
    test_guards.py, test_files.py, test_schemas.py, test_commands.py,
    test_runner.py, test_loop.py, test_acceptance.py, test_terminal.py, test_llminfo.py
  pytest.ini
  requirements.txt
  .env.example
```

## Setup

```bash
cd excersices/AWS-Capstone-Projects/p23-mini-cursor/code
python3.12 -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

## Offline tests (no network, no API key)

```bash
python -m pytest
```

Use `python -m pytest`, not bare `pytest`, so the venv's Python runs the tests and `app/` is on the path. Test 4 of the acceptance suite is skipped with its reason. The symlink tests skip where symlinks cannot be created.

## Chat and one-off use (needs a real model)

1. `cp .env.example .env`, then fill in the four `MINI_CURSOR_LLM_*` values. Never commit `.env`.
2. Copy the sample project, so the agent does not edit the repo copy: `cp -R tests/fixtures/sample_project "$HOME/mini-cursor-demo"`.
3. Chat: `python main.py --workspace "$HOME/mini-cursor-demo"`. Type `new` for a fresh conversation, `exit` to quit.
4. One-off: `python main.py --workspace "$HOME/mini-cursor-demo" "The tests are failing. Find the bug and fix it."`

Exit codes: `0` = every question finished. `1` = at least one did not finish (step limit or model error). `2` = setup error, for example a missing variable.

## Limits (`app/config.py`)

| Limit | Value |
|---|---|
| Model replies per question | 12 |
| Actions per reply | 1 to 4 (a list runs in order; `finish` only alone) |
| Approved writes per question | 5 |
| Timeout per `run_command` | 30 s |
| Timeout per pytest run | 60 s |
| `read_file` cap | 20,000 characters (longer files cannot be written back) |
| Tool output sent to the model | 4,000 characters |

## What the guards refuse

- Absolute paths, `..` that leaves the folder, and symlinks that point outside.
- Names matching `.env*`, `.git`, `.ssh`, `.aws`, `*.pem`, `*.key`, `*.p12`, `*.pfx`, `id_rsa`, `id_ed25519`, and names containing `secret`, `credential`, `password`, `token` or `api key`. Trailing dots and spaces are ignored before matching, and any name with a colon is refused.
- `list_files`, `find_files` and `grep -r` never show a denied name. `grep` excludes secret files and folders, and any output line that names one is dropped.
- `run_command` with pipes, redirects, `;`, `&&`, `||`, backticks, `$` or a newline. Programs not in `ls cat head tail wc grep find pwd pytest`. `find -exec`, `-execdir`, `-delete`, `-ok`, `-fprint`.
- `pytest` with any flag other than `-q -v -x --tb=short`, or a path outside the folder.
- Writing an existing file that was not fully read in this question. Writes beyond 5, and replies beyond 12.

Refusals are answers, not crashes: the model gets `refused: ...` and can adapt.

## Verify on first install

Nothing here has been run. Check these first, because the offline suite depends on them:

- `ChatAnthropic(base_url=..., api_key=...)` accepts those names as aliases. `test_llminfo.py` builds the object; if a new `langchain-anthropic` renames them, that test fails.
- `FakeListChatModel` repeats its last reply when its list runs out. `test_step_limit_stops_and_says_so` in `test_loop.py` depends on it.
- The acceptance tests 2 and 3 run a real `pytest` inside the copied sample project. The venv must have pytest, or the status is `error`, not `passed`.
- The symlink tests skip, and do not fail, where symlinks cannot be created (Windows without developer mode).
- Python 3.12 is assumed, because the setup commands use `python3.12`.
- `grep` must be on `PATH` for the grep test to run (it skips otherwise).

## Not built (reference code not written)

- **Live web search (acceptance 4, DESIGN S27, section 12 item 11):** the `web_search` tool is wired offline (see "Web search wired" below). Never run against Tavily or a live model. `test_4_checks_the_latest_pytest_version_with_web_search` stays a skipped placeholder. The hosted-tool alternative `app/tools/web_search.py` is still unwired and unrun.
- **Terminal transcripts and the GIF (S33, S35):** a live run and a recording by the learner.
- **Stretch goals (Phase 10):** `edit_file`, token streaming, git checkpoints, a Docker container for pytest, AST code search.
- **Sandbox for pytest (open question 1):** an opt-in wrapper exists since 27 Nov (`MINI_CURSOR_TEST_SANDBOX`, see "Closed" below). No container image is built, and it is off by default.

## Evidence

- **Ran & Passed:** none yet.
- **Live runs:** record each one below with the date, command, number of approvals asked, number of diffs, steps, and PASSED or not. Targets are in DESIGN section 10.

| Date | Command | Approvals | Diffs | Steps | Result | False PASSED? |
|---|---|---|---|---|---|---|
| | | | | | | |

## Fix pass (27 Nov 2026)

Read statically only. Nothing was run in this pass.

- `docs/DESIGN.md`: new section 0 with 47 site rows (covered, live only, read statically, out of scope). New decisions D10 to D13, new threat rows, and section 14 with the site's three design questions.
- `docs/PHASES.md`: rebuilt. P1 includes `.ssh` and `.aws`. P2 adds `find_files` and the approved write. P3 adds the batch. P4 adds `run_command` and the approved pytest. P5 adds chat memory. P6 holds the site's five tests. P7 adds the terminal. P8 (web search) is live only. P9 holds the ADR review. P10 holds the stretch goals.
- `docs/STAGES.md`: rewritten for the new phases, with 13 blocks per stage, real line ranges, and the phase-end blocks.
- `docs/adr/ADR-001` to `ADR-003`: status and evidence updated; ADR-001 records the batch; ADR-003 records the approval gate added without a graph.
- `docs/adr/ADR-004-langchain-and-message-memory.md`: new. LangChain chat model and a message list, not the OpenAI Responses API.
- `app/guards.py`: denylist adds `.ssh` and `.aws`. New `is_hidden()` used by the output filter.
- `app/tools/files.py`: new `find_files`. `write_file` asks for approval before the write.
- `app/tools/commands.py`: new `run_command` with the allow-list, forbidden characters, path checks, grep excludes, `find` blocks, and the output filter.
- `app/tools/runner.py`: `run_tests(ctx, extra)` asks before any pytest process starts. Environment helper is public as `clean_env`.
- `app/schemas.py`: `run_tests` action removed; `run_command` and `find_files` added; `parse_actions` accepts a list of up to 4 actions, and `finish` only alone.
- `app/agent.py`: `ChatSession` keeps the conversation (`new()` clears it), runs batches in one step, and emits live step lines. `run_agent` kept for one-shot use.
- `app/state.py`: `ToolContext.approve` defaults to `deny_all`. `RunOutcome` moved to `agent.py`.
- `app/terminal.py`, `app/cli.py`, `main.py`: chat and one-off modes; coloured diff and `Allow? [y/N]`; live steps.
- `app/prompts.py` and `app/report.py`: prompt lists the six actions and the allow-list; stale message no longer names `run_tests`.
- `tests/fixtures/`: the calc fixture is replaced by `sample_project/` (site names; fictional banner; `NOTES.md` injection case). The old `workspace/` fixture folder was deleted.
- Tests: acceptance tests follow the site's numbering (1, 2, 3, 5 offline; 4 skipped). Guard tests moved to Phase 1 only; file tests to Phase 2; command tests to Phase 4. `helpers.py` imports no `app` modules, so Phase 1 collects alone. New `test_terminal.py`. Step-limit test added to `test_loop.py`.

## Verify on first install (fix pass)

1. `python -m pytest -q --co` collects every file, and no test in Phase 1 imports a later module.
2. `python -m pytest -q tests/test_guards.py` passes (refused, allowed, denylist with `.ssh` and `.aws`).
3. `python -m pytest -q tests/test_files.py` passes (listing, `find_files`, read before write, a rejected write changes nothing).
4. `python -m pytest -q tests/test_commands.py tests/test_runner.py` passes (allow-list, chaining, grep excludes, a pytest "no" starts no process).
5. `python -m pytest -q tests/test_loop.py tests/test_schemas.py tests/test_terminal.py` passes.
6. `python -m pytest -q tests/test_acceptance.py -rs` passes tests 1, 2, 3 and 5, and shows test 4 as skipped with its reason.
7. `python main.py --help` shows the questions argument, `--workspace` and `--max-tokens`.

## Open items

- **Live runs:** none yet (P7). The first live run may show a bug in this code or in the reference; record it as a finding.
- **Consecutive human messages:** closed 27 Nov in code (a short assistant note); still check the provider's behaviour on the first live run (ADR-004).
- **Context budget:** the message list grows with every turn (DESIGN open question 3).
- **Output size versus the read cap:** the default `--max-tokens` of 1,024 may cut a large write (DESIGN open question 8).
- **CRLF:** closed 27 Nov in code (see below). Not yet tested on a real Windows checkout.
- **Windows timeout:** closed 27 Nov in code: the tree is killed. Read statically only; not run on Windows.
- **Denylist false positive:** `tokenizer.py` matches `token` (DESIGN open question 6).
- **Test length:** closed 27 Nov: `tests/test_loop.py` (141 lines) and `tests/test_chat.py` (55 lines).

## Closed in the 27 Nov open-items pass

- **Process tree on timeout:** `app/tools/runner.py` starts pytest and `run_command` through `run_captured` (`Popen`, own process group, `kill_tree` on timeout, then a bounded drain). Tests: `tests/test_runner_tree.py` (a real grandchild that holds the pipe; the run must return inside 40 seconds). Before the fix the run never returned.
- **Opt-in sandbox:** `MINI_CURSOR_TEST_SANDBOX` holds a wrapper command (for example `firejail --net=none`). It is split into words and put in front of the pytest argv, never run through a shell. Unset by default. A bad value is a reported error. Tests: `tests/test_runner_tree.py`. The wrapper itself is the learner's choice and is not tested here.
- **CRLF:** `app/tools/newlines.py` keeps the file's line endings. `read_file` and `write_file` work in LF, `_atomic_write` writes bytes, so no doubled CR on Windows. Tests: `tests/test_newlines.py` (fail on the old text-mode code: every line of a CRLF file showed in the diff).
- **Consecutive human turns:** `ChatSession.ask` adds an assistant note after a step limit or model error. Test: `tests/test_chat.py::test_no_two_human_turns_in_a_row_after_the_step_limit`.
- **Test file length:** `tests/test_loop.py` split; chat memory, `new`, the step limit and consecutive turns are in `tests/test_chat.py`.
- **Web search reference (phase 8):** `app/tools/web_search.py` with `extract_answer` (reads text and cited URLs) and `ask_with_web_search` (one hosted-tool call). LIVE ONLY, flagged; the tool type string must be checked on first install. Tests: `tests/test_web_search.py` (reading and the empty-question check only).
- `app/agent.py` 148 lines; `app/tools/runner.py` 114; `app/tools/files.py` 129; `app/tools/newlines.py` 28; `app/tools/web_search.py` 56.

## Web search wired (28 Nov 2026, offline only)

- `web_search` takes `{"query": "..."}`. It is in the action schema (`app/schemas.py` `WebSearchCall`), the dispatch (`app/tools/dispatch.py`) and the system prompt. Read-only: no approval.
- `app/tools/search.py`: `web_search` calls `ToolContext.search` when one is injected. Otherwise `build_tavily_search()` uses `langchain_tavily.TavilySearch` (3 results). The key is read when the tool runs. A missing or blank `TAVILY_API_KEY` raises `ValueError` (fail fast; it is not turned into an observation, so the question stops). Add `langchain-tavily` (in `requirements.txt`) and `TAVILY_API_KEY` (in `.env.example`) before a live run.
- A blank query is an observation: `error: web_search needs a query`. Results are cut to 4,000 characters.
- Tests: `tests/test_search_tool.py` (13 cases): routing to the fake, a blank query, the cap, a missing or blank key, other tools still work, unknown names and extra fields refused, the chat loop passes the result back, the result format, and the prompt lists the tool. Offline suite: 182 passed, 1 skipped (test 4).
- Not run: the Tavily call, and the result keys in `format_results` (check them against one real `TavilySearch` output on first install).

## Still open after the 27 Nov pass

- Not run: everything. No pytest, no live model, no Windows run.
- `run_command` for `grep -r` and `find` on large trees still has no file-count cap (only the output cap).
- The denylist is a name rule (`tokenizer.py` false positive).
- The web search tool is wired offline (28 Nov); the live Tavily run is not done.

## Review pass (26 Nov 2026, static reads only, nothing run)

Kept for history. Several items were superseded by the 27 Nov fix pass: `run_tests` is now reached through `run_command`, and the fixture is `sample_project/`.

- `app/guards.py`: denylist strips trailing dots and spaces before matching, and refuses any name with a colon. Closes `.env.` and `.env::$DATA` on Windows.
- `app/guards.py`: `api[ _-]?key` matches `api key`, as this README says.
- `app/tools/files.py`: `_atomic_write` no longer writes through the fixed `<name>.mini-cursor.tmp` path. A link planted there used to receive the write outside the workspace.
- Warning added at the top of this file and in DESIGN section 8. pytest is still not sandboxed.

Test run 27 Nov: 152 passed, 1 skipped (fixed: app/tools/runner.py dropped a second -q so pytest no longer runs at -qq and hides the summary line; tests/test_schemas.py now imports json).

## Closed in the 28 Nov build pass

Owner decisions, 28 Nov 2026: reference defaults, learner may change (DESIGN open question 6 and section 12 item 7).

- **Denylist keyword boundary** (`app/guards.py::DENY_NAME`): a keyword followed by another letter is allowed, so `tokenizer.py` is no longer refused. Plurals and separators are still refused (`tokens.txt`, `session_token.json`, `API_KEY.txt`). Test: `tests/test_denylist.py` (new, 11 cases). Without the lookahead, `tokenizer.py` is refused, and the tests would fail.
- **Line endings**: `tests/test_newline_detect.py` (new, six tests) covers a stray LF in a CRLF file, a stray CRLF in an LF file, no line breaks, and the no-doubled-CR case. The rule was already in `newlines.py`; these tests pin it.
- **Sandbox**: stays opt-in (`MINI_CURSOR_TEST_SANDBOX` unset by default). Recorded in DESIGN section 12 item 7.
- **Stage 11.1 and 11.2** in `docs/STAGES.md`.

## Still open after the 28 Nov build pass

- **Windows**: nothing ran on Windows. The CRLF and timeout behaviour is tested offline on macOS only.
- **`grep -r` and `find` file-count cap**: not built. Only the output cap exists. A cap needs a change to how the command is run, so it is not an offline-only fix.
- **Name rule**: a secret in a file with an unrelated name is not caught (DESIGN open question 6).
- **Live runs**: none yet (P7).
