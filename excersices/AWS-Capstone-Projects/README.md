# AWS AI Capstone: system design docs and code

Written 26 Nov 2026. Source: https://balajiraghuram92.github.io/AWS-Capstone/ (23 projects).

- Each project gets a **system design doc** (`docs/DESIGN.md`), a **phase plan** (`docs/PHASES.md`), **ADRs** for real trade-offs, and **working Python code** with offline tests (`code/`). The design shape is in [TEMPLATE.md](TEMPLATE.md).
- **Not run yet.** Nothing here has been built or tested. The learner tests all of it after the last batch.
- **Reference design:** Trip Buddy (`excersices/Lab-project/Practice/`) is the base. P1 is that project, so it is not rebuilt here.
- **Cloud target: Azure**, per the learner's decision in `TRIP_BUDDY_HANDOFF.md`. The AWS-specific projects (P15–P18) are rebuilt on Azure equivalents, and each DESIGN.md shows the mapping.
- **Batch order:** the learner's own priorities from `TRIP_BUDDY_DESIGN_SUMMARY.md` §10 ("Do fully", then "Do, but deploy on Azure", then the rest). P7 (the capstone) comes last because it joins P4, P5 and P6.

## Batches

| Batch | Projects | Status |
|---|---|---|
| 1 | P21 AI Tutor, P15 to P18 inventory agent on Azure | in progress |
| 2 | P11 Teams of agents, P13 Eval harness, P12 Agentic RAG in finance | pending |
| 3 | P2 Finance part 1, P8 Finance part 2, P9 Finance part 3 | pending |
| 4 | P4 Production RAG, P5 Agentic RAG, P6 Deep search | pending |
| 5 | P3 NPS analyst, P10 Reasoning paradigms, P14 Adaptive learning design | pending |
| 6 | P20 Nova + Brown blog writer, P22 ClaimSense, P23 Mini Cursor | pending |
| 7 | P7 Capstone (vendor risk assessor), P19 Live Auction House | pending |

## Project folders

| # | Project | Folder |
|---|---|---|
| P2 | AI agents in finance, Part 1 | `p02-finance-part1-agents/` |
| P3 | NPS analyst in a box | `p03-nps-analyst/` |
| P4 | Production RAG from scratch | `p04-production-rag/` |
| P5 | Agentic RAG | `p05-agentic-rag/` |
| P6 | Deep search agents | `p06-deep-search-agents/` |
| P7 | AI vendor risk assessor (capstone) | `p07-capstone-vendor-risk/` |
| P8 | Agent frameworks and fundamental analysis | `p08-fundamental-analysis/` |
| P9 | Deep search research agents | `p09-deep-search-research/` |
| P10 | Reasoning paradigms | `p10-reasoning-paradigms/` |
| P11 | Teams of agents | `p11-teams-of-agents/` |
| P12 | Agentic RAG in finance | `p12-agentic-rag-finance/` |
| P13 | Prove it, then run it (eval harness, release gate) | `p13-eval-harness-release-gate/` |
| P14 | Designing an adaptive learning app | `p14-adaptive-learning-design/` |
| P15 | Ship an AI agent to the cloud (start here) | `p15-inventory-start-here/` |
| P16 | Understand the system before you deploy it | `p16-inventory-understand-system/` |
| P17 | Deploy it yourself, one command at a time | `p17-inventory-deploy-by-hand/` |
| P18 | Automate it with CI/CD | `p18-inventory-github-actions/` |
| P19 | Live Auction House (concurrency and outbox) | `p19-live-auction-house/` |
| P20 | Nova + Brown: multi-agent blog writer (MCP) | `p20-nova-brown-blog-writer/` |
| P21 | AI Tutor with agentic RAG | `p21-ai-tutor-agentic-rag/` |
| P22 | ClaimSense: insurance claims agent | `p22-claimsense-claims-agent/` |
| P23 | Mini Cursor: coding agent in the terminal | `p23-mini-cursor/` |

P1 (Trip Buddy) is the reference in `excersices/Lab-project/Practice/`.

## How to read a project

1. `docs/DESIGN.md`: the problem, the requirements, and the trade-offs. Try the design yourself before you read the code.
2. `docs/PHASES.md`: the build order. The **(extra)** rows show what goes beyond Trip Buddy.
3. `code/README.md`: how to set it up later, and how to run the offline tests.
4. `code/`: the reference implementation. Compare it with your own build, not the other way round.
