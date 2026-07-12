from __future__ import annotations

from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = PROJECT_ROOT / "data"
RAW_DATA_DIR = DATA_DIR / "raw"
PROCESSED_DATA_DIR = DATA_DIR / "processed"
MODEL_DIR = PROJECT_ROOT / "models"
REPORT_DIR = PROJECT_ROOT / "reports"

RAW_DATASET_PATH = RAW_DATA_DIR / "trader_psychology_dataset_10000.csv"
PROCESSED_DATASET_PATH = PROCESSED_DATA_DIR / "trader_psychology_dataset_10000_processed.csv"
MODEL_PATH = MODEL_DIR / "psychology_model.pkl"
FEATURE_COLUMNS_PATH = MODEL_DIR / "feature_columns.json"
LABEL_ENCODERS_PATH = MODEL_DIR / "label_encoders.pkl"
MODEL_METADATA_PATH = MODEL_DIR / "model_metadata.json"
TRAINING_METRICS_PATH = REPORT_DIR / "training_metrics.json"
VALIDATION_REPORT_PATH = REPORT_DIR / "validation_report.xlsx"
EVALUATION_REPORT_PATH = REPORT_DIR / "evaluation_report.xlsx"
FEATURE_IMPORTANCE_PATH = REPORT_DIR / "feature_importance.csv"

MODEL_VERSION = "psychology-v4-random-forest-41-feature"
RANDOM_STATE = 42
TEST_SIZE = 0.2
EXPECTED_ROWS = 10_000

FEATURE_NAMES = [
    "Side",
    "Quantity",
    "Leverage",
    "TP_Used",
    "TP_Executed",
    "TP_ManualExit",
    "SL_Used",
    "SL_Executed",
    "SL_ManualExit",
    "Filled_Price",
    "PnL",
    "Holding_Time_sec",
    "Position_Value",
    "Time_Between_Trades_sec",
    "Quantity_Change_Percent",
    "Leverage_Change",
    "Previous_Trade_Result",
    "Previous_PnL",
    "Consecutive_Wins",
    "Consecutive_Losses",
    "Win_Rate_Last10",
    "Avg_Quantity_Last10",
    "Avg_Leverage_Last10",
    "Avg_Holding_Last10_sec",
    "Trades_Per_Day",
    "TP_Usage_Rate",
    "SL_Usage_Rate",
    "Manual_Exit_Rate",
    "TP_Hit_Rate",
    "SL_Hit_Rate",
    "Risk_Reward_Ratio",
    "Account_Risk_Percent",
    "Drawdown_Percent",
    "Equity_After_Trade",
    "Time_of_Day",
    "Daily_Trade_Number",
    "Win_Streak_Before_Trade",
    "Loss_Streak_Before_Trade",
    "Leverage_to_Account_Ratio",
    "Position_Size_Percent",
    "Trade_Protection_Score",
]

TARGET_NAMES = ["Discipline", "FOMO", "Emotional", "Revenge", "Overtrading", "Risk"]

CATEGORICAL_FEATURES = ["Side", "Previous_Trade_Result", "Time_of_Day"]
NUMERIC_FEATURES = [name for name in FEATURE_NAMES if name not in CATEGORICAL_FEATURES]
DERIVED_FEATURES = ["Trade_Protection_Score"]

EXPECTED_CATEGORIES = {
    "Side": ["BUY", "SELL"],
    "Previous_Trade_Result": ["Win", "Loss"],
    "Time_of_Day": ["Asia", "London", "NewYork", "Overlap"],
}

assert len(FEATURE_NAMES) == 41, f"Expected 41 features, got {len(FEATURE_NAMES)}"
assert "Trade_ID" not in FEATURE_NAMES, "Trade_ID must not be in 41-feature config."
assert len(set(FEATURE_NAMES)) == len(FEATURE_NAMES), "Duplicate feature names found."