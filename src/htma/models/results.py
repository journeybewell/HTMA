"""Evaluation output. Field order is the order JSON emits."""

from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, ConfigDict

from htma.models.disclaimer import Disclaimer
from htma.models.issues import Issue
from htma.models.ratios import RatioValue
from htma.models.rulebook import Citation
from htma.models.units import Unit

Payload = Decimal | str | bool | list[Decimal] | None
Status = Literal["present", "absent", "indeterminate"]
Severity = Literal["informational", "notable", "significant"]
ScientificStatus = Literal["documented", "contested", "framework"]


class Evidence(BaseModel):
    """One primitive comparison. `result` is null when the comparison is indeterminate."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    expr: dict[str, Payload]
    actual: Decimal | str | None
    result: bool | None
    cutoff: Decimal | None = None
    margin: Decimal | None = None
    near_threshold: bool = False


class RulebookRef(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")

    id: str
    version: str
    content_hash: str


class ReportedValue(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")

    value: Decimal
    unit: Unit
    source_key: str


class NormalizedPanel(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")

    units: Literal["mg_percent"]
    minerals: dict[str, Decimal]
    toxic_metals: dict[str, Decimal]
    reported: dict[str, ReportedValue]


class Finding(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")

    pattern_id: str
    name: str
    status: Status
    near_threshold: bool = False
    severity: Severity
    scientific_status: ScientificStatus
    description: str
    rulebook: RulebookRef
    evidence: tuple[Evidence, ...]
    citations: tuple[Citation, ...]


class EvaluationResult(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")

    schema_version: Literal["1.0"]
    engine_version: str
    panel_id: str
    rulebook: RulebookRef
    normalized: NormalizedPanel
    ratios: tuple[RatioValue, ...]
    findings: tuple[Finding, ...]
    diagnostics: tuple[Issue, ...]
    disclaimer: Disclaimer
