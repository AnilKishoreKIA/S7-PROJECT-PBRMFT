from __future__ import annotations

from typing import Any


def is_open_trade(trade: dict[str, Any]) -> bool:
    return str(trade.get("status", "")).strip().lower() == "open"


def find_open_position(trades: list[dict[str, Any]]) -> dict[str, Any] | None:
    for trade in trades:
        if is_open_trade(trade):
            return trade
    return None
