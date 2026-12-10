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

# PATCH-POINT G2-a: tie epsilon
TIE_EPSILON = 0.02

FunctionNode = ast.FunctionDef | ast.AsyncFunctionDef


@dataclass(frozen=True)
class FunctionInfo:
    """Location and normalised-shape fingerprint of one function."""

    name: str
    lineno: int
    end_lineno: int
    shape_hash: str
    qualname: str = ""


@dataclass(frozen=True)
class Match:
    """Best counterpart of a function inside another file."""

    path: str
    name: str
    lineno: int
    score: float
    reason: str


# Populated when `find_counterpart` returns None due to a tie within TIE_EPSILON.
last_ambiguity: list[Match] = []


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


def _shape_hash_from_dump(dump: str) -> str:
    return hashlib.sha256(dump.encode()).hexdigest()[:16]


def _shape_hash(node: ast.AST) -> str:
    return _shape_hash_from_dump(_normalised_dump(node))


def _functions(tree: ast.AST) -> list[tuple[str, FunctionNode]]:
    """Return `(qualname, node)` for functions in `tree`, tracking enclosing classes."""
    found: list[tuple[str, FunctionNode]] = []
    class_stack: list[str] = []

    def _visit(node: ast.AST) -> None:
        if isinstance(node, ast.ClassDef):
            class_stack.append(node.name)
            for child in ast.iter_child_nodes(node):
                _visit(child)
            class_stack.pop()
            return
        if isinstance(node, ast.FunctionDef | ast.AsyncFunctionDef):
            qualname = ".".join((*class_stack, node.name)) if class_stack else node.name
            found.append((qualname, node))
            return
        for child in ast.iter_child_nodes(node):
            _visit(child)

    _visit(tree)
    return found


def list_functions(source: str) -> dict[str, FunctionInfo]:
    """Return {qualname: FunctionInfo} for every function in `source` (first occurrence wins).

    Keys are `ClassName.method` for methods and `name` for top-level functions.
    """
    found: dict[str, FunctionInfo] = {}
    for qualname, node in _functions(ast.parse(source)):
        found.setdefault(
            qualname,
            FunctionInfo(
                name=node.name,
                lineno=node.lineno,
                end_lineno=node.end_lineno or node.lineno,
                shape_hash=_shape_hash(node),
                qualname=qualname,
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

    1. An exact unique `qualname` match (score 1.0) wins.
    2. If no exact qualname matches and a single candidate shares the bare name, it wins (score 1.0).
       If more than one candidate shares the bare name, fall through to structural scoring.
    3. Structural step: equal `shape_hash` is a 1.0 fast path; otherwise difflib ratio of
       normalised AST dumps at or above `SIMILARITY_THRESHOLD`. If the top two scores are within
       `TIE_EPSILON`, record the tied candidates in `last_ambiguity` and return `None`.
    """
    last_ambiguity.clear()

    parsed_candidates: list[tuple[str, str, FunctionNode]] = []
    for path in sorted(candidate_files):
        tree = _try_parse(candidate_files[path])
        if tree is None:
            continue
        for qualname, node in _functions(tree):
            parsed_candidates.append((path, qualname, node))

    exact_qual = [item for item in parsed_candidates if item[1] == fn_name]
    if len(exact_qual) == 1:
        path, qualname, node = exact_qual[0]
        return Match(path=path, name=qualname, lineno=node.lineno, score=1.0, reason="exact name")

    if not exact_qual:
        bare_name = fn_name.rsplit(".", 1)[-1]
        bare_matches = [item for item in parsed_candidates if item[2].name == bare_name]
        if len(bare_matches) == 1:
            path, qualname, node = bare_matches[0]
            return Match(path=path, name=qualname, lineno=node.lineno, score=1.0, reason="exact name")

    target_tree = _try_parse(textwrap.dedent(fn_source))
    target_fns = _functions(target_tree) if target_tree is not None else []
    if not target_fns:
        return None
    target_dump = _normalised_dump(target_fns[0][1])
    target_hash = _shape_hash_from_dump(target_dump)

    scored: list[tuple[float, Match]] = []
    for path, qualname, node in parsed_candidates:
        cand_dump = _normalised_dump(node)
        cand_hash = _shape_hash_from_dump(cand_dump)
        if cand_hash == target_hash:
            score = 1.0
            reason = "structural similarity 1.00 (exact shape_hash)"
        else:
            score = difflib.SequenceMatcher(None, target_dump, cand_dump, autojunk=False).ratio()
            reason = f"structural similarity {score:.2f} >= {SIMILARITY_THRESHOLD}"
        scored.append(
            (
                score,
                Match(
                    path=path,
                    name=qualname,
                    lineno=node.lineno,
                    score=round(score, 3),
                    reason=reason,
                ),
            )
        )

    scored.sort(key=lambda item: item[0], reverse=True)
    if not scored or scored[0][0] < SIMILARITY_THRESHOLD:
        return None
    if len(scored) >= 2 and (scored[0][0] - scored[1][0]) <= TIE_EPSILON:
        top_score = scored[0][0]
        last_ambiguity.extend(match for score, match in scored if (top_score - score) <= TIE_EPSILON)
        return None
    return scored[0][1]
