# ADR-004: Shared API key in an X-API-Key header, checked with hmac.compare_digest

**Status:** accepted for this project. **Date:** 26 Nov 2026. **Amended:** 27 Nov 2026 (status code note).

## Context

The course's app has no login. Here the API and the chat UI are two public container apps. Each `POST /chat` runs a paid model call, so an open URL costs money for anyone who finds it. One team of three to five staff uses the app, and there are no user accounts in v1 (DESIGN section 1).

## Decision

`POST /chat` requires the header `X-API-Key`. `require_api_key` in `app/api.py` compares it with the configured `INVENTORY_API_KEY` using `hmac.compare_digest` on the encoded bytes. A missing or wrong key returns 401. `GET /health` needs no key, so the p18 smoke test can call it.

The key is stored in Key Vault as `inventory-api-key`. The `api` and `web` container apps both reference that secret (p17 `06-deploy-apps.sh`). The model never sees the key.

## Alternatives

| Option | Why not |
|---|---|
| No check (the course's shape) | Anyone with the URL can run the model at your cost |
| Login with Entra ID | The right step for more than one team. It needs user accounts, token checks and more setup. DESIGN section 12, item 1 |
| One key per staff member | More keys to issue and rotate for a team of five, and there is no user table to hold them |
| A plain `==` comparison | It can leak timing information about the key. `hmac.compare_digest` takes the same time for any wrong value of the same length |

## Consequences

- One shared secret. Anyone who holds it can call `/chat`, so the key identifies the caller only as "someone with the key". It does not isolate users.
- Rotation means writing a new Key Vault version and restarting the `api` and `web` revisions, because the apps read the secret when a revision starts.
- A missing `INVENTORY_API_KEY` stops the app at startup (`ValueError` from `require_env`), so an open API cannot start by accident.
- The `api` must be public for the p18 smoke test, so the key is the only check on `/chat` (ADR-003).
- **Status code (27 Nov 2026):** the course returns 403 for a missing or wrong key. This project returns **401**, because the credential is missing or invalid, which is the 401 meaning. The site's reference is not followed on this point, and the difference is recorded here.
