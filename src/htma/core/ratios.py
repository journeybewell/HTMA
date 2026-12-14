"""Compute the ratios a rulebook declares.

Missing minerals suppress the ratio. A zero denominator is reported and does
not raise. Percentage of ideal uses the rounded ratio, so it matches the
figure a reader sees.
"""

from collections.abc import Mapping, Sequence
from decimal import Decimal

from htma.core.number import hundredths
from htma.models.issues import Issue
from htma.models.ratios import RatioSpec, RatioValue


def compute_ratios(
    minerals: Mapping[str, Decimal],
    definitions: Sequence[RatioSpec],
) -> tuple[tuple[RatioValue, ...], tuple[Issue, ...]]:
    """Return one value per definition, in definition order, plus diagnostics."""
    values: list[RatioValue] = []
    issues: list[Issue] = []
    for spec in definitions:
        numerator = minerals.get(spec.numerator)
        denominator = minerals.get(spec.denominator)
        if numerator is None or denominator is None:
            values.append(_blank(spec))
            continue
        if denominator == 0:
            issues.append(
                Issue(
                    level="warning",
                    path=f"ratios.{spec.id}",
                    code="division_by_zero",
                    message=(f"{spec.id} was not computed because {spec.denominator} is zero"),
                )
            )
            values.append(_blank(spec))
            continue
        rounded = hundredths(numerator / denominator)
        percent: Decimal | None
        if spec.ideal == 0:
            percent = None
            issues.append(
                Issue(
                    level="warning",
                    path=f"ratios.{spec.id}",
                    code="ideal_is_zero",
                    message=f"{spec.id} has an ideal of zero, so percent of ideal is omitted",
                )
            )
        else:
            percent = hundredths(rounded / spec.ideal * Decimal("100"))
        values.append(
            RatioValue(
                id=spec.id,
                value=rounded,
                ideal=spec.ideal,
                percent_of_ideal=percent,
                numerator=spec.numerator,
                denominator=spec.denominator,
            )
        )
    return tuple(values), tuple(issues)


def _blank(spec: RatioSpec) -> RatioValue:
    return RatioValue(
        id=spec.id,
        value=None,
        ideal=spec.ideal,
        percent_of_ideal=None,
        numerator=spec.numerator,
        denominator=spec.denominator,
    )
