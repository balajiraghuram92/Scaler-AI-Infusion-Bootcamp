"""Import order (FIX_BRIEF item 5): Phase 1 and Phase 2 modules must not pull in later phases.

Each probe imports one module in a fresh interpreter and lists which later-phase modules got loaded.
A fresh interpreter is needed, because other test modules in this process have already imported them.
"""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

CODE_DIR = Path(__file__).resolve().parents[1]
LATER_PHASE_MODULES = [
    "app.container",
    "app.services.outbox",
    "app.services.bid_events",
    "app.observability.tracing",
    "app.adapters.broker",
    "app.services.relay",
    "app.services.checkout",
    "app.services.closing",
    "app.services.webhooks",
]


def _later_phases_loaded_by(module: str) -> set[str]:
    code = (
        f"import importlib, sys; importlib.import_module({module!r}); "
        f"print('\\n'.join(m for m in sys.modules if m in {LATER_PHASE_MODULES!r}))"
    )
    result = subprocess.run(
        [sys.executable, "-c", code], cwd=CODE_DIR, capture_output=True, text=True, check=True
    )
    return set(result.stdout.split())


def test_phase1_routes_load_no_later_phase():
    assert _later_phases_loaded_by("app.api.routes") == set()


def test_phase2_bidding_loads_no_later_phase():
    assert _later_phases_loaded_by("app.services.bidding") == set()
    assert _later_phases_loaded_by("app.services.bid_rules") == set()
