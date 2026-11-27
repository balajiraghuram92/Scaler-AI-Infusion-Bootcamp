# ADR-002: Secrets through Key Vault references, not values in scripts or env

**Status:** accepted for this project. **Date:** 26 Nov 2026. **Updated:** 27 Nov 2026 (fix pass).

## Context

The apps need three secrets: the database URL (which contains the password), the LLM key, and the UI-to-API key. Options for giving them to a container app:

1. Write the value into the `az containerapp create` command (env var). The value lands in shell history, in the script, and in the revision configuration that anyone with reader access can view.
2. Store the value in the Container Apps secret store by value, from the script. The value is in the script run and in the app's secret list.
3. Store the value in Key Vault. The app's revision holds only a reference, and the identity reads the value at start.

## Decision

Option 3. Script 03 writes the values to Key Vault once. Script 06 refers to them with `keyvaultref:<vault URI>secrets/<name>,identityref:<identity ID>`, and the app reads them with `secretref:` environment variables. Only non-secret settings (the endpoint and the model name) are plain environment variables.

## Alternatives

| Option | Why not |
|---|---|
| Plain env values | Visible in history and in the app's configuration |
| Secrets by value in the app | Still stored in the app config. Rotation means editing the app |
| A Key Vault per app, with more roles | More to manage for one team. One vault is enough here |

## Consequences

- Rotating a secret means writing a new version to Key Vault and restarting every revision that reads it. The app does not need a new deployment. Rotate `inventory-api-key` on both apps, then restart both, or the web app gets 401 from the api.
- Two roles are needed: `AcrPull` for images and `Key Vault Secrets User` for secrets. Propagation takes a minute, and scripts wait for it.
- **Fixed (27 Nov):** `kv_set` in script 03 writes the value to a 600-mode temporary file and calls `az keyvault secret set --file`, so the value is not on the command line. `database-url` goes through the same function, so the password is not on the command line either. The old `2>/dev/null` that hid Key Vault errors is removed.
- **Still open (residual):** `az postgres flexible-server create --admin-password` (script 03) takes the PostgreSQL admin password as a command-line flag. The Azure CLI has no file or stdin option for it, so the password is visible in the process list for the seconds the call runs. On a personal laptop this is acceptable. The follow-up is to create the server with Microsoft Entra-only authentication, or to call the ARM API with a body file. The offline test `tests/test_scripts.py` allows this one use and no other.
- **Known limit:** `kv_set` removes its temporary file after the last attempt. If you stop the script with Ctrl-C during the retry wait, the file can stay behind. It is in your temporary folder, mode 600, and holds one secret. Delete it by hand if you see it.
- The API key and the database password are generated with `openssl rand`. They are never printed.
