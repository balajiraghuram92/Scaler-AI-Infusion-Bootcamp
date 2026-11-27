# Handoffs

> FICTIONAL TEST PAGE. Made up for offline tests. It is not the OpenAI Agents SDK documentation.

A handoff lets one agent pass the conversation to a more specialised agent.

## Creating a handoff

Pass other agents in the `handoffs` list of an `Agent`.

```python
from agents import Agent

triage = Agent(name="Triage", instructions="Route the request.", handoffs=[billing, refunds])
```

## Handoff tools

Each handoff appears to the model as a tool, for example `transfer_to_refunds`.
