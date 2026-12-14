"""Hand-checked ratios from PRD Appendix D, plus missing-data behavior."""

from decimal import Decimal
from pathlib import Path

from hypothesis import given, settings
from hypothesis import strategies as st

from htma.core.panel import load_panel
from htma.core.ratios import compute_ratios
from htma.models.ratios import RatioSpec

ROOT = Path(__file__).resolve().parents[1]

APPENDIX_D = (
    RatioSpec(id="Ca_Mg", numerator="Ca", denominator="Mg", ideal=Decimal("6.67")),
    RatioSpec(id="Ca_K", numerator="Ca", denominator="K", ideal=Decimal("4.00")),
    RatioSpec(id="Na_Mg", numerator="Na", denominator="Mg", ideal=Decimal("4.17")),
    RatioSpec(id="Na_K", numerator="Na", denominator="K", ideal=Decimal("2.50")),
    RatioSpec(id="Zn_Cu", numerator="Zn", denominator="Cu", ideal=Decimal("8.00")),
)

# Checked by hand: 98/4, 98/6, 11/4, 11/6, 14/3.8, half-up to hundredths.
EXPECTED = {
    "Ca_Mg": (Decimal("24.50"), Decimal("367.32")),
    "Ca_K": (Decimal("16.33"), Decimal("408.25")),
    "Na_Mg": (Decimal("2.75"), Decimal("65.95")),
    "Na_K": (Decimal("1.83"), Decimal("73.20")),
    "Zn_Cu": (Decimal("3.68"), Decimal("46.00")),
}


def test_appendix_d_fixture_matches_the_worked_example() -> None:
    panel, warnings = load_panel(ROOT / "fixtures/panels/appendix_d.json")
    assert warnings == []
    values, issues = compute_ratios(panel.mg_percent("mineral"), APPENDIX_D)
    assert issues == ()
    assert [item.id for item in values] == [spec.id for spec in APPENDIX_D]
    for item in values:
        value, percent = EXPECTED[item.id]
        assert item.value == value
        assert item.percent_of_ideal == percent


def test_missing_mineral_suppresses_the_ratio() -> None:
    minerals = {"Ca": Decimal("40"), "K": Decimal("10")}
    specs = (
        APPENDIX_D[1],
        RatioSpec(id="Na_Mg", numerator="Na", denominator="Mg", ideal=Decimal("4.17")),
    )
    values, issues = compute_ratios(minerals, specs)
    assert issues == ()
    assert values[0].value == Decimal("4.00")
    assert values[1].value is None
    assert values[1].percent_of_ideal is None


def test_zero_denominator_and_zero_ideal_are_diagnostics() -> None:
    minerals = {"Ca": Decimal("40"), "K": Decimal("0"), "Na": Decimal("10"), "Mg": Decimal("5")}
    specs = (
        RatioSpec(id="Ca_K", numerator="Ca", denominator="K", ideal=Decimal("4")),
        RatioSpec(id="Na_Mg", numerator="Na", denominator="Mg", ideal=Decimal("0")),
    )
    values, issues = compute_ratios(minerals, specs)
    assert values[0].value is None
    assert values[1].value == Decimal("2.00")
    assert values[1].percent_of_ideal is None
    assert {item.code for item in issues} == {"division_by_zero", "ideal_is_zero"}


@settings(max_examples=40)
@given(
    minerals=st.fixed_dictionaries(
        {
            symbol: st.decimals(
                min_value=Decimal("0.10"),
                max_value=Decimal("400"),
                places=2,
                allow_nan=False,
                allow_infinity=False,
            )
            for symbol in ("Ca", "Mg", "Na", "K", "Zn", "Cu")
        }
    ),
    factor=st.decimals(
        min_value=Decimal("0.25"),
        max_value=Decimal("4"),
        places=2,
        allow_nan=False,
        allow_infinity=False,
    ),
)
def test_scaling_every_mineral_preserves_ratios(
    minerals: dict[str, Decimal], factor: Decimal
) -> None:
    base, _ = compute_ratios(minerals, APPENDIX_D)
    scaled = {symbol: value * factor for symbol, value in minerals.items()}
    again, issues = compute_ratios(scaled, APPENDIX_D)
    assert issues == ()
    assert [item.value for item in again] == [item.value for item in base]
