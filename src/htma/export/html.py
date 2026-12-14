"""Self-contained HTML report. No network assets."""

from decimal import Decimal
from pathlib import Path

from jinja2 import Environment, FileSystemLoader, select_autoescape

from htma.core.expr import DEFAULT_NEAR_FRACTION
from htma.export.text import comparison_sentence, literature_payload, near_note, whole_percent
from htma.models.results import EvaluationResult
from htma.models.rulebook import Rulebook

_ENV = Environment(
    loader=FileSystemLoader(Path(__file__).resolve().parent / "templates"),
    autoescape=select_autoescape(["html", "xml"]),
)


def render_html(
    result: EvaluationResult,
    rulebook: Rulebook | None = None,
    agreement: list[str] | None = None,
    near_fraction: Decimal = DEFAULT_NEAR_FRACTION,
    literature_notes: bool = False,
) -> str:
    """Render a printable chart. Meaning is in the text, not only in color."""
    template = _ENV.get_template("report.html.j2")
    meanings = {} if rulebook is None else {item.id: item for item in rulebook.ratios}
    ratio_rows = []
    for ratio in result.ratios:
        spec = meanings.get(ratio.id)
        low = None if spec is None else spec.low
        high = None if spec is None else spec.high
        band = "no band" if low is None or high is None else f"{low} to {high}"
        ratio_rows.append(
            {
                "id": ratio.id,
                "value": ratio.value,
                "ideal": ratio.ideal,
                "percent": whole_percent(ratio.percent_of_ideal),
                "band": band,
                "meaning": "" if spec is None or not spec.meaning else spec.meaning,
            }
        )
    findings = []
    for finding in result.findings:
        findings.append(
            {
                "name": finding.name,
                "status": finding.status,
                "near": finding.near_threshold,
                "description": finding.description.strip(),
                "lines": [comparison_sentence(item) for item in finding.evidence],
                "citations": finding.citations,
            }
        )
    return template.render(
        result=result,
        minerals=_rows(result, rulebook, "mineral"),
        toxics=_rows(result, rulebook, "toxic"),
        present=[item for item in result.findings if item.status == "present"],
        ratio_rows=ratio_rows,
        findings=findings,
        agreement=agreement or [],
        near_note=near_note(near_fraction),
        literature_block=(
            literature_payload(result, rulebook) if literature_notes and rulebook else None
        ),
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
        percent = None if ideal in (None, 0) else (value / ideal) * Decimal("100")
        rows.append(
            {
                "symbol": symbol,
                "value": format(value, "f"),
                "ideal": "" if ideal is None else format(ideal, "f"),
                "percent": whole_percent(percent),
                "relation": relation,
                "band": "no band",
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
