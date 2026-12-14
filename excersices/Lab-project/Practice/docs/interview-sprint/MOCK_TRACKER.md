# EPAM mock tracker (live state; update after every answer)

The plan is in [MOCK_PLAN.md](MOCK_PLAN.md). **Continue from the first row that isn't ✅.** Keep each note to one line. Never paste the learner's full answers here, only the score and the gap.

**Status key:** ⬜ not asked · 🔁 asked, needs a retry · ✅ Advanced or better · ⏭ skipped by learner

## Where we are
- **Last updated:** 11 Dec 2026 (Claude, Mac).
- **Mock has not started formally.** Prep done today: resume aligned with the finals; Scaler bank + EPAM reports researched and folded into INTERVIEW_SIMULATION.md / MOCK_PLAN.md.
- **Next action:** ask **R1-01** (intro, 90 s).

## Round 1
| ID | Status | Score (1–5) / EPAM | Weak spot to fix |
|---|---|---|---|
| R1-01 intro | ⬜ | | |
| R1-02 production vs POC | 🔁 | 2 / Intermediate (warm-up 11 Dec) | Said "mostly production-ready", no proof. Fix: "Yes, production. Two systems." + one number each + a one-line definition of production + role |
| R1-03 architecture | ⬜ | | |
| R1-04 chunking / book | ⬜ | | |
| R1-05 hybrid + RRF + rerank | ⬜ | | |
| R1-06 Graph RAG vs multi-hop vs cross-doc | ⬜ | | |
| R1-07 tables / structured data | ⬜ | | |
| R1-08 adaptive retrieval | ⬜ | | |
| R1-09 retrieval vs generation eval | ⬜ | | |
| R1-10 RAG debugging | ⬜ | | |
| R1-11 agent flow + HITL | ⬜ | | |
| R1-12 multi-agent coordination / loops | ⬜ | | |
| R1-13 similarity + HNSW + filters | ⬜ | | |
| R1-14 async coding | ⬜ | | |

## Round 2
| ID | Status | Score / EPAM | Weak spot |
|---|---|---|---|
| R2-01 FastAPI build | ⬜ | | |
| R2-02 LangChain vs LangGraph | ⬜ | | |
| R2-03 ReAct + reducers | ⬜ | | |
| R2-04 observability (LangSmith bridge) | ⬜ | | |
| R2-05 MLflow bridge | ⬜ | | |
| R2-06 serverless vs AKS | ⬜ | | |
| R2-07 design: enterprise RAG | ⬜ | | |
| R2-08 design: translation quality gate | ⬜ | | |
| R2-09 judge bias + calibration | ⬜ | | |
| R2-10 prompt injection | ⬜ | | |
| R2-11 Translator vs LLM | ⬜ | | |
| R2-12 placeholders / tags / terminology | ⬜ | | |
| R2-13 MT quality metrics + hard languages | ⬜ | | |
| R2-14 CI/CD for AI services | ⬜ | | Confirm CI tool + IaC with learner |
| R2-15 MLOps vs LLMOps | ⬜ | | |
| R2-16 Responsible AI / governance | ⬜ | | |
| R2-17 RAG access control (RBAC) | ⬜ | | |
| R2-18 Docker + K8s basics | ⬜ | | |
| R2-19 AWS bridge | ⬜ | | |
| R2-20 scalability + cost | ⬜ | | |
| R2-21 enterprise AI platforms | ⬜ | | |

## Round 3 + HR
| ID | Status | Score / EPAM | Weak spot |
|---|---|---|---|
| R3-01 contribution | ⬜ | | |
| R3-02 production on cloud | ⬜ | | |
| R3-03 eval + observability | ⬜ | | |
| R3-04 business impact | ⬜ | | |
| R3-05 disagreement story | ⬜ | | |
| R3-06 trade-off story | ⬜ | | |
| R3-07 AI tools day to day | ⬜ | | |
| R3-08 do differently | ⬜ | | |
| R3-09 why leaving | ⬜ | | |
| R3-10 strengths / weakness | ⬜ | | |
| HR (notice, CTC, relocation) | ⬜ | | Learner to decide the CTC number |

## Drills
| Group | Done | Notes |
|---|---|---|
| Coding D-C1…D-C15 | — | |
| LangGraph D-L1, D-L2 | — | |
| Async / FastAPI D-A1, D-F1 | — | |
| Python OOP D-P1…D-P5 | — | |
| LLM fundamentals D-M1…D-M7 | — | |
| Classical ML D-ML1…D-ML7 | — | |

## Running weak spots (top first; carry into Saturday-morning review)
1. Opening answers hedge ("mostly") and skip proof. Lead with the claim, then a number.

## Learner decisions captured during prep (don't re-ask)
- ML path: 2018: computer-vision POCs (OpenCV, OCR, image detection). Then NLP on the localizer: it began as a POC, then machine translation went to production with Azure Translator (2023), then GenAI (pilot mid-2023 → full implementation late 2023 → production since late 2024). OCR stays a one-line mention; lead with Translator + LLM work.
- Stay inside our circle: no new topics; bridge honestly for MLflow / AKS / LangSmith.
- GenAI timeline (settled 11 Dec): pilot mid-2023 → full implementation late 2023 → production since late 2024 (~2 yrs in production). Same sentence every round.
- Resume: no personal projects (super app not ready), no client name, Coforge "Jun 2019 – Present".
