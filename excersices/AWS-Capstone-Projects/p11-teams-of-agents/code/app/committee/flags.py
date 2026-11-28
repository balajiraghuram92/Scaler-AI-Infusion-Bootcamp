"""Feature flags for the committee graph. Every flag is off by default, except the confidence floor (50, site 8.1),
which is on. Set confidence_floor to 0 to turn it off.

Each flag adds one node (or a short chain of nodes) to the graph in graph.py. A test in tests/test_committee_wiring.py
shows each path. Flags are set by the caller of build_committee_graph, never read from model output.
"""

from dataclasses import dataclass

from app.core.otel_hook import SpanSink


@dataclass(frozen=True)
class CommitteeFlags:
    sizing: bool = False              # PM sizing node between the debate and the risk officer (sizing.py)
    negotiation: bool = False         # with sizing: negotiate the size instead of a direct calculation (negotiation.py)
    contract_net: bool = False        # contract-net allocates the focus seat after research (contract_net.py)
    devil_judge: bool = False         # devil and judge review after the chair; the judge can only downgrade (devil_judge.py)
    confidence_floor: int = 50        # 0 is off; below this the chair's recommendation becomes PASS and is marked for review
    retention_days: int = 0           # 0 is off; otherwise a dry-run list of old records after the record (retention.py)
    span_sink: SpanSink | None = None  # None is off; otherwise audit events are exported after the record (otel_hook.py)

    def __post_init__(self) -> None:
        if self.negotiation and not self.sizing:
            raise ValueError("negotiation needs sizing on: the negotiation is what sizes the position")
        if not 0 <= self.confidence_floor <= 100:
            raise ValueError("confidence_floor must be 0 to 100; 0 turns the gate off")
        if self.retention_days < 0:
            raise ValueError("retention_days cannot be negative; 0 turns retention off")


NO_FLAGS = CommitteeFlags()
