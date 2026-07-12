from __future__ import annotations

from typing import Any

from fastapi import HTTPException

from models.user import find_user_by_id, serialize_user, update_account_state
from services.journalRepository import get_all_trades
from services.position_utils import find_open_position
from services.utils import number as _number


def _entry_price(trade: dict[str, Any]) -> float:
    return _number(trade.get("fill") or trade.get("entryPrice") or trade.get("price"))


def _quantity(trade: dict[str, Any]) -> float:
    return _number(trade.get("qty") or trade.get("quantity"))


def _leverage(trade: dict[str, Any]) -> float:
    leverage = _number(trade.get("leverage"), 1)
    return leverage if leverage > 0 else 1


def _trade_value(trade: dict[str, Any]) -> float:
    value = _number(trade.get("tradeValue") or trade.get("positionValue"))
    return value if value > 0 else _entry_price(trade) * _quantity(trade)


def margin_used(trade: dict[str, Any] | None) -> float:
    if not trade:
        return 0.0
    margin = _number(trade.get("marginUsed") or trade.get("margin"))
    return margin if margin > 0 else _trade_value(trade) / _leverage(trade)


def unrealized_pnl(trade: dict[str, Any] | None, current_price: float | None) -> float:
    if not trade or not current_price:
        return 0.0
    direction = 1 if str(trade.get("side")).lower() == "buy" else -1
    return (float(current_price) - _entry_price(trade)) * _quantity(trade) * direction


def open_position(trades: list[dict[str, Any]]) -> dict[str, Any] | None:
    return find_open_position(trades)


def _completed_trades(trades: list[dict[str, Any]]) -> list[dict[str, Any]]:
    return [
        trade
        for trade in trades
        if str(trade.get("status", "")).lower() == "filled"
    ]


def account_summary(user_id: int, *, current_price: float | None = None) -> dict[str, Any]:
    user = find_user_by_id(user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found.")

    trades = get_all_trades(user_id)
    active_trade = open_position(trades)
    completed = _completed_trades(trades)
    realized_pnl = sum(_number(trade.get("pnl")) for trade in completed)
    total_profit = sum(max(0.0, _number(trade.get("pnl"))) for trade in completed)
    total_loss = abs(sum(min(0.0, _number(trade.get("pnl"))) for trade in completed))
    number_of_trades = len(completed)
    winning_trades = sum(1 for trade in completed if _number(trade.get("pnl")) > 0)
    win_rate = (winning_trades / number_of_trades * 100.0) if number_of_trades else 0.0
    initial_balance = _number(user["initial_balance"], _number(user["balance"], 100000.0))
    balance = initial_balance + realized_pnl
    used_margin = margin_used(active_trade)
    current_unrealized = unrealized_pnl(active_trade, current_price)
    equity = balance + current_unrealized
    available_margin = max(0.0, equity - used_margin)

    return {
        "id": user["id"],
        "username": user["username"],
        "email": user["email"],
        "initialBalance": initial_balance,
        "initial_balance": initial_balance,
        "balance": balance,
        "currentBalance": balance,
        "availableBalance": available_margin,
        "available_balance": available_margin,
        "usedMargin": used_margin,
        "used_margin": used_margin,
        "availableMargin": available_margin,
        "available_margin": available_margin,
        "equity": equity,
        "realizedPnl": realized_pnl,
        "realized_pnl": realized_pnl,
        "unrealizedPnl": current_unrealized,
        "unrealized_pnl": current_unrealized,
        "totalProfit": total_profit,
        "total_profit": total_profit,
        "totalLoss": total_loss,
        "total_loss": total_loss,
        "winRate": win_rate,
        "win_rate": win_rate,
        "numberOfTrades": number_of_trades,
        "number_of_trades": number_of_trades,
        "created_at": user["created_at"],
    }


def sync_account_state(user_id: int, *, current_price: float | None = None) -> dict[str, Any]:
    summary = account_summary(user_id, current_price=current_price)
    updated = update_account_state(
        user_id,
        balance=summary["balance"],
        equity=summary["equity"],
        available_balance=summary["available_balance"],
        available_margin=summary["available_margin"],
        used_margin=summary["used_margin"],
        realized_pnl=summary["realized_pnl"],
        unrealized_pnl=summary["unrealized_pnl"],
        total_profit=summary["total_profit"],
        total_loss=summary["total_loss"],
        win_rate=summary["win_rate"],
        number_of_trades=summary["number_of_trades"],
    )
    serialized = serialize_user(updated) or {}
    return {
        **summary,
        **serialized,
        "initialBalance": summary["initialBalance"],
        "currentBalance": summary["currentBalance"],
        "availableBalance": summary["availableBalance"],
        "usedMargin": summary["usedMargin"],
        "availableMargin": summary["availableMargin"],
        "realizedPnl": summary["realizedPnl"],
        "unrealizedPnl": summary["unrealizedPnl"],
        "totalProfit": summary["totalProfit"],
        "totalLoss": summary["totalLoss"],
        "winRate": summary["winRate"],
        "numberOfTrades": summary["numberOfTrades"],
    }
