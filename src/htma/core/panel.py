"""Parse a panel document and collect every problem, not just the first."""

from __future__ import annotations

import json
from datetime import date
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Literal

from htma.core.elements import canonical_symbol
from htma.core.units import (
    MASS_FRACTION_CEILING_MG_PERCENT,
    parse_unit,
    to_mg_percent,
)
from htma.models.issues import Issue
from htma.models.panel import Lab, Measurement, Panel, Provenance, Subject
from htma.models.units import Unit

_TOP_REQUIRED = ("schema_version", "panel_id", "units", "minerals")
_TOP_OPTIONAL = {"collected_on", "lab", "subject", "toxic_metals", "provenance"}
_LAB_FIELDS = {"name", "code"}
_SUBJECT_FIELDS = {"sex", "age_band"}
_PROVENANCE_FIELDS = {"source", "entered_by"}


class PanelError(Exception):
    """The document is not a usable panel. `issues` holds every error."""

    def __init__(self, issues: list[Issue]) -> None:
        self.issues = issues
        detail = "; ".join(f"{item.path or '<panel>'}: {item.message}" for item in issues)
        super().__init__(detail)


def load_panel(
    source: str | Path,
    *,
    required: tuple[str, ...] = (),
) -> tuple[Panel, list[Issue]]:
    """Read a JSON panel. Raises PanelError when any error-level issue exists.

    Warning-level issues (a negative value, a mass fraction above the sample)
    are returned and do not reject the panel.
    """
    path = Path(source)
    try:
        text = path.read_text(encoding="utf-8")
    except OSError as exc:
        raise PanelError(
            [Issue(level="error", path="", code="unreadable", message=str(exc))]
        ) from exc
    panel, issues = validate_panel_text(text, required=required)
    errors = [item for item in issues if item.level == "error"]
    if panel is None or errors:
        raise PanelError(errors or issues)
    return panel, [item for item in issues if item.level == "warning"]


def validate_panel_text(
    text: str,
    *,
    required: tuple[str, ...] = (),
) -> tuple[Panel | None, list[Issue]]:
    """Validate a JSON string. JSON syntax failure is a single issue."""
    try:
        data = json.loads(text, parse_float=Decimal, parse_int=_decimal_int)
    except json.JSONDecodeError as exc:
        issue = Issue(
            level="error",
            path="",
            code="invalid_json",
            message=f"panel is not valid JSON ({exc.msg})",
        )
        return None, [issue]
    return validate_panel_document(data, required=required)


def validate_panel_document(
    data: object,
    *,
    required: tuple[str, ...] = (),
) -> tuple[Panel | None, list[Issue]]:
    """Validate a decoded document. Every offending field is reported."""
    issues: list[Issue] = []
    if not isinstance(data, dict):
        issues.append(
            Issue(
                level="error",
                path="",
                code="not_object",
                message="panel must be a JSON object",
            )
        )
        return None, issues

    for key in _TOP_REQUIRED:
        if key not in data:
            issues.append(
                Issue(
                    level="error",
                    path=key,
                    code="missing",
                    message=f"missing required field {key}",
                )
            )
    for key in data:
        if key not in _TOP_REQUIRED and key not in _TOP_OPTIONAL:
            issues.append(
                Issue(
                    level="error",
                    path=str(key),
                    code="unknown_field",
                    message=f"unknown field {key}",
                )
            )

    schema_version = _require_exact(
        data.get("schema_version", "1.0") if "schema_version" in data else None,
        path="schema_version",
        expected="1.0",
        issues=issues,
    )
    panel_id = _require_str(data.get("panel_id"), path="panel_id", issues=issues)
    panel_unit = _require_unit(data.get("units"), path="units", issues=issues)
    collected = _optional_date(data.get("collected_on"), path="collected_on", issues=issues)
    lab = _optional_object(
        data.get("lab"), path="lab", fields=_LAB_FIELDS, issues=issues, kind="lab"
    )
    subject = _optional_object(
        data.get("subject"),
        path="subject",
        fields=_SUBJECT_FIELDS,
        issues=issues,
        kind="subject",
    )
    provenance = _optional_object(
        data.get("provenance"),
        path="provenance",
        fields=_PROVENANCE_FIELDS,
        issues=issues,
        kind="provenance",
    )

    minerals_raw = data.get("minerals", {})
    toxics_raw = data.get("toxic_metals", {})
    if "minerals" in data and not isinstance(minerals_raw, dict):
        issues.append(
            Issue(
                level="error",
                path="minerals",
                code="not_object",
                message="minerals must be an object",
            )
        )
        minerals_raw = {}
    if "toxic_metals" in data and toxics_raw is not None and not isinstance(toxics_raw, dict):
        issues.append(
            Issue(
                level="error",
                path="toxic_metals",
                code="not_object",
                message="toxic_metals must be an object",
            )
        )
        toxics_raw = {}
    if toxics_raw is None:
        toxics_raw = {}

    measurements: list[Measurement] = []
    seen: dict[str, str] = {}
    annotated: list[bool] = []
    if isinstance(minerals_raw, dict):
        _read_group(
            minerals_raw,
            group="mineral",
            path_prefix="minerals",
            panel_unit=panel_unit,
            measurements=measurements,
            seen=seen,
            annotated=annotated,
            issues=issues,
        )
    if isinstance(toxics_raw, dict):
        _read_group(
            toxics_raw,
            group="toxic",
            path_prefix="toxic_metals",
            panel_unit=panel_unit,
            measurements=measurements,
            seen=seen,
            annotated=annotated,
            issues=issues,
        )

    _check_required(measurements, required, issues)
    _check_mixed_units(measurements, annotated, issues)

    if any(item.level == "error" for item in issues):
        return None, issues
    assert schema_version is not None
    assert panel_id is not None
    assert panel_unit is not None

    measurements.sort(key=lambda item: (item.group, item.symbol))
    panel = Panel(
        schema_version="1.0",
        panel_id=panel_id,
        collected_on=collected,
        units=panel_unit,
        lab=_build_lab(lab),
        subject=_build_subject(subject),
        provenance=_build_provenance(provenance),
        measurements=tuple(measurements),
    )
    return panel, issues


def _read_group(
    raw: dict[object, object],
    *,
    group: Literal["mineral", "toxic"],
    path_prefix: str,
    panel_unit: Unit | None,
    measurements: list[Measurement],
    seen: dict[str, str],
    annotated: list[bool],
    issues: list[Issue],
) -> None:
    for key, raw_value in raw.items():
        path = f"{path_prefix}.{key}"
        if not isinstance(key, str):
            issues.append(
                Issue(
                    level="error",
                    path=path_prefix,
                    code="bad_key",
                    message="analyte names must be strings",
                )
            )
            continue
        symbol = canonical_symbol(key)
        if symbol is None:
            issues.append(
                Issue(
                    level="error",
                    path=path,
                    code="unknown_element",
                    message=f"unknown element {key!r}",
                )
            )
            continue
        if symbol in seen:
            issues.append(
                Issue(
                    level="error",
                    path=path,
                    code="duplicate",
                    message=f"{symbol} is already set at {seen[symbol]}",
                )
            )
            continue
        parsed = _parse_measurement(raw_value, path=path, panel_unit=panel_unit, issues=issues)
        if parsed is None:
            continue
        value, unit, explicit = parsed
        mg = to_mg_percent(value, unit)
        _sanity(mg, path=path, issues=issues)
        seen[symbol] = path
        annotated.append(explicit)
        measurements.append(
            Measurement(
                symbol=symbol,
                source_key=key,
                group=group,
                value=value,
                unit=unit,
                mg_percent=mg,
            )
        )


def _parse_measurement(
    raw: object,
    *,
    path: str,
    panel_unit: Unit | None,
    issues: list[Issue],
) -> tuple[Decimal, Unit, bool] | None:
    """Return value, unit, and whether the value carried its own unit."""
    if raw is None:
        issues.append(Issue(level="error", path=path, code="missing", message="value is missing"))
        return None
    if isinstance(raw, dict):
        extra = set(raw) - {"value", "unit"}
        for key in sorted(str(item) for item in extra):
            issues.append(
                Issue(
                    level="error",
                    path=f"{path}.{key}",
                    code="unknown_field",
                    message=f"unknown field {key}",
                )
            )
        if "value" not in raw:
            issues.append(
                Issue(
                    level="error", path=f"{path}.value", code="missing", message="value is missing"
                )
            )
            return None
        number = _decimal(raw.get("value"), path=f"{path}.value", issues=issues)
        if "unit" not in raw:
            if number is None or panel_unit is None:
                return None
            return number, panel_unit, False
        unit = _require_unit(raw.get("unit"), path=f"{path}.unit", issues=issues)
        if number is None or unit is None:
            return None
        return number, unit, True
    number = _decimal(raw, path=path, issues=issues)
    if number is None or panel_unit is None:
        return None
    return number, panel_unit, False


def _check_required(
    measurements: list[Measurement],
    required: tuple[str, ...],
    issues: list[Issue],
) -> None:
    present = {item.symbol for item in measurements}
    for name in required:
        symbol = canonical_symbol(name)
        path = f"minerals.{name}"
        if symbol is None:
            issues.append(
                Issue(
                    level="error",
                    path=path,
                    code="unknown_element",
                    message=f"unknown required element {name!r}",
                )
            )
            continue
        if symbol not in present:
            issues.append(
                Issue(
                    level="error",
                    path=path,
                    code="missing",
                    message=f"required mineral {name} is missing",
                )
            )


def _check_mixed_units(
    measurements: list[Measurement],
    annotated: list[bool],
    issues: list[Issue],
) -> None:
    units = {item.unit for item in measurements}
    if len(units) <= 1:
        return
    if annotated and all(annotated):
        return
    issues.append(
        Issue(
            level="error",
            path="minerals",
            code="mixed_units",
            message=("values use more than one unit; give every value its own unit annotation"),
        )
    )


def _sanity(mg_percent: Decimal, *, path: str, issues: list[Issue]) -> None:
    if mg_percent < 0:
        issues.append(
            Issue(
                level="warning",
                path=path,
                code="negative_value",
                message="value is negative; kept, because the panel is still evaluated",
            )
        )
    elif mg_percent > MASS_FRACTION_CEILING_MG_PERCENT:
        issues.append(
            Issue(
                level="warning",
                path=path,
                code="above_mass_ceiling",
                message=(
                    "value exceeds 100000 mg%, which is more analyte than the hair sample "
                    "can contain; kept, because the panel is still evaluated"
                ),
            )
        )


def _require_exact(
    value: object,
    *,
    path: str,
    expected: str,
    issues: list[Issue],
) -> str | None:
    if value is None:
        return None
    if value != expected:
        issues.append(
            Issue(
                level="error",
                path=path,
                code="unsupported_version",
                message=(
                    f"schema_version {value!r} is not supported; this engine reads {expected}. "
                    "Upgrade htma-patterns or rewrite the document to schema 1.0."
                ),
            )
        )
        return None
    return expected


def _require_str(value: object, *, path: str, issues: list[Issue]) -> str | None:
    if value is None:
        return None
    if not isinstance(value, str) or not value.strip():
        issues.append(
            Issue(
                level="error",
                path=path,
                code="bad_type",
                message=f"{path} must be a non-empty string",
            )
        )
        return None
    return value


def _require_unit(value: object, *, path: str, issues: list[Issue]) -> Unit | None:
    if value is None:
        return None
    if not isinstance(value, str):
        issues.append(
            Issue(level="error", path=path, code="bad_type", message=f"{path} must be a string")
        )
        return None
    unit = parse_unit(value)
    if unit is None:
        issues.append(
            Issue(
                level="error",
                path=path,
                code="bad_unit",
                message=f"unsupported unit {value!r}; use mg_percent, ppm, or mg_per_g",
            )
        )
        return None
    return unit


def _optional_date(value: object, *, path: str, issues: list[Issue]) -> date | None:
    if value is None:
        return None
    if not isinstance(value, str):
        issues.append(
            Issue(level="error", path=path, code="bad_type", message=f"{path} must be a date")
        )
        return None
    try:
        return date.fromisoformat(value)
    except ValueError:
        issues.append(
            Issue(
                level="error",
                path=path,
                code="bad_date",
                message=f"{path} must be YYYY-MM-DD",
            )
        )
        return None


def _optional_object(
    value: object,
    *,
    path: str,
    fields: set[str],
    issues: list[Issue],
    kind: str,
) -> dict[str, str | None] | None:
    if value is None:
        return None
    if not isinstance(value, dict):
        issues.append(
            Issue(level="error", path=path, code="not_object", message=f"{kind} must be an object")
        )
        return None
    parsed: dict[str, str | None] = {}
    for key, raw in value.items():
        key_text = str(key)
        if key_text not in fields:
            issues.append(
                Issue(
                    level="error",
                    path=f"{path}.{key_text}",
                    code="unknown_field",
                    message=f"unknown field {key_text}",
                )
            )
            continue
        if raw is None:
            parsed[key_text] = None
            continue
        if not isinstance(raw, str):
            issues.append(
                Issue(
                    level="error",
                    path=f"{path}.{key_text}",
                    code="bad_type",
                    message=f"{path}.{key_text} must be a string",
                )
            )
            continue
        parsed[key_text] = raw
    return parsed


def _build_lab(data: dict[str, str | None] | None) -> Lab | None:
    if data is None:
        return None
    return Lab(name=data.get("name"), code=data.get("code"))


def _build_subject(data: dict[str, str | None] | None) -> Subject | None:
    if data is None:
        return None
    return Subject(sex=data.get("sex"), age_band=data.get("age_band"))


def _build_provenance(data: dict[str, str | None] | None) -> Provenance | None:
    if data is None:
        return None
    return Provenance(source=data.get("source"), entered_by=data.get("entered_by"))


def _decimal(value: object, *, path: str, issues: list[Issue]) -> Decimal | None:
    if isinstance(value, bool) or value is None:
        issues.append(
            Issue(level="error", path=path, code="bad_type", message=f"{path} must be a number")
        )
        return None
    if isinstance(value, Decimal):
        number = value
    elif isinstance(value, int):
        number = Decimal(value)
    elif isinstance(value, str):
        try:
            number = Decimal(value)
        except InvalidOperation:
            issues.append(
                Issue(level="error", path=path, code="bad_type", message=f"{path} must be a number")
            )
            return None
    else:
        issues.append(
            Issue(level="error", path=path, code="bad_type", message=f"{path} must be a number")
        )
        return None
    if not number.is_finite():
        issues.append(
            Issue(
                level="error",
                path=path,
                code="not_finite",
                message=f"{path} must be a finite number",
            )
        )
        return None
    return number


def _decimal_int(text: str) -> Decimal:
    return Decimal(text)
