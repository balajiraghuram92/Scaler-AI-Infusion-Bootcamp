# ADR-009: Signed bearer tokens for identity and roles

Status: accepted for the reference build (28 Nov 2026). Decided 27 Nov: reference default; learner may change.

## Context

Until this pass, `X-User-Id` and `X-User-Roles` were plain headers. Any caller could send any id and any role, so the reviewer check was not authentication (DESIGN.md section 12, items 9 and 15). A claimant could send a second id with the reviewer role and resume someone else's claim.

## Decision

`app/auth.py` verifies an HMAC-SHA256 bearer token signed with `CLAIMSENSE_TOKEN_SECRET`. The payload carries `sub` (user id), `role` (`claimant` or `reviewer`) and `exp` (Unix seconds). The user id and the role come only from the verified token. The identity headers are not read.

- The secret is required. `create_app` raises `ValueError` when it is unset or shorter than 32 characters.
- The signature is compared with `hmac.compare_digest`. Expiry is checked after the signature.
- `issue_token` mints tokens for tests and for a local dev script. Production tokens come from the identity provider (Entra ID, app role `reviewer`).

## Consequences

- A forged role header is ignored. A tampered payload, an expired token, a wrong secret and a missing token all return 401 (`tests/test_auth_tokens.py`).
- The owner-approval check now holds for any identity, because the id a reviewer resumes under cannot be chosen by the caller.
- No login endpoint exists. Anyone who holds the secret can mint a reviewer token, so the secret is the trust root and belongs in Key Vault.
- The stdlib signer is a teaching choice. The alternative is PyJWT with `aud` and `iss` checks; it is not used here to keep the dependency list short.

## Alternatives rejected

- Keep the headers and document the limit (the state before this pass). Rejected: the limit made the reviewer gate unsafe for any real decision.
- A session cookie. Rejected: the API is called by other systems, and bearer tokens fit that.
