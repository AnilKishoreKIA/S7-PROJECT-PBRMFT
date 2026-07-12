from __future__ import annotations

import logging
from datetime import datetime, timezone
from typing import Any

logger = logging.getLogger(__name__)

RL_STATE_VERSION = "q-learning-performance-v1"

OUTPUT_KEYS = ["discipline", "fomo", "emotional", "revenge", "overtrading", "risk"]
ACTIONS = [-10.0, -5.0, 0.0, 5.0, 10.0]

ALPHA = 0.16
GAMMA = 0.82
MIN_ALPHA = 0.03
PERFORMANCE_SMOOTHING_RATE = 0.25
PERFORMANCE_BASELINE_WEIGHT = 0.72
PERFORMANCE_ACTION_WEIGHT = 0.8
PERFORMANCE_QVALUE_WEIGHT = 3.5
PERFORMANCE_REWARD_WEIGHT = 4.5
PERFORMANCE_MAX_DELTA = 12.0


def _number(value: Any, default: float = 0.0) -> float:
    try:
        return float(value)
    except (TypeError, ValueError):
        return default


def _clamp(value: Any, low: float = 0.0, high: float = 100.0) -> float:
    return round(max(low, min(high, _number(value))), 2)


def _factor_performance(rf_prediction: dict[str, Any]) -> float:
    return _clamp(
        (0.30 * _number(rf_prediction.get("discipline")))
        + (0.15 * (100.0 - _number(rf_prediction.get("fomo"))))
        + (0.15 * (100.0 - _number(rf_prediction.get("emotional"))))
        + (0.15 * (100.0 - _number(rf_prediction.get("revenge"))))
        + (0.10 * (100.0 - _number(rf_prediction.get("overtrading"))))
        + (0.15 * (100.0 - _number(rf_prediction.get("risk"))))
    )


def default_state() -> dict[str, Any]:
    return {
        "version": RL_STATE_VERSION,
        "trade_count": 0,
        "q_table": {},
        "reward_avg": 0.0,
        "performance": 50.0,
        "last_trade_id": None,
        "previous_state": None,
        "previous_action": None,
    }


def ensure_state(state: dict[str, Any] | None) -> dict[str, Any]:
    if not state or state.get("version") != RL_STATE_VERSION:
        return default_state()

    next_state = default_state()
    next_state.update(state)
    next_state["trade_count"] = max(0, int(_number(next_state.get("trade_count"))))
    next_state["reward_avg"] = max(-1.0, min(1.0, _number(next_state.get("reward_avg"))))
    next_state["performance"] = _clamp(next_state.get("performance"), 0.0, 100.0)
    next_state["q_table"] = next_state.get("q_table") if isinstance(next_state.get("q_table"), dict) else {}
    return next_state


def _bucket(value: float, boundaries: list[float], labels: list[str]) -> str:
    for boundary, label in zip(boundaries, labels, strict=False):
        if value <= boundary:
            return label
    return labels[-1]


def _state_key(feature_record: dict[str, Any], rf_prediction: dict[str, Any]) -> str:
    pnl = _number(feature_record.get("PnL"))
    leverage = _number(feature_record.get("Leverage"))
    risk = _number(feature_record.get("Account_Risk_Percent"))
    trades_per_day = _number(feature_record.get("Trades_Per_Day"))
    loss_streak = _number(feature_record.get("Consecutive_Losses"))
    protected = int(_number(feature_record.get("TP_Used")) > 0) + int(_number(feature_record.get("SL_Used")) > 0)
    rf_score = _factor_performance(rf_prediction)

    return "|".join(
        [
            f"rf:{_bucket(rf_score, [40, 55, 70, 85], ['poor', 'weak', 'steady', 'strong', 'elite'])}",
            f"pnl:{'win' if pnl > 0 else 'loss' if pnl < 0 else 'flat'}",
            f"lev:{_bucket(leverage, [10, 25, 50], ['low', 'medium', 'high', 'extreme'])}",
            f"risk:{_bucket(risk, [1, 3, 6], ['low', 'normal', 'high', 'danger'])}",
            f"freq:{_bucket(trades_per_day, [2, 4, 7], ['calm', 'active', 'busy', 'over'])}",
            f"loss:{_bucket(loss_streak, [0, 1, 3], ['none', 'one', 'chain', 'spiral'])}",
            f"prot:{protected}",
        ]
    )


def _q_values(state: dict[str, Any], state_key: str) -> dict[str, float]:
    table = state.setdefault("q_table", {})
    values = table.setdefault(state_key, {str(action): 0.0 for action in ACTIONS})
    for action in ACTIONS:
        values.setdefault(str(action), 0.0)
        values[str(action)] = max(-1.0, min(1.0, _number(values[str(action)])))
    return values


def _best_action(state: dict[str, Any], state_key: str) -> float:
    values = _q_values(state, state_key)
    return max(ACTIONS, key=lambda action: (values[str(action)], -abs(action)))


def _reward(feature_record: dict[str, Any], rf_prediction: dict[str, Any]) -> float:
    pnl = _number(feature_record.get("PnL"))
    rr = _number(feature_record.get("Risk_Reward_Ratio"), 1.0)
    leverage = _number(feature_record.get("Leverage"), 1.0)
    trades_per_day = _number(feature_record.get("Trades_Per_Day"))
    drawdown = _number(feature_record.get("Drawdown_Percent"))
    manual_exit_rate = _number(feature_record.get("Manual_Exit_Rate"))
    tp_used = min(1.0, max(0.0, _number(feature_record.get("TP_Used"))))
    sl_used = min(1.0, max(0.0, _number(feature_record.get("SL_Used"))))
    rf_score = _factor_performance(rf_prediction)

    pnl_signal = 0.45 if pnl > 0 else -0.35 if pnl < 0 else 0.0
    protection_signal = ((tp_used + sl_used) / 2.0) * 0.35
    rr_signal = max(-0.25, min(0.25, (rr - 1.0) / 6.0))
    risk_penalty = min(0.35, max(0.0, (leverage - 25.0) / 180.0))
    overtrade_penalty = min(0.30, max(0.0, (trades_per_day - 3.0) / 18.0))
    drawdown_penalty = min(0.35, abs(drawdown) / 100.0)
    manual_penalty = min(0.20, manual_exit_rate * 0.20)
    rf_signal = ((rf_score - 50.0) / 50.0) * 0.20

    return max(
        -1.0,
        min(
            1.0,
            pnl_signal
            + protection_signal
            + rr_signal
            + rf_signal
            - risk_penalty
            - overtrade_penalty
            - drawdown_penalty
            - manual_penalty,
        ),
    )


def _learning_rate(trade_count: int) -> float:
    return max(MIN_ALPHA, ALPHA * (0.995 ** trade_count))


def update_state(
    state: dict[str, Any] | None,
    trade_id: str,
    feature_record: dict[str, Any],
    rf_prediction: dict[str, Any],
) -> tuple[dict[str, Any], dict[str, Any]]:
    """Q-learning update that returns only psychology performance insights."""
    next_state = ensure_state(state)
    current_state_key = _state_key(feature_record, rf_prediction)
    reward = _reward(feature_record, rf_prediction)

    if str(next_state.get("last_trade_id") or "") == str(trade_id):
        return next_state, {
            "tradeId": str(trade_id),
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "reward": 0.0,
            "qState": current_state_key,
            "qAction": next_state.get("previous_action"),
            "psychologyPerformance": next_state["performance"],
            "performanceScore": next_state["performance"],
            "duplicate": True,
            "learningProgress": {
                "tradeCount": next_state["trade_count"],
                "averageReward": round(next_state["reward_avg"], 4),
                "learningRate": _learning_rate(next_state["trade_count"]),
            },
        }

    alpha = _learning_rate(next_state["trade_count"])
    previous_state_key = next_state.get("previous_state")
    previous_action = next_state.get("previous_action")

    if previous_state_key is not None and previous_action is not None:
        previous_values = _q_values(next_state, str(previous_state_key))
        current_values = _q_values(next_state, current_state_key)
        old_q = _number(previous_values.get(str(previous_action)))
        target = reward + (GAMMA * max(current_values.values()))
        previous_values[str(previous_action)] = max(-1.0, min(1.0, old_q + alpha * (target - old_q)))

    action = _best_action(next_state, current_state_key)
    current_values = _q_values(next_state, current_state_key)
    action_value = _number(current_values.get(str(action)))
    rf_baseline = _factor_performance(rf_prediction)

    n = next_state["trade_count"]
    reward_avg = ((_number(next_state.get("reward_avg")) * n) + reward) / (n + 1)
    next_state["reward_avg"] = max(-1.0, min(1.0, reward_avg))
    next_state["trade_count"] = n + 1
    next_state["last_trade_id"] = str(trade_id)
    next_state["previous_state"] = current_state_key
    next_state["previous_action"] = action

    raw_performance = (
        (PERFORMANCE_BASELINE_WEIGHT * rf_baseline)
        + ((1 - PERFORMANCE_BASELINE_WEIGHT) * next_state["performance"])
        + (action * PERFORMANCE_ACTION_WEIGHT)
        + (action_value * PERFORMANCE_QVALUE_WEIGHT)
        + (next_state["reward_avg"] * PERFORMANCE_REWARD_WEIGHT)
    )

    previous_performance = next_state["performance"]
    delta = raw_performance - previous_performance
    if abs(delta) > PERFORMANCE_MAX_DELTA:
        delta = PERFORMANCE_MAX_DELTA if delta > 0 else -PERFORMANCE_MAX_DELTA

    smoothed_performance = previous_performance + (delta * PERFORMANCE_SMOOTHING_RATE)
    performance = _clamp(smoothed_performance, 0.0, 100.0)
    next_state["performance"] = performance

    insights = {
        "tradeId": str(trade_id),
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "reward": round(reward, 4),
        "qState": current_state_key,
        "qAction": action,
        "qValue": round(action_value, 4),
        "rfBaselinePerformance": rf_baseline,
        "psychologyPerformance": performance,
        "performanceScore": performance,
        "learningProgress": {
            "tradeCount": next_state["trade_count"],
            "averageReward": round(next_state["reward_avg"], 4),
            "learningRate": round(alpha, 6),
        },
    }

    logger.info(
        "[ML_RUNTIME] Q-learning performance: trade_id=%s reward=%.4f action=%.1f performance=%.2f",
        trade_id,
        reward,
        action,
        performance,
    )
    return next_state, insights
