"""Map a function to its counterpart on another branch by name, then by normalised AST shape."""

from __future__ import annotations

import ast
from dataclasses import dataclass
import copy
import difflib
import hashlib
import textwrap

# PATCH-POINT II1-b: similarity threshold for accepting a structural counterpart (0-1).
SIMILARITY_THRESHOLD = 0.6

FunctionNode = ast.FunctionDef | ast.AsyncFunctionDef


@dataclass(frozen=True)
class FunctionInfo:
    """Location and normalised-shape fingerprint of one function."""

    name: str
    lineno: int
    end_lineno: int
    shape_hash: str


@dataclass(frozen=True)
class Match:
    """Best counterpart of a function inside another file."""

    path: str
    name: str
    lineno: int
    score: float
    reason: str


class _Normaliser(ast.NodeTransformer):
    """Erase identifiers, constant values, annotations and docstrings so only structure remains."""

    def visit_Name(self, node: ast.Name) -> ast.Name:
        return ast.Name(id="_name", ctx=node.ctx)

    def visit_arg(self, node: ast.arg) -> ast.arg:
        return ast.arg(arg="_arg", annotation=None)

    def visit_Attribute(self, node: ast.Attribute) -> ast.Attribute:
        self.generic_visit(node)
        node.attr = "_attr"
        return node

    def visit_keyword(self, node: ast.keyword) -> ast.keyword:
        self.generic_visit(node)
        node.arg = "_kw" if node.arg else None
        return node

    def visit_Constant(self, node: ast.Constant) -> ast.Constant:
        return ast.Constant(value=type(node.value).__name__)

    def visit_FunctionDef(self, node: FunctionNode) -> FunctionNode:
        node.name = "_fn"
        node.returns = None
        body = node.body
        if body and isinstance(body[0], ast.Expr) and isinstance(body[0].value, ast.Constant):
            if isinstance(body[0].value.value, str):
                node.body = body[1:] or [ast.Pass()]
        self.generic_visit(node)
        return node

    visit_AsyncFunctionDef = visit_FunctionDef


def _normalised_dump(node: ast.AST) -> str:
    """Return the `ast.dump` of `node` after identifier/constant normalisation."""
    return ast.dump(_Normaliser().visit(copy.deepcopy(node)), include_attributes=False)


def _shape_hash(node: ast.AST) -> str:
    return hashlib.sha256(_normalised_dump(node).encode()).hexdigest()[:16]


def _functions(tree: ast.AST) -> list[FunctionNode]:
    return [n for n in ast.walk(tree) if isinstance(n, ast.FunctionDef | ast.AsyncFunctionDef)]


def list_functions(source: str) -> dict[str, FunctionInfo]:
    """Return {name: FunctionInfo} for every function in `source` (first occurrence wins)."""
    found: dict[str, FunctionInfo] = {}
    for node in _functions(ast.parse(source)):
        found.setdefault(
            node.name,
            FunctionInfo(
                name=node.name,
                lineno=node.lineno,
                end_lineno=node.end_lineno or node.lineno,
                shape_hash=_shape_hash(node),
            ),
        )
    return found


def _try_parse(source: str) -> ast.Module | None:
    try:
        return ast.parse(source)
    except SyntaxError:
        return None


def find_counterpart(
    fn_name: str, fn_source: str, candidate_files: dict[str, str]
) -> Match | None:
    """Find the function that corresponds to `fn_name` in `candidate_files`.

    1. Exact name match (score 1.0) wins if any candidate defines `fn_name`.
    2. Otherwise the best structural match (difflib ratio of normalised dumps) at or above
       SIMILARITY_THRESHOLD. Files that do not parse are skipped.
    """
    for path in sorted(candidate_files):
        tree = _try_parse(candidate_files[path])
        if tree is None:
            continue
        for node in _functions(tree):
            if node.name == fn_name:
                return Match(path=path, name=fn_name, lineno=node.lineno, score=1.0, reason="exact name")

    target_tree = _try_parse(textwrap.dedent(fn_source))
    target_fns = _functions(target_tree) if target_tree is not None else []
    if not target_fns:
        return None
    target_dump = _normalised_dump(target_fns[0])

    best: Match | None = None
    for path in sorted(candidate_files):
        tree = _try_parse(candidate_files[path])
        if tree is None:
            continue
        for node in _functions(tree):
            ratio = difflib.SequenceMatcher(None, target_dump, _normalised_dump(node), autojunk=False).ratio()
            if best is None or ratio > best.score:
                best = Match(path=path, name=node.name, lineno=node.lineno, score=ratio, reason="")

    if best is None or best.score < SIMILARITY_THRESHOLD:
        return None
    return Match(
        path=best.path,
        name=best.name,
        lineno=best.lineno,
        score=round(best.score, 3),
        reason=f"structural similarity {best.score:.2f} >= {SIMILARITY_THRESHOLD}",
    )
