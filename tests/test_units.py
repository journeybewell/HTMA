"""Conversion factors are exact and live in one table."""

from decimal import Decimal

import pytest

from htma.core.units import (
    MASS_FRACTION_CEILING_MG_PERCENT,
    TO_MG_PERCENT,
    from_mg_percent,
    to_mg_percent,
)
from htma.models.units import Unit


def test_documented_relationships() -> None:
    assert to_mg_percent(Decimal("1"), Unit.MG_PERCENT) == Decimal("1")
    assert to_mg_percent(Decimal("10"), Unit.PPM) == Decimal("1")
    assert to_mg_percent(Decimal("0.01"), Unit.MG_PER_G) == Decimal("1")
    assert to_mg_percent(Decimal("500"), Unit.PPM) == Decimal("50")
    assert to_mg_percent(Decimal("0.50"), Unit.MG_PER_G) == Decimal("50")


def test_round_trip_is_exact() -> None:
    samples = [Decimal("40"), Decimal("1.25"), Decimal("0.04"), Decimal("1000")]
    for unit in Unit:
        for value in samples:
            canonical = to_mg_percent(value, unit)
            assert from_mg_percent(canonical, unit) == value


def test_factors_are_the_only_multipliers() -> None:
    assert set(TO_MG_PERCENT) == set(Unit)
    assert Decimal("100000") == MASS_FRACTION_CEILING_MG_PERCENT


@pytest.mark.parametrize(
    ("value", "unit", "expected"),
    [
        (Decimal("40"), Unit.MG_PERCENT, Decimal("40")),
        (Decimal("400"), Unit.PPM, Decimal("40")),
        (Decimal("0.4"), Unit.MG_PER_G, Decimal("40")),
    ],
)
def test_same_calcium_three_ways(value: Decimal, unit: Unit, expected: Decimal) -> None:
    assert to_mg_percent(value, unit) == expected
