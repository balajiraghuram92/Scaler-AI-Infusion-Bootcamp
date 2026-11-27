"""Policy library loader (27 Nov): status and trust rules, one owner per library. Offline, fictional policies."""

import pytest

from app.policy.loader import load_policy_store, policy_chunks_for_owner


def test_only_current_trusted_documents_are_loaded():
    docs = {c.doc_id for c in policy_chunks_for_owner("owner-a")}
    assert "information-security-policy-2026" in docs
    assert "chat-export-2026-11" not in docs  # untrusted: never cited
    assert "information-security-policy-2025" not in docs  # archived


def test_every_loaded_chunk_belongs_to_the_owner_and_other_users_find_nothing():
    store = load_policy_store("owner-a")
    assert store.search("owner-a", "security incidents", 3)  # the 2026 policy's section 9.3 heading
    assert store.search("owner-b", "security incidents", 3) == []


def test_an_empty_owner_is_refused():
    with pytest.raises(ValueError, match="owner"):
        policy_chunks_for_owner("   ")


def test_a_directory_with_no_usable_document_is_refused(tmp_path):
    (tmp_path / "chat.md").write_text(
        "---\ndoc_id: chat\ntitle: Chat\nstatus: current\ntrust: untrusted\naccess: [all]\n---\n# Chat\nFICTIONAL line.\n",
        encoding="utf-8",
    )
    with pytest.raises(ValueError, match="no usable policy chunks"):
        policy_chunks_for_owner("owner-a", tmp_path)
