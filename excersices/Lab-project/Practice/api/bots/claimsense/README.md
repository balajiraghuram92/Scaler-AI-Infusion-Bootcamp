# `claimsense` (Port of P22 ClaimSense)

Insurance claims pipeline with strict pre-LLM PII + license plate redaction, prompt-injection stripping/flagging, deterministic Decimal payable calculation, deterministic fraud detection, maker-checker HITL `interrupt()` bound to canonical `decision_hash`, PostgreSQL persistence (`claimsense_claims`), and RBAC roles derived strictly from `Depends(get_current_user)` (never headers or LLM output).

## Patch points
- `PATCH-POINT SA7-a` (`auth.py`): `role_for_user` / `require_reviewer` role check.
- `PATCH-POINT SA7-b` (`security.py`): `redact_claim_text` pre-LLM PII redaction point.
