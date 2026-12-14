"""In-memory rulebook. Loading from YAML is a separate layer."""

from datetime import date
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from htma.models.expr import Expr
from htma.models.ratios import RatioSpec
from htma.models.units import Unit

SUPPORTED_SCHEMA = "1.0"


class Citation(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")

    id: str
    title: str
    publisher: str | None = None
    url: str | None = None
    accessed: date | None = None
    locator: str | None = None


class Ideal(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")

    symbol: str
    value: Decimal
    verification: Literal["verified", "needs-source"]
    citation_id: str | None = None
    note: str | None = None


class LiteratureNote(BaseModel):
    """A cited paraphrase. It is about the source, not about a person."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    citation_id: str
    kind: Literal["association", "approach"]
    text: str


class PatternRule(BaseModel):
    model_config = ConfigDict(frozen=True, arbitrary_types_allowed=True, extra="forbid")

    id: str
    name: str
    category: str
    severity: Literal["informational", "notable", "significant"]
    severity_basis: str
    scientific_status: Literal["documented", "contested", "framework"]
    description: str
    when: Expr
    citations: tuple[str, ...] = Field(min_length=1)
    literature_notes: tuple[LiteratureNote, ...] = ()


class Rulebook(BaseModel):
    model_config = ConfigDict(frozen=True, arbitrary_types_allowed=True, extra="forbid")

    schema_version: Literal["1.0"]
    id: str
    name: str
    version: str
    effective_from: date
    units: Unit
    attribution: str
    citations: tuple[Citation, ...]
    ideals: tuple[Ideal, ...]
    ratios: tuple[RatioSpec, ...]
    patterns: tuple[PatternRule, ...]
    content_hash: str

    @property
    def reference(self) -> str:
        return f"{self.id}/{self.version}"
