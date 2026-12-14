"""Text report, whole-number percents, and near-threshold margins."""

import json
from decimal import Decimal
from pathlib import Path

from typer.testing import CliRunner

from htma.cli.main import app, resolve_format
from htma.core.engine import run
from htma.core.panel import load_panel
from htma.export.html import render_html
from htma.export.text import render_text
from htma.rulebook import load_rulebook

ROOT = Path(__file__).resolve().parents[1]

runner = CliRunner()


def test_resolve_format_uses_the_terminal() -> None:
    class _TTY:
        def isatty(self) -> bool:
            return True

    class _Pipe:
        def isatty(self) -> bool:
            return False

    assert resolve_format(None, _TTY()) == "text"
    assert resolve_format(None, _Pipe()) == "json"
    assert resolve_format("fhir", _TTY()) == "fhir"


def test_text_rounds_percent_and_json_keeps_hundredths() -> None:
    panel = ROOT / "fixtures" / "panels" / "appendix_d.json"
    text = runner.invoke(app, ["evaluate", str(panel), "--format", "text"])
    raw = runner.invoke(app, ["evaluate", str(panel), "--format", "json"])
    assert text.exit_code == 0, text.stderr
    line = next(item for item in text.stdout.splitlines() if item.startswith("Na_Mg"))
    assert line.split()[3] == "66"
    payload = json.loads(raw.stdout)
    sodium = next(item for item in payload["ratios"] if item["id"] == "Na_Mg")
    assert sodium["percent_of_ideal"] == 65.95


def test_shell_margin_is_near_without_changing_status() -> None:
    panel, _ = load_panel(ROOT / "fixtures" / "panels" / "appendix_d.json")
    book = load_rulebook("arl/2024.1")
    result = run(panel, book)
    shell = next(item for item in result.findings if item.pattern_id == "structure.calcium_shell")
    assert shell.status == "absent"
    assert shell.near_threshold is True
    report = render_text(result, book)
    assert "Ca 98 is 2 below the 100 cutoff" in report
    assert "near threshold" in report
    page = render_html(result, book)
    assert "percent of ideal" in page
    assert "65.95" not in page


def test_tighter_margin_drops_the_near_flag_only() -> None:
    panel, _ = load_panel(ROOT / "fixtures" / "panels" / "appendix_d.json")
    result = run(panel, load_rulebook("arl/2024.1"), near_fraction=Decimal("0.01"))
    shell = next(item for item in result.findings if item.pattern_id == "structure.calcium_shell")
    assert shell.status == "absent"
    assert shell.near_threshold is False
