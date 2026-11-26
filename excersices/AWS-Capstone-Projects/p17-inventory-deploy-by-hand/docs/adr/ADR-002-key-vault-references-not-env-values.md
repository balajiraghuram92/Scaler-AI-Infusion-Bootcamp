# ADR-002: Secrets through Key Vault references, not values in scripts or env

**Status:** accepted for this project. **Date:** 26 Nov 2026.

## Context

The apps need three secrets: the database URL (which contains the password), the LLM key, and the UI-to-API key. Options for giving them to a container app:

1. Write the value into the `az containerapp create` command (env var). The value lands in shell history, in the script, and in the revision configuration that anyone with reader access can view.
2. Store the value in the Container Apps secret store by value, from the script. The value is in the script run and in the app's secret list.
3. Store the value in Key Vault. The app's revision holds only a reference, and the identity reads the value at start.

## Decision

Option 3. Script 03 writes the values to Key Vault once. Review pass: script 06 only refers to them, so the old wording was wrong. Script 06 refers to them with `keyvaultref:<vault URI>secrets/<name>,identityref:<identity ID>`, and the app reads them with `secretref:` environment variables. Only non-secret settings (the endpoint and the model name) are plain environment variables.

## Alternatives

| Option | Why not |
|---|---|
| Plain env values | Visible in history and in the app's configuration |
| Secrets by value in the app | Still stored in the app config. Rotation means editing the app |
| A Key Vault per app, with more roles | More to manage for one team. One vault is enough here |

## Consequences

- Rotating a secret means writing a new version to Key Vault and restarting the revision. The app does not need a new deployment.
- Two roles are needed: `AcrPull` for images and `Key Vault Secrets User` for secrets. Propagation takes a minute, and scripts wait for it.
- Known limit: `az keyvault secret set --value` passes the value on the command line, which can be seen briefly by other users on a shared machine. On a personal laptop this is acceptable. A stricter route is `--file` with a temporary file, or a stdin pipe. Recorded as a follow-up.
- The API key and the database password are generated with `openssl rand`. They are never printed.
