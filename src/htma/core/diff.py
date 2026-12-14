"""Compare two rulebooks, and optionally one panel under both.

A numeric literal that moves is a threshold change. An ideal that moves is an
ideal change. A different expression shape is a logic change. A pattern that
exists on only one side is a presence change.
"""

from __future__ import annotations

from decimal import Decimal

from htma.core.engine import run
from htma.models.diff import DiffChange, DiffReport, StatusDelta
from htma.models.disclaimer import current_disclaimer
from htma.models.expr import AllOf, AnyOf, Band, Derived, Expr, LevelCmp, NotOf, RatioCmp
from htma.models.panel import Panel
from htma.models.ratios import RatioSpec
from htma.models.rulebook import Rulebook


def compare(
    left: Rulebook,
    right: Rulebook,
    panel: Panel | None = None,
) -> DiffReport:
    """Build a deterministic diff. Pattern status rows are omitted when there is no panel."""
    changes = (
        *_ideal_changes(left, right),
        *_ratio_changes(left, right),
        *_pattern_changes(left, right),
    )
    ordered = tuple(
        sorted(changes, key=lambda item: (item.kind, item.path, item.left or "", item.right or ""))
    )
    statuses: tuple[StatusDelta, ...] = ()
    panel_id = None
    if panel is not None:
        panel_id = panel.panel_id
        statuses = _status_changes(panel, left, right)
    return DiffReport(
        schema_version="1.0",
        left=left.reference,
        right=right.reference,
        panel_id=panel_id,
        changes=ordered,
        status_changes=statuses,
        disclaimer=current_disclaimer(),
    )


def render_text(report: DiffReport) -> str:
    """Human-readable diff. The disclaimer is first."""
    lines = [
        report.disclaimer.text,
        "",
        f"rulebooks\t{report.left}\t{report.right}",
    ]
    if report.panel_id is not None:
        lines.append(f"panel\t{report.panel_id}")
    lines.append("")
    for change in report.changes:
        lines.append(f"{change.kind}\t{change.path}\t{_cell(change.left)}\t{_cell(change.right)}")
    if report.status_changes:
        lines.append("")
        for row in report.status_changes:
            lines.append(
                (
                    "status\t{pid}\t{left} under {lref} ({lrule}); {right} under {rref} ({rrule})"
                ).format(
                    pid=row.pattern_id,
                    left=row.left_status or "not-in-rulebook",
                    right=row.right_status or "not-in-rulebook",
                    lref=report.left,
                    rref=report.right,
                    lrule=row.left_rule or "no rule",
                    rrule=row.right_rule or "no rule",
                )
            )
    return "\n".join(lines) + "\n"


def _cell(value: str | None) -> str:
    return value if value is not None else "-"


def _ideal_changes(left: Rulebook, right: Rulebook) -> list[DiffChange]:
    found: list[DiffChange] = []
    left_map = {item.symbol: item.value for item in left.ideals}
    right_map = {item.symbol: item.value for item in right.ideals}
    for symbol in sorted(set(left_map) | set(right_map)):
        before = left_map.get(symbol)
        after = right_map.get(symbol)
        if before == after:
            continue
        if before is None or after is None:
            found.append(
                DiffChange(
                    kind="presence",
                    path=f"ideals.{symbol}",
                    left=_num(before),
                    right=_num(after),
                )
            )
        else:
            found.append(
                DiffChange(
                    kind="ideal",
                    path=f"ideals.{symbol}",
                    left=_num(before),
                    right=_num(after),
                )
            )
    return found


def _ratio_changes(left: Rulebook, right: Rulebook) -> list[DiffChange]:
    found: list[DiffChange] = []
    left_map = {item.id: item for item in left.ratios}
    right_map = {item.id: item for item in right.ratios}
    for ratio_id in sorted(set(left_map) | set(right_map)):
        before = left_map.get(ratio_id)
        after = right_map.get(ratio_id)
        path = f"ratios.{ratio_id}"
        if before is None or after is None:
            found.append(
                DiffChange(
                    kind="presence",
                    path=path,
                    left=_ratio_label(before),
                    right=_ratio_label(after),
                )
            )
            continue
        if (before.numerator, before.denominator) != (after.numerator, after.denominator):
            found.append(
                DiffChange(
                    kind="logic",
                    path=path,
                    left=f"{before.numerator}/{before.denominator}",
                    right=f"{after.numerator}/{after.denominator}",
                )
            )
        if before.ideal != after.ideal:
            found.append(
                DiffChange(
                    kind="ideal",
                    path=path,
                    left=_num(before.ideal),
                    right=_num(after.ideal),
                )
            )
    return found


def _pattern_changes(left: Rulebook, right: Rulebook) -> list[DiffChange]:
    found: list[DiffChange] = []
    left_map = {item.id: item for item in left.patterns}
    right_map = {item.id: item for item in right.patterns}
    for pattern_id in sorted(set(left_map) | set(right_map)):
        before = left_map.get(pattern_id)
        after = right_map.get(pattern_id)
        path = f"patterns.{pattern_id}"
        if before is None or after is None:
            found.append(
                DiffChange(
                    kind="presence",
                    path=path,
                    left=None if before is None else _rule_text(before.when),
                    right=None if after is None else _rule_text(after.when),
                )
            )
            continue
        found.extend(_expr_changes(before.when, after.when, path))
    return found


def _expr_changes(left: Expr, right: Expr, path: str) -> list[DiffChange]:
    if type(left) is not type(right):
        return [_logic(path, left, right)]
    if isinstance(left, (AllOf, AnyOf)) and isinstance(right, (AllOf, AnyOf)):
        if len(left.items) != len(right.items):
            return [_logic(path, left, right)]
        found: list[DiffChange] = []
        pairs = zip(left.items, right.items, strict=True)
        for index, (child_left, child_right) in enumerate(pairs):
            found.extend(_expr_changes(child_left, child_right, f"{path}[{index}]"))
        return found
    if isinstance(left, NotOf) and isinstance(right, NotOf):
        return _expr_changes(left.item, right.item, f"{path}.not")
    if isinstance(left, RatioCmp) and isinstance(right, RatioCmp):
        return _cmp_changes(
            path,
            left.ratio,
            right.ratio,
            left.op,
            right.op,
            left.ideal,
            right.ideal,
            left.value,
            right.value,
        )
    if isinstance(left, LevelCmp) and isinstance(right, LevelCmp):
        return _cmp_changes(
            path,
            left.level,
            right.level,
            left.op,
            right.op,
            left.ideal,
            right.ideal,
            left.value,
            right.value,
        )
    if isinstance(left, Band) and isinstance(right, Band):
        if left.level != right.level:
            return [_logic(path, left, right)]
        if left.low != right.low or left.high != right.high:
            return [
                DiffChange(
                    kind="threshold",
                    path=path,
                    left=f"{_num(left.low)}..{_num(left.high)}",
                    right=f"{_num(right.low)}..{_num(right.high)}",
                )
            ]
        return []
    if isinstance(left, Derived) and isinstance(right, Derived):
        if (left.pattern, left.status) != (right.pattern, right.status):
            return [_logic(path, left, right)]
        return []
    return [_logic(path, left, right)]


def _cmp_changes(
    path: str,
    left_name: str,
    right_name: str,
    left_op: str,
    right_op: str,
    left_ideal: bool,
    right_ideal: bool,
    left_value: Decimal | None,
    right_value: Decimal | None,
) -> list[DiffChange]:
    if left_name != right_name or left_op != right_op or left_ideal != right_ideal:
        return [
            DiffChange(
                kind="logic",
                path=path,
                left=f"{left_name} {left_op} {_target(left_ideal, left_value)}",
                right=f"{right_name} {right_op} {_target(right_ideal, right_value)}",
            )
        ]
    if left_value != right_value:
        return [
            DiffChange(
                kind="threshold",
                path=path,
                left=_target(left_ideal, left_value),
                right=_target(right_ideal, right_value),
            )
        ]
    return []


def _status_changes(panel: Panel, left: Rulebook, right: Rulebook) -> tuple[StatusDelta, ...]:
    left_result = run(panel, left)
    right_result = run(panel, right)
    left_status = {item.pattern_id: item.status for item in left_result.findings}
    right_status = {item.pattern_id: item.status for item in right_result.findings}
    left_rules = {item.id: _rule_text(item.when) for item in left.patterns}
    right_rules = {item.id: _rule_text(item.when) for item in right.patterns}
    rows: list[StatusDelta] = []
    for pattern_id in sorted(set(left_status) | set(right_status)):
        before = left_status.get(pattern_id)
        after = right_status.get(pattern_id)
        if before == after:
            continue
        rows.append(
            StatusDelta(
                pattern_id=pattern_id,
                left_status=before,
                right_status=after,
                left_rule=left_rules.get(pattern_id),
                right_rule=right_rules.get(pattern_id),
            )
        )
    return tuple(rows)


def _logic(path: str, left: Expr, right: Expr) -> DiffChange:
    return DiffChange(kind="logic", path=path, left=_rule_text(left), right=_rule_text(right))


def _ratio_label(spec: RatioSpec | None) -> str | None:
    if spec is None:
        return None
    return f"{spec.numerator}/{spec.denominator}={_num(spec.ideal)}"


def _rule_text(expr: Expr) -> str:
    if isinstance(expr, AllOf):
        return "all(" + "; ".join(_rule_text(item) for item in expr.items) + ")"
    if isinstance(expr, AnyOf):
        return "any(" + "; ".join(_rule_text(item) for item in expr.items) + ")"
    if isinstance(expr, NotOf):
        return "not(" + _rule_text(expr.item) + ")"
    if isinstance(expr, RatioCmp):
        return f"{expr.ratio} {expr.op} {_target(expr.ideal, expr.value)}"
    if isinstance(expr, LevelCmp):
        return f"{expr.level} {expr.op} {_target(expr.ideal, expr.value)}"
    if isinstance(expr, Band):
        return f"{expr.level} between {_num(expr.low)} {_num(expr.high)}"
    return f"{expr.pattern} is {expr.status}"


def _target(ideal: bool, value: Decimal | None) -> str:
    if ideal:
        return "ideal"
    return _num(value) or "-"


def _num(value: Decimal | None) -> str | None:
    if value is None:
        return None
    return format(value, "f")
