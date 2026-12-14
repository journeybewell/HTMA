"""Canonical JSON. Decimals are emitted as JSON numbers, not strings, in fixed point."""

from __future__ import annotations

import json
import re
from datetime import date
from decimal import Decimal
from enum import Enum
from typing import Any

from pydantic import BaseModel

_MARK = "\u0000dec:"


def dumps(model: BaseModel) -> str:
    """Serialize a model to deterministic, pretty JSON ending in a newline."""
    payload = _convert(model.model_dump(mode="python"))
    text = json.dumps(payload, indent=2, ensure_ascii=False)
    text = re.sub(r'"\u0000dec:([^"]*)"', r"\1", text)
    return text + "\n"


def _convert(value: object) -> Any:
    if isinstance(value, Decimal):
        return _MARK + format(value, "f")
    if isinstance(value, date):
        return value.isoformat()
    if isinstance(value, Enum):
        return value.value
    if isinstance(value, BaseModel):
        return _convert(value.model_dump(mode="python"))
    if isinstance(value, dict):
        return {str(key): _convert(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [_convert(item) for item in value]
    return value
