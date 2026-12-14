"""Optional practitioner literature notes stay cited and off by default."""

import json
from pathlib import Path

from typer.testing import CliRunner

from htma.cli.main import app
from htma.core.check import validate_rulebook
from htma.models.rulebook import LiteratureNote
from htma.rulebook.load import load_rulebook, read_rulebook

ROOT = Path(__file__).resolve().parents[1]
runner = CliRunner()
PANEL = ROOT / "fixtures" / "panels" / "appendix_d.json"


def test_arl_notes_are_cited_and_tei_patterns_are_skipped() -> None:
    book = load_rulebook("arl/2024.1")
    assert validate_rulebook(book) == []
    for pattern in book.patterns:
        assert pattern.literature_notes
        assert {note.kind for note in pattern.literature_notes} == {"association", "approach"}
    tei = load_rulebook("tei/2020.1")
    assert all(not pattern.literature_notes for pattern in tei.patterns)


def test_flag_adds_notes_to_text_and_json_and_stays_off_by_default() -> None:
    plain = runner.invoke(app, ["evaluate", str(PANEL), "--format", "json"])
    text = runner.invoke(app, ["evaluate", str(PANEL), "--format", "text", "--literature-notes"])
    raw = runner.invoke(app, ["evaluate", str(PANEL), "--format", "json", "--literature-notes"])
    assert "practitioner_literature_notes" not in plain.stdout
    assert "Practitioner literature notes" not in plain.stdout
    assert text.exit_code == 0, text.stderr
    assert "not a diagnosis of this person" in text.stdout
    assert "ARL literature describes slow oxidation" in text.stdout
    assert "Wilson literature describes a bowl" in text.stdout
    assert "Patterns without a verified literature note: none" in text.stdout
    payload = json.loads(raw.stdout)
    names = [item["name"] for item in payload["practitioner_literature_notes"]["present"]]
    assert names == ["Slow Oxidation", "Bowl Pattern"]
    note = payload["practitioner_literature_notes"]["present"][0]["notes"][0]
    assert note["citation"]["url"] == "https://arltma.com/oxidation-types/"
    assert note["citation"]["accessed"] == "2026-12-14"


def test_tei_report_lists_the_patterns_without_notes() -> None:
    panel = ROOT / "fixtures" / "panels" / "susie_sample_tei.json"
    text = runner.invoke(
        app,
        ["evaluate", str(panel), "-r", "tei/2020.1", "--format", "text", "--literature-notes"],
    )
    assert text.exit_code == 0, text.stderr
    omitted = text.stdout.split("Patterns without a verified literature note: ", 1)[1]
    assert "Fast oxidation (two-ratio approximation)" in omitted
    assert "Slow oxidation (two-ratio approximation)" in omitted
    assert "Mixed oxidation (two-ratio approximation)" in omitted


def test_a_note_without_a_citation_is_rejected(tmp_path: Path) -> None:
    raw = (ROOT / "rulebooks" / "arl" / "2024.1.yaml").read_text()
    broken = raw.replace(
        "      - citation: wilson-bowl\n        kind: approach",
        "      - kind: approach",
        1,
    )
    path = tmp_path / "broken.yaml"
    path.write_text(broken)
    _book, issues = read_rulebook(path)
    assert any(item.code == "missing_citation" for item in issues)


def test_bad_frame_and_prohibited_language_are_rejected() -> None:
    book = load_rulebook("arl/2024.1")
    pattern = book.patterns[0]
    banned = pattern.model_copy(
        update={
            "literature_notes": (
                LiteratureNote(
                    citation_id="arl-oxidation",
                    kind="approach",
                    text="ARL literature discusses a supplement for this pattern.",
                ),
            )
        }
    )
    unframed = pattern.model_copy(
        update={
            "literature_notes": (
                LiteratureNote(
                    citation_id="arl-oxidation",
                    kind="association",
                    text="This pattern means fast oxidation.",
                ),
            )
        }
    )
    banned_book = book.model_copy(update={"patterns": (banned, *book.patterns[1:])})
    unframed_book = book.model_copy(update={"patterns": (unframed, *book.patterns[1:])})
    assert any(item.code == "prohibited_language" for item in validate_rulebook(banned_book))
    assert any(item.code == "bad_literature_note" for item in validate_rulebook(unframed_book))
