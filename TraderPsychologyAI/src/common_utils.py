from __future__ import annotations

from typing import Any
import pandas as pd


def risk_reward_ratio_from_values(side: Any, entry: Any, tp: Any, sl: Any) -> float | None:
    try:
        entry_v = float(entry)
        tp_v = float(tp)
        sl_v = float(sl)
    except Exception:
        return None
    direction = str(side or "buy").strip().lower()
    if direction == "sell":
        risk = sl_v - entry_v
        reward = entry_v - tp_v
    else:
        risk = entry_v - sl_v
        reward = tp_v - entry_v

    if risk <= 0 or reward <= 0:
        return None
    return reward / risk


def risk_reward_ratio_from_trade(trade: dict[str, Any]) -> float:
    entry = trade.get("filled_price") or trade.get("fill") or trade.get("price")
    tp = trade.get("tp") or trade.get("takeProfit") or trade.get("take_profit")
    sl = trade.get("sl") or trade.get("stopLoss") or trade.get("stop_loss")
    r = risk_reward_ratio_from_values(trade.get("side"), entry, tp, sl)
    return float(r) if r is not None else None


def trade_protection_score_series(frame: pd.DataFrame) -> pd.Series:
    tp_used = pd.to_numeric(frame.get("TP_Used", 0), errors="coerce").fillna(0).clip(0, 1)
    sl_used = pd.to_numeric(frame.get("SL_Used", 0), errors="coerce").fillna(0).clip(0, 1)
    tp_executed = pd.to_numeric(frame.get("TP_Executed", 0), errors="coerce").fillna(0).clip(0, 1)
    sl_executed = pd.to_numeric(frame.get("SL_Executed", 0), errors="coerce").fillna(0).clip(0, 1)
    manual_exit = (
        pd.to_numeric(frame.get("TP_ManualExit", 0), errors="coerce").fillna(0).clip(0, 1)
        + pd.to_numeric(frame.get("SL_ManualExit", 0), errors="coerce").fillna(0).clip(0, 1)
    ).clip(0, 1)
    score = (
        (tp_used * 25.0)
        + (sl_used * 35.0)
        + (tp_executed * 20.0)
        + (sl_executed * 10.0)
        - (manual_exit * 15.0)
    )
    return score.clip(0.0, 100.0)


def trade_protection_score_scalar(tp_used: Any, sl_used: Any, tp_executed: Any, sl_executed: Any, manual_exit: Any) -> float:
    try:
        tp_u = float(tp_used or 0)
        sl_u = float(sl_used or 0)
        tp_e = float(tp_executed or 0)
        sl_e = float(sl_executed or 0)
        m = float(manual_exit or 0)
    except Exception:
        return 0.0
    score = (tp_u * 25.0) + (sl_u * 35.0) + (tp_e * 20.0) + (sl_e * 10.0) - (m * 15.0)
    if score < 0:
        return 0.0
    if score > 100.0:
        return 100.0
    return float(score)
