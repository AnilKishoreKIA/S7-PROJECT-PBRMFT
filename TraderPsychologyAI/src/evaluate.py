from __future__ import annotations

import logging

import numpy as np
import pandas as pd
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score

from TraderPsychologyAI.src.config import (
    EVALUATION_REPORT_PATH,
    FEATURE_IMPORTANCE_PATH,
    TARGET_NAMES,
)
from TraderPsychologyAI.src.reporting import write_simple_xlsx

LOGGER = logging.getLogger(__name__)

# ─────────────────────────────────────────────────────────────────
# Thresholds — adjust if your scoring scale changes
# ─────────────────────────────────────────────────────────────────
SCORE_MIN               = 0.0
SCORE_MAX               = 100.0
R2_WARNING_THRESHOLD    = 0.70   # below this per-target = poor fit
R2_NEGATIVE_THRESHOLD   = 0.0    # negative R² = worse than mean baseline
IMPORTANCE_DOMINANCE    = 0.50   # single feature > 50% = leakage risk
MAE_WARNING_THRESHOLD   = 5.0    # MAE > 5 points on 0-100 scale = notable


# ─────────────────────────────────────────────────────────────────
# Prediction validation helpers
# ─────────────────────────────────────────────────────────────────

def _validate_predictions(predictions: np.ndarray, y_test: pd.DataFrame) -> None:
    """
    🔧 FIX #8: Check predictions for NaN/Inf and out-of-range values
    before computing any metrics.
    """
    # ── NaN / Inf check ───────────────────────────────────────────
    if np.isnan(predictions).any():
        raise ValueError(
            "Model produced NaN predictions! "
            "Check your input features for NaN values before predicting."
        )
    if np.isinf(predictions).any():
        raise ValueError(
            "Model produced Inf predictions! "
            "Check for extreme feature values (very large leverage, etc.)."
        )

    # 🔧 FIX #1: Out-of-range prediction warning per target
    for i, target in enumerate(TARGET_NAMES):
        col_preds = predictions[:, i]
        out_of_range = np.sum((col_preds < SCORE_MIN) | (col_preds > SCORE_MAX))
        if out_of_range > 0:
            pct = out_of_range / len(col_preds) * 100
            LOGGER.warning(
                "⚠️  Target '%s': %d/%d predictions (%.1f%%) are outside "
                "[%.0f, %.0f]. Range: [%.2f, %.2f]. "
                "Consider clamping outputs in TraderPsychologyAI/src/predict.py.",
                target, out_of_range, len(col_preds), pct,
                SCORE_MIN, SCORE_MAX,
                col_preds.min(), col_preds.max(),
            )
        else:
            LOGGER.info(
                "✅ Target '%-15s' predictions in range [%.2f, %.2f]",
                target, col_preds.min(), col_preds.max(),
            )


# ─────────────────────────────────────────────────────────────────
# Per-target metric helpers
# ─────────────────────────────────────────────────────────────────

def _check_per_target_r2(report: pd.DataFrame) -> None:
    """
    🔧 FIX #4: Flag any target with low or negative R².

    Negative R² means the model is WORSE than predicting the mean.
    This is a critical failure for that psychology dimension.
    """
    for _, row in report.iterrows():
        target = row["target"]
        r2     = row["r2"]

        if r2 < R2_NEGATIVE_THRESHOLD:
            LOGGER.error(
                "🚨 CRITICAL — Target '%s' has NEGATIVE R²: %.4f. "
                "Model is worse than predicting the mean for this target! "
                "Check for label noise, wrong target column, or data issues.",
                target, r2,
            )
        elif r2 < R2_WARNING_THRESHOLD:
            LOGGER.warning(
                "⚠️  Target '%s' has low R²: %.4f (threshold %.2f). "
                "This psychology dimension may need more/better features.",
                target, r2, R2_WARNING_THRESHOLD,
            )
        else:
            LOGGER.info(
                "✅ Target '%-15s' R²=%.4f  MAE=%.4f  RMSE=%.4f",
                target, r2, row["mae"], row["rmse"],
            )


# ─────────────────────────────────────────────────────────────────
# Core evaluation
# ─────────────────────────────────────────────────────────────────

def evaluate_model(
    model,
    x_test: pd.DataFrame,
    y_test: pd.DataFrame,
) -> tuple[dict[str, float], pd.DataFrame]:
    """
    Evaluate the trained model on the test set.

    Returns
    -------
    metrics : dict  — overall MAE, RMSE, R² (uniform average)
    report  : DataFrame — per-target MAE, RMSE, R²
    """
    LOGGER.info("📊 Evaluating model on %d test samples...", len(x_test))

    predictions = model.predict(x_test)

    # 🔧 FIX #8 + FIX #1: Validate predictions before computing metrics
    _validate_predictions(predictions, y_test)

    # ── Per-target metrics ────────────────────────────────────────
    rows: list[dict] = []
    for index, target in enumerate(TARGET_NAMES):
        y_true_col = y_test.iloc[:, index].values
        y_pred_col = predictions[:, index]

        mae  = float(mean_absolute_error(y_true_col, y_pred_col))
        # 🔧 FIX #5: Add RMSE alongside MAE
        rmse = float(np.sqrt(mean_squared_error(y_true_col, y_pred_col)))
        r2   = float(r2_score(y_true_col, y_pred_col))

        rows.append({
            "target" : target,
            "mae"    : round(mae,  4),
            "rmse"   : round(rmse, 4),   # 🔧 FIX #5: Added
            "r2"     : round(r2,   4),
            "pred_min"  : round(float(y_pred_col.min()),  2),
            "pred_max"  : round(float(y_pred_col.max()),  2),
            "pred_mean" : round(float(y_pred_col.mean()), 2),
        })

    report = pd.DataFrame(rows)

    # 🔧 FIX #4: Check per-target R² for failures
    _check_per_target_r2(report)

    # ── Overall metrics ───────────────────────────────────────────
    overall_mae  = float(mean_absolute_error(y_test, predictions))
    # 🔧 FIX #5: Overall RMSE
    overall_rmse = float(np.sqrt(mean_squared_error(y_test, predictions)))
    overall_r2   = float(r2_score(y_test, predictions, multioutput="uniform_average"))

    # 🔧 FIX #2: Include test-only marker so train.py can compare
    metrics = {
        "mae"       : round(overall_mae,  4),
        "rmse"      : round(overall_rmse, 4),   # 🔧 FIX #5: Added
        "r2"        : round(overall_r2,   4),
        "test_mae"  : round(overall_mae,  4),   # 🔧 FIX #2: Explicit test label
        "test_rmse" : round(overall_rmse, 4),
        "test_r2"   : round(overall_r2,   4),
    }

    # 🔧 FIX #6: Log summary to console, not just xlsx
    LOGGER.info("=" * 55)
    LOGGER.info("📈 EVALUATION SUMMARY")
    LOGGER.info("   Overall MAE  : %.4f", overall_mae)
    LOGGER.info("   Overall RMSE : %.4f", overall_rmse)
    LOGGER.info("   Overall R²   : %.4f", overall_r2)

    if overall_mae > MAE_WARNING_THRESHOLD:
        LOGGER.warning(
            "⚠️  Overall MAE (%.4f) exceeds warning threshold (%.1f). "
            "Model accuracy may be insufficient for production.",
            overall_mae, MAE_WARNING_THRESHOLD,
        )

    # ── Save report ───────────────────────────────────────────────
    write_simple_xlsx(EVALUATION_REPORT_PATH, report, "Evaluation")
    LOGGER.info("✅ Evaluation report saved to %s", EVALUATION_REPORT_PATH)
    LOGGER.info("=" * 55)

    return metrics, report


# ─────────────────────────────────────────────────────────────────
# Feature importance
# ─────────────────────────────────────────────────────────────────

def save_feature_importance(
    model,
    feature_columns: list[str],
) -> pd.DataFrame:
    """
    Average feature importances across all 6 target estimators
    and save to CSV.

    🔧 FIX #3: Validate estimator count and feature length match.
    🔧 FIX #7: Warn if any single feature dominates (leakage signal).
    """
    # 🔧 FIX #3: Guard against empty estimators list
    if not hasattr(model, "estimators_") or len(model.estimators_) == 0:
        raise ValueError(
            "Model has no fitted estimators. "
            "Call model.fit() before save_feature_importance()."
        )

    importances = [est.feature_importances_ for est in model.estimators_]

    # 🔧 FIX #3: Validate feature count matches importances length
    n_importance_features = len(importances[0])
    if n_importance_features != len(feature_columns):
        raise ValueError(
            f"Feature importance length mismatch! "
            f"Model has {n_importance_features} features, "
            f"but feature_columns has {len(feature_columns)}. "
            f"Ensure FEATURE_NAMES in config.py matches training data."
        )

    averaged = np.mean(importances, axis=0)   # 🔧 np.mean is safer than sum/len
    frame = pd.DataFrame({
        "feature"    : feature_columns,
        "importance" : averaged,
    }).sort_values("importance", ascending=False).reset_index(drop=True)

    # Add rank and cumulative importance columns
    frame["rank"]       = range(1, len(frame) + 1)
    frame["cumulative"] = frame["importance"].cumsum().round(4)

    # 🔧 FIX #7: Warn if single feature dominates (possible leakage)
    top_feature    = frame.iloc[0]["feature"]
    top_importance = frame.iloc[0]["importance"]

    if top_importance > IMPORTANCE_DOMINANCE:
        LOGGER.warning(
            "⚠️  Feature '%s' dominates with %.1f%% importance! "
            "This may indicate data leakage — check if this feature "
            "is derived from your target scores.",
            top_feature, top_importance * 100,
        )
    else:
        LOGGER.info(
            "✅ Top feature: '%s' (%.1f%%) — no single-feature dominance",
            top_feature, top_importance * 100,
        )

    # 🔧 FIX #6: Log top-10 features
    LOGGER.info("📊 Top 10 feature importances:")
    for _, row in frame.head(10).iterrows():
        LOGGER.info(
            "   #%-2d  %-30s  %.4f  (%.1f%%)",
            int(row["rank"]), row["feature"],
            row["importance"], row["importance"] * 100,
        )

    FEATURE_IMPORTANCE_PATH.parent.mkdir(parents=True, exist_ok=True)
    frame.to_csv(FEATURE_IMPORTANCE_PATH, index=False)
    LOGGER.info(
        "✅ Feature importance saved to %s (%d features)",
        FEATURE_IMPORTANCE_PATH, len(frame),
    )

    return frame
