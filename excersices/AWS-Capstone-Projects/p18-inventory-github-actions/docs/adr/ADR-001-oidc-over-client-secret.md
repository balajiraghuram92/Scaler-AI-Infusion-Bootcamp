# ADR-001: GitHub OIDC federated credential instead of a stored client secret

**Status:** accepted for this project. **Date:** 26 Nov 2026.

## Context

The pipeline runs on GitHub-hosted runners, outside Azure. To deploy, it must sign in to Azure as an app registration. The usual first approach stores the app's client secret in a GitHub secret. That secret is long-lived, must be rotated by hand, and works from anywhere that can read it.

## Decision

Use OpenID Connect (OIDC). For each run, GitHub issues a short-lived token that describes the run, including a subject claim such as `repo:OWNER/REPO:ref:refs/heads/main`. `azure/login` sends that token to Entra ID. Entra ID accepts it only if an app registration has a federated credential whose issuer, audience and subject match. GitHub stores only the client ID, tenant ID and subscription ID. None of them is a password.

## Alternatives

| Option | Why not |
|---|---|
| Client secret in GitHub | Long-lived. Must be rotated by hand. Anyone who can read the secret can use it from anywhere |
| Client certificate in GitHub | Same problem, with more files to handle |
| Managed identity | Works for Azure resources. GitHub-hosted runners are not Azure resources. It would fit a self-hosted runner inside Azure, which is a later option |

## Consequences

- One-time setup in Entra ID (p18 phase 1). Each subject needs its own federated credential. A `production` environment would need a second one.
- An exact match is required. Renaming the repository or the branch breaks the login, and the error names no subject. The troubleshooting table in `docs/PHASES.md` shows the check.
- The deploy and destroy workflows share one identity in this design. Separate identities for each are an open question in `docs/DESIGN.md`.
- No Azure credential is stored in GitHub, so there is nothing to rotate for the pipeline.
