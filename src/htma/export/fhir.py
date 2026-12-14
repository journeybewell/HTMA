"""FHIR R4 bundle for one panel and its pattern findings.

LOINC codes are the mass/mass hair members of panel 76770-7, read from
https://loinc.org/76770-7 on 2026-12-14. Calcium, potassium, phosphorus, and
sulfur have no mass/mass hair code on that panel (calcium and potassium are
published there only as moles/mass; phosphorus is not listed; phosphate is a
different analyte). Those four use a project-local code. Values are milligrams
per gram, which is 0.01 times milligrams percent. LOINC's example unit for
many of these codes is ug/g; magnesium's example unit is mg/g. One mass unit
is used so the bundle does not mix scales.

Validation in CI uses fhir.resources R4B models. That package has no Pydantic
v2 FHIR R4 model set. The resources below use only elements that R4 and R4B share.
"""

from __future__ import annotations

from decimal import Decimal

from htma.models.panel import Panel
from htma.models.results import EvaluationResult
from htma.models.rulebook import Rulebook

LOINC = "http://loinc.org"
UCUM = "http://unitsofmeasure.org"
LOCAL_ANALYTE = "https://github.com/journeybewell/HTMA/CodeSystem/htma-analyte"
LOCAL_PATTERN = "https://github.com/journeybewell/HTMA/CodeSystem/htma-pattern"
PANEL_CODE = "76770-7"
PANEL_DISPLAY = "Trace elements panel - Hair"

# Mass/mass hair codes confirmed on LOINC 76770-7.
_MASS_HAIR: dict[str, tuple[str, str]] = {
    "Mg": ("16172-9", "Magnesium [Mass/mass] in Hair"),
    "Na": ("51205-3", "Sodium [Mass/mass] in Hair"),
    "Fe": ("2497-6", "Iron [Mass/mass] in Hair"),
    "Cu": ("5629-1", "Copper [Mass/mass] in Hair"),
    "Mn": ("17244-5", "Manganese [Mass/mass] in Hair"),
    "Zn": ("13652-3", "Zinc [Mass/mass] in Hair"),
    "Cr": ("5620-0", "Chromium [Mass/mass] in Hair"),
    "Se": ("29499-1", "Selenium [Mass/mass] in Hair"),
    "B": ("77178-2", "Boron [Mass/mass] in Hair"),
    "Co": ("5626-7", "Cobalt [Mass/mass] in Hair"),
    "Mo": ("5697-8", "Molybdenum [Mass/mass] in Hair"),
    "Li": ("3718-4", "Lithium [Mass/mass] in Hair"),
    "Ni": ("5701-8", "Nickel [Mass/mass] in Hair"),
    "Pb": ("5673-9", "Lead [Mass/mass] in Hair"),
    "Hg": ("5686-1", "Mercury [Mass/mass] in Hair"),
    "Cd": ("5610-1", "Cadmium [Mass/mass] in Hair"),
    "As": ("5584-8", "Arsenic [Mass/mass] in Hair"),
    "Al": ("5573-1", "Aluminum [Mass/mass] in Hair"),
}

# Why a local code is used instead of a nearby LOINC code.
_LOCAL_REASON: dict[str, str] = {
    "Ca": "LOINC 50836-6 is Calcium [Moles/mass] in Hair. This export is a mass result.",
    "K": "LOINC 50902-6 on panel 76770-7 is Potassium [Moles/mass] in Hair only.",
    "P": "Panel 76770-7 lists phosphate, not elemental phosphorus.",
    "S": "Sulfur is not a member of LOINC 76770-7.",
}

_MG_PER_G = Decimal("0.01")


def to_fhir(result: EvaluationResult, panel: Panel, rulebook: Rulebook) -> dict[str, object]:
    """Build a collection Bundle. The subject is anonymous."""
    patient = _patient(panel)
    observations = [
        _observation(symbol, value, result, rulebook) for symbol, value in _measurements(result)
    ]
    report = _report(result, panel, observations)
    return {
        "resourceType": "Bundle",
        "type": "collection",
        "entry": [
            {"resource": patient},
            {"resource": report},
            *({"resource": item} for item in observations),
        ],
    }


def _measurements(result: EvaluationResult) -> list[tuple[str, Decimal]]:
    combined = {**result.normalized.minerals, **result.normalized.toxic_metals}
    return sorted(combined.items(), key=lambda item: item[0])


def _patient(panel: Panel) -> dict[str, object]:
    patient: dict[str, object] = {
        "resourceType": "Patient",
        "id": "anonymous",
        "identifier": [
            {
                "system": "https://github.com/journeybewell/HTMA/identifier/subject",
                "value": "anonymous",
            }
        ],
    }
    sex = panel.subject.sex if panel.subject is not None else None
    if isinstance(sex, str) and sex.lower() in {"male", "female"}:
        patient["gender"] = sex.lower()
    return patient


def _observation(
    symbol: str,
    mg_percent: Decimal,
    result: EvaluationResult,
    rulebook: Rulebook,
) -> dict[str, object]:
    coding, text = _coding(symbol)
    observation: dict[str, object] = {
        "resourceType": "Observation",
        "id": symbol,
        "status": "final",
        "code": {"coding": [coding], "text": text},
        "subject": {"reference": "Patient/anonymous", "display": "anonymous"},
        "valueQuantity": {
            "value": mg_percent * _MG_PER_G,
            "unit": "mg/g",
            "system": UCUM,
            "code": "mg/g",
        },
    }
    if result.panel_id:
        observation["identifier"] = [
            {
                "system": "https://github.com/journeybewell/HTMA/identifier/panel",
                "value": result.panel_id,
            }
        ]
    ideal = next((item.value for item in rulebook.ideals if item.symbol == symbol), None)
    if ideal is not None:
        observation["referenceRange"] = [
            {"text": f"Ideal {format(ideal, 'f')} mg% under {rulebook.reference}"}
        ]
    return observation


def _coding(symbol: str) -> tuple[dict[str, str], str]:
    known = _MASS_HAIR.get(symbol)
    if known is not None:
        code, display = known
        return {"system": LOINC, "code": code, "display": display}, display
    fallback = "No mass/mass hair LOINC code was confirmed for this analyte."
    reason = _LOCAL_REASON.get(symbol, fallback)
    display = f"{symbol} [Mass/mass] in Hair"
    return {
        "system": LOCAL_ANALYTE,
        "code": f"{symbol}-mass-hair",
        "display": display,
    }, f"{display}. {reason}"


def _report(
    result: EvaluationResult,
    panel: Panel,
    observations: list[dict[str, object]],
) -> dict[str, object]:
    present = [item for item in result.findings if item.status == "present"]
    lines = [result.disclaimer.text, ""]
    if present:
        ref = f"{result.rulebook.id}/{result.rulebook.version}"
        lines.append(f"Patterns present under {ref}:")
        for finding in present:
            lines.append(f"{finding.name}: {finding.description.strip()}")
    else:
        lines.append("No pattern in this rulebook is present.")
    report: dict[str, object] = {
        "resourceType": "DiagnosticReport",
        "id": "report",
        "status": "preliminary",
        "code": {
            "coding": [{"system": LOINC, "code": PANEL_CODE, "display": PANEL_DISPLAY}],
            "text": PANEL_DISPLAY,
        },
        "subject": {"reference": "Patient/anonymous", "display": "anonymous"},
        "result": [{"reference": f"Observation/{item['id']}"} for item in observations],
        "conclusion": " ".join(lines),
        "conclusionCode": [
            {
                "coding": [
                    {
                        "system": LOCAL_PATTERN,
                        "code": finding.pattern_id,
                        "display": finding.name,
                    }
                ],
                "text": finding.name,
            }
            for finding in present
        ],
    }
    if panel.collected_on is not None:
        report["effectiveDateTime"] = panel.collected_on.isoformat()
    return report
