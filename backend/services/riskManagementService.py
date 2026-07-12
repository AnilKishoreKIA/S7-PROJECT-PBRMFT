from __future__ import annotations

import json
from datetime import datetime, timedelta
from typing import Any

from models.user import find_user_by_id
from services.journalRepository import get_all_trades, get_connection
from services.position_utils import find_open_position
from TraderPsychologyAI.src.common_utils import risk_reward_ratio_from_values
from services.psychologyRepository import get_profile
from services.utils import number as _number, optional_number as _optional_number, clamp_score as _clamp_score, parse_datetime as _parse_time, format_time as _format_time
from services.riskManagementConfig import (
    DEMOTION_THRESHOLDS,
    LEVEL_ORDER,
    PROMOTION_THRESHOLDS,
    RISK_LEVELS,
)


CAPITAL_ALLOCATION_REASON = (
    "Trade value exceeds the maximum capital allocation allowed for your current trader level."
)
RISK_PER_TRADE_REASON = (
    "The configured Stop Loss exceeds the maximum allowed risk for your current trader level."
)
COOLDOWN_REASON = "Trading is temporarily restricted during the cooldown period."
OPEN_POSITION_REASON = "Close the current open position before placing a new order."
AUTO_PROTECTION_REASON = "Take Profit and Stop Loss are automatically managed for your current trader level."
MISSING_PROTECTION_REASON = "Take Profit and Stop Loss are required for your current trader level."
TP_DIRECTION_REASON = "Take Profit is on the wrong side of the entry price for this order."
SL_DIRECTION_REASON = "Stop Loss is on the wrong side of the entry price for this order."
RISK_REWARD_REASON = "Risk Reward Ratio must remain at least 1:2."
MANUAL_EXIT_DISABLED_REASON = "Manual Exit is disabled for your current trader level."
SCORE_HISTORY_LIMIT = 10
EMA_ALPHA = 2.0 / (SCORE_HISTORY_LIMIT + 1)
PROMOTION_SAMPLE_SIZE = 10

LEVEL_COLORS = {
    "high_risk": "red",
    "moderate": "yellow",
    "disciplined": "green",
}

LEVEL_REASONS = {
    "high_risk": [
        "Your latest EMA is below the Moderate threshold.",
        "Manual TP/SL requirements, lower leverage, and cooldown protections are enforced.",
    ],
    "moderate": [
        "Your EMA is improving but has not reached the Disciplined threshold.",
        "Manual risk protection remains active while consistency continues to improve.",
    ],
    "disciplined": [
        "Your EMA demonstrates consistent discipline and proper risk management.",
        "Maximum trading flexibility is available.",
    ],
}


# numeric, parsing, and formatting helpers delegated to services.utils


from services.encoding import encode_json as _encode_json, decode_json as _decode_json
from services.tradeEngine import MANUAL_EXIT


def _psychology_score(profile: dict[str, Any] | None) -> float:
    if not profile:
        return 0.0
    return _clamp_score(
        profile.get(
            "psychologyPerformance",
            profile.get("performanceScore", 0.0),
        )
    )


def _progress_history(progress: dict[str, Any]) -> list[float]:
    history = progress.get("scoreHistory", [])
    if not isinstance(history, list):
        return []
    return [_clamp_score(score) for score in history[-SCORE_HISTORY_LIMIT:]]


def _calculate_ema_from_scores(score_history: list[float]) -> tuple[float, float, list[float]]:
    """Compute EMA from the latest up to 10 overall psychology scores."""
    if not score_history:
        return 0.0, 0.0, []

    bounded = [_clamp_score(score) for score in score_history[-SCORE_HISTORY_LIMIT:]]
    ema_history: list[float] = []
    ema = bounded[0]
    ema_history.append(ema)

    for score in bounded[1:]:
        ema = round(score * EMA_ALPHA + ema * (1 - EMA_ALPHA), 2)
        ema_history.append(ema)

    previous_ema = ema_history[-2] if len(ema_history) > 1 else ema_history[-1]
    return ema_history[-1], previous_ema, ema_history


def _level_from_ema(current_level: str, ema_score: float, sample_count: int) -> str:
    """Derive trader level from EMA only, with hysteresis to prevent rapid switching."""
    level = current_level if current_level in RISK_LEVELS else "high_risk"

    if sample_count < PROMOTION_SAMPLE_SIZE:
        return level

    ema = _clamp_score(ema_score)

    if level == "high_risk":
        if ema >= PROMOTION_THRESHOLDS["high_risk"]:
            return "moderate"
        return level

    if level == "moderate":
        if ema >= PROMOTION_THRESHOLDS["moderate"]:
            return "disciplined"
        if ema < DEMOTION_THRESHOLDS["moderate"]:
            return "high_risk"
        return level

    if level == "disciplined":
        if ema < DEMOTION_THRESHOLDS["disciplined"]:
            return "moderate"
        return level

    return level


def init_risk_management_db() -> None:
    with get_connection() as connection:
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS risk_management_state (
                user_id INTEGER PRIMARY KEY,
                trader_level TEXT NOT NULL,
                cooldown_until TEXT,
                permissions_json TEXT NOT NULL,
                restrictions_json TEXT NOT NULL,
                recommendations_json TEXT NOT NULL,
                validation_state_json TEXT NOT NULL,
                level_progress_json TEXT NOT NULL,
                consecutive_clean_trades INTEGER NOT NULL DEFAULT 0,
                last_completed_trade_id TEXT,
                updated_at TEXT DEFAULT CURRENT_TIMESTAMP
            )
            """
        )
        connection.commit()


def _config_for(level_key: str) -> dict[str, Any]:
    return RISK_LEVELS.get(level_key, RISK_LEVELS["high_risk"])


def _permissions(config: dict[str, Any], *, allowed: bool = True) -> dict[str, Any]:
    return {
        "canTrade": bool(allowed),
        "allowedLeverage": config["allowed_leverage"],
        "recommendedLeverage": config["recommended_leverage"],
        "capitalAllocationPct": config["capital_allocation_pct"],
        "riskPerTradePct": config["risk_per_trade_pct"],
        "takeProfitMode": config.get("take_profit_mode", "manual"),
        "stopLossMode": config.get("stop_loss_mode", "manual"),
        "autoTakeProfit": str(config.get("take_profit_mode", "")).startswith("auto"),
        "autoStopLoss": str(config.get("stop_loss_mode", "")).startswith("auto"),
        "takeProfitEditable": config.get("take_profit_mode") != "auto_locked",
        "stopLossEditable": config.get("stop_loss_mode") != "auto_locked",
        "riskRewardRatio": config.get("risk_reward_ratio"),
        "maximumOpenPositions": config.get("maximum_open_positions", 1),
    }


def _restrictions(config: dict[str, Any]) -> dict[str, Any]:
    rejected_leverage = [
        leverage
        for leverage in RISK_LEVELS["disciplined"]["allowed_leverage"]
        if leverage not in config["allowed_leverage"]
    ]
    return {
        "rejectedLeverage": rejected_leverage,
        "cooldownMinutes": config["cooldown_minutes"],
        "takeProfitMode": config.get("take_profit_mode", "manual"),
        "stopLossMode": config.get("stop_loss_mode", "manual"),
        "maximumOpenPositions": config.get("maximum_open_positions", 1),
    }


def _restriction_items(config: dict[str, Any], max_trade_value: float) -> list[str]:
    restrictions: list[str] = []
    rejected_leverage = [
        leverage
        for leverage in RISK_LEVELS["disciplined"]["allowed_leverage"]
        if leverage not in config["allowed_leverage"]
    ]
    if rejected_leverage:
        restrictions.append(
            "Disabled leverage: "
            + ", ".join(f"{leverage}x" for leverage in rejected_leverage)
        )
    if config.get("label") == "High Risk":
        restrictions.append("Take Profit and Stop Loss must be entered manually.")
    elif config.get("take_profit_mode") == "auto_locked":
        restrictions.append("Take Profit is automatically generated and locked.")
    elif config.get("take_profit_mode") == "auto_editable":
        restrictions.append("Take Profit is automatically generated and can be edited, but not removed.")
    if config.get("stop_loss_mode") == "auto_locked":
        restrictions.append("Stop Loss is automatically generated and locked.")
    elif config.get("stop_loss_mode") == "auto_editable":
        restrictions.append("Stop Loss is automatically generated and can be edited, but not removed.")
    restrictions.append(f"Maximum Open Positions: {config.get('maximum_open_positions', 1)}.")
    if config.get("risk_reward_ratio"):
        restrictions.append(f"Risk Reward: 1:{config['risk_reward_ratio']}.")
    if config["cooldown_minutes"] > 0:
        restrictions.append(f"Cooldown: {config['cooldown_minutes']} minutes after each completed trade.")
    restrictions.extend(
        [
            f"Capital Allocation Limit: {config['capital_allocation_pct']}% of current account balance.",
            f"Risk Per Trade: {config['risk_per_trade_pct']}% of trade value.",
            f"Maximum Trade Value: ${max_trade_value:,.2f}.",
        ]
    )
    return restrictions


def _progression(level_key: str, progress: dict[str, Any]) -> dict[str, Any]:
    if level_key == "high_risk":
        next_level = "Moderate"
        requirements = [
            "EMA >= 40.",
            "At least 10 completed psychology scores are required before promotion.",
        ]
    elif level_key == "moderate":
        next_level = "Disciplined"
        requirements = [
            "EMA >= 75.",
            "Demotion occurs if EMA drops below 35.",
        ]
    else:
        next_level = None
        requirements = [
            "Maintain EMA >= 70.",
            "Demotion occurs if EMA drops below 70.",
        ]

    return {
        **progress,
        "currentLevelLabel": _config_for(level_key)["label"],
        "nextLevel": next_level,
        "requirements": requirements,
    }


def _level_cards(active_level_key: str) -> list[dict[str, Any]]:
    return [
        {
            "key": level_key,
            "label": RISK_LEVELS[level_key]["label"],
            "color": LEVEL_COLORS[level_key],
            "active": level_key == active_level_key,
        }
        for level_key in LEVEL_ORDER
    ]


def _initial_progress(level_key: str) -> dict[str, Any]:
    return {
        "currentLevel": level_key,
        "consecutiveCleanTrades": 0,
        "requiredCleanTrades": SCORE_HISTORY_LIMIT,
        "scoreHistory": [],
        "emaHistory": [],
        "currentEma": 0.0,
        "previousEma": 0.0,
        "emaSampleCount": 0,
        "lastEvaluation": None,
        "lastUpdated": None,
        "lastTransition": None,
    }


def _state_row(user_id: int) -> dict[str, Any] | None:
    init_risk_management_db()
    with get_connection() as connection:
        row = connection.execute(
            "SELECT * FROM risk_management_state WHERE user_id = ?",
            (user_id,),
        ).fetchone()
    return dict(row) if row else None


def _persist_state(
    *,
    user_id: int,
    level_key: str,
    cooldown_until: datetime | None,
    recommendations: list[str],
    validation_state: dict[str, Any] | None,
    progress: dict[str, Any],
    consecutive_clean_trades: int,
    last_completed_trade_id: str | None,
) -> None:
    config = _config_for(level_key)
    init_risk_management_db()
    with get_connection() as connection:
        connection.execute(
            """
            INSERT INTO risk_management_state (
                user_id, trader_level, cooldown_until, permissions_json, restrictions_json,
                recommendations_json, validation_state_json, level_progress_json,
                consecutive_clean_trades, last_completed_trade_id, updated_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP)
            ON CONFLICT(user_id) DO UPDATE SET
                trader_level = excluded.trader_level,
                cooldown_until = excluded.cooldown_until,
                permissions_json = excluded.permissions_json,
                restrictions_json = excluded.restrictions_json,
                recommendations_json = excluded.recommendations_json,
                validation_state_json = excluded.validation_state_json,
                level_progress_json = excluded.level_progress_json,
                consecutive_clean_trades = excluded.consecutive_clean_trades,
                last_completed_trade_id = excluded.last_completed_trade_id,
                updated_at = CURRENT_TIMESTAMP
            """,
            (
                user_id,
                level_key,
                _format_time(cooldown_until),
                _encode_json(_permissions(config)),
                _encode_json(_restrictions(config)),
                _encode_json(recommendations),
                _encode_json(validation_state or {"allowed": True, "violations": []}),
                _encode_json(progress),
                max(0, int(consecutive_clean_trades)),
                last_completed_trade_id,
            ),
        )
        connection.commit()


def _load_or_create_state(user_id: int, score: float) -> dict[str, Any]:
    row = _state_row(user_id)
    if row:
        return row

    level_key = "high_risk"
    config = _config_for(level_key)
    recommendations = _build_recommendations(
        level_key=level_key,
        score=score,
        config=config,
        violations=[],
        cooldown_remaining=0,
    )
    progress = _initial_progress(level_key)
    _persist_state(
        user_id=user_id,
        level_key=level_key,
        cooldown_until=None,
        recommendations=recommendations,
        validation_state={"allowed": True, "violations": []},
        progress=progress,
        consecutive_clean_trades=0,
        last_completed_trade_id=None,
    )
    return _state_row(user_id) or {
        "trader_level": level_key,
        "cooldown_until": None,
        "recommendations_json": _encode_json(recommendations),
        "validation_state_json": _encode_json({"allowed": True, "violations": []}),
        "level_progress_json": _encode_json(progress),
        "consecutive_clean_trades": 0,
        "last_completed_trade_id": None,
    }


def _cooldown_from_state(row: dict[str, Any], config: dict[str, Any]) -> dict[str, Any]:
    cooldown_until = _parse_time(row.get("cooldown_until"))
    remaining = 0
    if cooldown_until:
        remaining = max(0, int((cooldown_until - datetime.now()).total_seconds()))
    return {
        "active": remaining > 0,
        "remainingSeconds": remaining,
        "cooldownMinutes": int(config["cooldown_minutes"]),
        "cooldownUntil": _format_time(cooldown_until),
        "lastCompletedTradeId": row.get("last_completed_trade_id"),
    }


def _latest_open_position(user_id: int) -> dict[str, Any] | None:
    return find_open_position(get_all_trades(user_id))


def _stop_loss_loss(
    *,
    side: Any,
    price: Any,
    quantity: Any,
    stop_loss: Any,
) -> float | None:
    sl = _optional_number(stop_loss)
    entry = _optional_number(price)
    qty = _optional_number(quantity)
    if sl is None or entry is None or qty is None:
        return None
    direction = str(side or "buy").strip().lower()
    if direction == "sell":
        return max(0.0, sl - entry) * qty
    return max(0.0, entry - sl) * qty


def _auto_protection(
    *,
    side: Any,
    price: Any,
    config: dict[str, Any],
    level_key: str | None = None,
) -> dict[str, Any]:
    entry = _optional_number(price)
    ratio = _number(config.get("risk_reward_ratio"), 2.0)
    if entry is None or entry <= 0 or not ratio:
        return {"takeProfit": None, "stopLoss": None, "riskRewardRatio": ratio}

    direction = str(side or "buy").strip().lower()
    risk_distance = round(entry * (_number(config.get("risk_per_trade_pct")) / 100.0), 2)
    reward_distance = round(risk_distance * ratio, 2)
    if direction == "sell":
        stop_loss = entry + risk_distance
        take_profit = entry - reward_distance
    else:
        stop_loss = entry - risk_distance
        take_profit = entry + reward_distance

    return {
        "takeProfit": round(take_profit, 2),
        "stopLoss": round(stop_loss, 2),
        "riskRewardRatio": ratio,
    }


def _protection_is_valid(*, side: Any, price: Any, take_profit: Any, stop_loss: Any) -> bool:
    entry = _optional_number(price)
    tp = _optional_number(take_profit)
    sl = _optional_number(stop_loss)
    if entry is None or tp is None or sl is None:
        return False
    direction = str(side or "buy").strip().lower()
    if direction == "sell":
        return tp < entry < sl
    return sl < entry < tp


def _protection_errors(*, side: Any, price: Any, take_profit: Any, stop_loss: Any) -> list[str]:
    entry = _optional_number(price)
    tp = _optional_number(take_profit)
    sl = _optional_number(stop_loss)
    if entry is None or tp is None or sl is None:
        return [MISSING_PROTECTION_REASON]

    direction = str(side or "buy").strip().lower()
    errors: list[str] = []
    if direction == "sell":
        if not tp < entry:
            errors.append(TP_DIRECTION_REASON)
        if not sl > entry:
            errors.append(SL_DIRECTION_REASON)
    else:
        if not tp > entry:
            errors.append(TP_DIRECTION_REASON)
        if not sl < entry:
            errors.append(SL_DIRECTION_REASON)
    return errors


def _risk_reward_ratio(*, side: Any, price: Any, take_profit: Any, stop_loss: Any) -> float | None:
    # delegate to shared implementation which accepts raw values
    r = risk_reward_ratio_from_values(side, price, take_profit, stop_loss)
    return float(r) if r is not None else None


def _build_recommendations(
    *,
    level_key: str,
    score: float,
    config: dict[str, Any],
    violations: list[str],
    cooldown_remaining: int,
) -> list[str]:
    recommendations: list[str] = []
    violation_text = " ".join(violations).lower()

    if "leverage" in violation_text:
        recommendations.append(
            f"Reduce leverage to one of the allowed values: "
            f"{', '.join(str(item) + 'x' for item in config['allowed_leverage'])}."
        )
    if "capital allocation" in violation_text or "trade value" in violation_text:
        recommendations.append("Reduce position size so trade value stays inside the level allocation limit.")
    if "stop loss" in violation_text:
        recommendations.append("Use a Stop Loss that follows the current level rules.")
    if "take profit" in violation_text:
        recommendations.append("Use a Take Profit that follows the current level rules.")
    if "cooldown" in violation_text:
        recommendations.append(f"Wait {cooldown_remaining} seconds for cooldown to expire before trading again.")
    if "open position" in violation_text:
        recommendations.append("Close the current open position before opening another trade.")

    if not recommendations:
        recommendations.extend(
            [
                f"Use {config['recommended_leverage']}x or lower for the current {config['label']} level.",
                f"Keep trade value within {config['capital_allocation_pct']}% of current account balance.",
            ]
        )
        if level_key == "high_risk":
            recommendations.extend(
                [
                    "Follow the generated Take Profit and Stop Loss.",
                    "Use only the allowed leverage values.",
                    "Focus on consistent execution.",
                    "Improve your psychology EMA before increasing trading freedom.",
                ]
            )
        elif level_key == "moderate":
            recommendations.extend(
                [
                    "Continue disciplined execution.",
                    "Maintain a minimum Risk Reward Ratio of 1:2.",
                    "Avoid unnecessary leverage increases.",
                    "Improve your EMA toward the Disciplined level.",
                ]
            )
        elif level_key == "disciplined":
            recommendations.extend(
                [
                    "Maintain disciplined trading.",
                    "Continue journaling your trades.",
                    "Avoid unnecessary leverage.",
                    "Maintain your Psychology EMA.",
                ]
            )
        if config.get("take_profit_mode", "").startswith("auto"):
            recommendations.append("Trade using the automatically generated TP and SL.")
        if config.get("next_level"):
            recommendations.append(
                f"Improve your EMA to progress toward {config['next_level']}."
            )
        else:
            recommendations.append("Maintain your EMA above 70 to keep Disciplined permissions.")

    return recommendations[:6]


def _status_response(
    *,
    user_id: int,
    account_balance: float,
    score: float,
    row: dict[str, Any],
    validation_state: dict[str, Any] | None = None,
    recommendations: list[str] | None = None,
) -> dict[str, Any]:
    level_key = row.get("trader_level") or "high_risk"
    progress = _decode_json(row.get("level_progress_json"), _initial_progress(level_key))
    score_history = _progress_history(progress)
    if not score_history:
        level_key = "high_risk"
        progress = {**progress, "currentLevel": level_key}

    if score_history:
        current_ema, previous_ema, ema_history = _calculate_ema_from_scores(score_history)
    else:
        current_ema = 0.0
        previous_ema = 0.0
        ema_history = []

    last_updated = progress.get("lastUpdated") or row.get("updated_at")

    progress = {
        **progress,
        "scoreHistory": score_history,
        "emaHistory": ema_history,
        "currentEma": current_ema,
        "previousEma": previous_ema,
        "emaSampleCount": len(score_history),
        "lastUpdated": last_updated,
    }
    config = _config_for(level_key)
    balance = max(0.0, _number(account_balance))
    max_trade_value = balance * (config["capital_allocation_pct"] / 100.0)
    max_loss = max_trade_value * (config["risk_per_trade_pct"] / 100.0)
    cooldown = _cooldown_from_state(row, config)
    progression = _progression(level_key, progress)
    saved_validation = _decode_json(row.get("validation_state_json"), {"allowed": True, "violations": []})
    active_validation = validation_state or saved_validation
    active_recommendations = recommendations or _decode_json(row.get("recommendations_json"), [])
    if not active_recommendations:
        active_recommendations = _build_recommendations(
            level_key=level_key,
            score=score,
            config=config,
            violations=[],
            cooldown_remaining=cooldown["remainingSeconds"],
        )
    active_restrictions = _restriction_items(config, max_trade_value)
    active_allowed = bool(active_validation.get("allowed", True)) and not cooldown["active"]
    availability_reason = None
    availability_status = "ready"
    if cooldown["active"]:
        availability_reason = COOLDOWN_REASON
        availability_status = "cooldown"
    elif not active_validation.get("allowed", True):
        availability_reason = active_validation.get("violationReason") or "Trading is currently blocked by the risk policy."
        availability_status = "blocked"

    response = {
        "traderLevel": config["label"],
        "levelKey": level_key,
        "level": config["label"],
        "overallScore": score,
        "currentOverallScore": score,
        "currentEma": current_ema,
        "ema": current_ema,
        "emaScore": current_ema,
        "emaHistory": ema_history,
        "emaSampleCount": len(score_history),
        "lastUpdated": last_updated,
        "psychologyPerformance": score,
        "allowedLeverage": config["allowed_leverage"],
        "recommendedLeverage": config["recommended_leverage"],
        "capitalAllocation": config["capital_allocation_pct"],
        "capitalAllocationPct": config["capital_allocation_pct"],
        "maximumTradeValue": round(max_trade_value, 2),
        "riskPerTrade": config["risk_per_trade_pct"],
        "riskPerTradePct": config["risk_per_trade_pct"],
        "mandatoryTP": bool(config.get("mandatory_take_profit")),
        "mandatorySL": bool(config.get("mandatory_stop_loss")),
        "cooldownStatus": cooldown["active"],
        "cooldownRemaining": cooldown["remainingSeconds"],
        "remainingTime": cooldown["remainingSeconds"],
        "cooldown": cooldown,
        "tradingAvailability": {
            "canTrade": active_allowed,
            "status": availability_status,
            "reason": availability_reason,
            "remainingSeconds": cooldown["remainingSeconds"],
            "cooldownActive": cooldown["active"],
            "message": COOLDOWN_REASON if cooldown["active"] else "Trading is available." if active_allowed else "Trading is currently blocked by the risk policy.",
        },
        "tradingStatus": availability_status,
        "tradingPermissions": _permissions(config, allowed=active_allowed),
        "tradingRestrictions": _restrictions(config),
        "permissions": _permissions(config, allowed=active_allowed),
        "restrictions": _restrictions(config),
        "recommendations": active_recommendations,
        "levelProgression": progression,
        "validationResult": bool(active_validation.get("allowed", True)),
        "violationReason": active_validation.get("violationReason"),
        "violations": active_validation.get("violations", []),
        "rules": {
            "scoreRange": [config["score_min"], config["score_max"]],
            "allowedLeverage": config["allowed_leverage"],
            "recommendedLeverage": config["recommended_leverage"],
            "capitalAllocationPct": config["capital_allocation_pct"],
            "riskPerTradePct": config["risk_per_trade_pct"],
            "mandatoryTakeProfit": bool(config.get("mandatory_take_profit")),
            "recommendedTakeProfit": bool(config.get("recommended_take_profit")),
            "mandatoryStopLoss": bool(config.get("mandatory_stop_loss")),
            "takeProfitMode": config.get("take_profit_mode", "manual"),
            "stopLossMode": config.get("stop_loss_mode", "manual"),
            "autoTakeProfit": str(config.get("take_profit_mode", "")).startswith("auto"),
            "autoStopLoss": str(config.get("stop_loss_mode", "")).startswith("auto"),
            "takeProfitEditable": config.get("take_profit_mode") != "auto_locked",
            "stopLossEditable": config.get("stop_loss_mode") != "auto_locked",
            "riskRewardRatio": config.get("risk_reward_ratio"),
            "maximumOpenPositions": config.get("maximum_open_positions", 1),
            "cooldownMinutes": config["cooldown_minutes"],
        },
        "limits": {
            "currentAccountBalance": round(balance, 2),
            "maxTradeValue": round(max_trade_value, 2),
            "maxLossPerTrade": round(max_loss, 2),
        },
        "presentation": {
            "levels": _level_cards(level_key),
            "activeLevel": {
                "key": level_key,
                "label": config["label"],
                "color": LEVEL_COLORS[level_key],
                "reason": LEVEL_REASONS[level_key],
            },
            "tradingPermissions": [
                {"label": "Trader Level", "value": config["label"]},
                {"label": "Current Overall Score", "value": f"{score:.2f}"},
                {"label": "Current EMA", "value": f"{current_ema:.2f}"},
                {"label": "Allowed Leverage", "value": ", ".join(f"{item}x" for item in config["allowed_leverage"])},
                {"label": "Recommended Leverage", "value": f"{config['recommended_leverage']}x"},
                {"label": "Maximum Capital Allocation", "value": f"{config['capital_allocation_pct']}%"},
                {"label": "Maximum Trade Value", "value": f"${max_trade_value:,.2f}"},
                {"label": "Take Profit", "value": str(config.get("take_profit_mode", "manual")).replace("_", " ").title()},
                {"label": "Stop Loss", "value": str(config.get("stop_loss_mode", "manual")).replace("_", " ").title()},
                {"label": "Max Open Positions", "value": str(config.get("maximum_open_positions", 1))},
                {"label": "Cooldown Time", "value": f"{config['cooldown_minutes']} minutes"},
            ],
            "tradingRestrictions": active_restrictions,
            "recommendations": active_recommendations,
            "levelProgression": progression,
        },
        "explanation": (
            "Risk permissions, restrictions, validation, cooldown, and level progression "
            "come from the centralized backend Risk Management Engine."
        ),
    }
    return response


def risk_status(
    user_id: int,
    account_balance: float,
    *,
    current_trade: dict[str, Any] | None = None,
    current_trader_level: str | None = None,
    existing_permissions: dict[str, Any] | None = None,
    current_cooldown_state: dict[str, Any] | None = None,
    current_open_position: dict[str, Any] | None = None,
) -> dict[str, Any]:
    score = _psychology_score(get_profile(user_id))
    row = _load_or_create_state(user_id, score)
    saved_validation = {"allowed": True, "violations": [], "violationReason": None}

    if current_trade is not None:
        account_balance = _number(current_trade.get("accountBalance", account_balance)) or account_balance

    if current_trader_level is not None:
        row = dict(row)
        row["trader_level"] = current_trader_level

    if existing_permissions is not None:
        row = dict(row)
        row["permissions_json"] = _encode_json(existing_permissions)

    if current_cooldown_state is not None:
        row = dict(row)
        saved_validation = dict(saved_validation)
        saved_validation.setdefault("cooldown", current_cooldown_state)

    if current_open_position is not None:
        row = dict(row)
        saved_validation = dict(saved_validation)
        saved_validation["hasOpenPosition"] = True

    return _status_response(user_id=user_id, account_balance=account_balance, score=score, row=row, validation_state=saved_validation)


def _collect_order_validation_violations(
    *,
    level_key: str,
    config: dict[str, Any],
    rules: dict[str, Any],
    limits: dict[str, Any],
    cooldown: dict[str, Any],
    current_open_position: dict[str, Any] | None,
    normalized_leverage: int,
    normalized_trade_value: float,
) -> list[str]:
    violations: list[str] = []

    if level_key not in RISK_LEVELS:
        violations.append("The trader level is not recognized by the risk policy.")

    if normalized_leverage not in rules["allowedLeverage"]:
        violations.append(
            f"{config['label']} traders may only use leverage: "
            f"{', '.join(str(item) + 'x' for item in rules['allowedLeverage'])}."
        )

    if normalized_trade_value > limits["maxTradeValue"]:
        violations.append(CAPITAL_ALLOCATION_REASON)

    if level_key == "high_risk" and normalized_leverage > 25:
        violations.append("High Risk traders are limited to 25x leverage or lower.")
    elif level_key == "moderate" and normalized_leverage > 100:
        violations.append("Moderate traders are limited to 100x leverage or lower.")
    elif level_key == "disciplined" and normalized_leverage > 200:
        violations.append("Disciplined traders are limited to 200x leverage or lower.")

    if current_open_position and config.get("maximum_open_positions", 1) <= 1:
        violations.append(OPEN_POSITION_REASON)

    if cooldown["active"]:
        violations.append(COOLDOWN_REASON)

    return violations


def validate_order(
    *,
    user_id: int,
    account_balance: float,
    trade_value: float,
    leverage: float,
    take_profit: Any = None,
    stop_loss: Any = None,
    side: str | None = None,
    price: float | None = None,
    quantity: float | None = None,
    current_open_position: dict[str, Any] | None = None,
    check_persisted_open_position: bool = True,
) -> dict[str, Any]:
    score = _psychology_score(get_profile(user_id))
    row = _load_or_create_state(user_id, score)
    status = _status_response(user_id=user_id, account_balance=account_balance, score=score, row=row)
    level_key = status["levelKey"]
    config = _config_for(level_key)
    rules = status["rules"]
    limits = status["limits"]
    cooldown = status["cooldown"]
    violations: list[str] = []

    normalized_leverage = int(_number(leverage))
    normalized_trade_value = max(0.0, _number(trade_value))
    normalized_price = _optional_number(price)
    normalized_quantity = _optional_number(quantity)
    final_take_profit = _optional_number(take_profit)
    final_stop_loss = _optional_number(stop_loss)
    take_profit_mode = config.get("take_profit_mode", "manual")
    stop_loss_mode = config.get("stop_loss_mode", "manual")
    auto_protection_applied = take_profit_mode.startswith("auto") or stop_loss_mode.startswith("auto")
    generated_protection = _auto_protection(side=side, price=normalized_price, config=config, level_key=level_key) if auto_protection_applied else {
        "takeProfit": None,
        "stopLoss": None,
        "riskRewardRatio": None,
    }

    if current_open_position is None and check_persisted_open_position:
        current_open_position = _latest_open_position(user_id)

    violations.extend(
        _collect_order_validation_violations(
            level_key=level_key,
            config=config,
            rules=rules,
            limits=limits,
            cooldown=cooldown,
            current_open_position=current_open_position,
            normalized_leverage=normalized_leverage,
            normalized_trade_value=normalized_trade_value,
        )
    )

    if take_profit_mode == "auto_locked":
        final_take_profit = generated_protection["takeProfit"]
    elif take_profit_mode == "auto_editable" and final_take_profit is None:
        final_take_profit = generated_protection["takeProfit"]

    if stop_loss_mode == "auto_locked":
        final_stop_loss = generated_protection["stopLoss"]
    elif stop_loss_mode == "auto_editable" and final_stop_loss is None:
        final_stop_loss = generated_protection["stopLoss"]

    protection_errors = _protection_errors(
        side=side,
        price=normalized_price,
        take_profit=final_take_profit,
        stop_loss=final_stop_loss,
    )
    if protection_errors:
        violations.extend(protection_errors)

    if normalized_price is not None and normalized_quantity is not None and final_stop_loss is not None:
        max_loss = normalized_trade_value * (_number(config.get("risk_per_trade_pct")) / 100.0)
        actual_loss = _stop_loss_loss(
            side=side,
            price=normalized_price,
            quantity=normalized_quantity,
            stop_loss=final_stop_loss,
        )
        if actual_loss is not None and actual_loss > max_loss + 1e-9:
            violations.append(RISK_PER_TRADE_REASON)

    risk_reward_ratio = _risk_reward_ratio(
        side=side,
        price=normalized_price,
        take_profit=final_take_profit,
        stop_loss=final_stop_loss,
    )
    minimum_ratio = _number(config.get("risk_reward_ratio"))
    if minimum_ratio and risk_reward_ratio is not None and risk_reward_ratio + 1e-9 < minimum_ratio:
        violations.append(RISK_REWARD_REASON)

    validation_state = {
        "allowed": not violations,
        "violations": violations,
        "violationReason": violations[0] if violations else None,
        "checkedAt": _format_time(datetime.now()),
    }
    recommendations = _build_recommendations(
        level_key=level_key,
        score=score,
        config=config,
        violations=violations,
        cooldown_remaining=cooldown["remainingSeconds"],
    )
    progress = _decode_json(row.get("level_progress_json"), _initial_progress(level_key))
    _persist_state(
        user_id=user_id,
        level_key=level_key,
        cooldown_until=_parse_time(row.get("cooldown_until")),
        recommendations=recommendations,
        validation_state=validation_state,
        progress=progress,
        consecutive_clean_trades=int(row.get("consecutive_clean_trades") or 0),
        last_completed_trade_id=row.get("last_completed_trade_id"),
    )

    response = _status_response(
        user_id=user_id,
        account_balance=account_balance,
        score=score,
        row=_state_row(user_id) or row,
        validation_state=validation_state,
        recommendations=recommendations,
    )
    response.update(
        {
            "allowed": not violations,
            "order": {
                "tradeValue": round(normalized_trade_value, 2),
                "leverage": normalized_leverage,
                "marginUsed": round(normalized_trade_value / max(1, normalized_leverage), 2),
                "takeProfit": final_take_profit,
                "stopLoss": final_stop_loss,
                "riskRewardRatio": None if risk_reward_ratio is None else round(risk_reward_ratio, 2),
                "autoProtection": {
                    "applied": auto_protection_applied,
                    "locked": take_profit_mode == "auto_locked" or stop_loss_mode == "auto_locked",
                    **generated_protection,
                },
            },
            "decision": "approved" if not violations else "rejected",
        }
    )
    return response


def validate_trade_exit(
    *,
    user_id: int,
    exit_reason: str | None = None,
) -> dict[str, Any]:
    score = _psychology_score(get_profile(user_id))
    row = _load_or_create_state(user_id, score)
    config = _config_for(row.get("trader_level") or "high_risk")
    violations: list[str] = []

    return {
        "allowed": not violations,
        "decision": "approved" if not violations else "rejected",
        "violations": violations,
        "violationReason": violations[0] if violations else None,
        "checkedAt": _format_time(datetime.now()),
        "traderLevel": config["label"],
    }


def evaluate_completed_trade(
    *,
    user_id: int,
    completed_trade: dict[str, Any],
    had_risk_violation: bool = False,
) -> dict[str, Any]:
    score = _psychology_score(get_profile(user_id))
    row = _load_or_create_state(user_id, score)
    current_level = row.get("trader_level") or "high_risk"
    completed_at = _parse_time(completed_trade.get("closed")) or datetime.now()
    trade_id = str(completed_trade.get("id") or completed_trade.get("Trade_ID") or "")
    last_trade_id = row.get("last_completed_trade_id")
    previous_progress = _decode_json(row.get("level_progress_json"), _initial_progress(current_level))
    score_history = _progress_history(previous_progress)
    if not score_history and int(previous_progress.get("emaSampleCount") or 0) == 0:
        current_level = "high_risk"
    previous_level = current_level

    if trade_id and trade_id != str(last_trade_id or ""):
        score_history = [*score_history, score][-SCORE_HISTORY_LIMIT:]

    current_ema, previous_ema_value, updated_ema_history = _calculate_ema_from_scores(score_history)
    current_level = _level_from_ema(current_level, current_ema, len(score_history))

    next_config = _config_for(current_level)
    cooldown_until = None
    exit_reason = str(completed_trade.get("exitReason") or "").strip()
    if next_config["cooldown_minutes"] > 0 and exit_reason in {"Take Profit", "Stop Loss", "Manual Exit"}:
        cooldown_until = completed_at + timedelta(minutes=int(next_config["cooldown_minutes"]))

    evaluated_at = _format_time(datetime.now())
    progress = {
        "currentLevel": current_level,
        "previousLevel": previous_level,
        "consecutiveCleanTrades": len(score_history),
        "requiredCleanTrades": SCORE_HISTORY_LIMIT,
        "scoreHistory": score_history,
        "emaHistory": updated_ema_history,
        "currentEma": current_ema,
        "previousEma": previous_ema_value,
        "emaSampleCount": len(score_history),
        "lastEvaluation": evaluated_at,
        "lastUpdated": evaluated_at,
        "lastTransition": evaluated_at if current_level != previous_level else previous_progress.get("lastTransition"),
        "lastCompletedTradeId": trade_id or None,
    }
    recommendations = _build_recommendations(
        level_key=current_level,
        score=score,
        config=next_config,
        violations=[] if not had_risk_violation else ["risk management violation"],
        cooldown_remaining=0,
    )
    balance = _number(find_user_by_id(user_id).get("balance")) if find_user_by_id(user_id) else 0.0
    _persist_state(
        user_id=user_id,
        level_key=current_level,
        cooldown_until=cooldown_until,
        recommendations=recommendations,
        validation_state={
            "allowed": not had_risk_violation,
            "violations": [] if not had_risk_violation else ["Completed trade had a Risk Management violation."],
            "violationReason": None if not had_risk_violation else "Completed trade had a Risk Management violation.",
            "checkedAt": _format_time(datetime.now()),
        },
        progress=progress,
        consecutive_clean_trades=len(score_history),
        last_completed_trade_id=trade_id or last_trade_id,
    )
    return risk_status(user_id, balance)
