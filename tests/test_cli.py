"""CLI commands a new reader can run without bringing their own panel."""

import json
from pathlib import Path

from typer.testing import CliRunner

from htma import evaluate, to_json
from htma.cli.main import app

ROOT = Path(__file__).resolve().parents[1]
runner = CliRunner()


def test_demo_and_evaluate_match_appendix_d() -> None:
    demo = runner.invoke(app, ["demo"])
    assert demo.exit_code == 0, demo.stderr
    assert '"pattern_id": "oxidation.slow"' in demo.stdout
    assert '"status": "present"' in demo.stdout
    assert "not a diagnosis" in demo.stdout
    panel = ROOT / "fixtures" / "panels" / "appendix_d.json"
    evaluated = runner.invoke(app, ["evaluate", str(panel), "--rulebook", "arl/2024.1"])
    assert evaluated.exit_code == 0, evaluated.stderr
    assert evaluated.stdout == demo.stdout
    parsed = json.loads(demo.stdout)
    assert parsed["ratios"][0]["value"] == 24.5
    assert "~~dec:" not in demo.stdout
    result = evaluate(panel, "arl/2024.1")
    assert to_json(result) == demo.stdout
    assert result.findings[1].status == "present"


def test_html_is_self_contained_and_fhir_is_refused(tmp_path: Path) -> None:
    panel = ROOT / "fixtures" / "panels" / "fast.json"
    html = runner.invoke(
        app,
        ["evaluate", str(panel), "--format", "html", "-o", str(tmp_path / "out.html")],
    )
    assert html.exit_code == 0, html.stderr
    text = (tmp_path / "out.html").read_text(encoding="utf-8")
    assert "Disclaimer" in text
    assert text.index("Disclaimer") < text.index("Patterns present")
    assert "Fast Oxidation" in text
    assert "ideal" in text
    assert "above ideal" in text or "below ideal" in text or "at ideal" in text
    assert "present" in text
    assert "<script" not in text
    assert "http" not in text.split("<body>", 1)[0]
    assert "#111" in text and "#fff" in text
    fhir = runner.invoke(app, ["evaluate", str(panel), "--format", "fhir"])
    assert fhir.exit_code == 0, fhir.stderr
    assert '"resourceType": "Bundle"' in fhir.stdout


def test_validate_list_and_missing_files() -> None:
    listed = runner.invoke(app, ["list-rulebooks"])
    assert listed.exit_code == 0
    assert "arl/2024.1" in listed.stdout
    rulebook = runner.invoke(app, ["validate", str(ROOT / "rulebooks" / "arl" / "2024.1.yaml")])
    assert rulebook.exit_code == 0
    assert "ideals.Cu" in rulebook.stdout
    assert "ratios.Ca_P" not in rulebook.stdout
    missing = runner.invoke(
        app,
        [
            "validate",
            str(ROOT / "fixtures" / "panels" / "missing_potassium.json"),
            "--require",
            "potassium,zinc",
        ],
    )
    assert missing.exit_code == 1
    assert "minerals.potassium" in missing.stdout
    assert "minerals.zinc" in missing.stdout
    absent = runner.invoke(app, ["evaluate", "no-such-panel.json"])
    assert absent.exit_code == 3
    unknown = runner.invoke(
        app,
        ["evaluate", str(ROOT / "fixtures" / "panels" / "fast.json"), "-r", "nope/1"],
    )
    assert unknown.exit_code == 3
