from datetime import datetime
from typing import Any


DEFAULT_SYMBOL = "BTCUSDT"
BTCUSDT_TICK_SIZE = 0.1
SUPPORTED_LEVERAGE = {1, 10, 25, 50, 100, 200}
OPEN_STATUS = "open"
FILLED_STATUS = "filled"
MANUAL_EXIT = "Manual Exit"
TAKE_PROFIT = "Take Profit"
STOP_LOSS = "Stop Loss"
VALID_EXIT_REASONS = {MANUAL_EXIT, TAKE_PROFIT, STOP_LOSS}

def _timestamp() -> str:
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def _optional_number(value: Any) -> Any:
    return "-" if value in (None, "", "-") else value


def _nullable_number(value: Any) -> float | None:
    if value in (None, "", "-"):
        return None
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def _normalize_side(side: str) -> str:
    side_text = str(side).strip().lower()
    if side_text not in {"buy", "sell"}:
        raise ValueError("side must be buy or sell")
    return side_text


def _normalize_leverage(leverage: float) -> int:
    parsed = int(float(leverage))
    if parsed not in SUPPORTED_LEVERAGE:
        raise ValueError("leverage must be one of 1, 10, 25, 50, 100, 200")
    return parsed


def _realized_pnl(trade: dict[str, Any], exit_price: float) -> float:
    direction = 1 if trade["side"] == "buy" else -1
    return (float(exit_price) - float(trade["fill"])) * float(trade["qty"]) * direction


def _tick_value(quantity: float) -> float:
    return float(quantity) * BTCUSDT_TICK_SIZE


def _trade_value(price: float, quantity: float) -> float:
    return float(price) * float(quantity)


def _margin_used(price: float, quantity: float, leverage: float) -> float:
    return _trade_value(price, quantity) / float(leverage)


def _risk_reward_ratio(side: str, entry_price: float, take_profit: float | None, stop_loss: float | None) -> float | None:
    tp = _nullable_number(take_profit)
    sl = _nullable_number(stop_loss)
    if tp is None or sl is None:
        return None

    normalized_side = _normalize_side(side)
    if normalized_side == "sell":
        risk = sl - entry_price
        reward = entry_price - tp
    else:
        risk = entry_price - sl
        reward = tp - entry_price

    if risk <= 0 or reward <= 0:
        return None

    return round(reward / risk, 2)


def create_trade(
    *,
    trade_id: str,
    side: str,
    price: float,
    quantity: float,
    leverage: float,
    take_profit: float | None = None,
    stop_loss: float | None = None,
    symbol: str = DEFAULT_SYMBOL,
) -> dict[str, Any]:
    trade_quantity = float(quantity)
    normalized_leverage = _normalize_leverage(leverage)
    trade_value = _trade_value(price, trade_quantity)
    margin_used = _margin_used(price, trade_quantity, normalized_leverage)
    trade = {
        "id": str(trade_id),
        "symbol": symbol,
        "side": _normalize_side(side),
        "qty": trade_quantity,
        "quantity": trade_quantity,
        "leverage": normalized_leverage,
        "takeProfit": _optional_number(take_profit),
        "stopLoss": _optional_number(stop_loss),
        "fill": float(price),
        "tickSize": BTCUSDT_TICK_SIZE,
        "tickValue": _tick_value(trade_quantity),
        "tradeValue": trade_value,
        "positionValue": trade_value,
        "marginUsed": margin_used,
        "margin": margin_used,
        "status": OPEN_STATUS,
        "pnl": 0,
        "placed": _timestamp(),
        "closed": "-",
        "exitReason": None,
        "riskRewardRatio": _risk_reward_ratio(side, price, take_profit, stop_loss),
    }
    return trade


def buy(
    trade_id: str,
    price: float,
    quantity: float,
    leverage: float,
    takeProfit: float | None = None,
    stopLoss: float | None = None,
    symbol: str = DEFAULT_SYMBOL,
) -> dict[str, Any]:
    return create_trade(
        trade_id=trade_id,
        side="buy",
        price=price,
        quantity=quantity,
        leverage=leverage,
        take_profit=takeProfit,
        stop_loss=stopLoss,
        symbol=symbol,
    )


def sell(
    trade_id: str,
    price: float,
    quantity: float,
    leverage: float,
    takeProfit: float | None = None,
    stopLoss: float | None = None,
    symbol: str = DEFAULT_SYMBOL,
) -> dict[str, Any]:
    return create_trade(
        trade_id=trade_id,
        side="sell",
        price=price,
        quantity=quantity,
        leverage=leverage,
        take_profit=takeProfit,
        stop_loss=stopLoss,
        symbol=symbol,
    )


def complete_trade(
    trade: dict[str, Any],
    *,
    exit_price: float | None = None,
    exit_reason: str = MANUAL_EXIT,
) -> dict[str, Any]:
    reason = exit_reason if exit_reason in VALID_EXIT_REASONS else MANUAL_EXIT

    if trade["status"] == FILLED_STATUS:
        return trade

    completed_price = float(exit_price if exit_price is not None else trade["fill"])
    realized = _realized_pnl(trade, completed_price)
    completed = dict(trade)
    completed["exitPrice"] = completed_price
    completed["status"] = FILLED_STATUS
    completed["pnl"] = realized
    completed["closed"] = _timestamp()
    completed["exitReason"] = reason
    return completed


def manual_exit(tradeId: str, exit_price: float | None = None) -> dict[str, Any] | None:
    return None


def take_profit(tradeId: str, exit_price: float | None = None) -> dict[str, Any] | None:
    return None


def stop_loss(tradeId: str, exit_price: float | None = None) -> dict[str, Any] | None:
    return None


def get_all_trades() -> list[dict[str, Any]]:
    return []
