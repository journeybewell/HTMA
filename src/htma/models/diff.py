"""Structured diff between two rulebooks, with optional panel statuses."""

from typing import Literal

from pydantic import BaseModel, ConfigDict

from htma.models.disclaimer import Disclaimer

ChangeKind = Literal["ideal", "threshold", "logic", "presence"]


class DiffChange(BaseModel):
    """One difference between two rulebooks. `kind` separates ideal, threshold, and logic."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    kind: ChangeKind
    path: str
    left: str | None = None
    right: str | None = None


class StatusDelta(BaseModel):
    """A pattern whose status is not the same under both rulebooks."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    pattern_id: str
    left_status: str | None
    right_status: str | None
    left_rule: str | None
    right_rule: str | None


class DiffReport(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")

    schema_version: Literal["1.0"]
    left: str
    right: str
    panel_id: str | None
    changes: tuple[DiffChange, ...]
    status_changes: tuple[StatusDelta, ...]
    disclaimer: Disclaimer
