from __future__ import annotations

import logging
from datetime import datetime
from statistics import mean
from typing import Any
from TraderPsychologyAI.src.common_utils import trade_protection_score_scalar, risk_reward_ratio_from_values

from services.psychology_schema import FEATURE_NAMES
from services.utils import number as _number, parse_datetime as _parse_datetime, seconds_between as _seconds_between

LOGGER = logging.getLogger(__name__)

DEFAULT_STARTING_EQUITY = 10_000.0

# ─────────────────────────────────────────────────────────────────
# 🔧 FIX #1: Win_Rate_Last10 scale — MUST match training dataset.
# Open trader_psychology_dataset_10000.csv and check the column:
#   values like 60   → leave True   (stored as 0–100)
#   values like 0.6  → set  False   (stored as 0.0–1.0)
# Wrong scale saturates the RF and flattens all 6 factors.
# ─────────────────────────────────────────────────────────────────
WIN_RATE_AS_PERCENTAGE = True   # ← adjust to match your dataset!

# 🔧 FIX #7: Fallback RRR when TP/SL are missing
DEFAULT_RRR_FALLBACK = 1.0

# ─────────────────────────────────────────────────────────────────
# Primitive coercion helpers
# ─────────────────────────────────────────────────────────────────

def _has_value(value: Any) -> bool:
    return value not in (None, "", "-")


def _bool_flag(value: Any) -> bool | None:
    if value is None:
        return None
    if isinstance(value, bool):
        return value
    if isinstance(value, (int, float)):
        return value != 0
    text = str(value).strip().lower()
    if text in ("true", "1", "yes", "y"):
        return True
    if text in ("false", "0", "no", "n", "", "-"):
        return False
    return None


def _trade_value(trade: dict[str, Any], *keys: str) -> Any:
    for key in keys:
        if key in trade:
            return trade[key]
    return None


def _side(value: Any) -> str:
    return "BUY" if str(value or "").strip().lower() == "buy" else "SELL"


def _session(value: datetime | None) -> str:
    if value is None:
        return "Overlap"
    hour = value.hour
    if 0 <= hour < 7:
        return "Asia"
    if 7 <= hour < 13:
        return "London"
    if 13 <= hour < 17:
        return "Overlap"
    return "NewYork"

# ─────────────────────────────────────────────────────────────────
# Trade normalization
# ─────────────────────────────────────────────────────────────────

def _is_already_normalized(trade: dict[str, Any]) -> bool:
    """🔧 FIX #5: Detect already-normalized trades to prevent double-normalization."""
    return (
        "placing_time" in trade
        and isinstance(trade.get("placing_time"), (datetime, type(None)))
    )


def _normalize_trade(trade: dict[str, Any]) -> dict[str, Any]:
    """🔧 FIX #5: Skip normalization if already normalized (double-norm corrupts fields)."""
    if _is_already_normalized(trade):
        return trade

    placing_time = _trade_value(trade, "placingTime", "placed")
    closing_time = _trade_value(trade, "closingTime", "closed")
    exit_reason  = str(_trade_value(trade, "exitReason", "exit_reason") or "").lower()
    tp = _trade_value(trade, "TP_Used", "tp", "takeProfit", "take_profit")
    sl = _trade_value(trade, "SL_Used", "sl", "stopLoss", "stop_loss")

    return {
        "id"                        : _trade_value(trade, "Trade_ID", "id"),
        "side"                      : _side(_trade_value(trade, "Side", "side")),
        "quantity"                  : _number(_trade_value(trade, "Quantity", "quantity", "qty")),
        "leverage"                  : _number(_trade_value(trade, "Leverage", "leverage"), 1.0),
        "tp"                        : tp,
        "sl"                        : sl,
        "tp_used"                   : _bool_flag(_trade_value(trade, "TP_Used", "tpUsed", "tp_used")),
        "sl_used"                   : _bool_flag(_trade_value(trade, "SL_Used", "slUsed", "sl_used")),
        "tp_executed"               : _bool_flag(_trade_value(trade, "TP_Executed", "tpExecuted", "tp_executed")),
        "tp_manual_exit"            : _bool_flag(_trade_value(trade, "TP_ManualExit", "tpManualExit", "tp_manual_exit")),
        "sl_executed"               : _bool_flag(_trade_value(trade, "SL_Executed", "slExecuted", "sl_executed")),
        "sl_manual_exit"            : _bool_flag(_trade_value(trade, "SL_ManualExit", "slManualExit", "sl_manual_exit")),
        "filled_price"              : _number(_trade_value(trade, "Filled_Price", "filledPrice", "fill", "price")),
        "pnl"                       : _number(_trade_value(trade, "PnL", "pnl")),
        "placing_time"              : _parse_datetime(placing_time),
        "closing_time"              : _parse_datetime(closing_time),
        "exit_reason"               : exit_reason,
        "status"                    : str(_trade_value(trade, "status") or "").lower(),
        "risk_reward_ratio"         : _number(_trade_value(trade, "Risk_Reward_Ratio"), None),
        "account_risk_percent"      : _number(_trade_value(trade, "Account_Risk_Percent"), None),
        "drawdown_percent"          : _number(_trade_value(trade, "Drawdown_Percent"), None),
        "equity_after_trade"        : _number(_trade_value(trade, "Equity_After_Trade"), None),
        "daily_trade_number"        : _number(_trade_value(trade, "Daily_Trade_Number"), None),
        "leverage_to_account_ratio" : _number(_trade_value(trade, "Leverage_to_Account_Ratio"), None),
        "position_size_percent"     : _number(_trade_value(trade, "Position_Size_Percent"), None),
        "time_of_day"               : _trade_value(trade, "Time_of_Day"),
    }


def completed_trades(trades: list[dict[str, Any]]) -> list[dict[str, Any]]:
    normalized = [_normalize_trade(trade) for trade in trades]
    return sorted(
        [trade for trade in normalized if trade["status"] == "filled"],
        key=lambda trade: trade["placing_time"] or datetime.min,
    )

# ─────────────────────────────────────────────────────────────────
# Streak helpers
# ─────────────────────────────────────────────────────────────────

def _current_streak(trades: list[dict[str, Any]], *, winning: bool) -> int:
    """
    Count the current consecutive win/loss streak from the most recent trade back.
    🔧 FIX #9: Breakeven (pnl == 0) explicitly breaks either streak.
    """
    streak = 0
    for trade in reversed(trades):
        pnl = trade["pnl"]
        if winning:
            if pnl > 0:
                streak += 1
            else:
                break
        else:
            if pnl < 0:
                streak += 1
            else:
                break
    return streak

# ─────────────────────────────────────────────────────────────────
# TP / SL flag helpers  (FIX #3 — mutual recursion removed)
# ─────────────────────────────────────────────────────────────────

def _tp_used(trade: dict[str, Any]) -> bool:
    if trade["tp_used"] is not None:
        return trade["tp_used"]
    return _has_value(trade["tp"])


def _sl_used(trade: dict[str, Any]) -> bool:
    if trade["sl_used"] is not None:
        return trade["sl_used"]
    return _has_value(trade["sl"])


def _tp_executed(trade: dict[str, Any]) -> bool:
    if trade["tp_executed"] is not None:
        return trade["tp_executed"]
    reason = trade["exit_reason"]
    return "take profit" in reason or "tp" in reason


def _sl_executed(trade: dict[str, Any]) -> bool:
    if trade["sl_executed"] is not None:
        return trade["sl_executed"]
    reason = trade["exit_reason"]
    return "stop loss" in reason or "sl" in reason


def _tp_manual_exit(trade: dict[str, Any]) -> bool:
    """🔧 FIX #3: Direct exit_reason check — no mutual recursion."""
    if trade["tp_manual_exit"] is not None:
        return trade["tp_manual_exit"]
    reason = trade["exit_reason"]
    return "manual" in reason and _has_value(trade["tp"])


def _sl_manual_exit(trade: dict[str, Any]) -> bool:
    """🔧 FIX #3: Direct exit_reason check — no mutual recursion."""
    if trade["sl_manual_exit"] is not None:
        return trade["sl_manual_exit"]
    reason = trade["exit_reason"]
    return "manual" in reason and _has_value(trade["sl"])


def _manual_exit(trade: dict[str, Any]) -> bool:
    """🔧 FIX #3: Reads stored flags directly — no cross-calls, no recursion."""
    reason = trade["exit_reason"]
    if "manual" in reason:
        return True
    if trade.get("tp_manual_exit") is True:
        return True
    if trade.get("sl_manual_exit") is True:
        return True
    return False

# ─────────────────────────────────────────────────────────────────
# Financial calculation helpers
# ─────────────────────────────────────────────────────────────────

def _risk_reward_ratio(trade: dict[str, Any]) -> float:
    """Delegate to canonical implementation; return fallback when missing."""
    entry = trade.get("filled_price")
    tp = trade.get("tp")
    sl = trade.get("sl")
    r = risk_reward_ratio_from_values(trade.get("side"), entry, tp, sl)
    if r is None:
        LOGGER.debug(
            "⚠️  RRR fallback for trade_id=%s: entry=%s tp=%s sl=%s → using %.1f",
            trade.get("id"), entry, tp, sl, DEFAULT_RRR_FALLBACK,
        )
        return DEFAULT_RRR_FALLBACK
    return float(r)


def _account_risk_percent(trade: dict[str, Any], equity: float) -> float:
    entry = trade["filled_price"]
    sl    = _number(trade["sl"], None)
    if not equity or not entry or sl is None:
        return 0.0
    risk_value = abs(entry - sl) * trade["quantity"]
    return (risk_value / equity) * 100


def _daily_trade_number(
    trades: list[dict[str, Any]],
    placing_time: datetime | None,
) -> float:
    if placing_time is None:
        return float(len(trades))
    return float(
        sum(
            1 for trade in trades
            if trade["placing_time"]
            and trade["placing_time"].date() == placing_time.date()
        )
    )


def _compute_peak_equity(completed: list[dict[str, Any]]) -> float:
    """🔧 FIX #2: O(n) running-total peak equity; safe when empty."""
    if not completed:
        return DEFAULT_STARTING_EQUITY

    peak    = DEFAULT_STARTING_EQUITY
    running = DEFAULT_STARTING_EQUITY
    for trade in completed:
        running += trade["pnl"]
        if running > peak:
            peak = running
    return peak

# ─────────────────────────────────────────────────────────────────
# Main feature extraction
# ─────────────────────────────────────────────────────────────────

def extract_feature_map(trades: list[dict[str, Any]]) -> dict[str, Any]:
    """
    Build the feature dict from a trade history list. The last trade is the
    "current" trade. Output keys/order are governed entirely by FEATURE_NAMES.
    """
    completed = completed_trades(trades)
    if not completed:
        raise ValueError(
            "At least one completed (filled) trade is required for psychology prediction."
        )

    latest                  = completed[-1]
    previous                = completed[-2] if len(completed) > 1 else None
    previous_before_latest  = completed[:-1]
    last10                  = completed[-10:]

    # ── Holding times ─────────────────────────────────────────────
    holding_times   = [
        _seconds_between(t["closing_time"], t["placing_time"])
        for t in completed
    ]
    last10_holding  = holding_times[-10:]

    # 🔧 FIX #6: Exclude 0.0 holding times (missing timestamps) from average
    valid_holding   = [h for h in last10_holding if h > 0.0]
    avg_holding     = mean(valid_holding) if valid_holding else 0.0

    if len(valid_holding) < len(last10_holding):
        LOGGER.debug(
            "⚠️  %d/%d last-10 trades had missing timestamps — "
            "excluded from Avg_Holding_Last10_sec.",
            len(last10_holding) - len(valid_holding), len(last10_holding),
        )

    # ── Aggregated flags ──────────────────────────────────────────
    wins          = [t for t in completed if t["pnl"] > 0]
    tp_used_list  = [t for t in completed if _tp_used(t)]
    sl_used_list  = [t for t in completed if _sl_used(t)]
    manual_exits  = [t for t in completed if _manual_exit(t)]
    tp_hits       = [t for t in completed if _tp_executed(t)]
    sl_hits       = [t for t in completed if _sl_executed(t)]
    n             = len(completed)

    consecutive_wins    = _current_streak(completed, winning=True)
    consecutive_losses  = _current_streak(completed, winning=False)
    win_streak_before   = _current_streak(previous_before_latest, winning=True)
    loss_streak_before  = _current_streak(previous_before_latest, winning=False)

    # ── Time calculations ─────────────────────────────────────────
    placing_time    = latest["placing_time"]
    closing_time    = latest["closing_time"]
    latest_holding  = _seconds_between(closing_time, placing_time)

    first_time  = completed[0]["placing_time"]
    now         = datetime.now()

    # 🔧 FIX #4: Warn when timestamps are missing for day_span
    if placing_time is None or first_time is None:
        LOGGER.warning(
            "⚠️  Missing timestamps for day_span (placing_time=%s, first_time=%s). "
            "Defaulting day_span=1 — Trades_Per_Day may be inaccurate.",
            placing_time, first_time,
        )
    day_span = max(1, ((placing_time or now) - (first_time or now)).days + 1)

    # ── Previous trade values ─────────────────────────────────────
    previous_quantity   = previous["quantity"] if previous else latest["quantity"]
    previous_leverage   = previous["leverage"] if previous else latest["leverage"]
    previous_pnl        = previous["pnl"]      if previous else 0.0
    previous_result     = "Win" if (previous and previous["pnl"] > 0) else "Loss"

    # ── Equity & drawdown ─────────────────────────────────────────
    equity_after_trade = (
        latest["equity_after_trade"]
        if latest["equity_after_trade"] is not None
        else DEFAULT_STARTING_EQUITY + sum(t["pnl"] for t in completed)
    )

    peak_equity = _compute_peak_equity(completed)   # 🔧 FIX #2

    drawdown_percent = (
        latest["drawdown_percent"]
        if latest["drawdown_percent"] is not None
        else max(
            0.0,
            ((peak_equity - equity_after_trade) / peak_equity) * 100
            if peak_equity > 0 else 0.0,
        )
    )

    # ── Position sizing ───────────────────────────────────────────
    quantity_change_pct = (
        ((latest["quantity"] - previous_quantity) / previous_quantity) * 100
        if previous_quantity else 0.0
    )
    position_value = latest["filled_price"] * latest["quantity"]
    position_size_percent = (
        latest["position_size_percent"]
        if latest["position_size_percent"] is not None
        else (position_value / equity_after_trade) * 100
        if equity_after_trade else 0.0
    )

    # ── Win rate ─────────────────────────────────────────────────
    last10_wins  = sum(1 for t in last10 if t["pnl"] > 0)
    raw_win_rate = last10_wins / len(last10)   # always 0.0–1.0

    # 🔧 FIX #1: Scale to match training dataset
    win_rate_last10 = raw_win_rate * 100 if WIN_RATE_AS_PERCENTAGE else raw_win_rate

    tp_used_latest     = 1.0 if _tp_used(latest) else 0.0
    tp_executed_latest = 1.0 if _tp_executed(latest) else 0.0
    sl_used_latest     = 1.0 if _sl_used(latest) else 0.0
    sl_executed_latest = 1.0 if _sl_executed(latest) else 0.0
    manual_exit_latest = 1.0 if _manual_exit(latest) else 0.0
    trade_protection_score = trade_protection_score_scalar(
        tp_used_latest,
        sl_used_latest,
        tp_executed_latest,
        sl_executed_latest,
        manual_exit_latest,
    )

    # ✅ FIX: keep the identifier in a LOCAL for logging only.
    # It is NOT added to feature_values — Trade_ID is an incrementing
    # identifier, not a behavior signal, and including it (a) feeds noise
    # to the RF and (b) caused the 41-vs-42 mismatch that broke inference.
    current_trade_id = _number(latest["id"], n)

    # ── Build feature dict (NO Trade_ID) ──────────────────────────
    feature_values: dict[str, Any] = {
        "Side"                      : latest["side"],
        "Quantity"                  : latest["quantity"],
        "Leverage"                  : latest["leverage"],
        "TP_Used"                   : tp_used_latest,
        "TP_Executed"               : tp_executed_latest,
        "TP_ManualExit"             : 1.0 if _tp_manual_exit(latest) else 0.0,
        "SL_Used"                   : sl_used_latest,
        "SL_Executed"               : sl_executed_latest,
        "SL_ManualExit"             : 1.0 if _sl_manual_exit(latest) else 0.0,
        "Filled_Price"              : latest["filled_price"],
        "PnL"                       : latest["pnl"],
        "Holding_Time_sec"          : latest_holding,
        "Position_Value"            : position_value,
        "Time_Between_Trades_sec"   : _seconds_between(
                                          placing_time,
                                          previous["closing_time"] if previous else None,
                                      ),
        "Quantity_Change_Percent"   : quantity_change_pct,
        "Leverage_Change"           : latest["leverage"] - previous_leverage,
        "Previous_Trade_Result"     : previous_result,
        "Previous_PnL"              : previous_pnl,
        "Consecutive_Wins"          : float(consecutive_wins),
        "Consecutive_Losses"        : float(consecutive_losses),
        "Win_Rate_Last10"           : win_rate_last10,   # 🔧 FIX #1
        "Avg_Quantity_Last10"       : mean(t["quantity"] for t in last10),
        "Avg_Leverage_Last10"       : mean(t["leverage"] for t in last10),
        "Avg_Holding_Last10_sec"    : avg_holding,       # 🔧 FIX #6
        "Trades_Per_Day"            : n / day_span,
        "TP_Usage_Rate"             : len(tp_used_list) / n,
        "SL_Usage_Rate"             : len(sl_used_list) / n,
        "Manual_Exit_Rate"          : len(manual_exits)  / n,
        "TP_Hit_Rate"               : len(tp_hits)       / n,
        "SL_Hit_Rate"               : len(sl_hits)       / n,
        "Risk_Reward_Ratio"         : (
                                          latest["risk_reward_ratio"]
                                          if latest["risk_reward_ratio"] is not None
                                          else _risk_reward_ratio(latest)
                                      ),
        "Account_Risk_Percent"      : (
                                          latest["account_risk_percent"]
                                          if latest["account_risk_percent"] is not None
                                          else _account_risk_percent(latest, equity_after_trade)
                                      ),
        "Drawdown_Percent"          : drawdown_percent,
        "Equity_After_Trade"        : equity_after_trade,
        "Time_of_Day"               : str(latest["time_of_day"] or _session(placing_time)),
        "Daily_Trade_Number"        : (
                                          latest["daily_trade_number"]
                                          if latest["daily_trade_number"] is not None
                                          else _daily_trade_number(completed, placing_time)
                                      ),
        "Win_Streak_Before_Trade"   : float(win_streak_before),
        "Loss_Streak_Before_Trade"  : float(loss_streak_before),
        "Leverage_to_Account_Ratio" : (
                                          latest["leverage_to_account_ratio"]
                                          if latest["leverage_to_account_ratio"] is not None
                                          else (
                                              latest["leverage"] / equity_after_trade
                                              if equity_after_trade else 0.0
                                          )
                                      ),
        "Position_Size_Percent"     : position_size_percent,
        "Trade_Protection_Score"    : trade_protection_score,
    }

    # ✅ FIX #8 (hardened): validate BOTH directions so the count can never
    # silently drift again. If FEATURE_NAMES still lists "Trade_ID", this
    # raises a clear error telling you to remove it from config.py.
    missing_features = [name for name in FEATURE_NAMES if name not in feature_values]
    if missing_features:
        raise ValueError(
            f"extract_feature_map() is missing {len(missing_features)} "
            f"feature(s) required by FEATURE_NAMES: {missing_features}. "
            f"If 'Trade_ID' is listed here, remove it from FEATURE_NAMES in config.py."
        )
    extra_features = [name for name in feature_values if name not in FEATURE_NAMES]
    if extra_features:
        raise ValueError(
            f"extract_feature_map() built {len(extra_features)} feature(s) "
            f"NOT in FEATURE_NAMES: {extra_features}. Remove them or add to FEATURE_NAMES."
        )

    # 🔧 FIX #10: Feature summary (trade_id from local, not feature_values)
    LOGGER.info(
        "✅ Features extracted: %d features, trade_id=%s, pnl=%.2f, side=%s, "
        "win_rate=%.1f, consec_wins=%d, consec_losses=%d, drawdown=%.2f%%",
        len(feature_values),
        current_trade_id,                         # ✅ local, not feature_values
        feature_values["PnL"],
        feature_values["Side"],
        feature_values["Win_Rate_Last10"],
        int(feature_values["Consecutive_Wins"]),
        int(feature_values["Consecutive_Losses"]),
        feature_values["Drawdown_Percent"],
    )

    return {name: feature_values[name] for name in FEATURE_NAMES}


def extract_features(trades: list[dict[str, Any]]) -> list[Any]:
    """Return features as an ordered list matching FEATURE_NAMES."""
    feature_map = extract_feature_map(trades)
    return [feature_map[name] for name in FEATURE_NAMES]