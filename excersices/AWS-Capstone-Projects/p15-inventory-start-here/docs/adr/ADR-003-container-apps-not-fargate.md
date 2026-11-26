# ADR-003: Azure Container Apps (two apps) instead of ECS Fargate with an ALB

**Status:** accepted for this project. **Date:** 26 Nov 2026.

## Context

The course runs the app on ECS Fargate behind an Application Load Balancer. That needs a cluster, task definitions, target groups and listener rules. The Azure guide (`AZURE_REPLACEMENTS.md`) rates Container Apps as high priority for APIs, and says to avoid AKS unless Kubernetes is required.

## Decision

Use an Azure Container Apps environment on the Consumption plan, with two container apps: `web` (Gradio, public) and `api` (FastAPI, public, protected by the API key). Built-in ingress gives HTTPS. Both apps scale to zero and run at most one replica.

## Alternatives

| Option | Why not |
|---|---|
| AKS | Kubernetes is not needed for two small containers. The guide says medium priority |
| App Service | Works. Scale-to-zero and per-container images fit Container Apps better |
| Azure Functions | A long-lived Gradio app is a poor fit |
| One container with UI and API | Couples the UI and API release cycles. Harder to scale or restart one |

## Consequences

- No load balancer to manage. HTTPS comes with the ingress.
- Cold start on the first request after idle (budgeted at 30 s in DESIGN N1).
- The `api` must be publicly reachable, so the p18 smoke test on GitHub runners can call `/health`. The key protects `/chat`.
- The environment is Consumption-only, so the scripts do not configure workload profiles.
