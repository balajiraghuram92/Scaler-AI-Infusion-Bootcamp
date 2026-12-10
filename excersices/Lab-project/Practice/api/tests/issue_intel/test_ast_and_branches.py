"""AST counterpart mapping and EOL-aware branch selection (pure functions, no git writes)."""

from bots.issue_intel.ast_map import find_counterpart, last_ambiguity, list_functions
from bots.issue_intel.branch_select import select_targets
from bots.issue_intel.gitops import read_python_files, run_git
from bots.issue_intel.repo_fixture import AcmeRepo


def test_list_functions_reports_span_and_shape_hash():
    source = "def a(x):\n    return x\n\n\ndef b(y):\n    z = y + 1\n    return z\n"
    funcs = list_functions(source)
    assert set(funcs) == {"a", "b"}
    assert (funcs["a"].lineno, funcs["a"].end_lineno) == (1, 2)
    assert (funcs["b"].lineno, funcs["b"].end_lineno) == (5, 7)
    assert len(funcs["a"].shape_hash) == 16


def test_shape_hash_ignores_identifiers_and_constants_but_not_structure():
    same_shape = list_functions("def a(x):\n    return x + 1\n")["a"].shape_hash
    renamed = list_functions("def b(y):\n    return y + 99\n")["b"].shape_hash
    different = list_functions("def c(x):\n    return x * 1\n")["c"].shape_hash
    assert same_shape == renamed
    assert same_shape != different


def test_find_counterpart_prefers_exact_name(acme_repo: AcmeRepo):
    fn_source = "def compute_invoice_total(lines, tax_rate):\n    return 0\n"
    candidates = {
        "acme_engine/other.py": "def helper():\n    return 1\n",
        "acme_engine/billing.py": fn_source,
    }
    match = find_counterpart("compute_invoice_total", fn_source, candidates)
    assert match is not None
    assert (match.path, match.name, match.score, match.reason) == (
        "acme_engine/billing.py",
        "compute_invoice_total",
        1.0,
        "exact name",
    )


def test_find_counterpart_finds_calc_invoice_total_by_structure(acme_repo: AcmeRepo):
    pre_fix = run_git(acme_repo.path, "show", f"{acme_repo.fix_sha}^:acme_engine/billing.py").stdout
    candidates = read_python_files(acme_repo.path, "release/2021.3")
    match = find_counterpart("compute_invoice_total", pre_fix, candidates)
    assert match is not None
    assert match.path == "acme_engine/legacy/billing_legacy.py"
    assert match.name == "calc_invoice_total"
    assert match.score >= 0.6
    assert "structural similarity" in match.reason


def test_find_counterpart_returns_none_below_threshold():
    pre_fix = (
        "def compute_invoice_total(lines, tax_rate):\n"
        "    total = 0.0\n"
        "    for amount in lines:\n"
        "        total += round(amount * (1 + tax_rate), 2)\n"
        "    return total\n"
    )
    candidates = {"acme_engine/tax.py": "def tax_only(rate):\n    return rate * 0.2\n"}
    assert find_counterpart("compute_invoice_total", pre_fix, candidates) is None


def test_find_counterpart_skips_files_that_do_not_parse():
    pre_fix = "def compute_invoice_total(lines, tax_rate):\n    return sum(lines) * (1 + tax_rate)\n"
    candidates = {
        "a_broken.py": "def (:\n",
        "b_legacy.py": "def calc_invoice_total(lines, tax_rate):\n    return sum(lines) * (1 + tax_rate)\n",
    }
    match = find_counterpart("compute_invoice_total", pre_fix, candidates)
    assert match is not None and match.path == "b_legacy.py"


def test_select_targets_existing_affected_newest_first():
    branches = ["main", "release/2019.1", "release/2021.3", "release/2022.3"]
    picked = select_targets(["2021.3", "2022.3", "2020.2"], branches, eol=set())
    assert picked == ["release/2022.3", "release/2021.3"]


def test_select_targets_skips_eol_versions_and_branches():
    branches = ["main", "release/2021.3", "release/2022.3", "release/2023.1"]
    affected = ["2021.3", "2022.3", "2023.1"]
    assert select_targets(affected, branches, eol={"2021.3"}) == ["release/2023.1", "release/2022.3"]
    assert select_targets(affected, branches, eol={"release/2023.1"}) == ["release/2022.3", "release/2021.3"]


def test_select_targets_sorts_versions_numerically():
    branches = ["release/2021.9", "release/2021.10"]
    assert select_targets(["2021.9", "2021.10"], branches, eol=set()) == ["release/2021.10", "release/2021.9"]


def test_list_functions_qualifies_methods_with_enclosing_class():
    source = (
        "def top(x):\n"
        "    return x\n\n\n"
        "class Invoice:\n"
        "    def total(self, lines):\n"
        "        return sum(lines)\n\n\n"
        "class Quote:\n"
        "    def total(self, lines):\n"
        "        return sum(lines)\n"
    )
    funcs = list_functions(source)
    assert set(funcs) == {"top", "Invoice.total", "Quote.total"}
    assert funcs["top"].name == "top" and funcs["top"].qualname == "top"
    assert funcs["Invoice.total"].name == "total" and funcs["Invoice.total"].qualname == "Invoice.total"
    assert funcs["Quote.total"].name == "total" and funcs["Quote.total"].qualname == "Quote.total"


def test_find_counterpart_returns_none_on_ambiguous_identical_methods():
    candidates = {
        "acme_engine/billing.py": (
            "class Invoice:\n"
            "    def total(self, lines):\n"
            "        return sum(lines)\n\n\n"
            "class Quote:\n"
            "    def total(self, lines):\n"
            "        return sum(lines)\n"
        )
    }
    target_src = "def total(self, items):\n    return sum(items)\n"
    match = find_counterpart("total", target_src, candidates)
    assert match is None
    assert [m.name for m in last_ambiguity] == ["Invoice.total", "Quote.total"]


def test_find_counterpart_class_qualified_exact_match_wins():
    candidates = {
        "acme_engine/billing.py": (
            "class Invoice:\n"
            "    def total(self, lines):\n"
            "        return sum(lines)\n\n\n"
            "class Quote:\n"
            "    def total(self, lines):\n"
            "        return sum(lines)\n"
        )
    }
    target_src = "def total(self, items):\n    return sum(items)\n"
    match = find_counterpart("Quote.total", target_src, candidates)
    assert match is not None
    assert (match.path, match.name, match.score, match.reason) == (
        "acme_engine/billing.py",
        "Quote.total",
        1.0,
        "exact name",
    )
    assert last_ambiguity == []


def test_find_counterpart_shape_hash_fast_path_gives_score_one():
    target_src = "def compute(xs):\n    return sum(xs) + 1\n"
    candidates = {
        "acme_engine/legacy.py": (
            "def legacy_compute(vals):\n"
            "    return sum(vals) + 42\n\n\n"
            "def unrelated(flag):\n"
            "    if flag:\n"
            "        return 0\n"
            "    return 1\n"
        )
    }
    match = find_counterpart("compute", target_src, candidates)
    assert match is not None
    assert match.name == "legacy_compute"
    assert match.score == 1.0
    assert "shape_hash" in match.reason
