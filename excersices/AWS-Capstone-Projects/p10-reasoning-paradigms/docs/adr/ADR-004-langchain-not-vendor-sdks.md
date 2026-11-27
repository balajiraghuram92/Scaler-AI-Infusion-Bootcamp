# ADR-004: Every model call goes through LangChain; the site's Anthropic SDK, Agent SDK and skills are not used

- Status: Accepted (27 Nov 2026)
- Scope: `code/app/core/llminfo.py`, `code/app/core/meter.py`, `code/app/lats/`, `code/requirements.txt`

## Context

The site's labs call the `anthropic` SDK directly (`messages.create`), pass sampling settings through `extra_body`, ask for JSON through `output_config`, and run ReAct and LATS through the Claude Agent SDK (`ClaudeSDKClient`, an in-process MCP server, `.claude/skills/*/SKILL.md`). AGENTS.md says every LLM call goes through LangChain or LangGraph, and the learner's stack is Azure AI Foundry.

## Decision

- Each model call is a LangChain `BaseChatModel.invoke`, built by `get_llm` (`ChatAnthropic` pointed at the Foundry endpoint). `Meter.ask` is the only place a call is counted.
- Sampling temperature is a `get_llm` argument. `None` leaves the setting out, which covers models that reject it (the site's 6.2 and 6.3 note). The self-consistency paradigm gets 0.8 from `harness._live_model`. Every other paradigm gets 0.0.
- Structured output is the JSON text protocol with `find_json_object` and Pydantic (ADR-001), not `output_config`.
- LATS skills become prompt constants in `app/lats/prompts.py`. The rubric text is the same, but it is sent as part of the prompt, not loaded by a skill loader.
- The Agent SDK's in-process MCP server is replaced by the plain ReAct loop in `app/paradigms/react.py`. The Thought, Action, Observation labels are the same.

## Alternatives

- The Anthropic SDK and Agent SDK, as the site shows. Matches the lab exactly, but breaks the LangChain-only rule and needs a second code path for the offline fakes.
- LangGraph for ReAct and LATS. Hides the loop control this project is meant to show (ADR-001 makes the same point).

## Consequences

- Good: one fake (`GenericFakeChatModel`) drives every offline test. The same functions run live.
- Good: a provider that rejects `temperature` is a one-line change (`get_llm(temperature=None)`).
- Bad: the site's `ClaudeSDKClient` message stream (ToolSearch first, parallel tool calls in one step) is not reproduced. That behaviour is SDK-specific and is noted as a concept in STAGES.
- Not built: live market tools (yfinance). They need network access, so the offline suite cannot cover them. The design row and stage are in PHASES.md (Phase 11). Reference code not written.
