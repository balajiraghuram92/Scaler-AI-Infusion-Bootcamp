# ADR-004: The API is private (internal ingress), and the restart test checks the revision and reads PostgreSQL directly

**Status:** accepted for this project. **Date:** 27 Nov 2026.

## Context

The course keeps the backend private: its address exists only inside the network, and it accepts traffic only from the frontend. The first version of this project gave the api external ingress, so anyone on the internet could reach `/chat`. The API key is the only protection. The restart test also called `/health` from the laptop, and it used `az postgres flexible-server execute --admin-password`, which put the password on the command line.

## Decision

1. **API on internal ingress.** Script 06 creates the api with `--ingress internal --target-port 8000`. The web app calls `https://<api FQDN>`, which resolves only inside the environment. The web app keeps external ingress, since it is the chat page.
2. **Restart test without a public call.** Script 07 sets `--min-replicas 1` on the api for the test, waits until the active revision reports `healthState` `Healthy`, writes a marker row with `psql`, restarts the revision, waits again, and reads the row back with `psql`. A trap sets `--min-replicas` back to 0 when the script ends.
3. **Password through the environment.** `psql` reads the password from `PGPASSWORD`, which the script sets for the one command. It never appears in an argument list.

## Alternatives

| Option | Why not |
|---|---|
| Keep the api external, protected by the API key | Any internet client can try the key. The course does not do this |
| Private endpoint and VNet now | More resources and a longer deploy. Recorded as phase 12 (design only) |
| Keep `/health` and call it from your laptop | Not reachable once the api is internal |
| Test from inside the web container with `az containerapp exec` | Interactive and slower. Kept as the manual check in phase 9 |

## Consequences

- You cannot `curl` the api from your laptop. Phase 9 shows the check from inside the web container.
- The restart test needs `psql` on your laptop (`brew install libpq` on macOS).
- The revision `healthState` check is a proxy. A fresh replica may still report the old state for a short time, so script 07 waits 20 seconds after the restart. The row read-back is the proof. The health state is the wait.
- Scale changes may create a new revision. Script 07 accepts that and restores `min-replicas` 0 in its exit trap.
- An api created before this change keeps its external ingress. Delete it and re-run script 06.
