# Mini Cursor (p23): code

A small coding agent for one project folder. It lists and reads files, applies edits as recorded diffs, runs pytest, and reports the test result that the tool saw. It refuses paths outside the folder and secret-like files.

**Status:** written, not run. Nothing in this folder has been executed yet.

> **Warning: `run_tests` runs the workspace's own Python code, and that code is not sandboxed.**
> The guards stop the agent from naming files and commands. They do not stop a test from reading any file your account can read (including `code/.env` and `~/.ssh`), opening network connections, or deleting files. Clearing the environment keeps API keys out of environment variables only. Point the agent only at folders whose code you have read and trust. Run the live demo only on a copy of the fixture. A container with no network and no secrets is open question 1 in `docs/DESIGN.md`. It is not built.

## Layout

```
code/
  app/
    cli.py             command line and exit codes
    agent.py           the loop: one model call per step
    prompts.py         system prompt
    schemas.py         action protocol (Pydantic)
    guards.py          path guards and denylist
    state.py           run log, tool context, outcome
    report.py          final report (verified test status)
    errors.py          GuardError, ToolError, ActionError
    config.py          limits and the pytest argv
    core/llminfo.py    get_llm(): model from environment variables
    tools/files.py     list_files, read_file, write_file (diff)
    tools/runner.py    run_tests (fixed argv, no shell)
    tools/dispatch.py  routes a validated action to a tool
    tools/common.py    cap() for long output
  tests/
    helpers.py         scripted fake model and action builder
    conftest.py        fresh copy of the fixture per test
    fixtures/workspace/  FICTIONAL project with one failing test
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

Use `python -m pytest`, not bare `pytest`, so the venv's Python runs the tests and `app/` is on the path. The suite covers the five acceptance tests, the guards, the action schema, the loop edge cases, the runner and the config check.

## Verify on first install

Nothing here has been run. Check these first, because they are the assumptions the offline suite rests on:

- `ChatAnthropic(base_url=..., api_key=...)` accepts those names as aliases. `test_llminfo.py` builds the object; if a new `langchain-anthropic` renames them, that test fails.
- `FakeListChatModel` repeats its replies when they run out. `test_4_stops_at_the_step_limit_and_says_so` in `test_acceptance.py` depends on that.
- The symlink tests skip, and do not fail, where symlinks cannot be created (Windows without developer mode).
- Python 3.12 is assumed, because the setup commands use `python3.12`.

## Live run (needs a real model)

1. `cp .env.example .env`, then fill in the four `MINI_CURSOR_LLM_*` values. Never commit `.env`.
2. Copy the fixture, so the agent does not edit the repo copy:
   `cp -R tests/fixtures/workspace "$HOME/mini-cursor-demo"`
3. Run:
   `python -m app.cli --workspace "$HOME/mini-cursor-demo" --task "Make the failing test pass. The bug is in calc.py."`

Exit codes: `0` = finished and tests PASSED. `1` = anything else. `2` = setup error, for example a missing variable.

## Limits (`app/config.py`)

| Limit | Value |
|---|---|
| Model replies per run | 12 |
| Applied writes per run | 5 |
| Timeout per `run_tests` | 60 s |
| `read_file` cap | 20,000 characters (longer files cannot be written back) |
| Tool output sent to the model | 4,000 characters |

## What the guards refuse

- Absolute paths, `..` that leaves the folder, and symlinks that point outside.
- Names matching `.env*`, `.git`, `*.pem`, `*.key`, `*.p12`, `*.pfx`, `id_rsa`, `id_ed25519`, and names containing `secret`, `credential`, `password`, `token` or `api key` (or `api_key`, `api-key`). Trailing dots and spaces are ignored before matching, and any name with a colon is refused.
- Writing an existing file that was not fully read in this run.
- Writes beyond 5, and replies beyond 12.
- Any argument to `run_tests`.

## Not tested

- **UI:** none. This project is CLI only.
- **Live model calls:** not run. Offline tests use a scripted fake model. `get_llm` is tested only for its config check.
- **Platforms:** macOS, WSL and native Windows runs are not done yet.
- **Read statically only:** pytest missing from the venv, huge test output, crash during a write.

## Security note

`run_tests` runs the workspace's own Python code with your OS rights. The environment is cleared, so API keys are not in environment variables, but files on disk are readable and network calls are possible. See the warning at the top. Point the agent only at folders you trust. The guards control which paths and commands the agent may use. They do not sandbox test code.

## Evidence

- **Ran & Passed:** none yet.
- **Live runs:** record each one below with the date, command, number of diffs, steps, and PASSED or not. Targets are in DESIGN section 10.

## Review pass (26 Nov 2026, static reads only, nothing run)

- `app/guards.py`: denylist strips trailing dots and spaces before matching, and refuses any name with a colon. Closes `.env.` and `.env::$DATA` on Windows. Test: `test_documented_secret_names_are_refused`.
- `app/guards.py`: `api[ _-]?key` now matches `api key`, as this README says. The regex had no space.
- `app/tools/files.py`: `_atomic_write` no longer writes through the fixed `<name>.mini-cursor.tmp` path. A link planted there used to receive the write outside the workspace. Test: `test_planted_temp_name_link_cannot_redirect_a_write`.
- `tests/test_runner.py`: checks the fixed argv, `shell=False`, the working folder, and the environment allowlist (known issue 2).
- `tests/test_guards.py`: adds a folder-link escape, a link to `.env` under a harmless name (known issue 3, resolve and symlink cases).
- Warning added at the top of this file and in DESIGN section 8 (known issue 1). `run_tests` is still not sandboxed.
- Open: a write near the 20,000-character read cap needs more output tokens than the default `--max-tokens` of 1,024 (DESIGN section 12, question 8).
- Open: CRLF files lose their line endings after one write on macOS and Linux (DESIGN question 9).
- Open: on Windows, a grandchild process that holds the pipe can block the timeout path (DESIGN question 10).
- Not re-read: `docs/adr/` (the ADR file names were not known, and the folder cannot be listed without running a command).
- Evidence ledger: Ran & Passed: none. Read statically: all of `code/app/`, all of `code/tests/`, `code/pytest.ini`, `requirements.txt`, `.env.example`, the fixture `calc.py`, `tests/test_calc.py` and `README.md`, `docs/DESIGN.md`, `docs/PHASES.md`. Untested: everything.
