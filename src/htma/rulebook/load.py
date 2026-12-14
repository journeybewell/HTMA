"""Load rulebook YAML. This is the only layer that reads those files."""

from __future__ import annotations

import hashlib
from datetime import date, datetime
from pathlib import Path

from ruamel.yaml import YAML

from htma.core.check import schema_issue, validate_rulebook
from htma.core.expr import parse_expression
from htma.core.number import as_decimal
from htma.core.units import parse_unit
from htma.models.expr import Expr
from htma.models.issues import Issue
from htma.models.ratios import RatioSpec
from htma.models.rulebook import Citation, Ideal, LiteratureNote, PatternRule, Rulebook
from htma.models.units import Unit

_SEVERITY = {"informational", "notable", "significant"}
_STATUS = {"documented", "contested", "framework"}
_VERIFY = {"verified", "needs-source"}


def rulebook_roots() -> list[Path]:
    """Directories searched for bundled rulebooks, repo checkout first."""
    here = Path(__file__).resolve()
    roots: list[Path] = []
    checkout = here.parents[3] / "rulebooks"
    packaged = here.parents[1] / "rulebooks"
    for candidate in (checkout, packaged):
        if candidate.is_dir() and candidate not in roots:
            roots.append(candidate)
    return roots


def list_rulebooks() -> list[Path]:
    """Every bundled ``lab/version.yaml``, in stable path order."""
    found: list[Path] = []
    for root in rulebook_roots():
        found.extend(path for path in sorted(root.glob("*/*.yaml")) if path.is_file())
    return found


def resolve_rulebook(selector: str | Path) -> Path:
    """Resolve ``arl/2024.1`` or a filesystem path to a YAML file."""
    raw = Path(selector)
    if raw.suffix in {".yaml", ".yml"} and raw.is_file():
        return raw
    if raw.is_file():
        return raw
    name = selector.as_posix() if isinstance(selector, Path) else selector
    relative = Path(name)
    if relative.suffix not in {".yaml", ".yml"}:
        relative = Path(str(relative) + ".yaml")
    for root in rulebook_roots():
        candidate = root / relative
        if candidate.is_file():
            return candidate
    raise FileNotFoundError(f"no rulebook named {selector}")


def load_rulebook(selector: str | Path) -> Rulebook:
    """Load and validate one rulebook. Raises RulebookError when it is unusable."""
    from htma.core.check import RulebookError

    path = resolve_rulebook(selector)
    book, issues = read_rulebook(path)
    errors = [item for item in issues if item.level == "error"]
    if book is None or errors:
        raise RulebookError(errors or issues)
    return book


def read_rulebook(path: Path) -> tuple[Rulebook | None, list[Issue]]:
    """Parse one file. The content hash is the SHA-256 of the raw bytes."""
    try:
        payload = path.read_bytes()
    except OSError as exc:
        return None, [Issue(level="error", path="", code="unreadable", message=str(exc))]
    digest = "sha256:" + hashlib.sha256(payload).hexdigest()
    try:
        loaded: object = _yaml().load(payload.decode("utf-8"))
    except Exception as exc:
        return None, [Issue(level="error", path="", code="invalid_yaml", message=str(exc))]
    return document_to_rulebook(loaded, content_hash=digest, source=path)


def document_to_rulebook(
    data: object,
    *,
    content_hash: str,
    source: Path | None = None,
) -> tuple[Rulebook | None, list[Issue]]:
    issues: list[Issue] = []
    if not isinstance(data, dict):
        return None, [
            Issue(level="error", path="", code="not_object", message="rulebook must be a mapping")
        ]
    version = data.get("schema_version")
    gate = schema_issue(version)
    if gate is not None:
        return None, [gate]

    header = data.get("rulebook")
    if not isinstance(header, dict):
        issues.append(
            Issue(
                level="error",
                path="rulebook",
                code="not_object",
                message="rulebook header must be a mapping",
            )
        )
        header = {}
    citations = _citations(data.get("citations"), issues)
    ideals = _ideals(data.get("ideals"), issues)
    ratios = _ratios(data.get("ratios"), issues)
    patterns = _patterns(data.get("patterns"), issues)
    units = _units(header.get("units"), issues)
    effective = _date(header.get("effective_from"), "rulebook.effective_from", issues)
    identity = _text(header.get("id"), "rulebook.id", issues)
    name = _text(header.get("name"), "rulebook.name", issues)
    book_version = _text(header.get("version"), "rulebook.version", issues)
    attribution = _text(header.get("attribution"), "rulebook.attribution", issues)
    if source is not None and identity and book_version:
        expected = f"{source.parent.name}/{source.stem}"
        actual = f"{identity}/{book_version}"
        if expected != actual:
            issues.append(
                Issue(
                    level="error",
                    path="rulebook.id",
                    code="path_mismatch",
                    message=f"file path {expected} does not match declared {actual}",
                )
            )
    if (
        issues
        or units is None
        or effective is None
        or not identity
        or not name
        or not book_version
        or not attribution
    ):
        return None, issues
    if patterns is None or ideals is None or ratios is None or citations is None:
        return None, issues
    book = Rulebook(
        schema_version="1.0",
        id=identity,
        name=name,
        version=book_version,
        effective_from=effective,
        units=units,
        attribution=attribution,
        citations=tuple(citations),
        ideals=tuple(ideals),
        ratios=tuple(ratios),
        patterns=tuple(patterns),
        content_hash=content_hash,
    )
    issues.extend(validate_rulebook(book))
    if any(item.level == "error" for item in issues):
        return None, issues
    return book, issues


def _yaml() -> YAML:
    parser = YAML(typ="safe")
    return parser


def _citations(raw: object, issues: list[Issue]) -> list[Citation] | None:
    if not isinstance(raw, list):
        issues.append(
            Issue(
                level="error", path="citations", code="not_list", message="citations must be a list"
            )
        )
        return None
    built: list[Citation] = []
    failed = False
    for index, item in enumerate(raw):
        path = f"citations[{index}]"
        if not isinstance(item, dict):
            issues.append(
                Issue(
                    level="error",
                    path=path,
                    code="not_object",
                    message="citation must be a mapping",
                )
            )
            failed = True
            continue
        citation_id = _text(item.get("id"), f"{path}.id", issues)
        title = _text(item.get("title"), f"{path}.title", issues)
        if citation_id is None or title is None:
            failed = True
            continue
        built.append(
            Citation(
                id=citation_id,
                title=title,
                publisher=_optional_str(item.get("publisher")),
                url=_optional_str(item.get("url")),
                accessed=_optional_date(item.get("accessed"), f"{path}.accessed", issues),
                locator=_optional_str(item.get("locator")),
            )
        )
    if failed:
        return None
    return built


def _ideals(raw: object, issues: list[Issue]) -> list[Ideal] | None:
    if not isinstance(raw, dict):
        issues.append(
            Issue(
                level="error", path="ideals", code="not_object", message="ideals must be a mapping"
            )
        )
        return None
    built: list[Ideal] = []
    failed = False
    for symbol, value in raw.items():
        path = f"ideals.{symbol}"
        if isinstance(value, dict):
            number = as_decimal(value.get("value"))
            verification = value.get("verification", "needs-source")
            citation = value.get("citation")
            note = value.get("note")
        else:
            number = as_decimal(value)
            verification = "needs-source"
            citation = None
            note = "Bare ideal with no verification flag."
        if number is None or not isinstance(symbol, str):
            issues.append(
                Issue(
                    level="error",
                    path=path,
                    code="bad_number",
                    message="ideal value must be a number",
                )
            )
            failed = True
            continue
        if verification not in _VERIFY:
            issues.append(
                Issue(
                    level="error",
                    path=path,
                    code="bad_verification",
                    message="verification must be verified or needs-source",
                )
            )
            failed = True
            continue
        built.append(
            Ideal(
                symbol=symbol,
                value=number,
                verification=verification,
                citation_id=citation if isinstance(citation, str) else None,
                note=note if isinstance(note, str) else None,
            )
        )
    if failed:
        return None
    return built


def _ratios(raw: object, issues: list[Issue]) -> list[RatioSpec] | None:
    if not isinstance(raw, dict):
        issues.append(
            Issue(
                level="error", path="ratios", code="not_object", message="ratios must be a mapping"
            )
        )
        return None
    built: list[RatioSpec] = []
    failed = False
    for ratio_id, value in raw.items():
        path = f"ratios.{ratio_id}"
        if not isinstance(value, dict) or not isinstance(ratio_id, str):
            issues.append(
                Issue(
                    level="error", path=path, code="not_object", message="ratio must be a mapping"
                )
            )
            failed = True
            continue
        ideal = as_decimal(value.get("ideal"))
        numerator = value.get("numerator")
        denominator = value.get("denominator")
        verification = value.get("verification", "needs-source")
        if ideal is None or not isinstance(numerator, str) or not isinstance(denominator, str):
            issues.append(
                Issue(
                    level="error",
                    path=path,
                    code="bad_ratio",
                    message="ratio needs numerator, denominator, and ideal",
                )
            )
            failed = True
            continue
        if verification not in _VERIFY:
            issues.append(
                Issue(
                    level="error",
                    path=path,
                    code="bad_verification",
                    message="verification must be verified or needs-source",
                )
            )
            failed = True
            continue
        citation = value.get("citation")
        note = value.get("note")
        meaning = value.get("meaning")
        built.append(
            RatioSpec(
                id=ratio_id,
                numerator=numerator,
                denominator=denominator,
                ideal=ideal,
                low=as_decimal(value.get("low")) if "low" in value else None,
                high=as_decimal(value.get("high")) if "high" in value else None,
                meaning=meaning if isinstance(meaning, str) else None,
                verification=verification,
                citation_id=citation if isinstance(citation, str) else None,
                note=note if isinstance(note, str) else None,
            )
        )
    if failed:
        return None
    return built


def _patterns(raw: object, issues: list[Issue]) -> list[PatternRule] | None:
    if not isinstance(raw, list):
        issues.append(
            Issue(
                level="error", path="patterns", code="not_list", message="patterns must be a list"
            )
        )
        return None
    built: list[PatternRule] = []
    failed = False
    for index, item in enumerate(raw):
        path = f"patterns[{index}]"
        if not isinstance(item, dict):
            issues.append(
                Issue(
                    level="error", path=path, code="not_object", message="pattern must be a mapping"
                )
            )
            failed = True
            continue
        parsed, expr_issues = parse_expression(item.get("when"), f"{path}.when")
        issues.extend(expr_issues)
        expr: Expr | None = parsed
        severity = item.get("severity")
        status = item.get("scientific_status")
        citations = item.get("citations")
        if severity not in _SEVERITY or status not in _STATUS or not isinstance(citations, list):
            issues.append(
                Issue(
                    level="error",
                    path=path,
                    code="bad_pattern",
                    message="severity, scientific_status, or citations is invalid",
                )
            )
            failed = True
            continue
        if expr is None:
            failed = True
            continue
        text_fields = {
            "id": _text(item.get("id"), f"{path}.id", issues),
            "name": _text(item.get("name"), f"{path}.name", issues),
            "category": _text(item.get("category"), f"{path}.category", issues),
            "description": _text(item.get("description"), f"{path}.description", issues),
            "severity_basis": _text(item.get("severity_basis"), f"{path}.severity_basis", issues),
        }
        if any(value is None for value in text_fields.values()):
            failed = True
            continue
        if not all(isinstance(entry, str) for entry in citations):
            issues.append(
                Issue(
                    level="error",
                    path=f"{path}.citations",
                    code="bad_pattern",
                    message="citations must be ids",
                )
            )
            failed = True
            continue
        notes = _note_list(item.get("literature_notes"), f"{path}.literature_notes", issues)
        if notes is None:
            failed = True
            continue
        built.append(
            PatternRule(
                id=text_fields["id"] or "",
                name=text_fields["name"] or "",
                category=text_fields["category"] or "",
                severity=severity,
                severity_basis=text_fields["severity_basis"] or "",
                scientific_status=status,
                description=text_fields["description"] or "",
                when=expr,
                citations=tuple(str(entry) for entry in citations),
                literature_notes=notes,
            )
        )
    if failed:
        return None
    return built


def _note_list(raw: object, path: str, issues: list[Issue]) -> tuple[LiteratureNote, ...] | None:
    if raw is None:
        return ()
    if not isinstance(raw, list):
        issues.append(
            Issue(
                level="error",
                path=path,
                code="bad_literature_note",
                message="literature_notes must be a list",
            )
        )
        return None
    built: list[LiteratureNote] = []
    failed = False
    for index, item in enumerate(raw):
        note_path = f"{path}[{index}]"
        if not isinstance(item, dict):
            issues.append(
                Issue(
                    level="error",
                    path=note_path,
                    code="bad_literature_note",
                    message="a literature note must be a mapping",
                )
            )
            failed = True
            continue
        citation = item.get("citation")
        kind = item.get("kind")
        text = _text(item.get("text"), f"{note_path}.text", issues)
        if not isinstance(citation, str) or not citation:
            issues.append(
                Issue(
                    level="error",
                    path=note_path,
                    code="missing_citation",
                    message="every literature note requires a citation",
                )
            )
            failed = True
            continue
        if kind not in {"association", "approach"}:
            issues.append(
                Issue(
                    level="error",
                    path=note_path,
                    code="bad_literature_note",
                    message="kind must be association or approach",
                )
            )
            failed = True
        if text is None or kind not in {"association", "approach"}:
            failed = True
            continue
        built.append(LiteratureNote(citation_id=citation, kind=kind, text=text))
    if failed:
        return None
    return tuple(built)


def _units(value: object, issues: list[Issue]) -> Unit | None:
    if not isinstance(value, str):
        issues.append(
            Issue(
                level="error",
                path="rulebook.units",
                code="bad_unit",
                message="units must be a string",
            )
        )
        return None
    unit = parse_unit(value)
    if unit is None:
        issues.append(
            Issue(
                level="error",
                path="rulebook.units",
                code="bad_unit",
                message=f"unsupported units {value!r}",
            )
        )
        return None
    return unit


def _text(value: object, path: str, issues: list[Issue]) -> str | None:
    if isinstance(value, str) and value.strip():
        return value.strip()
    issues.append(
        Issue(
            level="error", path=path, code="missing", message=f"{path} must be a non-empty string"
        )
    )
    return None


def _optional_str(value: object) -> str | None:
    if isinstance(value, str) and value.strip():
        return value.strip()
    return None


def _date(value: object, path: str, issues: list[Issue]) -> date | None:
    parsed = _optional_date(value, path, issues)
    if parsed is None and not any(item.path == path for item in issues):
        issues.append(
            Issue(level="error", path=path, code="bad_date", message=f"{path} must be YYYY-MM-DD")
        )
    return parsed


def _optional_date(value: object, path: str, issues: list[Issue]) -> date | None:
    if value is None:
        return None
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    if isinstance(value, str):
        try:
            return date.fromisoformat(value)
        except ValueError:
            issues.append(
                Issue(
                    level="error", path=path, code="bad_date", message=f"{path} must be YYYY-MM-DD"
                )
            )
            return None
    issues.append(
        Issue(level="error", path=path, code="bad_date", message=f"{path} must be YYYY-MM-DD")
    )
    return None
