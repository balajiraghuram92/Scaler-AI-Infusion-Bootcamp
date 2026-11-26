# Review pass: static checks after the build

Written 26 Nov 2026. Each project was written by a separate agent, and nothing was run. This pass re-reads one project as a whole and fixes what would break, by reading only. It still does not run, install, build or test anything.

## What to check, in order

1. **Imports.** Every `from x import y` must point at a real module and name. Check these paths with care: `langgraph` (for example `langgraph.graph`, `langgraph.graph.state`, `langgraph.types`, `langgraph.constants`), `langchain_core`, `langchain_ollama`, `langchain_tavily`, `langchain_openai`, `langchain_anthropic`, `mcp.server.fastmcp`. If you are not sure of a path, use the most common one and add a line to `code/README.md` under "Verify on first install".
2. **Names across files.** Functions, classes, state keys and file names used in one module must match their definitions in another. A LangGraph state key must not have the same name as a node, because LangGraph rejects it.
3. **Tests against code.** Each test must call a real function with the signature it has. Offline fakes: `FakeListChatModel` cannot bind tools and cannot run `with_structured_output`. Use `GenericFakeChatModel`, or the JSON-text path described in TEMPLATE.md.
4. **Secrets.** No real keys, endpoints or personal data. `.env.example` lists names only. Never read `.env` or `.env.txt`.
5. **Money.** Decimal everywhere. No float for money.
6. **Identity.** `user_id` comes only from the request or config. Every per-user query filters on it.
7. **Interrupts.** No side-effecting write before `interrupt()` in the same node.
8. **Module size.** Split any module that is well over about 150 lines, if the split is simple and safe.
9. **Docs match code.** Test names, file names, phase names and numbers quoted in DESIGN.md or PHASES.md must match the code and the fixtures. Recompute any hand-checked number you can. If a number is wrong, fix the doc.
10. **Known issues.** Your project block lists issues already reported by the build agent. Fix each one, or write it down as an open issue in DESIGN.md section 12 with the reason.

## What not to do

- Do not run anything. No `pip`, `pytest`, `python`, `docker`, `az`, `terraform`, `npm` or `git`.
- Do not change the project's scope. Do not redesign it.
- Do not edit any other project's folder. Do not edit the index or TEMPLATE files.
- Do not create `.env` or a `.github` folder at the repo root.

## What to record

- Add a short "Review pass" section at the end of `code/README.md`: one line per change, plus the open issues.
- If you change a DESIGN number, add a one-line note under that number saying what changed.

## Final report (under 200 words)

- Files changed (paths).
- Defects fixed: count, then one line each.
- Defects left open, with the reason.
- **Evidence Ledger:**
  - *Ran & Passed:* none.
  - *Read statically:* the files you re-read.
  - *Untested:* everything.
