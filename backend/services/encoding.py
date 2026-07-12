from __future__ import annotations

from typing import Any
import json


def encode_json(value: Any) -> str:
    return json.dumps(value, separators=(",", ":"), default=str)


def decode_json(value: Any, fallback: Any = None) -> Any:
    if value in (None, ""):
        return fallback
    if isinstance(value, (dict, list, tuple, int, float, bool)):
        return value
    try:
        return json.loads(value)
    except Exception:
        return fallback
