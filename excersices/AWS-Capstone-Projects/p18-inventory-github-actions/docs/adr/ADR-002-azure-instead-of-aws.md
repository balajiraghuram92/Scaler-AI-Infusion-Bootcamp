# ADR-002: Azure (Entra, ACR, Container Apps) instead of the course's AWS services

**Status:** accepted for this project. **Date:** 27 Nov 2026.

## Context

The course page builds this pipeline on AWS: GitHub OIDC to an IAM role, images in ECR, secrets copied to SSM Parameter Store, and a CloudFormation stack. The learner's own stack for Trip Buddy and the rest of this bootcamp is Azure (`AGENTS.md`, "Azure replacements"). The app and the platform are already on Azure through p15 and p17.

## Decision

Build the pipeline on Azure with the same pattern the course teaches. Each AWS part has an Azure equivalent:

| Course (AWS) | Here (Azure) | Notes |
|---|---|---|
| GitHub OIDC to an IAM role | GitHub OIDC to an Entra federated credential | ADR-001 |
| ECR push | ACR push | `az acr login`, AcrPush role |
| SSM Parameter Store copy on every run | Not done by the pipeline. p17 keeps app secrets in Key Vault | The pipeline never copies secret values (DESIGN D6) |
| CloudFormation stack deploy | `az containerapp update --image` | ADR-003 |
| CloudWatch logs | Container Apps logs, read by the diagnostics step | `az containerapp logs show` |
| Stack delete | `az group delete`, then the Entra identity | DESIGN section 4, D9 |

## Alternatives

| Option | Why not |
|---|---|
| Keep AWS for this project only | Two clouds for one learner's stack. The app and the platform are already Azure |
| Use the course's AWS steps with a translator | Hides the concepts behind a second cloud |

## Consequences

- The offline tests and the phases follow Azure names. The course page's CloudFormation, SSM and IAM steps are marked out of scope in DESIGN "Scope from the site page", each with a reason.
- Entra permissions differ from IAM. Deleting the app registration needs a Graph permission on the deploy identity (see `code/README.md`).
- The course's cost figures do not apply. DESIGN section 11 has Azure estimates, to verify on the day.
