"""Every expression primitive, plus the propagation rules."""

from decimal import Decimal

import pytest

from htma.core.expr import Context, Tri, evaluate, find_cycles, parse_expression
from htma.models.expr import AllOf, AnyOf, Derived, LevelCmp


def _ctx(**overrides: object) -> Context:
    base = Context(
        levels={"Ca": Decimal("50"), "K": Decimal("10")},
        ratios={"Ca_K": Decimal("5.00"), "Na_Mg": Decimal("3.90")},
        level_ideals={"Ca": Decimal("40")},
        ratio_ideals={"Ca_K": Decimal("4.00")},
        patterns={"oxidation.slow": "present", "oxidation.fast": "indeterminate"},
    )
    data = {
        "levels": base.levels,
        "ratios": base.ratios,
        "level_ideals": base.level_ideals,
        "ratio_ideals": base.ratio_ideals,
        "patterns": base.patterns,
    }
    data.update(overrides)
    return Context(**data)  # type: ignore[arg-type]


def _parse(node: object):
    expr, issues = parse_expression(node)
    assert issues == []
    assert expr is not None
    return expr


@pytest.mark.parametrize(
    ("op", "value", "expected"),
    [
        ("lt", "60", True),
        ("lte", "50", True),
        ("gt", "40", True),
        ("gte", "50", True),
        ("eq", "50", True),
        ("neq", "40", True),
        ("lt", "40", False),
        ("eq", "40", False),
    ],
)
def test_level_operators(op: str, value: str, expected: bool) -> None:
    expr = _parse({"level": "Ca", "op": op, "value": value})
    tri, evidence = evaluate(expr, _ctx())
    assert tri is (Tri.TRUE if expected else Tri.FALSE)
    assert evidence[0].result is expected
    assert evidence[0].actual == Decimal("50")
    assert evidence[0].expr["op"] == op


def test_level_against_ideal_and_missing_level() -> None:
    expr = _parse({"level": "Ca", "op": "gt", "ideal": True})
    tri, evidence = evaluate(expr, _ctx())
    assert tri is Tri.TRUE
    assert evidence[0].expr["ideal"] is True
    missing = _parse({"level": "Zn", "op": "gt", "value": "1"})
    tri, evidence = evaluate(missing, _ctx())
    assert tri is Tri.INDETERMINATE
    assert evidence[0].result is None
    assert evidence[0].actual is None


def test_ratio_comparison_matches_the_fast_oxidation_example() -> None:
    # PRD FR-4.5: Ca/K 3.2 is below 4, Na/Mg 3.9 is not above 4.17.
    expr = _parse(
        {
            "all": [
                {"ratio": "Ca_K", "op": "lt", "value": "4.00"},
                {"ratio": "Na_Mg", "op": "gt", "value": "4.17"},
            ]
        }
    )
    tri, evidence = evaluate(
        expr,
        _ctx(ratios={"Ca_K": Decimal("3.20"), "Na_Mg": Decimal("3.90")}),
    )
    assert tri is Tri.FALSE
    assert [(item.expr["ratio"], item.result) for item in evidence] == [
        ("Ca_K", True),
        ("Na_Mg", False),
    ]


def test_ratio_ideal_and_undefined_ratio() -> None:
    expr = _parse({"ratio": "Ca_K", "op": "gt", "ideal": True})
    tri, _ = evaluate(expr, _ctx())
    assert tri is Tri.TRUE
    undefined = _parse({"ratio": "Ca_K", "op": "gt", "value": "1"})
    tri, evidence = evaluate(undefined, _ctx(ratios={"Ca_K": None}))
    assert tri is Tri.INDETERMINATE
    assert evidence[0].result is None


def test_band_is_inclusive() -> None:
    expr = _parse({"level": "Ca", "between": ["40", "50"]})
    assert evaluate(expr, _ctx())[0] is Tri.TRUE
    above = _parse({"level": "Ca", "between": ["1", "49"]})
    assert evaluate(above, _ctx())[0] is Tri.FALSE
    missing = _parse({"level": "Zn", "between": ["0", "1"]})
    assert evaluate(missing, _ctx())[0] is Tri.INDETERMINATE


def test_boolean_propagation_and_not() -> None:
    ctx = _ctx()
    false_child = {"level": "Ca", "op": "lt", "value": "1"}
    true_child = {"level": "Ca", "op": "gt", "value": "1"}
    missing = {"level": "Zn", "op": "gt", "value": "1"}
    assert evaluate(_parse({"all": [true_child, true_child]}), ctx)[0] is Tri.TRUE
    assert evaluate(_parse({"all": [true_child, false_child]}), ctx)[0] is Tri.FALSE
    assert evaluate(_parse({"all": [true_child, missing]}), ctx)[0] is Tri.INDETERMINATE
    assert evaluate(_parse({"all": [false_child, missing]}), ctx)[0] is Tri.FALSE
    assert evaluate(_parse({"any": [false_child, true_child]}), ctx)[0] is Tri.TRUE
    assert evaluate(_parse({"any": [false_child, false_child]}), ctx)[0] is Tri.FALSE
    assert evaluate(_parse({"any": [false_child, missing]}), ctx)[0] is Tri.INDETERMINATE
    assert evaluate(_parse({"any": [true_child, missing]}), ctx)[0] is Tri.TRUE
    negated, evidence = evaluate(_parse({"not": true_child}), ctx)
    assert negated is Tri.FALSE
    assert evidence[0].result is True
    assert evaluate(_parse({"not": false_child}), ctx)[0] is Tri.TRUE
    assert evaluate(_parse({"not": missing}), ctx)[0] is Tri.INDETERMINATE


def test_derived_pattern() -> None:
    present = _parse({"pattern": "oxidation.slow", "status": "present"})
    assert evaluate(present, _ctx())[0] is Tri.TRUE
    absent = _parse({"pattern": "oxidation.slow", "status": "absent"})
    tri, evidence = evaluate(absent, _ctx())
    assert tri is Tri.FALSE
    assert evidence[0].actual == "present"
    assert evaluate(_parse({"pattern": "oxidation.fast", "status": "present"}), _ctx())[0] is (
        Tri.INDETERMINATE
    )
    assert evaluate(_parse({"pattern": "oxidation.other", "status": "present"}), _ctx())[0] is (
        Tri.INDETERMINATE
    )


def test_parser_rejects_closed_vocabulary_violations() -> None:
    samples = [
        ["nope"],
        {"all": []},
        {"any": "x"},
        {"level": "Ca", "op": "approx", "value": "1"},
        {"level": "Ca", "op": "gt", "value": "1", "ideal": True},
        {"level": "Ca", "op": "gt"},
        {"level": "Ca", "op": "gt", "ideal": False},
        {"level": "Ca", "op": "gt", "value": 1.2},
        {"level": "", "op": "gt", "value": "1"},
        {"ratio": "Ca_K", "op": "nope", "value": "1"},
        {"level": "Ca", "between": ["5"]},
        {"level": "Ca", "between": ["5", "1"]},
        {"level": "Ca", "between": ["a", "b"]},
        {"pattern": "oxidation.fast", "status": "maybe"},
        {"sex": "female"},
        {"not": ["nope"]},
    ]
    for node in samples:
        expr, issues = parse_expression(node)
        assert expr is None
        assert issues


def test_cycles_and_order() -> None:
    left = Derived("b", "present")
    right = Derived("a", "present")
    cycles = find_cycles([("a", left), ("b", right)])
    assert cycles
    self_ref = find_cycles([("a", Derived("a", "present"))])
    assert self_ref
    assert find_cycles([("a", LevelCmp("Ca", "gt", Decimal("1"), False))]) == []
    # Empty groups are a programmer error, not a parse result.
    with pytest.raises(ValueError):
        evaluate(AllOf(()), _ctx())
    with pytest.raises(ValueError):
        evaluate(AnyOf(()), _ctx())
