from services.feature_extractor import FEATURE_NAMES, completed_trades, extract_features


def feature_map(trades):
    return dict(zip(FEATURE_NAMES, extract_features(trades), strict=True))


def test_completed_trades_only_keeps_filled_and_sorts_by_placing_time():
    trades = [
        {"id": "open", "status": "open", "placed": "2026-07-03 09:00:00"},
        {"id": "later", "status": "Filled", "placed": "2026-07-03 10:00:00"},
        {"id": "rejected", "status": "rejected", "placed": "2026-07-03 08:30:00"},
        {"id": "earlier", "status": "filled", "placed": "2026-07-03 08:00:00"},
    ]

    completed = completed_trades(trades)

    assert [trade["status"] for trade in completed] == ["filled", "filled"]
    assert [trade["placing_time"].hour for trade in completed] == [8, 10]


def test_time_between_trades_uses_previous_closing_time_not_previous_placing_time():
    features = feature_map(
        [
            {
                "side": "buy",
                "qty": 1,
                "leverage": 10,
                "takeProfit": 110,
                "stopLoss": 90,
                "fill": 100,
                "status": "filled",
                "pnl": 5,
                "placed": "2026-07-03 09:00:00",
                "closed": "2026-07-03 09:30:00",
                "exitReason": "Take profit",
            },
            {
                "side": "sell",
                "qty": 2,
                "leverage": 15,
                "takeProfit": "-",
                "stopLoss": 95,
                "fill": 101,
                "status": "filled",
                "pnl": -3,
                "placed": "2026-07-03 10:00:00",
                "closed": "2026-07-03 10:20:00",
                "exitReason": "Manual exit",
            },
        ]
    )

    assert features["Time_Between_Trades_sec"] == 1800
    assert features["Holding_Time_sec"] == 1200


def test_quantity_change_percent_matches_percentage_difference_formula():
    features = feature_map(
        [
            {
                "side": "buy",
                "qty": 4,
                "leverage": 10,
                "fill": 100,
                "status": "filled",
                "pnl": 1,
                "placed": "2026-07-03 09:00:00",
                "closed": "2026-07-03 09:05:00",
            },
            {
                "side": "buy",
                "qty": 5,
                "leverage": 20,
                "fill": 100,
                "status": "filled",
                "pnl": 2,
                "placed": "2026-07-03 10:00:00",
                "closed": "2026-07-03 10:05:00",
            },
        ]
    )

    assert features["Quantity_Change_Percent"] == 25
    assert features["Leverage_Change"] == 10


def test_engineered_features_use_complete_completed_journal():
    trades = [
        {
            "side": "buy",
            "qty": 1,
            "leverage": 10,
            "takeProfit": 110,
            "stopLoss": 90,
            "fill": 100,
            "status": "filled",
            "pnl": 10,
            "placed": "2026-07-01 09:00:00",
            "closed": "2026-07-01 09:10:00",
            "exitReason": "Take profit",
        },
        {
            "side": "sell",
            "qty": 2,
            "leverage": 20,
            "takeProfit": "-",
            "stopLoss": 95,
            "fill": 100,
            "status": "filled",
            "pnl": -5,
            "placed": "2026-07-02 09:00:00",
            "closed": "2026-07-02 09:20:00",
            "exitReason": "Stop loss",
        },
        {
            "side": "buy",
            "qty": 3,
            "leverage": 30,
            "takeProfit": 120,
            "stopLoss": 80,
            "fill": 100,
            "status": "filled",
            "pnl": -2,
            "placed": "2026-07-03 09:00:00",
            "closed": "2026-07-03 09:30:00",
            "exitReason": "Manual exit",
        },
        {
            "side": "sell",
            "qty": 100,
            "leverage": 100,
            "fill": 100,
            "status": "cancelled",
            "pnl": 1000,
            "placed": "2026-07-03 10:00:00",
            "closed": "2026-07-03 10:01:00",
            "exitReason": "Take profit",
        },
    ]

    features = feature_map(trades)

    assert len(features) == 41
    assert features["Consecutive_Wins"] == 0
    assert features["Consecutive_Losses"] == 2
    assert features["Win_Streak_Before_Trade"] == 0
    assert features["Loss_Streak_Before_Trade"] == 1
    assert features["Win_Rate_Last10"] == (1 / 3) * 100
    assert features["Avg_Quantity_Last10"] == 2
    assert features["Avg_Leverage_Last10"] == 20
    assert features["Avg_Holding_Last10_sec"] == 1200
    assert features["Trades_Per_Day"] == 1
    assert features["TP_Usage_Rate"] == 2 / 3
    assert features["SL_Usage_Rate"] == 1
    assert features["Manual_Exit_Rate"] == 1 / 3
    assert features["TP_Hit_Rate"] == 1 / 3
    assert features["SL_Hit_Rate"] == 1 / 3
    assert features["Previous_Trade_Result"] == "Loss"
    assert features["Risk_Reward_Ratio"] == 1
    assert features["Equity_After_Trade"] == 10003
    assert features["Daily_Trade_Number"] == 1
    assert features["Time_of_Day"] == "London"
    assert features["Trade_Protection_Score"] == 45
