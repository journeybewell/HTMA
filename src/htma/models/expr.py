"""Expression tree. Data only; the evaluator lives in the core."""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal


@dataclass(frozen=True)
class AllOf:
    items: tuple[Expr, ...]


@dataclass(frozen=True)
class AnyOf:
    items: tuple[Expr, ...]


@dataclass(frozen=True)
class NotOf:
    item: Expr


@dataclass(frozen=True)
class LevelCmp:
    level: str
    op: str
    value: Decimal | None
    ideal: bool


@dataclass(frozen=True)
class RatioCmp:
    ratio: str
    op: str
    value: Decimal | None
    ideal: bool


@dataclass(frozen=True)
class Band:
    """Inclusive band. `low <= level <= high`."""

    level: str
    low: Decimal
    high: Decimal


@dataclass(frozen=True)
class Derived:
    pattern: str
    status: str


Expr = AllOf | AnyOf | NotOf | LevelCmp | RatioCmp | Band | Derived
