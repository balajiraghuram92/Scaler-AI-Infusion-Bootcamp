# ADR-002: Read the site's AWS and OpenAI stack as a map to our Azure and Claude stack

**Status:** accepted for this project. **Date:** 27 Nov 2026.

## Context

The site's Understand page teaches the inventory agent on AWS: ECS on Fargate, an Application Load Balancer, EFS, SSM Parameter Store, ECR and CloudFormation. Its agent calls OpenAI `gpt-4o-mini`, and its database is one SQLite file. The learner's target is Azure (`AGENTS.md`: Azure instead of AWS, LangChain instead of a vendor SDK). p15 builds the same app on Azure with PostgreSQL and Claude Haiku on Azure AI Foundry, through `get_llm` in `code/app/core/llminfo.py`.

## Decision

Keep p15's stack. Read every AWS service on the site as a map to its Azure equivalent (TOUR Part 3). Do not build the AWS stack here. Replace the site's OpenAI calls with the Claude model that `get_llm` returns, because LangChain keeps the provider behind one interface, so the swap is a few lines in one file.

## Alternatives

| Option | Why not |
|---|---|
| Build the site's AWS stack as written | Conflicts with the Azure target in `AGENTS.md`. The deploy steps are p17 and p18 work anyway |
| Keep the site's OpenAI model | p15 already runs Claude through LangChain. Two providers would double the setup and the test doubles |
| Keep the site's single SQLite file | p15 ADR-001 moved to PostgreSQL because SQLite allows one writer at a time |

## Consequences

- The site's guard-rail numbers do not apply. The site stops the agent after 6 rounds. p15's LangGraph loop stops at its recursion limit (TOUR Part 2, step 11). The learner should read p15's `code/app/agent/graph.py` for the real number and not expect 6.
- The site's cost figures are AWS and OpenAI list prices. They are not reused. p15 DESIGN section 11 has the cost budget for the Azure stack.
- The reorder maths does not depend on the provider. The site's formulas, numbers and tests carry over unchanged (`code/reorder/maths.py`, `code/tests/test_site_decision.py`).
- p15 ADR-003 (Container Apps, not Fargate) and p15 ADR-004 (shared API key) are the Azure versions of the site's compute and key decisions.
