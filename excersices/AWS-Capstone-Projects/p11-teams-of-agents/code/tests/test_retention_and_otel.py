"""Retention deletes only one user's old files, and only when asked. The OTel hook exports ids and sequence numbers,
never the event detail."""

import os
from datetime import datetime, timedelta, timezone

import pytest

from app.core.audit import audit_event
from app.core.otel_hook import event_to_span, export_events
from app.core.retention import files_due, purge

NOW = datetime(2026, 11, 27, tzinfo=timezone.utc)


def make_file(root, owner, name, age_days):
    folder = root / owner
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / name
    path.write_text("{}", encoding="utf-8")
    stamp = (NOW - timedelta(days=age_days)).timestamp()
    os.utime(path, (stamp, stamp))
    return path


def test_dry_run_lists_old_files_and_deletes_nothing(tmp_path):
    old = make_file(tmp_path, "adjuster-07", "C-1001.json", 100)
    fresh = make_file(tmp_path, "adjuster-07", "C-1002.json", 1)

    due = purge(tmp_path, "adjuster-07", keep_days=30, now=NOW)

    assert due == [old]
    assert old.exists() and fresh.exists()


def test_purge_removes_only_the_owners_old_files(tmp_path):
    old = make_file(tmp_path, "adjuster-07", "C-1001.json", 100)
    other_old = make_file(tmp_path, "adjuster-08", "C-1001.json", 100)

    purge(tmp_path, "adjuster-07", keep_days=30, now=NOW, dry_run=False)

    assert not old.exists()
    assert other_old.exists()


@pytest.mark.parametrize(("owner", "keep"), [("../adjuster", 30), ("adjuster-07", 0)])
def test_bad_owner_or_window_is_refused(tmp_path, owner, keep):
    with pytest.raises(ValueError):
        files_due(tmp_path, owner, keep, NOW)


class Sink:
    def __init__(self):
        self.batches = []

    def export(self, spans):
        self.batches.append(spans)


def test_span_names_and_attributes_carry_ids_not_detail():
    event = audit_event(3, "fraud_debate", "node_done", "C-1003", "adjuster-07", referral="likely_fraud",
                        note="claim data")
    span = event_to_span(event)

    assert span["name"] == "fraud_debate.node_done"
    assert span["attributes"]["enduser.id"] == "adjuster-07"
    assert "note" not in str(span) and "likely_fraud" not in str(span)


def test_export_sends_one_batch_and_nothing_for_no_events():
    sink = Sink()
    assert export_events([], sink) == 0 and sink.batches == []
    assert export_events([audit_event(1, "intake", "node_done", "C-1", "a-1")], sink) == 1
    assert len(sink.batches) == 1 and sink.batches[0][0]["name"] == "intake.node_done"
