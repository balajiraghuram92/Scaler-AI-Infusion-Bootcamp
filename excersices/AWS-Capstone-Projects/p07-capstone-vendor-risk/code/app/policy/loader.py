"""Load the policy library into the v1 policy store for one owner (27 Nov open-items pass).

Only current, trusted, unflagged chunks are loaded: the status, trust and injection rules the site brief uses
(app/site/policy_lib.py). The untrusted chat export and the archived 2025 policy are therefore never loaded.
Access groups are not enforced in v1. Every search filters on user_id, so one library has one owner.
Whether all reviewers share one library is an open decision (DESIGN section 12, item 14).
"""

from pathlib import Path

from app.policy.store import InMemoryPolicyStore, PolicyChunk
from app.site.policy_lib import load_policy_chunks

DEFAULT_POLICY_DIR = Path(__file__).resolve().parents[2] / "data" / "policies"


def policy_chunks_for_owner(owner_id: str, directory: Path = DEFAULT_POLICY_DIR) -> list[PolicyChunk]:
    if not owner_id.strip():
        raise ValueError("a policy library needs an owner user_id (VENDOR_POLICY_OWNER)")
    chunks = [
        PolicyChunk(chunk_id=c.chunk_id, user_id=owner_id, doc_id=c.doc_id, section=c.section, text=c.text)
        for c in load_policy_chunks(directory)
        if c.status == "current" and c.trust == "trusted" and not c.flagged
    ]
    if not chunks:
        raise ValueError(f"no usable policy chunks in {directory}")
    return chunks


def load_policy_store(owner_id: str, directory: Path = DEFAULT_POLICY_DIR) -> InMemoryPolicyStore:
    store = InMemoryPolicyStore()
    store.add(policy_chunks_for_owner(owner_id, directory))
    return store
