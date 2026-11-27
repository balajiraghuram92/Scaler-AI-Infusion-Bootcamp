# ADR-003: The pipeline updates the container images. It does not create or rebuild the platform

**Status:** accepted for this project. **Date:** 27 Nov 2026.

## Context

The course deploys a CloudFormation stack on every run. That needs special handling for a failed first creation (delete it, then create again), a `--disable-rollback` flag on creation, and rollback on update. Our platform (resource group, registry, PostgreSQL, Key Vault, Container Apps environment and the two apps) is created once by p17's scripts. Trip Buddy's Azure path also uses scripts for the platform.

## Decision

The pipeline changes only the image of each app, with `az containerapp update --image`, tagged with the commit SHA. It never creates a platform resource. p17's scripts create the apps, and the pipeline fails with a clear message if they are missing (the pre-flight check and the update step).

## Alternatives

| Option | Why not |
|---|---|
| Bicep or ARM template deployed on every run | Adds a second source of truth for the platform while p17 scripts already own it. Open question 5 in DESIGN |
| Terraform | A new tool for one project. Not in the learner's stack |
| Create-if-missing in the pipeline | Hides a missing p17 step. The learner should see that the platform is not ready |

## Consequences

- No first-creation cleanup logic. A failed first deploy of the platform is a p17 problem.
- Config changes (scale rules, environment variables, ingress) need a p17 script, not a push. The course's day-2 table rows for model switching and "pause overnight" are therefore out of scope (DESIGN "Scope from the site page").
- A failed update leaves the previous revision serving. Confirm the revision mode in p17 before relying on it (verify with `az containerapp revision list`).
