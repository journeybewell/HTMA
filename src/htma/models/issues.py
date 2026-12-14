"""Structured validation issues. One panel can produce many of them."""

from typing import Literal

from pydantic import BaseModel, ConfigDict


class Issue(BaseModel):
    """One problem found while reading a panel or a rulebook."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    level: Literal["error", "warning"]
    path: str
    code: str
    message: str
