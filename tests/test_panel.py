"""Panel documents: every bad field is reported, and partial panels still load."""

import json
from decimal import Decimal
from pathlib import Path

import pytest

from htma.core.panel import PanelError, load_panel, validate_panel_document, validate_panel_text
from htma.models.units import Unit


def _base(**overrides: object) -> dict[str, object]:
    document: dict[str, object] = {
        "schema_version": "1.0",
        "panel_id": "urn:example:1",
        "collected_on": "2026-11-02",
        "units": "mg_percent",
        "lab": {"name": "Analytical Research Labs", "code": "arl"},
        "subject": {"sex": "female", "age_band": "40-49"},
        "minerals": {"calcium": "40", "magnesium": 6, "sodium": 25, "potassium": 10},
        "toxic_metals": {"lead": "0.12"},
        "provenance": {"source": "manual_entry", "entered_by": "practitioner"},
    }
    document.update(overrides)
    return document


def test_aliases_normalize_and_preserve_the_reported_value() -> None:
    panel, issues = validate_panel_document(_base())
    assert issues == []
    assert panel is not None
    assert panel.mg_percent("mineral")["Ca"] == Decimal("40")
    assert panel.mg_percent("mineral")["K"] == Decimal("10")
    calcium = next(item for item in panel.measurements if item.symbol == "Ca")
    assert calcium.source_key == "calcium"
    assert calcium.value == Decimal("40")
    assert calcium.unit is Unit.MG_PERCENT
    assert panel.mg_percent("toxic")["Pb"] == Decimal("0.12")
    assert panel.collected_on is not None
    assert panel.collected_on.isoformat() == "2026-11-02"


def test_missing_potassium_is_named_and_other_errors_are_kept() -> None:
    document = _base(
        minerals={"calcium": "nope", "magnesium": True},
        units="bushels",
        collected_on="November",
    )
    panel, issues = validate_panel_document(document, required=("potassium", "sodium"))
    assert panel is None
    paths = [item.path for item in issues if item.level == "error"]
    assert "minerals.potassium" in paths
    assert "minerals.sodium" in paths
    assert "minerals.calcium" in paths
    assert "minerals.magnesium" in paths
    assert "units" in paths
    assert "collected_on" in paths
    assert not any(item.code == "invalid_json" for item in issues)


def test_partial_panel_loads_without_required_list() -> None:
    document = _base(minerals={"calcium": 40})
    panel, issues = validate_panel_document(document)
    assert panel is not None
    assert issues == []
    assert set(panel.mg_percent("mineral")) == {"Ca"}


def test_negative_and_impossible_mass_warn_but_load() -> None:
    document = _base(minerals={"calcium": -1, "iron": "100001"})
    panel, issues = validate_panel_document(document)
    assert panel is not None
    codes = {item.code for item in issues}
    assert codes == {"negative_value", "above_mass_ceiling"}
    assert all(item.level == "warning" for item in issues)
    assert panel.mg_percent("mineral")["Ca"] == Decimal("-1")
    # A laboratory calcium above 1000 mg% is still under the mass ceiling.
    high, high_issues = validate_panel_document(_base(minerals={"calcium": "1001"}))
    assert high is not None
    assert high_issues == []


def test_mixed_units_require_an_annotation_on_every_value() -> None:
    mixed = _base(
        minerals={
            "calcium": 40,
            "magnesium": {"value": 60, "unit": "ppm"},
        }
    )
    panel, issues = validate_panel_document(mixed)
    assert panel is None
    assert any(item.code == "mixed_units" for item in issues)

    annotated = _base(
        minerals={
            "calcium": {"value": 40, "unit": "mg_percent"},
            "magnesium": {"value": 60, "unit": "ppm"},
        },
        toxic_metals={"lead": {"value": "1.2", "unit": "ppm"}},
    )
    ok, ok_issues = validate_panel_document(annotated)
    assert ok_issues == []
    assert ok is not None
    assert ok.mg_percent("mineral")["Mg"] == Decimal("6")


def test_unknown_fields_and_elements_are_all_listed() -> None:
    document = _base()
    document["mood"] = "calm"
    minerals = document["minerals"]
    assert isinstance(minerals, dict)
    minerals["unobtainium"] = 1
    panel, issues = validate_panel_document(document)
    assert panel is None
    paths = {item.path for item in issues}
    assert "mood" in paths
    assert "minerals.unobtainium" in paths


def test_newer_schema_version_tells_the_reader_what_to_do() -> None:
    panel, issues = validate_panel_document(_base(schema_version="2.0"))
    assert panel is None
    message = issues[0].message
    assert "2.0" in message
    assert "Upgrade htma-patterns" in message


def test_invalid_json_and_non_object() -> None:
    panel, issues = validate_panel_text("{", required=("potassium",))
    assert panel is None
    assert issues[0].code == "invalid_json"
    panel, issues = validate_panel_document([1, 2, 3])
    assert panel is None
    assert issues[0].code == "not_object"


def test_duplicate_symbol_and_null_value() -> None:
    document = _base(minerals={"Ca": 40, "calcium": 41, "potassium": None})
    panel, issues = validate_panel_document(document)
    assert panel is None
    codes = {item.code for item in issues}
    assert "duplicate" in codes
    assert "missing" in codes


def test_load_panel_round_trip(tmp_path: Path) -> None:
    path = tmp_path / "panel.json"
    path.write_text(
        json.dumps(
            _base(
                minerals={
                    "Ca": {"value": 98, "unit": "mg_percent"},
                    "Mg": {"value": 40, "unit": "ppm"},
                },
                toxic_metals={"Pb": {"value": 1, "unit": "mg_percent"}},
            )
        ),
        encoding="utf-8",
    )
    panel, warnings = load_panel(path)
    assert warnings == []
    assert panel.mg_percent("mineral")["Mg"] == Decimal("4")


def test_load_panel_keeps_warnings_and_rejects_a_missing_file(tmp_path: Path) -> None:
    path = tmp_path / "panel.json"
    path.write_text(json.dumps(_base(minerals={"calcium": -2})), encoding="utf-8")
    panel, warnings = load_panel(path)
    assert panel.mg_percent("mineral")["Ca"] == Decimal("-2")
    assert warnings[0].code == "negative_value"
    with pytest.raises(PanelError) as caught:
        load_panel(tmp_path / "missing.json")
    assert caught.value.issues[0].code == "unreadable"


def test_load_panel_raises_with_every_error(tmp_path: Path) -> None:
    path = tmp_path / "panel.json"
    path.write_text(json.dumps(_base(minerals={"calcium": "nope"}, units="nope")), encoding="utf-8")
    with pytest.raises(PanelError) as caught:
        load_panel(path, required=("potassium",))
    paths = [item.path for item in caught.value.issues]
    assert "minerals.calcium" in paths
    assert "units" in paths
    assert "minerals.potassium" in paths
    assert "minerals.potassium" in str(caught.value)


def test_bad_nested_objects() -> None:
    document = _base(lab=["arl"], subject={"weight": 70}, provenance={"source": 3}, toxic_metals=[])
    panel, issues = validate_panel_document(document)
    assert panel is None
    paths = {item.path for item in issues}
    assert "lab" in paths
    assert "subject.weight" in paths
    assert "provenance.source" in paths
    assert "toxic_metals" in paths


def test_edge_documents() -> None:
    minimal, issues = validate_panel_document(
        {"schema_version": "1.0", "panel_id": "x", "units": "ppm", "minerals": {}}
    )
    assert issues == []
    assert minimal is not None
    assert minimal.lab is None
    assert minimal.subject is None
    assert minimal.provenance is None
    assert minimal.collected_on is None

    panel, issues = validate_panel_document(
        {
            "panel_id": "",
            "units": 1,
            "minerals": [],
            "toxic_metals": None,
            "collected_on": 5,
            "lab": {"name": None},
        },
        required=("not-an-element",),
    )
    assert panel is None
    codes = {item.code for item in issues}
    assert "missing" in codes
    assert "bad_type" in codes
    assert "not_object" in codes
    assert "unknown_element" in codes

    panel, issues = validate_panel_document(
        _base(
            minerals={
                1: 2,
                "calcium": {"unit": "ppm", "note": "no"},
                "magnesium": {"value": "nope"},
                "sodium": {"value": "NaN", "unit": "ppm"},
                "potassium": 1.5,
            }
        )
    )
    assert panel is None
    assert any(item.code == "bad_key" for item in issues)
    assert any(item.code == "not_finite" for item in issues)
    assert any(item.path == "minerals.calcium.note" for item in issues)


def test_explicit_unit_matching_the_panel_is_not_mixed() -> None:
    document = _base(minerals={"calcium": {"value": "40", "unit": "mg%"}, "magnesium": 6})
    panel, issues = validate_panel_document(document)
    assert issues == []
    assert panel is not None
    assert panel.units is Unit.MG_PERCENT
