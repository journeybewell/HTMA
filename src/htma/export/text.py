"""Human-readable evaluation. Percents are whole numbers; JSON keeps hundredths."""

from decimal import ROUND_HALF_UP, Decimal

from htma.core.expr import DEFAULT_NEAR_FRACTION
from htma.models.results import EvaluationResult, Evidence
from htma.models.rulebook import Rulebook


def near_note(fraction: Decimal = DEFAULT_NEAR_FRACTION) -> str:
    """One sentence. The width is a project setting, not a published tolerance."""
    percent = format((fraction * 100).normalize(), "f")
    return (
        "Near threshold is a project convention: the measured value is within "
        f"{percent} percent of the cutoff. "
        "It is not a laboratory tolerance. Present and absent are unchanged."
    )


LITERATURE_NOTICE = (
    "Practitioner literature notes. For qualified practitioners. "
    "Each sentence is what the cited source associates with the pattern name, "
    "or a general nutritional approach that source discusses. "
    "These notes are not a diagnosis of this person and they are not "
    "individualized supplement, dose, diet, or protocol instructions. "
    "Specific doses are omitted."
)


def render_text(
    result: EvaluationResult,
    rulebook: Rulebook,
    *,
    agreement: list[str] | None = None,
    near_fraction: Decimal = DEFAULT_NEAR_FRACTION,
    literature_notes: bool = False,
) -> str:
    """Literature reading of one panel. No disease name is applied to a person."""
    lines = [result.disclaimer.text, "", _header(result), "", "Minerals (mg%)"]
    lines.append("symbol  value  ideal  percent  versus ideal  band")
    lines.extend(_mineral_lines(result, rulebook, result.normalized.minerals))
    if result.normalized.toxic_metals:
        lines.extend(["", "Toxic metals (mg%)"])
        lines.append("symbol  value  ideal  percent  versus ideal  band")
        lines.extend(_mineral_lines(result, rulebook, result.normalized.toxic_metals))
    lines.extend(["", "Ratios"])
    lines.append("ratio  measured  ideal  percent  band  meaning")
    meanings = {item.id: item for item in rulebook.ratios}
    for ratio in result.ratios:
        spec = meanings.get(ratio.id)
        band = _band(None if spec is None else spec.low, None if spec is None else spec.high)
        meaning = (
            "no meaning recorded for this ratio"
            if spec is None or not spec.meaning
            else spec.meaning
        )
        lines.append(
            f"{ratio.id}  {_num(ratio.value)}  {_num(ratio.ideal)}  "
            f"{whole_percent(ratio.percent_of_ideal)}  {band}  {meaning}".rstrip()
        )
    lines.extend(["", "Findings"])
    for finding in result.findings:
        flag = "  near threshold" if finding.near_threshold else ""
        lines.append(f"{finding.name} — {finding.status}{flag}")
        lines.append(f"  {finding.description.strip()}")
        for item in finding.evidence:
            lines.append(f"  {comparison_sentence(item)}")
        if finding.citations:
            cites = "; ".join(
                f"{cite.title} ({cite.url})" if cite.url else cite.title
                for cite in finding.citations
            )
            lines.append(f"  Sources: {cites}")
        lines.append("")
    if literature_notes:
        lines.extend(literature_lines(result, rulebook))
        lines.append("")
    if agreement:
        lines.append("Cross-rulebook agreement")
        lines.extend(agreement)
        lines.append("")
    notes = _quality_notes(result) + missing_analyte_notes(result, rulebook)
    if notes:
        lines.append("Data quality")
        lines.extend(notes)
        lines.append("")
    lines.append(near_note(near_fraction))
    return "\n".join(lines).rstrip() + "\n"


def whole_percent(value: Decimal | None) -> str:
    """Round half up to a whole percent for text and HTML."""
    if value is None:
        return "not computed"
    return format(value.quantize(Decimal("1"), rounding=ROUND_HALF_UP), "f")


def comparison_sentence(item: Evidence) -> str:
    """State the measured value against the cutoff, including the margin."""
    expr = item.expr
    if "pattern" in expr:
        return f"depends on {expr['pattern']} being {expr.get('status')} (actual {item.actual})"
    name = str(expr.get("ratio") or expr.get("level") or "value")
    if not isinstance(item.actual, Decimal) or item.cutoff is None:
        return f"{name} could not be compared"
    if "between" in expr:
        return f"{name} {_num(item.actual)} versus band {expr['between']}"
    gap = item.margin if item.margin is not None else item.actual - item.cutoff
    if gap == 0:
        place = f"{name} {_num(item.actual)} is at the {_num(item.cutoff)} cutoff"
    else:
        side = "above" if gap > 0 else "below"
        place = (
            f"{name} {_num(item.actual)} is {_num(abs(gap))} {side} the {_num(item.cutoff)} cutoff"
        )
    mark = _bool_word(item.result)
    if item.near_threshold:
        mark = f"{mark}, near threshold"
    return f"{place} ({mark})"


def agreement_lines(results: list[EvaluationResult]) -> list[str]:
    """One line per pattern: which bundled rulebooks share a status."""
    by_book: dict[str, dict[str, str]] = {}
    names: dict[str, set[str]] = {}
    for result in results:
        ref = f"{result.rulebook.id}/{result.rulebook.version}"
        by_book[ref] = {}
        for finding in result.findings:
            by_book[ref][finding.pattern_id] = finding.status
            names.setdefault(finding.pattern_id, set()).add(finding.name)
    lines: list[str] = []
    for pattern_id in sorted(names):
        groups: dict[str, list[str]] = {}
        for ref, statuses in by_book.items():
            status = statuses.get(pattern_id)
            if status is None:
                continue
            groups.setdefault(status, []).append(ref)
        parts = [f"{status} under {', '.join(refs)}" for status, refs in groups.items()]
        label = pattern_id if len(names[pattern_id]) > 1 else next(iter(names[pattern_id]))
        lines.append(f"{label} — " + "; ".join(parts))
    return lines


def _header(result: EvaluationResult) -> str:
    return (
        f"Panel {result.panel_id}. Rulebook {result.rulebook.id}/{result.rulebook.version}. "
        f"Engine {result.engine_version}."
    )


def _mineral_lines(
    result: EvaluationResult,
    rulebook: Rulebook,
    values: dict[str, Decimal],
) -> list[str]:
    ideals = {item.symbol: item.value for item in rulebook.ideals}
    rows: list[str] = []
    for symbol, value in values.items():
        ideal = ideals.get(symbol)
        percent = None if ideal in (None, 0) else (value / ideal) * Decimal("100")
        rows.append(
            f"{symbol}  {_num(value)}  {_num(ideal)}  {whole_percent(percent)}  "
            f"{_versus(value, ideal)}  no band"
        )
    return rows


def _versus(value: Decimal, ideal: Decimal | None) -> str:
    if ideal is None:
        return "no ideal"
    if value > ideal:
        return "above ideal"
    if value < ideal:
        return "below ideal"
    return "at ideal"


def _band(low: Decimal | None, high: Decimal | None) -> str:
    if low is None or high is None:
        return "no band"
    return f"{_num(low)} to {_num(high)}"


def _quality_notes(result: EvaluationResult) -> list[str]:
    notes: list[str] = []
    for item in result.diagnostics:
        if item.code == "needs_source":
            notes.append(f"needs-source {item.path}: {item.message}")
        elif item.level == "warning":
            notes.append(f"{item.code} {item.path}: {item.message}")
    missing = [
        comparison_sentence(piece)
        for finding in result.findings
        for piece in finding.evidence
        if piece.result is None and "pattern" not in piece.expr
    ]
    for line in missing:
        notes.append(f"missing comparison: {line}")
    return notes


def literature_lines(result: EvaluationResult, rulebook: Rulebook) -> list[str]:
    """Present-pattern notes, then the names of patterns that have none."""
    lines = ["Practitioner literature notes", LITERATURE_NOTICE, ""]
    by_id = {item.id: item for item in rulebook.patterns}
    citations = {item.id: item for item in rulebook.citations}
    omitted: list[str] = []
    for finding in result.findings:
        pattern = by_id.get(finding.pattern_id)
        notes = () if pattern is None else pattern.literature_notes
        if not notes:
            omitted.append(finding.name)
            continue
        if finding.status != "present":
            continue
        lines.append(finding.name)
        for note in notes:
            cite = citations.get(note.citation_id)
            lines.append(f"  {note.text.strip()}")
            if cite is not None and cite.url:
                accessed = "" if cite.accessed is None else cite.accessed.isoformat()
                lines.append(f"  Source: {cite.title} ({cite.url}), accessed {accessed}")
        lines.append("")
    listed = "; ".join(omitted) if omitted else "none"
    lines.append(f"Patterns without a verified literature note: {listed}")
    return lines


def literature_payload(result: EvaluationResult, rulebook: Rulebook) -> dict[str, object]:
    """JSON block added only when --literature-notes is set."""
    by_id = {item.id: item for item in rulebook.patterns}
    citations = {item.id: item for item in rulebook.citations}
    present: list[dict[str, object]] = []
    omitted: list[str] = []
    for finding in result.findings:
        pattern = by_id.get(finding.pattern_id)
        notes = () if pattern is None else pattern.literature_notes
        if not notes:
            omitted.append(finding.name)
            continue
        if finding.status != "present":
            continue
        rendered = []
        for note in notes:
            cite = citations.get(note.citation_id)
            rendered.append(
                {
                    "kind": note.kind,
                    "text": note.text.strip(),
                    "citation": None
                    if cite is None
                    else {
                        "id": cite.id,
                        "title": cite.title,
                        "url": cite.url,
                        "accessed": cite.accessed,
                    },
                }
            )
        present.append({"pattern_id": finding.pattern_id, "name": finding.name, "notes": rendered})
    return {
        "notice": LITERATURE_NOTICE,
        "present": present,
        "patterns_without_a_verified_note": omitted,
    }


def missing_analyte_notes(result: EvaluationResult, rulebook: Rulebook) -> list[str]:
    """Ideals the rulebook states and the panel does not measure."""
    present = set(result.normalized.minerals) | set(result.normalized.toxic_metals)
    return [
        f"missing analyte {item.symbol}: this rulebook has an ideal and the panel has no value"
        for item in rulebook.ideals
        if item.symbol not in present
    ]


def _bool_word(result: bool | None) -> str:
    if result is True:
        return "meets cutoff"
    if result is False:
        return "does not meet cutoff"
    return "indeterminate"


def _num(value: Decimal | None) -> str:
    if value is None:
        return "-"
    text = format(value, "f")
    if "." in text:
        text = text.rstrip("0").rstrip(".")
    return text
