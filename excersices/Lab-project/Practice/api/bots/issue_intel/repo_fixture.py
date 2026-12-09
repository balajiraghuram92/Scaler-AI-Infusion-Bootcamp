"""Build the synthetic `acme-engine` git repo used by the backport flow (all data is fictional)."""

from __future__ import annotations

from dataclasses import dataclass
import os
from pathlib import Path
import subprocess

from bots.issue_intel.gitops import GIT_IDENTITY

FIX_MESSAGE = "ACME-123: round once on the total"

BUGGY_BILLING = '''"""Invoice maths for Acme Engine (synthetic)."""


def compute_invoice_total(lines: list[float], tax_rate: float) -> float:
    """Return the invoice total including tax."""
    total = 0.0
    for amount in lines:
        total += round(amount * (1 + tax_rate), 2)
    return total
'''

FIXED_BILLING = '''"""Invoice maths for Acme Engine (synthetic)."""


def compute_invoice_total(lines: list[float], tax_rate: float) -> float:
    """Return the invoice total including tax, rounded once on the total."""
    subtotal = sum(lines)
    return round(subtotal * (1 + tax_rate), 2)
'''

BASE_TEST = '''from acme_engine.billing import compute_invoice_total


def test_single_line_with_tax():
    assert compute_invoice_total([100.0], 0.2) == 120.0
'''

REGRESSION_TEST = '''

def test_rounds_once_on_total():
    # ACME-123: per-line rounding lost a cent on multi-line invoices
    assert compute_invoice_total([0.125, 0.125, 0.125], 0.0) == 0.38
'''

LEGACY_MODULE = '''"""Legacy billing for the 2021.3 release line (synthetic)."""


def calc_invoice_total(lines: list[float], tax_rate: float) -> float:
    """Return the legacy invoice total including tax."""
    total = 0.0
    for amount in lines:
        total += round(amount * (1 + tax_rate), 2)
    return total
'''

LEGACY_TEST = '''from acme_engine.legacy.billing_legacy import calc_invoice_total


def test_sums_lines():
    assert calc_invoice_total([10.0, 5.5], 0.0) == 15.5
'''

GITIGNORE = "__pycache__/\n.pytest_cache/\n"


@dataclass(frozen=True)
class AcmeRepo:
    """Handle to the synthetic repo: its path, the trunk fix commit and branch names."""

    path: Path
    fix_sha: str
    trunk: str = "main"
    branch_2022: str = "release/2022.3"
    branch_2021: str = "release/2021.3"


def _git(cwd: Path, *args: str) -> str:
    env = {**os.environ, **GIT_IDENTITY}
    result = subprocess.run(
        ["git", "-c", "init.defaultBranch=main", "-c", "commit.gpgsign=false", *args],
        cwd=cwd,
        env=env,
        capture_output=True,
        text=True,
        check=True,
    )
    return result.stdout.strip()


def _commit(root: Path, message: str, files: dict[str, str]) -> str:
    """Write `files` (relative path -> text), stage all changes and commit. Returns the new sha."""
    for rel, text in files.items():
        target = root / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(text, encoding="utf-8")
    _git(root, "add", "-A")
    _git(root, "commit", "-q", "-m", message)
    return _git(root, "rev-parse", "HEAD")


def build_acme_repo(root: Path) -> AcmeRepo:
    """Create `root` as a git repo with main, release/2022.3 and release/2021.3 plus the ACME-123 fix.

    - main and release/2022.3 share the same layout and the buggy `compute_invoice_total`.
    - release/2021.3 uses the legacy layout: `calc_invoice_total` in `acme_engine/legacy/billing_legacy.py`.
    - main then gets the fix commit (body change + regression test).
    """
    root.mkdir(parents=True, exist_ok=True)
    _git(root, "init", "-q")
    base_sha = _commit(
        root,
        "Initial Acme Engine billing (synthetic)",
        {
            ".gitignore": GITIGNORE,
            "acme_engine/__init__.py": '"""Acme Engine (synthetic)."""\n',
            "acme_engine/billing.py": BUGGY_BILLING,
            "tests/test_billing.py": BASE_TEST,
        },
    )
    _git(root, "branch", "release/2022.3", base_sha)

    _git(root, "checkout", "-q", "-b", "release/2021.3", base_sha)
    _git(root, "rm", "-q", "acme_engine/billing.py", "tests/test_billing.py")
    _commit(
        root,
        "release/2021.3: legacy layout (synthetic)",
        {
            "acme_engine/legacy/__init__.py": "",
            "acme_engine/legacy/billing_legacy.py": LEGACY_MODULE,
            "tests/test_legacy_billing.py": LEGACY_TEST,
        },
    )

    _git(root, "checkout", "-q", "main")
    fix_sha = _commit(
        root,
        FIX_MESSAGE,
        {
            "acme_engine/billing.py": FIXED_BILLING,
            "tests/test_billing.py": BASE_TEST + REGRESSION_TEST,
        },
    )
    return AcmeRepo(path=root, fix_sha=fix_sha)
