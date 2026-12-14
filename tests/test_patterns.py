"""Present and absent fixtures for every pattern in arl/2024.1."""

from decimal import Decimal
from pathlib import Path

from htma.core.engine import run
from htma.core.panel import load_panel
from htma.models.expr import AllOf, RatioCmp
from htma.rulebook.load import load_rulebook

ROOT = Path(__file__).resolve().parents[1]
BOOK = load_rulebook("arl/2024.1")


def statuses(name: str) -> dict[str, str]:
    panel, warnings = load_panel(ROOT / "fixtures" / "panels" / name)
    assert warnings == []
    result = run(panel, BOOK)
    return {item.pattern_id: item.status for item in result.findings}


def test_each_pattern_has_a_present_and_an_absent_case() -> None:
    low = statuses("four_lows.json")
    high = statuses("four_highs.json")
    shell = statuses("calcium_shell.json")
    sympathy = statuses("sympathetic.json")
    appendix = statuses("appendix_d.json")
    assert low["extremes.four_lows"] == "present"
    assert high["extremes.four_lows"] == "absent"
    assert high["extremes.four_highs"] == "present"
    assert low["extremes.four_highs"] == "absent"
    assert shell["structure.calcium_shell"] == "present"
    assert appendix["structure.calcium_shell"] == "absent"
    assert sympathy["ans.sympathetic_dominance"] == "present"
    assert appendix["ans.sympathetic_dominance"] == "absent"
    assert appendix["structure.bowl"] == "present"
    assert low["structure.bowl"] == "absent"
    # Appendix D is the worked slow-oxidation panel: shell is not above 100.
    assert appendix["oxidation.slow"] == "present"
    assert appendix["oxidation.fast"] == "absent"
    assert appendix["extremes.four_lows"] == "absent"


def test_tei_books_use_published_ratio_ideals() -> None:
    current = load_rulebook("tei/2020.1")
    older = load_rulebook("tei/1985-1993")
    fast = next(item for item in current.patterns if item.id == "oxidation.fast")
    assert isinstance(fast.when, AllOf)
    first, second = fast.when.items
    assert isinstance(first, RatioCmp) and first.value == Decimal("4.20")
    assert isinstance(second, RatioCmp) and second.value == Decimal("4.00")
    assert next(item.value for item in older.ideals if item.symbol == "Ca") == Decimal("42")
    assert next(item.value for item in older.ideals if item.symbol == "Fe") == Decimal("2.8")
    calcium = next(item for item in current.ideals if item.symbol == "Ca")
    assert calcium.verification == "needs-source"
    assert next(item.ideal for item in current.ratios if item.id == "Fe_Cu") == Decimal("0.90")
    assert next(item.ideal for item in older.ratios if item.id == "Fe_Cu") == Decimal("1.12")
