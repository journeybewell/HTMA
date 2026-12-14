"""The shipped ARL rulebook: citations, oxidation calls, and the Appendix D panel."""

from decimal import Decimal
from pathlib import Path

import pytest

from htma.core.check import RulebookError
from htma.core.engine import run
from htma.core.panel import load_panel
from htma.rulebook.load import document_to_rulebook, list_rulebooks, load_rulebook, read_rulebook

ROOT = Path(__file__).resolve().parents[1]


def _statuses(name: str) -> dict[str, str]:
    panel, warnings = load_panel(ROOT / "fixtures" / "panels" / name)
    assert warnings == []
    result = run(panel, load_rulebook("arl/2024.1"))
    return {item.pattern_id: item.status for item in result.findings}


def test_arl_rulebook_loads_and_is_discoverable() -> None:
    book = load_rulebook("arl/2024.1")
    assert book.reference == "arl/2024.1"
    assert book.content_hash.startswith("sha256:")
    assert len(book.content_hash) == 7 + 64
    paths = [path.name for path in list_rulebooks()]
    assert "2024.1.yaml" in paths
    needs = {item.symbol for item in book.ideals if item.verification == "needs-source"}
    assert needs == {"Cu", "Zn", "P", "Fe", "Mn"}
    ratio_needs = {item.id for item in book.ratios if item.verification == "needs-source"}
    assert ratio_needs == {"Ca_P"}
    assert all(pattern.citations for pattern in book.patterns)
    assert {pattern.id for pattern in book.patterns} == {
        "oxidation.fast",
        "oxidation.slow",
        "oxidation.mixed",
        "extremes.four_lows",
        "extremes.four_highs",
        "structure.calcium_shell",
        "ans.sympathetic_dominance",
        "structure.bowl",
    }
    assert len(list_rulebooks()) == 3


def test_appendix_d_ratios_follow_the_rulebook() -> None:
    panel, _ = load_panel(ROOT / "fixtures" / "panels" / "appendix_d.json")
    result = run(panel, load_rulebook("arl/2024.1"))
    got = {item.id: item.value for item in result.ratios}
    assert got["Ca_Mg"] == Decimal("24.50")
    assert got["Ca_K"] == Decimal("16.33")
    assert got["Na_Mg"] == Decimal("2.75")
    assert got["Na_K"] == Decimal("1.83")
    assert got["Zn_Cu"] == Decimal("3.68")


def test_oxidation_calls_on_hand_checked_panels() -> None:
    appendix = _statuses("appendix_d.json")
    assert appendix["oxidation.fast"] == "absent"
    assert appendix["oxidation.slow"] == "present"
    assert appendix["oxidation.mixed"] == "absent"
    assert _statuses("fast.json")["oxidation.fast"] == "present"
    assert _statuses("fast.json")["oxidation.slow"] == "absent"
    assert _statuses("fast.json")["oxidation.mixed"] == "absent"
    assert _statuses("mixed_high.json")["oxidation.mixed"] == "present"
    assert _statuses("mixed_high.json")["oxidation.fast"] == "absent"
    assert _statuses("mixed_low.json")["oxidation.mixed"] == "present"
    assert _statuses("mixed_low.json")["oxidation.slow"] == "absent"
    # On the published balance points, none of the three strict definitions match.
    assert set(_statuses("boundary_equal.json").values()) == {"absent"}


def test_missing_potassium_propagates() -> None:
    panel, _ = load_panel(ROOT / "fixtures" / "panels" / "missing_potassium.json")
    result = run(panel, load_rulebook("arl/2024.1"))
    statuses = {item.pattern_id: item.status for item in result.findings}
    assert statuses["oxidation.fast"] == "absent"
    assert statuses["oxidation.slow"] == "indeterminate"
    assert statuses["oxidation.mixed"] == "indeterminate"
    slow = next(item for item in result.findings if item.pattern_id == "oxidation.slow")
    assert any(piece.result is None for piece in slow.evidence)


def test_newer_schema_is_refused() -> None:
    book, issues = document_to_rulebook(
        {"schema_version": "2.0", "rulebook": {"id": "arl"}},
        content_hash="sha256:" + "ab" * 32,
    )
    assert book is None
    assert issues[0].code == "unsupported_schema"
    assert "Upgrade htma-patterns" in issues[0].message


def test_loader_reports_each_structural_problem(tmp_path: Path) -> None:
    digest = "sha256:" + "ab" * 32
    book, issues = document_to_rulebook(["nope"], content_hash=digest)
    assert book is None
    assert issues[0].code == "not_object"

    book, issues = document_to_rulebook(
        {
            "schema_version": "1.0",
            "rulebook": {
                "id": "",
                "name": " ",
                "version": 1,
                "effective_from": "March",
                "units": "bushels",
                "attribution": "",
            },
            "citations": [
                "nope",
                {"id": "c", "title": "T", "accessed": "nope"},
                {"id": "d", "title": "U", "accessed": 3},
            ],
            "ideals": {
                "Ca": {"value": "nope", "verification": "sure"},
                "Mg": "6",
            },
            "ratios": {
                "Ca_K": "4",
                "Na_Mg": {
                    "numerator": "Na",
                    "denominator": "Mg",
                    "ideal": "nope",
                    "verification": "sure",
                },
            },
            "patterns": [
                "nope",
                {
                    "id": "oxidation.fast",
                    "name": "Fast",
                    "category": "oxidation",
                    "severity": "urgent",
                    "scientific_status": "framework",
                    "description": "A pattern.",
                    "severity_basis": "A note.",
                    "when": {"level": "Ca", "op": "gt"},
                    "citations": [1],
                },
            ],
        },
        content_hash=digest,
        source=tmp_path / "other" / "9.yaml",
    )
    assert book is None
    codes = {item.code for item in issues}
    assert "bad_unit" in codes
    assert "bad_date" in codes
    assert "missing" in codes
    assert "bad_number" in codes
    assert "bad_pattern" in codes
    assert "bad_expression" in codes

    missing = tmp_path / "absent.yaml"
    book, issues = read_rulebook(missing)
    assert book is None
    assert issues[0].code == "unreadable"


def test_unknown_selector_and_bad_yaml(tmp_path: Path) -> None:
    with pytest.raises(FileNotFoundError):
        load_rulebook("nope/0")
    path = tmp_path / "arl" / "9.9.yaml"
    path.parent.mkdir()
    path.write_text("schema_version: [", encoding="utf-8")
    with pytest.raises(RulebookError):
        load_rulebook(path)
