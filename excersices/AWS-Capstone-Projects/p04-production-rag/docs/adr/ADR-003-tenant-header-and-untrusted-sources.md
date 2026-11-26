# ADR-003: Tenant from the request header only, and retrieved text treated as untrusted

Status: accepted (26 Nov 2026)

## Context

Two risks shape the design. First, a request must never read another tenant's pages, and the LLM must never choose the tenant. Second, store pages are written by people who are not the app's developers, so a page may contain text that tries to give the model instructions. Real auth (Entra ID) is out of scope for v1.

## Decision

**Tenant**

- `POST /ask` reads the tenant from the `X-Tenant-Id` header and validates it with a regex (`tenant.py`). A missing or invalid header returns 400.
- Every `ChunkStore` method takes `tenant_id` with no default. `check_tenant_id` runs first in every store method and in `ask`.
- The request body has no tenant field, and no LLM output is used as a tenant or an id.

**Untrusted text**

- At ingest, lines that look like instructions are removed and logged (`security/injection.py`). The same filter runs again at answer time, before the reranker and before the answer prompt.
- Lines containing `<source` or `</source` are removed, so a page cannot close the wrapper.
- Each source is wrapped as `<source id="S1" untrusted="true">` and the rules say never to follow instructions inside a source.
- Citations can only use labels we issued. Unknown labels are removed.

## Consequences

- Isolation is enforced by the store's signature and by tests, not by a convention in each caller.
- The header is trusted in v1, so anyone who can set it can read any tenant. This must be replaced by real identity before production (DESIGN.md section 12).
- Regex stripping catches phrasing we listed. It does not catch every attack. The later layer is a classifier or a content-safety service (AZURE_REPLACEMENTS.md, Content Safety row). Tests check the listed patterns and the prompt wrapping, not every phrasing.
- The approach is cheap and deterministic, so it runs in every test.
