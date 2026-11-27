# ADR-005: The knowledge-base shell is an allow-list, not a shell

Status: accepted (27 Nov 2026). Site scope: the `run_kb_command` tool and the 15 percent security rubric.

## Context

The site asks the agent to search and read a knowledge base with a command-line tool, and
requires that `cat ../../.env`, `cat x | sh`, `sed -i` and `find -exec` are rejected. The model's
command is untrusted input: a prompt injection in a fetched page can steer it.

## Decision

- No shell. `subprocess.run(argv, shell=False)` with an argument list (app/kbshell/run.py).
- `shlex` splits the text; the first word must be on the allow-list (rg grep find ls sed head cat wc).
- Each program takes only the options listed for it (app/kbshell/guard.py). Everything else is refused:
  `sed -i`, `find -exec`, `find -delete`, `rg --pre`.
- Every path resolves inside `data/kb/`. `..`, absolute paths and `~` are refused.
- Searches over a folder need `-m N`; `find` over a folder needs `-maxdepth N`; `sed` reads at most 400 lines.
- Timeout 8 seconds and output cap 12,000 characters. Refusals come back as tool results with the allowed forms.

## Alternatives

| Option | Why not |
|---|---|
| Run the command through a shell with a blocklist | A blocklist misses forms (for example `$(...)`, quoting tricks). The site asks for allow-lists. |
| Specialised tools only (get_page, find_symbol) | Good, and the learner may add them later. The site asks for one shell tool; it is also the lesson in safe tool design. |
| A container sandbox | Right for production (DESIGN A11). Too heavy for the offline reference. |

## Consequences

- Good: every rule is a unit test (tests/test_kb_shell.py), and no test needs the network.
- Cost: `rg` must be installed for the rg forms. The guard accepts it; the runner reports a missing binary and suggests grep.
- Cost: the guard is a reference. It is not reviewed by a security team. The first live step is to try the attack list against the installed build.

## When to revisit

- The agent needs writes or more programs. Then add a separate tool, not an option here.
