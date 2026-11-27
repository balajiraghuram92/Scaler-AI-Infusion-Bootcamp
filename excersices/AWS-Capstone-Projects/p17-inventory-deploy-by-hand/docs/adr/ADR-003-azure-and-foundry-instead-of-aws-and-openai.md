# ADR-003: Azure and Azure AI Foundry instead of the course's AWS and OpenAI

**Status:** accepted for this project. **Date:** 27 Nov 2026.

## Context

The course page for this project deploys the inventory agent on AWS: AWS CLI, ECR, Parameter Store, CloudFormation, ECS Fargate, EFS with SQLite, an Application Load Balancer, and the OpenAI API. The learner's stack is Azure AI Foundry for models and PostgreSQL for data (`AGENTS.md`, "LLM providers" and "Azure AI Foundry for Trip Buddy"). The p15 app this project deploys already calls Claude Haiku on Azure AI Foundry through `app/core/llminfo.py`.

## Decision

Deploy the same app on Azure, with the same steps in the same order:

| Course (AWS, OpenAI) | This project (Azure, Foundry) |
|---|---|
| AWS CLI | Azure CLI (`az`) |
| ECR | Azure Container Registry (Basic, admin off) |
| Parameter Store | Key Vault with RBAC |
| EFS with SQLite | PostgreSQL Flexible Server (B1ms) |
| ECS Fargate and Cloud Map | Container Apps environment, internal ingress for the api |
| ALB | Container Apps ingress on the web app |
| IAM task role | User-assigned managed identity (`AcrPull`, `Key Vault Secrets User`) |
| CloudWatch Logs | Log Analytics |
| OpenAI API key | Claude Haiku deployment on Azure AI Foundry (`AZURE_API_KEY`, `AZURE_HAIKU_ENDPOINT`) |
| CloudFormation stack and outputs | Eight scripts, and `az ... show --query` for names and addresses |

The full mapping per step is in `docs/DESIGN.md` section 3.

## Alternatives

| Option | Why not |
|---|---|
| Follow the course on AWS | Not the learner's cloud (AGENTS.md). Two clouds to learn for one deploy |
| Keep OpenAI and deploy on Azure | The app already uses Foundry. Two model providers to manage |
| Use Bicep or `azd` | See ADR-001 |

## Consequences

- Some course steps have no direct equivalent and are changed: there are no stack outputs, the front door is `https` by default (the course says `http`), and scale to zero wakes the app on request (the course's ECS service does not). Pause means stopping PostgreSQL, because the apps already scale to zero (phase 10).
- Cost figures in the course do not apply. DESIGN section 11 gives the Azure estimate, to be checked on the day.
- The five-minute check uses p15's fictional seed (`SKU001`, `SKU002`), which hold the same numbers as the course page, because the app and its data are p15's (phase 9).
