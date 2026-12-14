"""Invariants from the requirements: scale, extra minerals, and input order."""

import json
from decimal import Decimal
from pathlib import Path

from hypothesis import given, settings
from hypothesis import strategies as st

from htma import to_json
from htma.core.engine import run
from htma.core.panel import validate_panel_document
from htma.models.panel import Measurement
from htma.models.units import Unit
from htma.rulebook.load import load_rulebook

ROOT = Path(__file__).resolve().parents[1]
BOOK = load_rulebook("arl/2024.1")
RATIO_PATTERNS = (
    "oxidation.fast",
    "oxidation.slow",
    "oxidation.mixed",
    "structure.bowl",
    "ans.sympathetic_dominance",
)


def _appendix():
    document = json.loads((ROOT / "fixtures" / "panels" / "appendix_d.json").read_text())
    panel, issues = validate_panel_document(document)
    assert panel is not None and not any(item.level == "error" for item in issues)
    return document, panel


def _ratio_status(panel) -> dict[str, str]:
    result = run(panel, BOOK)
    chosen = (item for item in result.findings if item.pattern_id in RATIO_PATTERNS)
    return {item.pattern_id: item.status for item in chosen}


@settings(max_examples=25)
@given(
    factor=st.decimals(
        min_value=Decimal("0.25"),
        max_value=Decimal("4"),
        places=2,
        allow_nan=False,
        allow_infinity=False,
    )
)
def test_scaling_preserves_ratio_patterns(factor: Decimal) -> None:
    _, panel = _appendix()
    scaled = tuple(
        Measurement(
            symbol=item.symbol,
            source_key=item.source_key,
            group=item.group,
            value=item.value * factor,
            unit=item.unit,
            mg_percent=item.mg_percent * factor,
        )
        for item in panel.measurements
    )
    again = panel.model_copy(update={"measurements": scaled})
    assert _ratio_status(again) == _ratio_status(panel)


def test_adding_iron_does_not_remove_a_finding() -> None:
    _, panel = _appendix()
    before = {item.pattern_id: item.status for item in run(panel, BOOK).findings}
    extra = Measurement(
        symbol="Fe",
        source_key="Fe",
        group="mineral",
        value=Decimal("1.0"),
        unit=Unit.MG_PERCENT,
        mg_percent=Decimal("1.0"),
    )
    after_panel = panel.model_copy(update={"measurements": (*panel.measurements, extra)})
    after = {item.pattern_id: item.status for item in run(after_panel, BOOK).findings}
    for pattern_id, status in before.items():
        if status == "present":
            assert after[pattern_id] == "present"


def test_mineral_key_order_does_not_change_the_json() -> None:
    document, _ = _appendix()
    minerals = document["minerals"]
    flipped = {key: minerals[key] for key in reversed(list(minerals))}
    document["minerals"] = flipped
    panel, issues = validate_panel_document(document)
    assert panel is not None and not any(item.level == "error" for item in issues)
    original, _ = validate_panel_document(
        json.loads((ROOT / "fixtures" / "panels" / "appendix_d.json").read_text())
    )
    assert original is not None
    assert to_json(run(panel, BOOK)) == to_json(run(original, BOOK))
