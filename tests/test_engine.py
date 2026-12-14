"""Engine: evidence, determinism, and rulebook rejection."""

import time
from datetime import date
from decimal import Decimal

import pytest

from htma.core.check import RulebookError, schema_issue, validate_rulebook
from htma.core.engine import run
from htma.core.jsonutil import dumps
from htma.models.expr import AllOf, Derived, LevelCmp, RatioCmp
from htma.models.panel import Measurement, Panel
from htma.models.ratios import RatioSpec
from htma.models.rulebook import Citation, Ideal, PatternRule, Rulebook
from htma.models.units import Unit

HASH = "sha256:" + "cd" * 32


def _panel(values: dict[str, str], *, reverse: bool = False) -> Panel:
    items = [
        Measurement(
            symbol=symbol,
            source_key=symbol,
            group="mineral",
            value=Decimal(raw),
            unit=Unit.MG_PERCENT,
            mg_percent=Decimal(raw),
        )
        for symbol, raw in values.items()
    ]
    if reverse:
        items.reverse()
    return Panel(
        schema_version="1.0",
        panel_id="urn:test",
        collected_on=None,
        units=Unit.MG_PERCENT,
        lab=None,
        subject=None,
        provenance=None,
        measurements=tuple(items),
    )


def _citation() -> Citation:
    return Citation(
        id="arl-oxidation",
        title="Oxidation Types",
        publisher="Analytical Research Labs",
        url="https://arltma.com/oxidation-types/",
        accessed=date(2026, 12, 14),
        locator="Definitions Of The Oxidation Type And The Oxidation Rate",
    )


def _book(patterns: tuple[PatternRule, ...], *, ideals: tuple[Ideal, ...] = ()) -> Rulebook:
    return Rulebook(
        schema_version="1.0",
        id="arl",
        name="Analytical Research Labs",
        version="2024.1",
        effective_from=date(2024, 1, 1),
        units=Unit.MG_PERCENT,
        attribution="Test encoding of published ARL oxidation definitions",
        citations=(_citation(),),
        ideals=ideals,
        ratios=(
            RatioSpec(id="Ca_K", numerator="Ca", denominator="K", ideal=Decimal("4.00")),
            RatioSpec(id="Na_Mg", numerator="Na", denominator="Mg", ideal=Decimal("4.17")),
        ),
        patterns=patterns,
        content_hash=HASH,
    )


def _fast() -> PatternRule:
    return PatternRule(
        id="oxidation.fast",
        name="Fast Oxidation",
        category="oxidation",
        severity="notable",
        severity_basis="The source presents oxidation type as a primary classification.",
        scientific_status="framework",
        description="A calcium/potassium ratio under 4.00 with a sodium/magnesium ratio over 4.17.",
        when=AllOf(
            (
                RatioCmp("Ca_K", "lt", Decimal("4.00"), False),
                RatioCmp("Na_Mg", "gt", Decimal("4.17"), False),
            )
        ),
        citations=("arl-oxidation",),
    )


def test_fast_example_is_absent_and_output_is_deterministic() -> None:
    panel = _panel({"Ca": "32", "K": "10", "Na": "23.4", "Mg": "6"})
    # 32/10 = 3.20, 23.4/6 = 3.90. Same pair as the requirement's worked comparison.
    result = run(panel, _book((_fast(),)))
    assert result.disclaimer.version == "1.0"
    assert "not a diagnosis" in result.disclaimer.text
    finding = result.findings[0]
    assert finding.status == "absent"
    assert finding.citations[0].url == "https://arltma.com/oxidation-types/"
    assert finding.evidence[0].result is True
    assert finding.evidence[1].result is False
    assert result.ratios[0].value == Decimal("3.20")
    assert result.ratios[1].value == Decimal("3.90")
    shuffled = _panel({"Mg": "6", "Na": "23.4", "K": "10", "Ca": "32"}, reverse=True)
    again = run(shuffled, _book((_fast(),)))
    assert dumps(result) == dumps(again)
    assert dumps(result) == dumps(run(panel, _book((_fast(),))))
    assert '"result": false' in dumps(result)


def test_derived_pattern_runs_after_its_dependency() -> None:
    derived = PatternRule(
        id="meta.echo",
        name="Echo",
        category="meta",
        severity="informational",
        severity_basis="A test of derived expressions.",
        scientific_status="framework",
        description="Present when fast oxidation is present.",
        when=Derived("oxidation.fast", "present"),
        citations=("arl-oxidation",),
    )
    # Declared first on purpose. Ca/K = 2, Na/Mg = 5, so fast is present.
    panel = _panel({"Ca": "20", "K": "10", "Na": "30", "Mg": "6"})
    result = run(panel, _book((derived, _fast())))
    by_id = {item.pattern_id: item.status for item in result.findings}
    assert by_id == {"oxidation.fast": "present", "meta.echo": "present"}


def test_needs_source_is_a_visible_warning() -> None:
    book = _book(
        (_fast(),),
        ideals=(
            Ideal(
                symbol="Cu",
                value=Decimal("2.5"),
                verification="needs-source",
                note="PRD Appendix A value; primary source not located.",
            ),
        ),
    )
    result = run(_panel({"Ca": "20", "K": "10", "Na": "30", "Mg": "6"}), book)
    codes = {(item.code, item.path) for item in result.diagnostics}
    assert ("needs_source", "ideals.Cu") in codes


def test_invalid_rulebook_lists_problems() -> None:
    broken = _fast().model_copy(
        update={
            "description": "You are a fast oxidizer. Supplement with magnesium.",
            "id": "Fast",
            "category": "other",
        }
    )
    book = _book((broken,)).model_copy(update={"content_hash": "nope"})
    with pytest.raises(RulebookError) as caught:
        run(_panel({"Ca": "1"}), book)
    codes = {item.code for item in caught.value.issues}
    assert "prohibited_language" in codes
    assert "bad_id" in codes
    assert "bad_hash" in codes
    issue = schema_issue("2.0")
    assert issue is not None
    assert "Upgrade htma-patterns" in issue.message
    assert schema_issue("1.0") is None


def test_structural_rulebook_errors() -> None:
    good = _book((_fast(),))
    issues = validate_rulebook(
        good.model_copy(
            update={
                "citations": (_citation(), _citation()),
                "ideals": (
                    Ideal(
                        symbol="Ca",
                        value=Decimal("40"),
                        verification="verified",
                        citation_id="missing",
                    ),
                    Ideal(symbol="Ca", value=Decimal("41"), verification="verified"),
                    Ideal(symbol="Nope", value=Decimal("1"), verification="verified"),
                ),
                "ratios": (
                    RatioSpec(id="Ca_K", numerator="Ca", denominator="K", ideal=Decimal("4")),
                    RatioSpec(
                        id="Ca_K",
                        numerator="Xx",
                        denominator="K",
                        ideal=Decimal("4"),
                        citation_id="nope",
                    ),
                ),
            }
        )
    )
    codes = {item.code for item in issues}
    assert {"duplicate", "unknown_citation", "unknown_element"} <= codes


def test_unknown_ratio_missing_ideal_and_cycle() -> None:
    orphan = PatternRule(
        id="oxidation.fast",
        name="Fast Oxidation",
        category="oxidation",
        severity="notable",
        severity_basis="Cited.",
        scientific_status="framework",
        description="References a ratio the book does not define and an ideal it does not have.",
        when=AllOf(
            (
                RatioCmp("Zn_Cu", "gt", Decimal("1"), False),
                LevelCmp("Zn", "gt", None, True),
                Derived("oxidation.missing", "present"),
            )
        ),
        citations=("missing-citation",),
    )
    loop = PatternRule(
        id="oxidation.loop",
        name="Loop",
        category="oxidation",
        severity="informational",
        severity_basis="Cycle test.",
        scientific_status="framework",
        description="Refers to itself.",
        when=Derived("oxidation.loop", "present"),
        citations=("arl-oxidation",),
    )
    issues = validate_rulebook(_book((orphan, loop)))
    codes = {item.code for item in issues}
    expected = {"unknown_ratio", "missing_ideal", "unknown_pattern", "unknown_citation", "cycle"}
    assert expected <= codes


def test_twenty_five_patterns_stay_fast() -> None:
    patterns = []
    for index in range(25):
        patterns.append(
            PatternRule(
                id=f"level.n{index}",
                name=f"Level {index}",
                category="level",
                severity="informational",
                severity_basis="Speed fixture.",
                scientific_status="framework",
                description="Calcium above zero.",
                when=LevelCmp("Ca", "gt", Decimal("0"), False),
                citations=("arl-oxidation",),
            )
        )
    panel = _panel({"Ca": "40", "K": "10", "Na": "25", "Mg": "6"})
    book = _book(tuple(patterns))
    started = time.perf_counter()
    result = run(panel, book)
    elapsed = time.perf_counter() - started
    assert elapsed < 0.05
    assert len(result.findings) == 25
    assert all(item.status == "present" for item in result.findings)
