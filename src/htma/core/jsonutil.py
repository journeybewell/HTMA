"""Canonical JSON. Decimals are emitted as JSON numbers, not strings, in fixed point."""

from __future__ import annotations

import json
import re
from datetime import date
from decimal import Decimal
from enum import Enum
from typing import Any

from pydantic import BaseModel

_OPEN = "~~dec:"
_CLOSE = "~~"


def dumps(model: BaseModel) -> str:
    """Serialize a model to deterministic, pretty JSON ending in a newline."""
    return dumps_data(model.model_dump(mode="python"))


def dumps_data(value: object) -> str:
    """Serialize a plain structure. Decimals become JSON numbers."""
    text = json.dumps(_convert(value), indent=2, ensure_ascii=False)
    text = re.sub(r'"~~dec:(-?\d+(?:\.\d+)?)~~"', r"\1", text)
    return text + "\n"


def _convert(value: object) -> Any:
    if isinstance(value, Decimal):
        return _OPEN + format(value, "f") + _CLOSE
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
