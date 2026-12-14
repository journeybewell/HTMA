"""Command line. Exit codes are part of the contract.

0 success
1 the panel or rulebook failed validation
2 the command line itself was wrong (Typer's own code)
3 the file or rulebook id was not found
4 the requested output format is not in this release
"""

import sys
from decimal import Decimal, InvalidOperation
from pathlib import Path

import typer

from htma.cli.codes import EXIT_NOT_FOUND, EXIT_VALIDATION
from htma.core.check import RulebookError
from htma.core.diff import compare
from htma.core.diff import render_text as render_diff
from htma.core.engine import run
from htma.core.jsonutil import dumps, dumps_data
from htma.core.panel import PanelError, load_panel
from htma.export.fhir import to_fhir
from htma.export.html import render_html
from htma.export.text import agreement_lines, literature_payload
from htma.export.text import render_text as render_report
from htma.models.issues import Issue
from htma.models.panel import Panel
from htma.models.rulebook import Rulebook
from htma.rulebook.load import list_rulebooks, load_rulebook, rulebook_roots

app = typer.Typer(
    add_completion=False,
    no_args_is_help=True,
    help=(
        "Report hair tissue mineral patterns described in published literature. "
        "This tool does not name a disease or recommend a supplement."
    ),
)


def _emit(text: str, output: Path | None) -> None:
    if output is None:
        typer.echo(text, nl=False)
        return
    output.write_text(text, encoding="utf-8")


@app.command()
def evaluate(
    panel: Path = typer.Argument(..., help="Path to a panel JSON file."),
    rulebook: str = typer.Option(
        "arl/2024.1", "--rulebook", "-r", help="Rulebook id, such as arl/2024.1."
    ),
    output_format: str | None = typer.Option(
        None, "--format", "-f", help="text, json, html, or fhir. Terminal default is text."
    ),
    output: Path | None = typer.Option(
        None, "--output", "-o", help="Write to this file instead of stdout."
    ),
    near_margin: str = typer.Option(
        "0.10",
        "--near-margin",
        help="Fraction of the cutoff called near threshold. A project convention.",
    ),
    literature_notes: bool = typer.Option(
        False,
        "--literature-notes",
        help="Add cited practitioner notes. Not a diagnosis or a protocol.",
    ),
) -> None:
    """Evaluate a panel and print the findings."""
    chosen = resolve_format(output_format, sys.stdout)
    fraction = _near_fraction(near_margin)
    if chosen not in {"text", "json", "html", "fhir"}:
        typer.echo(f"Unknown format {chosen!r}. Use text, json, html, or fhir.", err=True)
        raise typer.Exit(code=EXIT_VALIDATION)
    try:
        loaded, warnings = load_panel(panel)
        book = load_rulebook(rulebook)
    except PanelError as exc:
        for item in exc.issues:
            typer.echo(f"error  {item.path or '<panel>'}  {item.message}", err=True)
        unreadable = any(item.code == "unreadable" for item in exc.issues)
        code = EXIT_NOT_FOUND if unreadable else EXIT_VALIDATION
        raise typer.Exit(code=code) from exc
    except FileNotFoundError as exc:
        typer.echo(str(exc), err=True)
        raise typer.Exit(code=EXIT_NOT_FOUND) from exc
    except RulebookError as exc:
        for item in exc.issues:
            typer.echo(f"error  {item.path or '<rulebook>'}  {item.message}", err=True)
        raise typer.Exit(code=EXIT_VALIDATION) from exc
    result = run(loaded, book, panel_warnings=warnings, near_fraction=fraction)
    agreement = _agreement(loaded, book, fraction)
    if chosen == "html":
        text = render_html(
            result,
            book,
            agreement=agreement,
            near_fraction=fraction,
            literature_notes=literature_notes,
        )
    elif chosen == "fhir":
        text = dumps_data(to_fhir(result, loaded, book))
    elif chosen == "text":
        text = render_report(
            result,
            book,
            agreement=agreement,
            near_fraction=fraction,
            literature_notes=literature_notes,
        )
    elif literature_notes:
        data = result.model_dump(mode="python")
        data["practitioner_literature_notes"] = literature_payload(result, book)
        text = dumps_data(data)
    else:
        text = dumps(result)
    if not text.endswith("\n"):
        text += "\n"
    _emit(text, output)


@app.command()
def validate(
    path: Path = typer.Argument(..., help="A panel JSON file or a rulebook YAML file."),
    require: str = typer.Option(
        "", "--require", help="Comma-separated mineral names a panel must include."
    ),
) -> None:
    """Check a panel or a rulebook and print every problem."""
    required = tuple(part.strip() for part in require.split(",") if part.strip())
    if not path.is_file():
        typer.echo(f"not found: {path}", err=True)
        raise typer.Exit(code=EXIT_NOT_FOUND)
    if path.suffix in {".yaml", ".yml"}:
        _validate_rulebook(path)
        return
    _validate_panel(path, required)


@app.command("list-rulebooks")
def list_rulebooks_cmd() -> None:
    """List the rulebooks shipped with this install."""
    paths = list_rulebooks()
    if not paths:
        typer.echo("no rulebooks found", err=True)
        raise typer.Exit(code=EXIT_NOT_FOUND)
    for item in paths:
        book = load_rulebook(item)
        typer.echo(f"{book.reference}\t{book.name}\t{book.effective_from.isoformat()}")


@app.command()
def demo(
    output_format: str | None = typer.Option(
        None, "--format", "-f", help="text, json, html, or fhir. Terminal default is text."
    ),
    near_margin: str = typer.Option("0.10", "--near-margin"),
    literature_notes: bool = typer.Option(False, "--literature-notes"),
) -> None:
    """Evaluate the bundled Appendix D panel under arl/2024.1."""
    panel_path = _demo_panel()
    chosen = resolve_format(output_format, sys.stdout)
    fraction = _near_fraction(near_margin)
    if chosen not in {"text", "json", "html", "fhir"}:
        typer.echo(f"Unknown format {chosen!r}. Use text, json, html, or fhir.", err=True)
        raise typer.Exit(code=EXIT_VALIDATION)
    panel, warnings = load_panel(panel_path)
    book = load_rulebook("arl/2024.1")
    result = run(panel, book, panel_warnings=warnings, near_fraction=fraction)
    agreement = _agreement(panel, book, fraction)
    if chosen == "html":
        text = render_html(
            result,
            book,
            agreement=agreement,
            near_fraction=fraction,
            literature_notes=literature_notes,
        )
    elif chosen == "fhir":
        text = dumps_data(to_fhir(result, panel, book))
    elif chosen == "text":
        text = render_report(
            result,
            book,
            agreement=agreement,
            near_fraction=fraction,
            literature_notes=literature_notes,
        )
    elif literature_notes:
        data = result.model_dump(mode="python")
        data["practitioner_literature_notes"] = literature_payload(result, book)
        text = dumps_data(data)
    else:
        text = dumps(result)
    if not text.endswith("\n"):
        text += "\n"
    typer.echo(text, nl=False)


def resolve_format(requested: str | None, stream: object) -> str:
    """Text on a terminal. JSON when stdout is a pipe or a file."""
    if requested:
        return requested
    isatty = getattr(stream, "isatty", None)
    if callable(isatty) and isatty():
        return "text"
    return "json"


def _near_fraction(raw: str) -> Decimal:
    try:
        value = Decimal(raw)
    except InvalidOperation as exc:
        raise typer.BadParameter("near margin must be a decimal fraction") from exc
    if value < 0:
        raise typer.BadParameter("near margin must be zero or positive")
    return value


def _agreement(panel: Panel, selected: Rulebook, near_fraction: Decimal) -> list[str]:
    results = [
        run(panel, load_rulebook(path), near_fraction=near_fraction) for path in list_rulebooks()
    ]
    selected_ref = (selected.id, selected.version)
    known = any((item.rulebook.id, item.rulebook.version) == selected_ref for item in results)
    if not known:
        results.append(run(panel, selected, near_fraction=near_fraction))
    return agreement_lines(results)


def _demo_panel() -> Path:
    roots = rulebook_roots()
    candidates = [root.parent / "fixtures" / "panels" / "appendix_d.json" for root in roots]
    packaged = Path(__file__).resolve().parents[1] / "fixtures" / "panels" / "appendix_d.json"
    candidates.append(packaged)
    for candidate in candidates:
        if candidate.is_file():
            return candidate
    typer.echo("bundled demo panel is missing", err=True)
    raise typer.Exit(code=EXIT_NOT_FOUND)


@app.command()
def diff(
    left: str = typer.Argument(..., help="Rulebook id, such as arl/2024.1."),
    right: str = typer.Argument(..., help="Rulebook id to compare against."),
    panel: Path | None = typer.Option(
        None, "--panel", "-p", help="Also compare this panel under both rulebooks."
    ),
    output_format: str = typer.Option("text", "--format", "-f", help="text or json."),
) -> None:
    """Show ideal, threshold, logic, and presence differences between two rulebooks."""
    if output_format not in {"text", "json"}:
        typer.echo("Unknown format. Use text or json.", err=True)
        raise typer.Exit(code=EXIT_VALIDATION)
    try:
        left_book = load_rulebook(left)
        right_book = load_rulebook(right)
        loaded = None
        warnings: list[Issue] = []
        if panel is not None:
            loaded, warnings = load_panel(panel)
    except PanelError as exc:
        for item in exc.issues:
            typer.echo(f"error  {item.path or '<panel>'}  {item.message}", err=True)
        missing = any(item.code == "unreadable" for item in exc.issues)
        raise typer.Exit(code=EXIT_NOT_FOUND if missing else EXIT_VALIDATION) from exc
    except FileNotFoundError as exc:
        typer.echo(str(exc), err=True)
        raise typer.Exit(code=EXIT_NOT_FOUND) from exc
    except RulebookError as exc:
        for item in exc.issues:
            typer.echo(f"error  {item.path or '<rulebook>'}  {item.message}", err=True)
        raise typer.Exit(code=EXIT_VALIDATION) from exc
    report = compare(left_book, right_book, loaded)
    if warnings:
        for item in warnings:
            typer.echo(f"warning  {item.path}  {item.message}", err=True)
    typer.echo(dumps(report) if output_format == "json" else render_diff(report), nl=False)


def _validate_rulebook(path: Path) -> None:
    try:
        book = load_rulebook(path)
    except RulebookError as exc:
        for item in exc.issues:
            typer.echo(f"error  {item.path or '<rulebook>'}  {item.message}")
        raise typer.Exit(code=EXIT_VALIDATION) from exc
    typer.echo(f"ok  {book.reference}")
    for ideal in book.ideals:
        if ideal.verification == "needs-source":
            typer.echo(f"warning  ideals.{ideal.symbol}  {ideal.note or 'needs-source'}")
    for spec in book.ratios:
        if spec.verification == "needs-source":
            typer.echo(f"warning  ratios.{spec.id}  {spec.note or 'needs-source'}")


def _validate_panel(path: Path, required: tuple[str, ...]) -> None:
    try:
        panel, warnings = load_panel(path, required=required)
    except PanelError as exc:
        for item in exc.issues:
            typer.echo(f"error  {item.path or '<panel>'}  {item.message}")
        raise typer.Exit(code=EXIT_VALIDATION) from exc
    typer.echo(f"ok  {panel.panel_id}")
    for item in warnings:
        typer.echo(f"warning  {item.path}  {item.message}")


def main() -> None:
    """Entry point used by the console script."""
    app()
