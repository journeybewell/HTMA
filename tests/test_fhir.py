"""FHIR bundle shape and R4B model validation."""

import json
from pathlib import Path

from fhir.resources.R4B.bundle import Bundle

from htma.core.engine import run
from htma.core.jsonutil import dumps_data
from htma.core.panel import load_panel
from htma.export.fhir import to_fhir
from htma.rulebook.load import load_rulebook

ROOT = Path(__file__).resolve().parents[1]


def _bundle() -> dict[str, object]:
    panel, warnings = load_panel(ROOT / "fixtures" / "panels" / "appendix_d.json")
    book = load_rulebook("arl/2024.1")
    result = run(panel, book, panel_warnings=warnings)
    payload = json.loads(dumps_data(to_fhir(result, panel, book)))
    Bundle.model_validate(payload)
    return payload


def test_appendix_d_bundle_validates() -> None:
    bundle = _bundle()
    assert bundle["resourceType"] == "Bundle"
    assert bundle["type"] == "collection"
    resources = [entry["resource"] for entry in bundle["entry"]]
    kinds = [item["resourceType"] for item in resources]
    assert kinds[0] == "Patient"
    assert kinds[1] == "DiagnosticReport"
    assert "name" not in resources[0]
    assert resources[0]["id"] == "anonymous"
    report = resources[1]
    assert report["code"]["coding"][0]["code"] == "76770-7"
    assert report["status"] == "preliminary"
    assert "Slow Oxidation" in report["conclusion"]
    assert "not a diagnosis" in report["conclusion"]
    codes = {item["coding"][0]["code"] for item in report["conclusionCode"]}
    assert "oxidation.slow" in codes
    observations = {item["id"]: item for item in resources if item["resourceType"] == "Observation"}
    magnesium = observations["Mg"]
    assert magnesium["code"]["coding"][0] == {
        "system": "http://loinc.org",
        "code": "16172-9",
        "display": "Magnesium [Mass/mass] in Hair",
    }
    assert magnesium["valueQuantity"]["value"] == 0.04
    assert magnesium["valueQuantity"]["code"] == "mg/g"
    calcium = observations["Ca"]
    assert calcium["code"]["coding"][0]["system"].endswith("htma-analyte")
    assert calcium["code"]["coding"][0]["code"] != "50836-6"
    assert "Ideal 40" in calcium["referenceRange"][0]["text"]
