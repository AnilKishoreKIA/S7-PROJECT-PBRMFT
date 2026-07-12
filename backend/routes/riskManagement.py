from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Header, HTTPException, Query
from pydantic import BaseModel, Field

from services.riskManagementService import risk_status, validate_order

router = APIRouter()


class RiskValidationRequest(BaseModel):
    accountBalance: float = Field(gt=0)
    tradeValue: float = Field(gt=0)
    leverage: float = Field(gt=0)
    takeProfit: Any = None
    stopLoss: Any = None
    side: str | None = None
    price: float | None = Field(default=None, gt=0)
    quantity: float | None = Field(default=None, gt=0)
    hasOpenPosition: bool | None = None
    currentOpenPosition: dict[str, Any] | None = None


def _user_id(x_user_id: str | None) -> int:
    if not x_user_id:
        raise HTTPException(status_code=401, detail="User ID is required.")

    try:
        return int(x_user_id)
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid user ID format.") from None


@router.get("/status")
def status(
    account_balance: float = Query(ge=0, alias="account_balance"),
    x_user_id: str | None = Header(default=None, alias="X-User-Id"),
) -> dict[str, Any]:
    return risk_status(_user_id(x_user_id), account_balance)


@router.post("/validate-order")
def validate(
    payload: RiskValidationRequest,
    x_user_id: str | None = Header(default=None, alias="X-User-Id"),
) -> dict[str, Any]:
    current_open_position = payload.currentOpenPosition

    if payload.hasOpenPosition is False:
        current_open_position = None
    elif payload.hasOpenPosition is True and current_open_position is None:
        current_open_position = {"status": "open"}

    return validate_order(
        user_id=_user_id(x_user_id),
        account_balance=payload.accountBalance,
        trade_value=payload.tradeValue,
        leverage=payload.leverage,
        take_profit=payload.takeProfit,
        stop_loss=payload.stopLoss,
        side=payload.side,
        price=payload.price,
        quantity=payload.quantity,
        current_open_position=current_open_position,
        check_persisted_open_position=payload.hasOpenPosition is None,
    )