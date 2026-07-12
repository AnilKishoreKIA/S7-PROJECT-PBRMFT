from __future__ import annotations

EMA_PERIOD = 10
PROMOTION_SAMPLE_SIZE = 10

TRADER_LEVELS = {
    "high_risk": {
        "label": "High Risk",
        "score_min": 0,
        "score_max": 39,
        "allowed_leverage": [1, 10, 25],
        "recommended_leverage": 10,
        "capital_allocation_pct": 20,
        "risk_per_trade_pct": 0.2,
        "take_profit_mode": "manual",
        "stop_loss_mode": "manual",
        "mandatory_take_profit": False,
        "mandatory_stop_loss": False,
        "risk_reward_ratio": 3,
        "maximum_open_positions": 1,
        "cooldown_minutes": 10,
        "promotion_threshold": 40,
        "demotion_threshold": 35,
        "next_level": "Moderate",
    },
    "moderate": {
        "label": "Moderate",
        "score_min": 40,
        "score_max": 74,
        "allowed_leverage": [1, 10, 25, 50, 100],
        "recommended_leverage": 25,
        "capital_allocation_pct": 40,
        "risk_per_trade_pct": 0.5,
        "take_profit_mode": "manual",
        "stop_loss_mode": "manual",
        "mandatory_take_profit": False,
        "recommended_take_profit": True,
        "mandatory_stop_loss": False,
        "risk_reward_ratio": 2,
        "maximum_open_positions": 1,
        "cooldown_minutes": 5,
        "promotion_threshold": 75,
        "demotion_threshold": 35,
        "next_level": "Disciplined",
    },
    "disciplined": {
        "label": "Disciplined",
        "score_min": 75,
        "score_max": 100,
        "allowed_leverage": [1, 10, 25, 50, 100, 200],
        "recommended_leverage": 50,
        "capital_allocation_pct": 60,
        "risk_per_trade_pct": 1,
        "take_profit_mode": "manual",
        "stop_loss_mode": "manual",
        "mandatory_take_profit": False,
        "mandatory_stop_loss": False,
        "risk_reward_ratio": None,
        "maximum_open_positions": 1,
        "cooldown_minutes": 0,
        "promotion_threshold": None,
        "demotion_threshold": 70,
        "next_level": None,
    },
}

PROMOTION_THRESHOLDS = {
    "high_risk": TRADER_LEVELS["high_risk"]["promotion_threshold"],
    "moderate": TRADER_LEVELS["moderate"]["promotion_threshold"],
}

DEMOTION_THRESHOLDS = {
    "moderate": TRADER_LEVELS["moderate"]["demotion_threshold"],
    "disciplined": TRADER_LEVELS["disciplined"]["demotion_threshold"],
}

# Hysteresis is encoded directly in promotion/demotion thresholds:
# High Risk (0-39)  -> Moderate when EMA >= 40; Moderate demotes to High when EMA < 35
# Moderate (40-74) -> Disciplined when EMA >= 75; Disciplined demotes to Moderate when EMA < 70
RISK_REWARD_POLICY = {"minimum_ratio": 2}
RISK_LEVELS = TRADER_LEVELS
LEVEL_ORDER = ("high_risk", "moderate", "disciplined")
