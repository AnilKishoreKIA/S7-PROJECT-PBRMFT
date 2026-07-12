from typing import Any
import logging

from fastapi import APIRouter, Header, HTTPException
from pydantic import BaseModel

from services.journalRepository import get_all_trades, upsert_trades

router = APIRouter()
logger = logging.getLogger(__name__)


class JournalSaveRequest(BaseModel):
    trades: list[dict[str, Any]]


def _filled_trade_ids(trades: list[dict[str, Any]]) -> set[str]:
    return {
        str(trade.get("id") or trade.get("Trade_ID"))
        for trade in trades
        if str(trade.get("status", "")).lower() == "filled"
        and (trade.get("id") is not None or trade.get("Trade_ID") is not None)
    }


def _filled_trades_by_id(trades: list[dict[str, Any]]) -> dict[str, dict[str, Any]]:
    return {
        str(trade.get("id") or trade.get("Trade_ID")): trade
        for trade in trades
        if str(trade.get("status", "")).lower() == "filled"
        and (trade.get("id") is not None or trade.get("Trade_ID") is not None)
    }


@router.get("/journal")
def journal(x_user_id: str | None = Header(default=None, alias="X-User-Id")) -> list[dict[str, Any]]:
    if not x_user_id:
        raise HTTPException(status_code=401, detail="User ID is required")
    
    try:
        user_id = int(x_user_id)
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid user ID format")
    
    return get_all_trades(user_id)


@router.put("/journal")
def save_journal(payload: JournalSaveRequest, x_user_id: str | None = Header(default=None, alias="X-User-Id")) -> list[dict[str, Any]]:
    raise HTTPException(
        status_code=409,
        detail="Trade journal writes must go through /api/trading/buy, /api/trading/sell, /api/trading/exit, or /api/trading/protection.",
    )
