# ADR-001: Numbered Azure CLI scripts before Bicep or azd

**Status:** accepted for this project. **Date:** 26 Nov 2026.

## Context

The course has you create cloud resources one CLI command at a time. The point is to see the moving parts: the order of creation, the identity, the roles, the secrets and the logs. Trip Buddy's plan is to use Bicep or `azd` for infrastructure as code, and that is the target for later.

## Decision

Build the platform with eight numbered Bash scripts (01 to 07, and 99). Review pass: "nine" corrected. Each script has one job and sources `01-env.sh` for names. Each phase has a "done when" check the learner runs by hand.

## Alternatives

| Option | Why not now |
|---|---|
| Bicep templates | Declarative. It hides the order of operations and the role assignments that make the apps work. Right for the next project |
| `azd up` | Fast, but it creates everything in one command. You learn less of what happened |
| Azure portal clicks | Not repeatable, and the steps are hard to review or put in git |
| Terraform | Another tool to learn on top of Azure. Not in the learner's plan |

## Consequences

- Script order matters, and the header of each script says what it needs. Re-running is safe for 02, 04 and 06. Script 03 is not idempotent.
- There is no drift detection. A resource changed in the portal stays changed.
- The scripts are the reference. Once understood, the same resources become Bicep (open question 1 in DESIGN).
