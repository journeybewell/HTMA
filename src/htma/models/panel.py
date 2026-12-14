"""Immutable panel model. Values are stored as reported and as mg%."""

from datetime import date
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, ConfigDict

from htma.models.units import Unit


class Lab(BaseModel):
    """Informational laboratory label. It never selects a rulebook."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    name: str | None = None
    code: str | None = None


class Subject(BaseModel):
    """Optional subject descriptors. Version 1 does not branch rules on them."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    sex: str | None = None
    age_band: str | None = None


class Provenance(BaseModel):
    """How the panel document was produced. Optional."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    source: str | None = None
    entered_by: str | None = None


class Measurement(BaseModel):
    """One analyte, in the unit the document used and in canonical mg%."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    symbol: str
    source_key: str
    group: Literal["mineral", "toxic"]
    value: Decimal
    unit: Unit
    mg_percent: Decimal


class Panel(BaseModel):
    """One hair sample. Immutable once constructed."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    schema_version: Literal["1.0"]
    panel_id: str
    collected_on: date | None
    units: Unit
    lab: Lab | None
    subject: Subject | None
    provenance: Provenance | None
    measurements: tuple[Measurement, ...]

    def mg_percent(self, group: Literal["mineral", "toxic"] | None = None) -> dict[str, Decimal]:
        """Canonical values keyed by element symbol, in symbol order."""
        chosen = self.measurements
        if group is not None:
            chosen = tuple(item for item in chosen if item.group == group)
        return {item.symbol: item.mg_percent for item in chosen}
