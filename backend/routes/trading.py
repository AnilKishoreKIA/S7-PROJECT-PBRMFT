import logging
from typing import Any

from fastapi import APIRouter, Header, HTTPException, Query
from pydantic import BaseModel, Field

from services.accountService import open_position, sync_account_state
from services.journalRepository import append_trade, get_all_trades, update_trade
from services.psychologyPredictionService import get_or_update_psychology_profile
from services.psychologyRepository import get_profile
from services.riskManagementService import (
    evaluate_completed_trade,
    risk_status,
    validate_order,
    validate_trade_exit,
)
from services.tradeEngine import MANUAL_EXIT, complete_trade, buy, sell

logger = logging.getLogger(__name__)

router = APIRouter()


class TradeRequest(BaseModel):
    symbol: str = "BTCUSDT"
    price: float = Field(gt=0)
    quantity: float = Field(gt=0)
    leverage: float = Field(gt=0)
    takeProfit: float | None = None
    stopLoss: float | None = None
    accountBalance: float | None = Field(default=None, ge=0)


class ExitRequest(BaseModel):
    tradeId: str
    price: float | None = Field(default=None, gt=0)
    exitReason: str = MANUAL_EXIT


class ProtectionUpdateRequest(BaseModel):
    tradeId: str
    takeProfit: float | None = None
    stopLoss: float | None = None
    currentPrice: float | None = Field(default=None, gt=0)


def _user_id(x_user_id: str | None) -> int:
    if not x_user_id:
        raise HTTPException(status_code=401, detail="User ID is required.")
    try:
        return int(x_user_id)
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid user ID format.") from None


def _optional_number(value) -> float | None:
    if value in (None, "", "-"):
        return None
    try:
        number = float(value)
        return number if number == number else None
    except (TypeError, ValueError):
        return None


def _next_trade_id(trades: list[dict[str, Any]]) -> str:
    highest = 0
    for trade in trades:
        digits = "".join(ch for ch in str(trade.get("id") or "") if ch.isdigit())
        if digits:
            highest = max(highest, int(digits))
    return str(highest + 1)


def _latest_psychology(user_id: int, trades: list[dict[str, Any]]) -> dict[str, Any] | None:
    if not any(str(trade.get("status", "")).lower() == "filled" for trade in trades):
        return get_profile(user_id)
    return get_or_update_psychology_profile(user_id, trades)


def _state_response(user_id: int, *, current_price: float | None = None) -> dict[str, Any]:
    account = sync_account_state(user_id, current_price=current_price)
    trades = get_all_trades(user_id)
    active_position = open_position(trades)
    psychology = _latest_psychology(user_id, trades)
    risk = risk_status(user_id, float(account["balance"]))
    return {
        "account": account,
        "trades": trades,
        "openPosition": active_position,
        "psychology": psychology,
        "riskManagement": risk,
    }


def _validated_trade(payload: TradeRequest, side: str, user_id: int) -> dict[str, Any]:
    account = sync_account_state(user_id, current_price=payload.price)
    trade_value = float(payload.price) * float(payload.quantity)
    decision = validate_order(
        user_id=user_id,
        account_balance=float(account["balance"]),
        trade_value=trade_value,
        leverage=payload.leverage,
        take_profit=payload.takeProfit,
        stop_loss=payload.stopLoss,
        side=side,
        price=payload.price,
        quantity=payload.quantity,
    )
    if not decision["allowed"]:
        raise HTTPException(status_code=400, detail=decision)
    return decision


@router.get("/state")
def state(
    current_price: float | None = Query(default=None, gt=0),
    x_user_id: str | None = Header(default=None, alias="X-User-Id"),
) -> dict[str, Any]:
    try:
        user_id = _user_id(x_user_id)
        return _state_response(user_id, current_price=current_price)
    except HTTPException:
        raise
    except Exception as exc:
        logger.exception("Unexpected error in /api/trading/state")
        raise HTTPException(status_code=500, detail="Unable to load trading state.") from exc


@router.post("/buy")
def buy_order(
    payload: TradeRequest,
    x_user_id: str | None = Header(default=None, alias="X-User-Id"),
) -> dict[str, Any]:
    user_id = _user_id(x_user_id)
    risk_decision = _validated_trade(payload, "buy", user_id)
    trade = buy(
        _next_trade_id(get_all_trades(user_id)),
        payload.price,
        payload.quantity,
        payload.leverage,
        takeProfit=risk_decision.get("order", {}).get("takeProfit", payload.takeProfit),
        stopLoss=risk_decision.get("order", {}).get("stopLoss", payload.stopLoss),
        symbol=payload.symbol,
    )
    append_trade(user_id, trade)
    response = _state_response(user_id, current_price=payload.price)
    response["trade"] = trade
    response["riskManagement"] = response.get("riskManagement") or risk_decision
    return response


@router.post("/sell")
def sell_order(
    payload: TradeRequest,
    x_user_id: str | None = Header(default=None, alias="X-User-Id"),
) -> dict[str, Any]:
    user_id = _user_id(x_user_id)
    risk_decision = _validated_trade(payload, "sell", user_id)
    trade = sell(
        _next_trade_id(get_all_trades(user_id)),
        payload.price,
        payload.quantity,
        payload.leverage,
        takeProfit=risk_decision.get("order", {}).get("takeProfit", payload.takeProfit),
        stopLoss=risk_decision.get("order", {}).get("stopLoss", payload.stopLoss),
        symbol=payload.symbol,
    )
    append_trade(user_id, trade)
    response = _state_response(user_id, current_price=payload.price)
    response["trade"] = trade
    response["riskManagement"] = response.get("riskManagement") or risk_decision
    return response


@router.post("/exit")
def exit_trade(
    payload: ExitRequest,
    x_user_id: str | None = Header(default=None, alias="X-User-Id"),
) -> dict[str, Any]:
    user_id = _user_id(x_user_id)
    trades = get_all_trades(user_id)
    trade = next((item for item in trades if str(item.get("id")) == str(payload.tradeId)), None)
    if trade is None:
        raise HTTPException(status_code=404, detail="Trade not found")
    if str(trade.get("status", "")).lower() != "open":
        response = _state_response(user_id, current_price=payload.price)
        response["trade"] = trade
        response["warning"] = "Trade is already closed."
        return response

    exit_decision = validate_trade_exit(user_id=user_id, exit_reason=payload.exitReason)
    if not exit_decision["allowed"]:
        raise HTTPException(status_code=400, detail=exit_decision)

    completed = complete_trade(trade, exit_price=payload.price, exit_reason=payload.exitReason)
    update_trade(user_id, completed)

    updated_trades = get_all_trades(user_id)
    analysis_warning = None
    try:
        get_or_update_psychology_profile(user_id, updated_trades)
        evaluate_completed_trade(user_id=user_id, completed_trade=completed)
    except Exception as exc:
        logger.exception("Post-trade analysis failed after closing trade")
        analysis_warning = str(exc)

    response = _state_response(user_id, current_price=payload.price)
    response["trade"] = completed
    if analysis_warning:
        response["warning"] = f"Post-trade analysis failed: {analysis_warning}"
    return response


@router.post("/protection")
def update_protection(
    payload: ProtectionUpdateRequest,
    x_user_id: str | None = Header(default=None, alias="X-User-Id"),
) -> dict[str, Any]:
    try:
        user_id = _user_id(x_user_id)
        trades = get_all_trades(user_id)
        trade = next((item for item in trades if str(item.get("id")) == str(payload.tradeId)), None)
        if trade is None:
            raise HTTPException(status_code=404, detail="Trade not found")
        if str(trade.get("status", "")).lower() != "open":
            raise HTTPException(status_code=400, detail="Only open trades can be updated.")

        updated = {
            **trade,
            "takeProfit": _optional_number(payload.takeProfit),
            "stopLoss": _optional_number(payload.stopLoss),
        }
        update_trade(user_id, updated)
        response = _state_response(user_id, current_price=payload.currentPrice)
        response["trade"] = updated
        return response
    except HTTPException:
        raise
    except Exception as exc:
        logger.exception("Unexpected error in /api/trading/protection")
        raise HTTPException(status_code=500, detail="Unable to update trade protection.") from exc
