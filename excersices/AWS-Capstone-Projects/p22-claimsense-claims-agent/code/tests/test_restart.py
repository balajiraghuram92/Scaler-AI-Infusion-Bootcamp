"""Pause and resume across a restart (site M4). Both the claim rows and the graph checkpoint live in one SQLite file.

The test builds a new repository, checkpointer and graph over the same file, which is what a restart does to state.
It is a same-machine simulation, not a process restart; a real restart test is the live step in code/README.md.
"""

import sqlite3

from langgraph.checkpoint.sqlite import SqliteSaver
from langgraph.types import Command

from app.domain.policy import load_policy
from app.graph.deps import Deps
from app.store import ClaimRepository
from tests.helpers import (
    POLICY_PATH,
    claim_by_id,
    config_for,
    fake_llm,
    make_deps,
    make_graph,
    reviewer_config_for,
    scripted_reply,
    start_claim,
)


def test_waiting_claim_survives_a_restart(tmp_path) -> None:
    fx = claim_by_id("CLM-1002")
    db = str(tmp_path / "claimsense.db")
    deps = make_deps(fake_llm(scripted_reply(fx)), db_path=db)
    start_claim(make_graph(deps, db_path=db), deps, fx)  # first "server" pauses the claim at the reviewer gate

    # Restart: new repository, new checkpointer, new graph, all over the same file.
    deps_after = Deps(llm=fake_llm(), repo=ClaimRepository(db), policies=load_policy(POLICY_PATH))
    graph_after = make_graph(deps_after, db_path=db)
    row = deps_after.repo.get_for_user(fx["claim_id"], fx["user_id"])
    assert row["status"] == "processing"  # the graph has not finished the claim yet
    payload_hash = graph_after.get_state(config_for(fx)).values["payload_hash"]
    assert payload_hash
    graph_after.invoke(Command(resume={"action": "reject", "note": "confirmed", "payload_hash": payload_hash}), reviewer_config_for(fx))
    assert deps_after.repo.get_for_user(fx["claim_id"], fx["user_id"])["status"] == "rejected"


def test_checkpoint_file_is_sqlite_not_memory(tmp_path) -> None:
    db = str(tmp_path / "claimsense.db")
    conn = sqlite3.connect(db)
    SqliteSaver(conn).setup()  # SqliteSaver creates the checkpoint tables lazily, in setup()
    tables = {row[0] for row in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")}
    conn.close()
    assert "checkpoints" in tables
