"""Susie Sample records the lab Fast 4 reading against the two-ratio approximation."""

import json
from pathlib import Path

from htma.core.engine import run
from htma.core.panel import load_panel
from htma.export.text import render_text
from htma.rulebook import load_rulebook

ROOT = Path(__file__).resolve().parents[1]


def test_susie_golden_documents_the_lab_difference() -> None:
    golden = json.loads((ROOT / "fixtures" / "golden" / "susie_tei_difference.json").read_text())
    panel, _ = load_panel(ROOT / golden["panel"])
    assert golden["lab_stated"]["metabolic_type"] == "FAST 4"
    assert golden["lab_stated"]["sympathetic_dominance"] is True
    for reference, expected in golden["engine"].items():
        result = run(panel, load_rulebook(reference))
        got = {item.pattern_id: item.status for item in result.findings}
        assert got == expected
    book = load_rulebook("tei/2020.1")
    report = render_text(run(panel, book), book)
    assert "not Trace Elements Fast 1-4" in report
    assert "Slow oxidation (two-ratio approximation) — present" in report
    assert "Toxic metals" in report
    assert "As" in report
    assert "no band" not in report.split("Ratios", 1)[1].split("Findings", 1)[0]
    assert "needs-source" in report
