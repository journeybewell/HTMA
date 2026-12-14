"""Self-contained HTML report. No network assets."""

from decimal import Decimal
from pathlib import Path

from jinja2 import Environment, FileSystemLoader, select_autoescape

from htma.models.results import EvaluationResult
from htma.models.rulebook import Rulebook

_ENV = Environment(
    loader=FileSystemLoader(Path(__file__).resolve().parent / "templates"),
    autoescape=select_autoescape(["html", "xml"]),
)


def render_html(result: EvaluationResult, rulebook: Rulebook | None = None) -> str:
    """Render a printable chart. Meaning is in the text, not only in color."""
    template = _ENV.get_template("report.html.j2")
    return template.render(
        result=result,
        minerals=_rows(result, rulebook, "mineral"),
        toxics=_rows(result, rulebook, "toxic"),
        present=[item for item in result.findings if item.status == "present"],
    )


def _rows(
    result: EvaluationResult,
    rulebook: Rulebook | None,
    group: str,
) -> list[dict[str, str]]:
    ideals = {}
    if rulebook is not None:
        ideals = {item.symbol: item.value for item in rulebook.ideals}
    source = result.normalized.minerals if group == "mineral" else result.normalized.toxic_metals
    rows: list[dict[str, str]] = []
    for symbol, value in source.items():
        ideal = ideals.get(symbol)
        scale = _scale(value, ideal)
        relation = _relation(value, ideal)
        rows.append(
            {
                "symbol": symbol,
                "value": format(value, "f"),
                "ideal": "" if ideal is None else format(ideal, "f"),
                "relation": relation,
                "value_pct": f"{_pct(value, scale):.1f}",
                "ideal_pct": "" if ideal is None else f"{_pct(ideal, scale):.1f}",
            }
        )
    return rows


def _scale(value: Decimal, ideal: Decimal | None) -> Decimal:
    peak = value if ideal is None else max(value, ideal)
    if peak <= 0:
        return Decimal("1")
    return peak


def _pct(value: Decimal, scale: Decimal) -> Decimal:
    if value < 0:
        return Decimal("0")
    return (value / scale) * Decimal("100")


def _relation(value: Decimal, ideal: Decimal | None) -> str:
    if ideal is None:
        return "no ideal in this rulebook"
    if value > ideal:
        return "above ideal"
    if value < ideal:
        return "below ideal"
    return "at ideal"
