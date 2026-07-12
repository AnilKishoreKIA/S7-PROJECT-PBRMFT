import sys
import unittest
from pathlib import Path
from unittest.mock import patch

PROJECT_ROOT = Path(__file__).resolve().parents[1]
BACKEND_ROOT = PROJECT_ROOT
ROOT_DIR = PROJECT_ROOT.parent
sys.path.insert(0, str(BACKEND_ROOT))
sys.path.insert(0, str(ROOT_DIR))

from services import psychologyPredictionService


def _analysis(value: float, performance: float = 70.0) -> dict:
    return {
        "tradeId": str(value),
        "rfPrediction": {
            "discipline": value,
            "fomo": 10.0,
            "emotional": 20.0,
            "revenge": 30.0,
            "overtrading": 40.0,
            "risk": 50.0,
        },
        "rlInsights": {"psychologyPerformance": performance},
    }


class PsychologyPredictionServiceTests(unittest.TestCase):
    def test_profile_uses_exponential_last_10_rf_factors_and_rl_performance(self) -> None:
        analyses = [_analysis(80.0, 72.0), _analysis(20.0, 45.0)]

        profile = psychologyPredictionService._profile_from_analyses(1, analyses, {})

        self.assertGreater(profile["discipline"], 50.0)
        self.assertLess(profile["discipline"], 80.0)
        self.assertEqual(profile["psychologyPerformance"], 72.0)
        self.assertEqual(profile["previousPsychologyPerformance"], 45.0)
        self.assertGreater(profile["factorChanges"]["discipline"], 0.0)

    def test_weighted_factors_only_use_last_10_trades(self) -> None:
        analyses = [_analysis(float(value)) for value in range(100, 0, -10)]
        analyses.append(_analysis(0.0))

        factors = psychologyPredictionService._weighted_rf_factors(analyses)

        self.assertGreater(factors["discipline"], 50.0)

    def test_get_or_update_returns_stored_profile_for_already_analyzed_trade(self) -> None:
        stored_profile = {"userId": 1, "discipline": 64.0, "psychologyPerformance": 71.0}
        trades = [{"id": "1", "status": "filled", "placed": "2026-07-07T10:00:00"}]
        analyses = [{"tradeId": "1", "modelVersion": psychologyPredictionService.MODEL_VERSION}]

        with patch.object(psychologyPredictionService, "get_profile", return_value=stored_profile), \
             patch.object(psychologyPredictionService, "get_trade_analyses", return_value=analyses), \
             patch.object(psychologyPredictionService, "analyze_trade_history") as analyze:
            result = psychologyPredictionService.get_or_update_psychology_profile(1, trades)

        self.assertIs(result, stored_profile)
        analyze.assert_not_called()


if __name__ == "__main__":
    unittest.main()
