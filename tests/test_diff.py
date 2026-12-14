"""Rulebook diff and the same panel under two rulebooks."""

import json
from pathlib import Path

from typer.testing import CliRunner

from htma.cli.main import app
from htma.core.diff import compare, render_text
from htma.core.jsonutil import dumps
from htma.core.panel import load_panel
from htma.rulebook.load import load_rulebook

ROOT = Path(__file__).resolve().parents[1]
runner = CliRunner()


def test_ca_k_4_10_fast_oxidation_differs_by_threshold() -> None:
    panel, _ = load_panel(ROOT / "fixtures" / "panels" / "ca_k_4_10.json")
    left = load_rulebook("arl/2024.1")
    right = load_rulebook("tei/2020.1")
    report = compare(left, right, panel)
    fast = next(row for row in report.status_changes if row.pattern_id == "oxidation.fast")
    # 4.10 is not below ARL's 4.00, and it is below TEI's 4.20. Na/Mg is 5.00, above both.
    assert fast.left_status == "absent"
    assert fast.right_status == "present"
    assert fast.left_rule is not None and "4.00" in fast.left_rule
    assert fast.right_rule is not None and "4.20" in fast.right_rule
    thresholds = [
        item
        for item in report.changes
        if item.kind == "threshold" and item.path.startswith("patterns.oxidation.fast")
    ]
    assert any(item.left == "4.00" and item.right == "4.20" for item in thresholds)
    text = render_text(report)
    assert "4.00" in text and "4.20" in text
    assert "absent under arl/2024.1" in text
    assert "present under tei/2020.1" in text
    parsed = json.loads(dumps(report))
    assert parsed["disclaimer"]["version"] == "1.0"
    ideal_paths = {item["path"] for item in parsed["changes"] if item["kind"] == "ideal"}
    assert "ratios.Ca_K" in ideal_paths


def test_appendix_d_shows_the_calcium_shell_gap() -> None:
    panel, _ = load_panel(ROOT / "fixtures" / "panels" / "appendix_d.json")
    report = compare(load_rulebook("arl/2024.1"), load_rulebook("tei/2020.1"), panel)
    shell = next(
        row for row in report.status_changes if row.pattern_id == "structure.calcium_shell"
    )
    assert shell.left_status == "absent"
    assert shell.right_status is None
    assert shell.left_rule is not None
    assert "100" in shell.left_rule
    bowl = next(row for row in report.status_changes if row.pattern_id == "structure.bowl")
    assert bowl.left_status == "present"
    assert bowl.right_status is None
    assert all(row.pattern_id != "oxidation.slow" for row in report.status_changes)
    presence = next(
        item for item in report.changes if item.path == "patterns.structure.calcium_shell"
    )
    assert presence.kind == "presence"
    assert presence.right is None


def test_cli_diff_text_and_json() -> None:
    panel = str(ROOT / "fixtures" / "panels" / "ca_k_4_10.json")
    text = runner.invoke(app, ["diff", "arl/2024.1", "tei/2020.1", "--panel", panel])
    assert text.exit_code == 0, text.stderr
    assert "oxidation.fast" in text.stdout
    blob = runner.invoke(
        app,
        ["diff", "arl/2024.1", "tei/2020.1", "--panel", panel, "--format", "json"],
    )
    assert blob.exit_code == 0, blob.stderr
    assert json.loads(blob.stdout)["status_changes"]
