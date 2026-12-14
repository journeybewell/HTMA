"""Ratio definitions and computed ratio values."""

from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, ConfigDict


class RatioSpec(BaseModel):
    """One ratio declared by a rulebook. The ideal is the rulebook's balance point."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    id: str
    numerator: str
    denominator: str
    ideal: Decimal
    low: Decimal | None = None
    high: Decimal | None = None
    meaning: str | None = None
    verification: Literal["verified", "needs-source"] = "verified"
    citation_id: str | None = None
    note: str | None = None


class RatioValue(BaseModel):
    """A computed ratio. `value` is None when an input is missing or the denominator is zero."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    id: str
    value: Decimal | None
    ideal: Decimal
    percent_of_ideal: Decimal | None
    numerator: str
    denominator: str
