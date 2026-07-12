import json
import sys
import unittest
from datetime import datetime, timedelta
from pathlib import Path
from unittest.mock import patch

PROJECT_ROOT = Path(__file__).resolve().parents[1]
ROOT_DIR = PROJECT_ROOT.parent
sys.path.insert(0, str(PROJECT_ROOT))
sys.path.insert(0, str(ROOT_DIR))

from services import riskManagementService


def state_row(level="high_risk", history=None, cooldown_until=None):
    history = list(history or [])
    if history:
        current_ema, previous_ema, ema_history = riskManagementService._calculate_ema_from_scores(history)
    else:
        current_ema, previous_ema, ema_history = 0.0, 0.0, []
    progress = {
        "currentLevel": level,
        "consecutiveCleanTrades": len(history),
        "requiredCleanTrades": 10,
        "scoreHistory": history,
        "emaHistory": ema_history,
        "currentEma": current_ema,
        "previousEma": previous_ema,
        "emaSampleCount": len(history),
        "lastUpdated": "2026-07-09 10:00:00",
    }
    return {
        "user_id": 1,
        "trader_level": level,
        "cooldown_until": cooldown_until,
        "permissions_json": json.dumps({"canTrade": True}),
        "restrictions_json": json.dumps({}),
        "recommendations_json": json.dumps([]),
        "validation_state_json": json.dumps({"allowed": True, "violations": []}),
        "level_progress_json": json.dumps(progress),
        "consecutive_clean_trades": len(history),
        "last_completed_trade_id": "previous",
    }


class RiskManagementServiceTests(unittest.TestCase):
    def test_status_uses_ema_not_current_score_for_level(self) -> None:
        row = state_row(level="high_risk", history=[20, 22, 24])

        with patch.object(riskManagementService, "get_profile", return_value={"psychologyPerformance": 95}), patch.object(
            riskManagementService,
            "_state_row",
            return_value=row,
        ), patch.object(riskManagementService, "_persist_state") as persist:
            status = riskManagementService.risk_status(1, 10000)

        self.assertEqual(status["levelKey"], "high_risk")
        self.assertEqual(status["currentEma"], 21.02)
        self.assertEqual(status["emaScore"], 21.02)
        persist.assert_not_called()

    def test_completed_trade_updates_ema_history_from_completed_scores(self) -> None:
        captured = {}

        def save_state(**kwargs):
            captured.update(kwargs)

        row = state_row(level="moderate", history=[50, 60])

        with patch.object(riskManagementService, "get_profile", return_value={"psychologyPerformance": 70}), patch.object(
            riskManagementService,
            "_load_or_create_state",
            return_value=row,
        ), patch.object(riskManagementService, "_persist_state", side_effect=save_state), patch.object(
            riskManagementService,
            "find_user_by_id",
            return_value={"balance": 10000},
        ), patch.object(riskManagementService, "risk_status", return_value={}):
            riskManagementService.evaluate_completed_trade(
                user_id=1,
                completed_trade={"id": "new", "closed": "2026-07-09 10:00:00"},
            )

        self.assertEqual(captured["progress"]["emaHistory"], [50.0, 51.82, 55.13])
        self.assertEqual(captured["progress"]["currentEma"], 55.13)
        self.assertEqual(captured["progress"]["previousEma"], 51.82)
        self.assertEqual(captured["progress"]["lastUpdated"], captured["progress"]["lastEvaluation"])

    def test_completed_trade_updates_latest_10_score_history(self) -> None:
        captured = {}

        def save_state(**kwargs):
            captured.update(kwargs)

        row = state_row(level="moderate", history=[10, 20, 30, 40, 50, 60, 70, 80, 90, 100])

        with patch.object(riskManagementService, "get_profile", return_value={"psychologyPerformance": 55}), patch.object(
            riskManagementService,
            "_load_or_create_state",
            return_value=row,
        ), patch.object(riskManagementService, "_persist_state", side_effect=save_state), patch.object(
            riskManagementService,
            "find_user_by_id",
            return_value={"balance": 10000},
        ), patch.object(riskManagementService, "risk_status", return_value={}):
            riskManagementService.evaluate_completed_trade(
                user_id=1,
                completed_trade={"id": "new", "closed": "2026-07-09 10:00:00"},
            )

        self.assertEqual(captured["progress"]["scoreHistory"], [20, 30, 40, 50, 60, 70, 80, 90, 100, 55])
        self.assertEqual(captured["progress"]["emaSampleCount"], 10)

    def test_promotion_requires_10_scores(self) -> None:
        captured = {}
        row = state_row(level="high_risk", history=[95])

        with patch.object(riskManagementService, "get_profile", return_value={"psychologyPerformance": 95}), patch.object(
            riskManagementService,
            "_load_or_create_state",
            return_value=row,
        ), patch.object(riskManagementService, "_persist_state", side_effect=lambda **kwargs: captured.update(kwargs)), patch.object(
            riskManagementService,
            "find_user_by_id",
            return_value={"balance": 10000},
        ), patch.object(riskManagementService, "risk_status", return_value={}):
            riskManagementService.evaluate_completed_trade(
                user_id=1,
                completed_trade={"id": "new", "closed": "2026-07-09 10:00:00"},
            )

        self.assertEqual(captured["level_key"], "high_risk")

    def test_promotion_high_to_moderate_at_ema_40_with_10_scores(self) -> None:
        captured = {}
        row = state_row(level="high_risk", history=[40] * 10)

        with patch.object(riskManagementService, "get_profile", return_value={"psychologyPerformance": 40}), patch.object(
            riskManagementService,
            "_load_or_create_state",
            return_value=row,
        ), patch.object(riskManagementService, "_persist_state", side_effect=lambda **kwargs: captured.update(kwargs)), patch.object(
            riskManagementService,
            "find_user_by_id",
            return_value={"balance": 10000},
        ), patch.object(riskManagementService, "risk_status", return_value={}):
            riskManagementService.evaluate_completed_trade(
                user_id=1,
                completed_trade={"id": "new", "closed": "2026-07-09 10:00:00"},
            )

        self.assertEqual(captured["level_key"], "moderate")

    def test_hysteresis_keeps_moderate_between_35_and_40(self) -> None:
        captured = {}
        row = state_row(level="moderate", history=[38] * 10)

        with patch.object(riskManagementService, "get_profile", return_value={"psychologyPerformance": 38}), patch.object(
            riskManagementService,
            "_load_or_create_state",
            return_value=row,
        ), patch.object(riskManagementService, "_persist_state", side_effect=lambda **kwargs: captured.update(kwargs)), patch.object(
            riskManagementService,
            "find_user_by_id",
            return_value={"balance": 10000},
        ), patch.object(riskManagementService, "risk_status", return_value={}):
            riskManagementService.evaluate_completed_trade(
                user_id=1,
                completed_trade={"id": "new", "closed": "2026-07-09 10:00:00"},
            )

        self.assertEqual(captured["level_key"], "moderate")

    def test_hysteresis_demotes_disciplined_below_70(self) -> None:
        captured = {}
        row = state_row(level="disciplined", history=[65] * 10)

        with patch.object(riskManagementService, "get_profile", return_value={"psychologyPerformance": 65}), patch.object(
            riskManagementService,
            "_load_or_create_state",
            return_value=row,
        ), patch.object(riskManagementService, "_persist_state", side_effect=lambda **kwargs: captured.update(kwargs)), patch.object(
            riskManagementService,
            "find_user_by_id",
            return_value={"balance": 10000},
        ), patch.object(riskManagementService, "risk_status", return_value={}):
            riskManagementService.evaluate_completed_trade(
                user_id=1,
                completed_trade={"id": "new", "closed": "2026-07-09 10:00:00"},
            )

        self.assertEqual(captured["level_key"], "moderate")

    def test_hysteresis_demotes_moderate_below_35(self) -> None:
        captured = {}
        row = state_row(level="moderate", history=[30] * 10)

        with patch.object(riskManagementService, "get_profile", return_value={"psychologyPerformance": 30}), patch.object(
            riskManagementService,
            "_load_or_create_state",
            return_value=row,
        ), patch.object(riskManagementService, "_persist_state", side_effect=lambda **kwargs: captured.update(kwargs)), patch.object(
            riskManagementService,
            "find_user_by_id",
            return_value={"balance": 10000},
        ), patch.object(riskManagementService, "risk_status", return_value={}):
            riskManagementService.evaluate_completed_trade(
                user_id=1,
                completed_trade={"id": "new", "closed": "2026-07-09 10:00:00"},
            )

        self.assertEqual(captured["level_key"], "high_risk")

    def test_high_risk_requires_manual_tp_sl(self) -> None:
        row = state_row(level="high_risk", history=[25] * 10)

        with patch.object(riskManagementService, "get_profile", return_value={"psychologyPerformance": 25}), patch.object(
            riskManagementService,
            "_load_or_create_state",
            return_value=row,
        ), patch.object(riskManagementService, "_state_row", return_value=row), patch.object(
            riskManagementService,
            "get_all_trades",
            return_value=[],
        ):
            decision = riskManagementService.validate_order(
                user_id=1,
                account_balance=10000,
                trade_value=1000,
                leverage=10,
                side="buy",
                price=100,
                quantity=10,
                check_persisted_open_position=False,
            )

        self.assertFalse(decision["allowed"])
        self.assertEqual(decision["violationReason"], riskManagementService.MISSING_PROTECTION_REASON)
        self.assertFalse(decision["order"]["autoProtection"]["applied"])
        self.assertFalse(decision["order"]["autoProtection"]["locked"])

    def test_high_risk_reports_manual_tp_sl_must_be_manual(self) -> None:
        row = state_row(level="high_risk", history=[25] * 10)

        with patch.object(riskManagementService, "get_profile", return_value={"psychologyPerformance": 25}), patch.object(
            riskManagementService,
            "_state_row",
            return_value=row,
        ), patch.object(riskManagementService, "_persist_state"):
            status = riskManagementService.risk_status(1, 10000)

        self.assertIn("Take Profit and Stop Loss must be entered manually.", status["presentation"]["tradingRestrictions"])

    def test_high_risk_requires_manual_tp_sl_for_scalping_prices(self) -> None:
        row = state_row(level="high_risk", history=[25] * 10)

        with patch.object(riskManagementService, "get_profile", return_value={"psychologyPerformance": 25}), patch.object(
            riskManagementService,
            "_load_or_create_state",
            return_value=row,
        ), patch.object(riskManagementService, "_state_row", return_value=row), patch.object(
            riskManagementService,
            "get_all_trades",
            return_value=[],
        ):
            decision = riskManagementService.validate_order(
                user_id=1,
                account_balance=10000,
                trade_value=1000,
                leverage=10,
                side="buy",
                price=50000,
                quantity=0.01,
                check_persisted_open_position=False,
            )

        self.assertFalse(decision["allowed"])
        self.assertEqual(decision["violationReason"], riskManagementService.MISSING_PROTECTION_REASON)
        self.assertFalse(decision["order"]["autoProtection"]["applied"])
        self.assertFalse(decision["order"]["autoProtection"]["locked"])

    def test_capital_allocation_rejects_excess_trade_value(self) -> None:
        row = state_row(level="high_risk", history=[25] * 10)

        with patch.object(riskManagementService, "get_profile", return_value={"psychologyPerformance": 25}), patch.object(
            riskManagementService,
            "_load_or_create_state",
            return_value=row,
        ), patch.object(riskManagementService, "_state_row", return_value=row), patch.object(
            riskManagementService,
            "get_all_trades",
            return_value=[],
        ):
            decision = riskManagementService.validate_order(
                user_id=1,
                account_balance=10000,
                trade_value=3000,
                leverage=10,
                side="buy",
                price=100,
                quantity=30,
                check_persisted_open_position=False,
            )

        self.assertFalse(decision["allowed"])
        self.assertEqual(decision["violationReason"], riskManagementService.CAPITAL_ALLOCATION_REASON)

    def test_active_cooldown_blocks_validation_with_exact_reason(self) -> None:
        cooldown_until = (datetime.now() + timedelta(minutes=4)).strftime("%Y-%m-%d %H:%M:%S")
        row = state_row(level="moderate", history=[60] * 10, cooldown_until=cooldown_until)

        with patch.object(riskManagementService, "get_profile", return_value={"psychologyPerformance": 60}), patch.object(
            riskManagementService,
            "_load_or_create_state",
            return_value=row,
        ), patch.object(riskManagementService, "_state_row", return_value=row), patch.object(
            riskManagementService,
            "get_all_trades",
            return_value=[],
        ):
            decision = riskManagementService.validate_order(
                user_id=1,
                account_balance=10000,
                trade_value=1000,
                leverage=10,
                stop_loss=95,
                side="buy",
                price=100,
                quantity=10,
                check_persisted_open_position=False,
            )

        self.assertFalse(decision["allowed"])
        self.assertEqual(decision["violationReason"], riskManagementService.COOLDOWN_REASON)

    def test_cooldown_starts_after_manual_exit_only(self) -> None:
        captured = {}
        row = state_row(level="moderate", history=[60] * 10)

        with patch.object(riskManagementService, "get_profile", return_value={"psychologyPerformance": 60}), patch.object(
            riskManagementService,
            "_load_or_create_state",
            return_value=row,
        ), patch.object(riskManagementService, "_persist_state", side_effect=lambda **kwargs: captured.update(kwargs)), patch.object(
            riskManagementService,
            "find_user_by_id",
            return_value={"balance": 10000},
        ), patch.object(riskManagementService, "risk_status", return_value={}):
            riskManagementService.evaluate_completed_trade(
                user_id=1,
                completed_trade={"id": "new", "closed": "2026-07-09 10:00:00", "exitReason": "Manual Exit"},
            )

        self.assertIsNotNone(captured["cooldown_until"])

    def test_cooldown_does_not_start_after_order_placement(self) -> None:
        captured = {}
        row = state_row(level="moderate", history=[60] * 10)

        with patch.object(riskManagementService, "get_profile", return_value={"psychologyPerformance": 60}), patch.object(
            riskManagementService,
            "_load_or_create_state",
            return_value=row,
        ), patch.object(riskManagementService, "_persist_state", side_effect=lambda **kwargs: captured.update(kwargs)), patch.object(
            riskManagementService,
            "find_user_by_id",
            return_value={"balance": 10000},
        ), patch.object(riskManagementService, "risk_status", return_value={}):
            riskManagementService.evaluate_completed_trade(
                user_id=1,
                completed_trade={"id": "new", "closed": "2026-07-09 10:00:00", "exitReason": None},
            )

        self.assertIsNone(captured["cooldown_until"])

    def test_status_response_exposes_api_summary_fields(self) -> None:
        row = state_row(level="moderate", history=[60] * 10)

        with patch.object(riskManagementService, "get_profile", return_value={"psychologyPerformance": 60}), patch.object(
            riskManagementService,
            "_state_row",
            return_value=row,
        ), patch.object(riskManagementService, "_persist_state"):
            status = riskManagementService.risk_status(1, 10000)

        self.assertEqual(status["ema"], 60.0)
        self.assertEqual(status["lastUpdated"], "2026-07-09 10:00:00")
        self.assertEqual(status["traderLevel"], "Moderate")
        self.assertEqual(status["tradingStatus"], "ready")
        self.assertEqual(status["remainingTime"], 0)
        self.assertIn("allowedLeverage", status["tradingPermissions"])
        self.assertIn("cooldownMinutes", status["tradingRestrictions"])

    def test_status_response_exposes_trading_availability_summary(self) -> None:
        cooldown_until = (datetime.now() + timedelta(minutes=2)).strftime("%Y-%m-%d %H:%M:%S")
        row = state_row(level="moderate", history=[60] * 10, cooldown_until=cooldown_until)

        with patch.object(riskManagementService, "get_profile", return_value={"psychologyPerformance": 60}), patch.object(
            riskManagementService,
            "_state_row",
            return_value=row,
        ), patch.object(riskManagementService, "_persist_state"):
            status = riskManagementService.risk_status(1, 10000)

        availability = status["tradingAvailability"]
        self.assertFalse(availability["canTrade"])
        self.assertEqual(availability["status"], "cooldown")
        self.assertEqual(availability["reason"], riskManagementService.COOLDOWN_REASON)

    def test_moderate_rejects_edit_below_minimum_risk_reward(self) -> None:
        row = state_row(level="moderate", history=[60] * 10)

        with patch.object(riskManagementService, "get_profile", return_value={"psychologyPerformance": 60}), patch.object(
            riskManagementService,
            "_load_or_create_state",
            return_value=row,
        ), patch.object(riskManagementService, "_state_row", return_value=row), patch.object(
            riskManagementService,
            "get_all_trades",
            return_value=[],
        ):
            decision = riskManagementService.validate_order(
                user_id=1,
                account_balance=10000,
                trade_value=1000,
                leverage=10,
                take_profit=100.3,
                stop_loss=99.8,
                side="buy",
                price=100,
                quantity=10,
                check_persisted_open_position=False,
            )

        self.assertFalse(decision["allowed"])
        self.assertIn(riskManagementService.RISK_REWARD_REASON, decision["violations"])
        self.assertEqual(decision["violationReason"], riskManagementService.RISK_REWARD_REASON)

    def test_moderate_allows_edit_at_minimum_risk_reward(self) -> None:
        row = state_row(level="moderate", history=[60] * 10)

        with patch.object(riskManagementService, "get_profile", return_value={"psychologyPerformance": 60}), patch.object(
            riskManagementService,
            "_load_or_create_state",
            return_value=row,
        ), patch.object(riskManagementService, "_state_row", return_value=row), patch.object(
            riskManagementService,
            "get_all_trades",
            return_value=[],
        ):
            decision = riskManagementService.validate_order(
                user_id=1,
                account_balance=10000,
                trade_value=1000,
                leverage=10,
                take_profit=100.4,
                stop_loss=99.8,
                side="buy",
                price=100,
                quantity=10,
                check_persisted_open_position=False,
            )

        self.assertTrue(decision["allowed"])
        self.assertEqual(decision["order"]["riskRewardRatio"], 2.0)

    def test_disciplined_validates_direction_without_risk_reward_limit(self) -> None:
        row = state_row(level="disciplined", history=[80] * 10)

        with patch.object(riskManagementService, "get_profile", return_value={"psychologyPerformance": 80}), patch.object(
            riskManagementService,
            "_load_or_create_state",
            return_value=row,
        ), patch.object(riskManagementService, "_state_row", return_value=row), patch.object(
            riskManagementService,
            "get_all_trades",
            return_value=[],
        ):
            decision = riskManagementService.validate_order(
                user_id=1,
                account_balance=10000,
                trade_value=1000,
                leverage=50,
                take_profit=100.5,
                stop_loss=99.5,
                side="buy",
                price=100,
                quantity=10,
                check_persisted_open_position=False,
            )

        self.assertTrue(decision["allowed"])

    def test_disciplined_status_recommends_discipline_and_journaling(self) -> None:
        row = state_row(level="disciplined", history=[80] * 10)

        with patch.object(riskManagementService, "get_profile", return_value={"psychologyPerformance": 80}), patch.object(
            riskManagementService,
            "_state_row",
            return_value=row,
        ), patch.object(riskManagementService, "_persist_state"):
            status = riskManagementService.risk_status(1, 10000)

        presentation = status["presentation"]
        self.assertIn("Maintain disciplined trading.", presentation["recommendations"])
        self.assertIn("Continue journaling your trades.", presentation["recommendations"])
        self.assertIn("Avoid unnecessary leverage.", presentation["recommendations"])
        self.assertIn("Maintain your Psychology EMA.", presentation["recommendations"])

    def test_high_risk_allows_manual_exit_in_backend(self) -> None:
        row = state_row(level="high_risk", history=[25] * 10)

        with patch.object(riskManagementService, "get_profile", return_value={"psychologyPerformance": 25}), patch.object(
            riskManagementService,
            "_load_or_create_state",
            return_value=row,
        ), patch.object(riskManagementService, "_state_row", return_value=row):
            decision = riskManagementService.validate_trade_exit(user_id=1, exit_reason="Manual Exit")

        self.assertTrue(decision["allowed"])
        self.assertIsNone(decision["violationReason"])

    def test_validate_order_does_not_start_cooldown_on_order_placement(self) -> None:
        row = state_row(level="moderate", history=[60] * 10, cooldown_until=None)
        captured = {}

        def capture_persist_state(**kwargs):
            captured.update(kwargs)

        with patch.object(riskManagementService, "get_profile", return_value={"psychologyPerformance": 60}), patch.object(
            riskManagementService,
            "_load_or_create_state",
            return_value=row,
        ), patch.object(riskManagementService, "_state_row", return_value=row), patch.object(
            riskManagementService,
            "_persist_state",
            side_effect=capture_persist_state,
        ), patch.object(
            riskManagementService,
            "get_all_trades",
            return_value=[],
        ):
            riskManagementService.validate_order(
                user_id=1,
                account_balance=10000,
                trade_value=1000,
                leverage=10,
                side="buy",
                price=100,
                quantity=10,
                stop_loss=99.8,
                check_persisted_open_position=False,
            )

        self.assertIsNone(captured.get("cooldown_until"))

    def test_evaluate_completed_trade_starts_cooldown_after_take_profit(self) -> None:
        row = state_row(level="moderate", history=[60] * 10)
        captured = {}

        def capture_persist_state(**kwargs):
            captured.update(kwargs)

        with patch.object(riskManagementService, "get_profile", return_value={"psychologyPerformance": 60}), patch.object(
            riskManagementService,
            "_load_or_create_state",
            return_value=row,
        ), patch.object(riskManagementService, "_persist_state", side_effect=capture_persist_state), patch.object(
            riskManagementService,
            "find_user_by_id",
            return_value={"balance": 10000},
        ), patch.object(riskManagementService, "risk_status", return_value={}):
            riskManagementService.evaluate_completed_trade(
                user_id=1,
                completed_trade={"id": "new", "closed": "2026-07-09 10:00:00", "exitReason": "Take Profit"},
            )

        self.assertIsNotNone(captured.get("cooldown_until"))

    def test_moderate_rejects_risk_per_trade_excess(self) -> None:
        row = state_row(level="moderate", history=[60] * 10)

        with patch.object(riskManagementService, "get_profile", return_value={"psychologyPerformance": 60}), patch.object(
            riskManagementService,
            "_load_or_create_state",
            return_value=row,
        ), patch.object(riskManagementService, "_state_row", return_value=row), patch.object(
            riskManagementService,
            "get_all_trades",
            return_value=[],
        ):
            decision = riskManagementService.validate_order(
                user_id=1,
                account_balance=10000,
                trade_value=1000,
                leverage=10,
                take_profit=100.6,
                stop_loss=99.4,
                side="buy",
                price=100,
                quantity=10,
                check_persisted_open_position=False,
            )

        self.assertFalse(decision["allowed"])
        self.assertEqual(decision["violationReason"], riskManagementService.RISK_PER_TRADE_REASON)


if __name__ == "__main__":
    unittest.main()
