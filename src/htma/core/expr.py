"""Parse and evaluate the closed rule expression language.

Indeterminate propagation, from the PRD:

* a comparison against a missing mineral or an undefined ratio is indeterminate
* `all` is false when any child is false, otherwise indeterminate if any child is
* `any` is true when any child is true, otherwise indeterminate if any child is
* `not` of indeterminate is indeterminate

Empty `all` / `any` lists are rejected. There is no code execution.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from decimal import Decimal
from enum import Enum

from htma.core.number import as_decimal
from htma.models.expr import AllOf, AnyOf, Band, Derived, Expr, LevelCmp, NotOf, RatioCmp
from htma.models.issues import Issue
from htma.models.results import Evidence

# Share of the cutoff. A project convention, not a published laboratory tolerance.
DEFAULT_NEAR_FRACTION = Decimal("0.10")

OPS = frozenset({"lt", "lte", "gt", "gte", "eq", "neq"})
_COMPARE = {
    "lt": lambda left, right: left < right,
    "lte": lambda left, right: left <= right,
    "gt": lambda left, right: left > right,
    "gte": lambda left, right: left >= right,
    "eq": lambda left, right: left == right,
    "neq": lambda left, right: left != right,
}


class Tri(Enum):
    TRUE = "true"
    FALSE = "false"
    INDETERMINATE = "indeterminate"


@dataclass(frozen=True)
class Context:
    """Values the evaluator may read. It cannot do I/O."""

    levels: Mapping[str, Decimal]
    ratios: Mapping[str, Decimal | None]
    level_ideals: Mapping[str, Decimal]
    ratio_ideals: Mapping[str, Decimal]
    patterns: Mapping[str, str]
    # Project convention, not a published laboratory tolerance.
    near_fraction: Decimal = DEFAULT_NEAR_FRACTION


def parse_expression(node: object, path: str = "when") -> tuple[Expr | None, list[Issue]]:
    """Parse one expression. Every structural problem is returned."""
    issues: list[Issue] = []
    parsed = _parse(node, path, issues)
    return parsed, issues


def referenced_patterns(expr: Expr) -> set[str]:
    if isinstance(expr, Derived):
        return {expr.pattern}
    if isinstance(expr, (AllOf, AnyOf)):
        found: set[str] = set()
        for item in expr.items:
            found |= referenced_patterns(item)
        return found
    if isinstance(expr, NotOf):
        return referenced_patterns(expr.item)
    return set()


def evaluation_order(patterns: list[tuple[str, Expr]]) -> list[str]:
    """Dependencies first. Independent patterns keep their declared order."""
    dependencies = {pattern_id: referenced_patterns(expr) for pattern_id, expr in patterns}
    pending = [pattern_id for pattern_id, _ in patterns]
    done: list[str] = []
    finished: set[str] = set()
    while pending:
        ready = [pattern_id for pattern_id in pending if dependencies[pattern_id] <= finished]
        if not ready:
            break
        chosen = ready[0]
        pending.remove(chosen)
        done.append(chosen)
        finished.add(chosen)
    return done


def find_cycles(patterns: list[tuple[str, Expr]]) -> list[list[str]]:
    """Return each cycle as a list of pattern ids. Self-references are cycles."""
    graph = {pattern_id: referenced_patterns(expr) for pattern_id, expr in patterns}
    known = set(graph)
    cycles: list[list[str]] = []
    visiting: set[str] = set()
    visited: set[str] = set()
    stack: list[str] = []

    def walk(pattern_id: str) -> None:
        if pattern_id in visited or pattern_id not in known:
            return
        if pattern_id in visiting:
            start = stack.index(pattern_id)
            cycles.append([*stack[start:], pattern_id])
            return
        visiting.add(pattern_id)
        stack.append(pattern_id)
        for child in sorted(graph[pattern_id]):
            walk(child)
        stack.pop()
        visiting.remove(pattern_id)
        visited.add(pattern_id)

    for pattern_id in graph:
        walk(pattern_id)
    return cycles


def evaluate(expr: Expr, ctx: Context) -> tuple[Tri, tuple[Evidence, ...]]:
    """Evaluate `expr`. Evidence lists every primitive comparison, in visit order."""
    if isinstance(expr, AllOf):
        return _combine_all(expr, ctx)
    if isinstance(expr, AnyOf):
        return _combine_any(expr, ctx)
    if isinstance(expr, NotOf):
        tri, evidence = evaluate(expr.item, ctx)
        return _negate(tri), evidence
    if isinstance(expr, LevelCmp):
        return _compare_level(expr, ctx)
    if isinstance(expr, RatioCmp):
        return _compare_ratio(expr, ctx)
    if isinstance(expr, Band):
        return _band(expr, ctx)
    return _derived(expr, ctx)


def _combine_all(expr: AllOf, ctx: Context) -> tuple[Tri, tuple[Evidence, ...]]:
    if not expr.items:
        raise ValueError("all requires at least one child")
    evidence: list[Evidence] = []
    saw_false = False
    saw_indeterminate = False
    for item in expr.items:
        child, child_evidence = evaluate(item, ctx)
        evidence.extend(child_evidence)
        saw_false = saw_false or child is Tri.FALSE
        saw_indeterminate = saw_indeterminate or child is Tri.INDETERMINATE
    if saw_false:
        return Tri.FALSE, tuple(evidence)
    if saw_indeterminate:
        return Tri.INDETERMINATE, tuple(evidence)
    return Tri.TRUE, tuple(evidence)


def _combine_any(expr: AnyOf, ctx: Context) -> tuple[Tri, tuple[Evidence, ...]]:
    if not expr.items:
        raise ValueError("any requires at least one child")
    evidence: list[Evidence] = []
    saw_true = False
    saw_indeterminate = False
    for item in expr.items:
        child, child_evidence = evaluate(item, ctx)
        evidence.extend(child_evidence)
        saw_true = saw_true or child is Tri.TRUE
        saw_indeterminate = saw_indeterminate or child is Tri.INDETERMINATE
    if saw_true:
        return Tri.TRUE, tuple(evidence)
    if saw_indeterminate:
        return Tri.INDETERMINATE, tuple(evidence)
    return Tri.FALSE, tuple(evidence)


def _margin(
    actual: Decimal | None, threshold: Decimal | None, near_fraction: Decimal
) -> tuple[Decimal | None, bool]:
    """Return actual minus cutoff, and whether that gap is within the project fraction."""
    if actual is None or threshold is None:
        return None, False
    gap = actual - threshold
    if threshold == 0:
        return gap, gap == 0
    return gap, abs(gap) <= abs(threshold) * near_fraction


def _band_edge(actual: Decimal, low: Decimal, high: Decimal) -> tuple[Decimal, Decimal, Decimal]:
    """Cutoff, signed margin, and distance to the nearer edge."""
    if actual < low:
        gap = actual - low
        return low, gap, -gap
    if actual > high:
        gap = actual - high
        return high, gap, gap
    to_low = actual - low
    to_high = high - actual
    if to_low <= to_high:
        return low, to_low, to_low
    return high, -to_high, to_high


def _negate(tri: Tri) -> Tri:
    if tri is Tri.TRUE:
        return Tri.FALSE
    if tri is Tri.FALSE:
        return Tri.TRUE
    return Tri.INDETERMINATE


def _compare_level(expr: LevelCmp, ctx: Context) -> tuple[Tri, tuple[Evidence, ...]]:
    actual = ctx.levels.get(expr.level)
    threshold = ctx.level_ideals.get(expr.level) if expr.ideal else expr.value
    return _finish(actual, threshold, expr.op, _level_payload(expr), ctx.near_fraction)


def _compare_ratio(expr: RatioCmp, ctx: Context) -> tuple[Tri, tuple[Evidence, ...]]:
    actual = ctx.ratios.get(expr.ratio)
    threshold = ctx.ratio_ideals.get(expr.ratio) if expr.ideal else expr.value
    return _finish(actual, threshold, expr.op, _ratio_payload(expr), ctx.near_fraction)


def _finish(
    actual: Decimal | None,
    threshold: Decimal | None,
    op: str,
    payload: dict[str, Decimal | str | bool | list[Decimal] | None],
    near_fraction: Decimal,
) -> tuple[Tri, tuple[Evidence, ...]]:
    margin, near = _margin(actual, threshold, near_fraction)
    if actual is None or threshold is None:
        evidence = Evidence(
            expr=payload, actual=actual, result=None, cutoff=threshold, margin=margin
        )
        return Tri.INDETERMINATE, (evidence,)
    outcome = _COMPARE[op](actual, threshold)
    evidence = Evidence(
        expr=payload,
        actual=actual,
        result=outcome,
        cutoff=threshold,
        margin=margin,
        near_threshold=near,
    )
    return (Tri.TRUE if outcome else Tri.FALSE), (evidence,)


def _band(expr: Band, ctx: Context) -> tuple[Tri, tuple[Evidence, ...]]:
    actual = ctx.levels.get(expr.level)
    payload: dict[str, Decimal | str | bool | list[Decimal] | None] = {
        "level": expr.level,
        "between": [expr.low, expr.high],
    }
    if actual is None:
        return Tri.INDETERMINATE, (Evidence(expr=payload, actual=None, result=None),)
    outcome = expr.low <= actual <= expr.high
    cutoff, margin, distance = _band_edge(actual, expr.low, expr.high)
    span = max(abs(expr.low), abs(expr.high), Decimal("1"))
    tri = Tri.TRUE if outcome else Tri.FALSE
    return tri, (
        Evidence(
            expr=payload,
            actual=actual,
            result=outcome,
            cutoff=cutoff,
            margin=margin,
            near_threshold=distance <= span * ctx.near_fraction,
        ),
    )


def _derived(expr: Derived, ctx: Context) -> tuple[Tri, tuple[Evidence, ...]]:
    status = ctx.patterns.get(expr.pattern)
    payload: dict[str, Decimal | str | bool | list[Decimal] | None] = {
        "pattern": expr.pattern,
        "status": expr.status,
    }
    if status is None or status == "indeterminate":
        return Tri.INDETERMINATE, (Evidence(expr=payload, actual=status, result=None),)
    outcome = status == expr.status
    tri = Tri.TRUE if outcome else Tri.FALSE
    return tri, (Evidence(expr=payload, actual=status, result=outcome),)


def _level_payload(expr: LevelCmp) -> dict[str, Decimal | str | bool | list[Decimal] | None]:
    payload: dict[str, Decimal | str | bool | list[Decimal] | None] = {
        "level": expr.level,
        "op": expr.op,
    }
    if expr.ideal:
        payload["ideal"] = True
    else:
        payload["value"] = expr.value
    return payload


def _ratio_payload(expr: RatioCmp) -> dict[str, Decimal | str | bool | list[Decimal] | None]:
    payload: dict[str, Decimal | str | bool | list[Decimal] | None] = {
        "ratio": expr.ratio,
        "op": expr.op,
    }
    if expr.ideal:
        payload["ideal"] = True
    else:
        payload["value"] = expr.value
    return payload


def _parse(node: object, path: str, issues: list[Issue]) -> Expr | None:
    if not isinstance(node, dict):
        _err(issues, path, "bad_expression", "expression must be a mapping")
        return None
    keys = set(node)
    if keys == {"all"}:
        return _parse_group(node["all"], path=f"{path}.all", issues=issues, kind="all")
    if keys == {"any"}:
        return _parse_group(node["any"], path=f"{path}.any", issues=issues, kind="any")
    if keys == {"not"}:
        child = _parse(node["not"], f"{path}.not", issues)
        if child is None:
            return None
        return NotOf(child)
    if keys <= {"level", "between"} and "level" in keys and "between" in keys:
        return _parse_band(node, path, issues)
    if "level" in keys and "op" in keys and keys <= {"level", "op", "value", "ideal"}:
        return _parse_level(node, path, issues)
    if "ratio" in keys and "op" in keys and keys <= {"ratio", "op", "value", "ideal"}:
        return _parse_ratio(node, path, issues)
    if keys == {"pattern", "status"}:
        return _parse_derived(node, path, issues)
    _err(
        issues,
        path,
        "bad_expression",
        "expression must be one of all, any, not, a comparison, a band, or a pattern reference",
    )
    return None


def _parse_group(raw: object, *, path: str, issues: list[Issue], kind: str) -> Expr | None:
    if not isinstance(raw, list) or not raw:
        _err(issues, path, "empty_group", f"{kind} requires a non-empty list")
        return None
    items: list[Expr] = []
    failed = False
    for index, child in enumerate(raw):
        parsed = _parse(child, f"{path}[{index}]", issues)
        if parsed is None:
            failed = True
        else:
            items.append(parsed)
    if failed:
        return None
    if kind == "all":
        return AllOf(tuple(items))
    return AnyOf(tuple(items))


def _parse_level(node: dict[object, object], path: str, issues: list[Issue]) -> LevelCmp | None:
    level = node.get("level")
    op = node.get("op")
    if not isinstance(level, str) or not level:
        _err(issues, f"{path}.level", "bad_expression", "level must be an element symbol")
        return None
    if not isinstance(op, str) or op not in OPS:
        _err(issues, f"{path}.op", "bad_operator", f"op must be one of {', '.join(sorted(OPS))}")
        return None
    value, ideal, ok = _threshold(node, path, issues)
    if not ok:
        return None
    return LevelCmp(level=level, op=op, value=value, ideal=ideal)


def _parse_ratio(node: dict[object, object], path: str, issues: list[Issue]) -> RatioCmp | None:
    ratio = node.get("ratio")
    op = node.get("op")
    if not isinstance(ratio, str) or not ratio:
        _err(issues, f"{path}.ratio", "bad_expression", "ratio must be a ratio id")
        return None
    if not isinstance(op, str) or op not in OPS:
        _err(issues, f"{path}.op", "bad_operator", f"op must be one of {', '.join(sorted(OPS))}")
        return None
    value, ideal, ok = _threshold(node, path, issues)
    if not ok:
        return None
    return RatioCmp(ratio=ratio, op=op, value=value, ideal=ideal)


def _parse_band(node: dict[object, object], path: str, issues: list[Issue]) -> Band | None:
    level = node.get("level")
    raw = node.get("between")
    if not isinstance(level, str) or not level:
        _err(issues, f"{path}.level", "bad_expression", "level must be an element symbol")
        return None
    if not isinstance(raw, list) or len(raw) != 2:
        _err(issues, f"{path}.between", "bad_expression", "between must be [low, high]")
        return None
    low = as_decimal(raw[0])
    high = as_decimal(raw[1])
    if low is None or high is None:
        _err(issues, f"{path}.between", "bad_number", "between endpoints must be numbers")
        return None
    if low > high:
        _err(issues, f"{path}.between", "bad_expression", "between low must be <= high")
        return None
    return Band(level=level, low=low, high=high)


def _parse_derived(node: dict[object, object], path: str, issues: list[Issue]) -> Derived | None:
    pattern = node.get("pattern")
    status = node.get("status")
    if not isinstance(pattern, str) or not pattern:
        _err(issues, f"{path}.pattern", "bad_expression", "pattern must be a pattern id")
        return None
    if status not in {"present", "absent"}:
        _err(issues, f"{path}.status", "bad_expression", "status must be present or absent")
        return None
    return Derived(pattern=pattern, status=status)


def _threshold(
    node: dict[object, object], path: str, issues: list[Issue]
) -> tuple[Decimal | None, bool, bool]:
    has_value = "value" in node
    has_ideal = "ideal" in node
    if has_value == has_ideal:
        _err(
            issues,
            path,
            "bad_expression",
            "a comparison needs exactly one of value or ideal",
        )
        return None, False, False
    if has_ideal:
        if node.get("ideal") is not True:
            _err(issues, f"{path}.ideal", "bad_expression", "ideal must be true")
            return None, False, False
        return None, True, True
    value = as_decimal(node.get("value"))
    if value is None:
        _err(issues, f"{path}.value", "bad_number", "value must be a finite number")
        return None, False, False
    return value, False, True


def _err(issues: list[Issue], path: str, code: str, message: str) -> None:
    issues.append(Issue(level="error", path=path, code=code, message=message))
