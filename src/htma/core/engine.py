"""Evaluate a panel against an in-memory rulebook. No I/O."""

from __future__ import annotations

from collections.abc import Sequence
from decimal import Decimal
from typing import Literal

from htma._version import __version__
from htma.core.check import RulebookError, validate_rulebook
from htma.core.expr import DEFAULT_NEAR_FRACTION, Context, Tri, evaluate, evaluation_order
from htma.core.ratios import compute_ratios
from htma.models.disclaimer import current_disclaimer
from htma.models.issues import Issue
from htma.models.panel import Panel
from htma.models.results import (
    EvaluationResult,
    Evidence,
    Finding,
    NormalizedPanel,
    ReportedValue,
    RulebookRef,
)
from htma.models.rulebook import Citation, PatternRule, Rulebook

Status = Literal["present", "absent", "indeterminate"]

_STATUS: dict[Tri, Status] = {
    Tri.TRUE: "present",
    Tri.FALSE: "absent",
    Tri.INDETERMINATE: "indeterminate",
}


def run(
    panel: Panel,
    rulebook: Rulebook,
    *,
    panel_warnings: Sequence[Issue] = (),
    near_fraction: Decimal = DEFAULT_NEAR_FRACTION,
) -> EvaluationResult:
    """Evaluate every pattern. The same inputs always build the same result."""
    problems = validate_rulebook(rulebook)
    if problems:
        raise RulebookError(problems)

    levels = panel.mg_percent()
    ratio_values, ratio_issues = compute_ratios(levels, rulebook.ratios)
    ratio_map = {item.id: item.value for item in ratio_values}
    level_ideals = {item.symbol: item.value for item in rulebook.ideals}
    ratio_ideals = {item.id: item.ideal for item in rulebook.ratios}
    by_id = {item.id: item for item in rulebook.patterns}
    order = evaluation_order([(item.id, item.when) for item in rulebook.patterns])
    statuses: dict[str, str] = {}
    findings: list[Finding] = []
    ref = RulebookRef(id=rulebook.id, version=rulebook.version, content_hash=rulebook.content_hash)
    citations = {item.id: item for item in rulebook.citations}

    for pattern_id in order:
        pattern = by_id[pattern_id]
        context = Context(
            levels=levels,
            ratios=ratio_map,
            level_ideals=level_ideals,
            ratio_ideals=ratio_ideals,
            patterns=statuses,
            near_fraction=near_fraction,
        )
        tri, evidence = evaluate(pattern.when, context)
        status = _STATUS[tri]
        statuses[pattern_id] = status
        findings.append(_finding(pattern, status, evidence, ref, citations))

    diagnostics = [*panel_warnings, *ratio_issues, *_source_warnings(rulebook)]
    diagnostics.sort(key=lambda item: (item.code, item.path, item.message))
    return EvaluationResult(
        schema_version="1.0",
        engine_version=__version__,
        panel_id=panel.panel_id,
        rulebook=ref,
        normalized=_normalized(panel),
        ratios=ratio_values,
        findings=tuple(findings),
        diagnostics=tuple(diagnostics),
        disclaimer=current_disclaimer(),
    )


def _finding(
    pattern: PatternRule,
    status: Status,
    evidence: tuple[Evidence, ...],
    ref: RulebookRef,
    citations: dict[str, Citation],
) -> Finding:
    return Finding(
        pattern_id=pattern.id,
        name=pattern.name,
        status=status,
        near_threshold=any(item.near_threshold for item in evidence),
        severity=pattern.severity,
        scientific_status=pattern.scientific_status,
        description=pattern.description,
        rulebook=ref,
        evidence=evidence,
        citations=tuple(citations[citation_id] for citation_id in pattern.citations),
    )


def _normalized(panel: Panel) -> NormalizedPanel:
    minerals = dict(sorted(panel.mg_percent("mineral").items()))
    toxics = dict(sorted(panel.mg_percent("toxic").items()))
    reported = {
        item.symbol: ReportedValue(value=item.value, unit=item.unit, source_key=item.source_key)
        for item in sorted(panel.measurements, key=lambda item: item.symbol)
    }
    return NormalizedPanel(
        units="mg_percent",
        minerals=minerals,
        toxic_metals=toxics,
        reported=reported,
    )


def _source_warnings(rulebook: Rulebook) -> list[Issue]:
    warnings: list[Issue] = []
    for ideal in rulebook.ideals:
        if ideal.verification == "needs-source":
            warnings.append(
                Issue(
                    level="warning",
                    path=f"ideals.{ideal.symbol}",
                    code="needs_source",
                    message=ideal.note or f"ideal for {ideal.symbol} is marked needs-source",
                )
            )
    for spec in rulebook.ratios:
        if spec.verification == "needs-source":
            warnings.append(
                Issue(
                    level="warning",
                    path=f"ratios.{spec.id}",
                    code="needs_source",
                    message=spec.note or f"ratio {spec.id} is marked needs-source",
                )
            )
    return warnings
