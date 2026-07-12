import sys
import unittest
from pathlib import Path
from unittest.mock import patch

PROJECT_ROOT = Path(__file__).resolve().parents[1]
ROOT_DIR = PROJECT_ROOT.parent
sys.path.insert(0, str(PROJECT_ROOT))
sys.path.insert(0, str(ROOT_DIR))

from services import accountService


class AccountServiceTests(unittest.TestCase):
    def test_account_summary_uses_initial_balance_plus_realized_pnl(self) -> None:
        with patch.object(
            accountService,
            "find_user_by_id",
            return_value={
                "id": 1,
                "username": "trader",
                "email": "trader@example.com",
                "initial_balance": 100000.0,
                "balance": 100000.0,
                "created_at": "2026-01-01",
            },
        ), patch.object(
            accountService,
            "get_all_trades",
            return_value=[
                {"id": "1", "status": "filled", "pnl": 3000, "fill": 100, "qty": 1, "leverage": 10, "marginUsed": 10},
                {"id": "2", "status": "filled", "pnl": -500, "fill": 100, "qty": 1, "leverage": 10, "marginUsed": 10},
                {"id": "3", "status": "open", "fill": 100, "qty": 1, "leverage": 10, "marginUsed": 10},
            ],
        ):
            summary = accountService.account_summary(1, current_price=101)

        self.assertEqual(summary["currentBalance"], 102500.0)
        self.assertEqual(summary["availableBalance"], 102489.0)
        self.assertEqual(summary["usedMargin"], 10.0)
        self.assertEqual(summary["numberOfTrades"], 2)


if __name__ == "__main__":
    unittest.main()
