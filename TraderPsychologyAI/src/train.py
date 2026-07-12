from __future__ import annotations

import json
import logging
import time

import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestRegressor
from sklearn.model_selection import cross_val_score, train_test_split
from sklearn.multioutput import MultiOutputRegressor

from TraderPsychologyAI.src.config import (
    FEATURE_NAMES,
    MODEL_VERSION,
    PROCESSED_DATASET_PATH,
    RANDOM_STATE,
    REPORT_DIR,
    TARGET_NAMES,
    TEST_SIZE,
    TRAINING_METRICS_PATH,
)
from TraderPsychologyAI.src.evaluate import evaluate_model, save_feature_importance
from TraderPsychologyAI.src.feature_engineering import build_processed_dataset, save_processed_dataset
from TraderPsychologyAI.src.model_utils import save_feature_columns, save_metadata, save_model
from TraderPsychologyAI.src.preprocess import (
    fit_label_encoders,
    save_label_encoders,
    split_features_targets,
    transform_features,
)
from TraderPsychologyAI.src.validate_dataset import load_dataset, validate_dataset

LOGGER = logging.getLogger(__name__)

# ─────────────────────────────────────────────
# Model hyperparameters — centralised here
# ─────────────────────────────────────────────
RF_PARAMS = {
    "n_estimators": 350,
    "max_depth": 15,           # 🔧 FIX #1: was None → prevents overfitting
    "min_samples_leaf": 2,
    "min_samples_split": 5,    # 🔧 FIX #2: added → further reduces overfitting
    "max_features": "sqrt",    # 🔧 FIX #3: added → standard RF best practice
    "random_state": RANDOM_STATE,
    "n_jobs": -1,
}


def build_model() -> MultiOutputRegressor:
    """Build the MultiOutput Random Forest model."""
    base_model = RandomForestRegressor(**RF_PARAMS)
    return MultiOutputRegressor(base_model, n_jobs=-1)


# ─────────────────────────────────────────────
# Validation helpers
# ─────────────────────────────────────────────

def _assert_feature_count(x: pd.DataFrame) -> None:
    """🔧 FIX #4: Guard against silent feature count mismatches."""
    actual = x.shape[1]
    expected = len(FEATURE_NAMES)
    if actual != expected:
        raise ValueError(
            f"Feature count mismatch! "
            f"Expected {expected} features, got {actual}. "
            f"Missing: {set(FEATURE_NAMES) - set(x.columns)}, "
            f"Extra: {set(x.columns) - set(FEATURE_NAMES)}"
        )
    LOGGER.info("✅ Feature count validated: %d features", actual)


def _assert_target_range(y: pd.DataFrame) -> None:
    """🔧 FIX #5: Ensure all target scores are within valid range [0, 100]."""
    for col in y.columns:
        col_min = y[col].min()
        col_max = y[col].max()
        if col_min < 0 or col_max > 100:
            raise ValueError(
                f"Target '{col}' out of expected range [0, 100]: "
                f"min={col_min:.2f}, max={col_max:.2f}. "
                f"Check your dataset or feature engineering step."
            )
    LOGGER.info("✅ All target scores validated within [0, 100]")


def _log_data_split_info(
    x_train: pd.DataFrame,
    x_test: pd.DataFrame,
    y_train: pd.DataFrame,
    y_test: pd.DataFrame,
) -> None:
    """🔧 FIX #6: Log split sizes so we can verify distribution."""
    total = len(x_train) + len(x_test)
    LOGGER.info(
        "📊 Data split — Total: %d | Train: %d (%.0f%%) | Test: %d (%.0f%%)",
        total,
        len(x_train), len(x_train) / total * 100,
        len(x_test),  len(x_test)  / total * 100,
    )
    for col in y_train.columns:
        LOGGER.info(
            "   Target %-15s → Train mean=%.2f std=%.2f | Test mean=%.2f std=%.2f",
            col,
            y_train[col].mean(), y_train[col].std(),
            y_test[col].mean(),  y_test[col].std(),
        )


def _log_overfit_check(
    model: MultiOutputRegressor,
    x_train: pd.DataFrame,
    x_test: pd.DataFrame,
    y_train: pd.DataFrame,
    y_test: pd.DataFrame,
) -> dict[str, float]:
    """
    🔧 FIX #7: Log BOTH train and test R² so overfitting is immediately visible.

    Healthy model  → Train R² ~0.97,  Test R² ~0.88-0.95  (gap < 0.10)
    Overfit model  → Train R² ~0.9995, Test R² ~0.50-0.70 (gap > 0.20) ← RED FLAG
    """
    train_r2 = model.score(x_train, y_train)
    test_r2  = model.score(x_test,  y_test)
    gap      = train_r2 - test_r2

    LOGGER.info("📈 Train R²: %.4f", train_r2)
    LOGGER.info("📉 Test  R²: %.4f", test_r2)

    if gap > 0.10:
        LOGGER.warning(
            "⚠️  Overfitting detected! Train-Test R² gap = %.4f (threshold 0.10). "
            "Consider reducing max_depth or increasing min_samples_leaf.",
            gap,
        )
    else:
        LOGGER.info("✅ No overfitting detected (gap = %.4f)", gap)

    return {"train_r2": round(train_r2, 4), "test_r2": round(test_r2, 4), "r2_gap": round(gap, 4)}


def _run_cross_validation(
    model: MultiOutputRegressor,
    x: pd.DataFrame,
    y: pd.DataFrame,
    cv: int = 5,
) -> dict[str, float]:
    """
    🔧 FIX #8: 5-fold cross-validation — the gold standard for generalization check.

    Good result  → mean CV R² ≥ 0.85, std ≤ 0.05
    Bad result   → mean CV R² < 0.70 or std > 0.10  ← model is unstable
    """
    LOGGER.info("🔄 Running %d-fold cross-validation (this may take a moment)...", cv)
    cv_scores = cross_val_score(
        model, x, y,
        cv=cv,
        scoring="r2",
        n_jobs=-1,
    )
    mean_cv = float(np.mean(cv_scores))
    std_cv  = float(np.std(cv_scores))

    LOGGER.info("📊 CV R² scores : %s", [round(s, 4) for s in cv_scores])
    LOGGER.info("📊 CV R² mean   : %.4f ± %.4f", mean_cv, std_cv)

    if mean_cv < 0.70:
        LOGGER.warning("⚠️  Low CV R² (%.4f) — model may not generalise well!", mean_cv)
    elif std_cv > 0.10:
        LOGGER.warning("⚠️  High CV std (%.4f) — model is unstable across folds!", std_cv)
    else:
        LOGGER.info("✅ Cross-validation passed (mean=%.4f, std=%.4f)", mean_cv, std_cv)

    return {"cv_r2_mean": round(mean_cv, 4), "cv_r2_std": round(std_cv, 4)}


# ─────────────────────────────────────────────
# Main training entry point
# ─────────────────────────────────────────────

def train() -> dict[str, float]:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    start_time = time.time()  # 🔧 FIX #9: Track training duration

    # ── Step 1: Load & validate raw dataset ──────────────────────────────────
    LOGGER.info("=" * 60)
    LOGGER.info("🚀 Starting training pipeline — %s", MODEL_VERSION)
    LOGGER.info("=" * 60)

    raw = load_dataset()
    validate_dataset(raw)
    LOGGER.info("✅ Raw dataset loaded: %d rows × %d cols", raw.shape[0], raw.shape[1])

    # ── Step 2: Build & save processed dataset ────────────────────────────────
    processed = build_processed_dataset(raw)
    save_processed_dataset(processed)
    LOGGER.info("✅ Processed dataset: %d rows × %d cols", processed.shape[0], processed.shape[1])

    # ── Step 3: Split features / targets ─────────────────────────────────────
    x_raw, y = split_features_targets(processed)

    # 🔧 FIX #4 & #5: Validate before doing anything else
    _assert_feature_count(x_raw)
    _assert_target_range(y)

    # ── Step 4: Train/test split ──────────────────────────────────────────────
    x_train_raw, x_test_raw, y_train, y_test = train_test_split(
        x_raw,
        y,
        test_size=TEST_SIZE,
        random_state=RANDOM_STATE,
        shuffle=True,          # 🔧 FIX #10: Explicit shuffle (good practice)
    )
    _log_data_split_info(x_train_raw, x_test_raw, y_train, y_test)

    # ── Step 5: Fit encoders on TRAIN only, transform both splits ─────────────
    # ✅ This is already correct in your code — encoders fit on train only!
    encoders = fit_label_encoders(x_train_raw)
    save_label_encoders(encoders)
    x_train = transform_features(x_train_raw, encoders)
    x_test  = transform_features(x_test_raw,  encoders)

    LOGGER.info("✅ Label encoders fitted on train set and saved")

    # ── Step 6: Build & train model ───────────────────────────────────────────
    model = build_model()
    LOGGER.info(
        "🏋️  Training %s | rows=%d | features=%d | params=%s",
        MODEL_VERSION, len(x_train), len(FEATURE_NAMES), RF_PARAMS,
    )
    model.fit(x_train, y_train)
    LOGGER.info("✅ Model training complete")

    # ── Step 7: Evaluate on test set ─────────────────────────────────────────
    metrics, _ = evaluate_model(model, x_test, y_test)

    # 🔧 FIX #7: Log overfitting check (train vs test R²)
    overfit_metrics = _log_overfit_check(model, x_train, x_test, y_train, y_test)
    metrics.update(overfit_metrics)

    # 🔧 FIX #8: Cross-validation on full dataset
    x_full      = transform_features(x_raw, encoders)
    cv_metrics  = _run_cross_validation(model, x_full, y)
    metrics.update(cv_metrics)

    # ── Step 8: Save everything ───────────────────────────────────────────────
    save_feature_importance(model, FEATURE_NAMES)
    save_model(model)
    save_feature_columns()
    save_metadata(metrics)

    # 🔧 FIX #6: Save FULL metrics including train/test/CV
    TRAINING_METRICS_PATH.parent.mkdir(parents=True, exist_ok=True)
    TRAINING_METRICS_PATH.write_text(json.dumps(metrics, indent=2), encoding="utf-8")

    # ── Step 9: Final summary ─────────────────────────────────────────────────
    elapsed = time.time() - start_time
    LOGGER.info("=" * 60)
    LOGGER.info("✅ Training complete in %.1f seconds", elapsed)
    LOGGER.info("   MAE          : %.4f", metrics.get("mae", -1))
    LOGGER.info("   Test  R²     : %.4f", metrics.get("test_r2", -1))
    LOGGER.info("   Train R²     : %.4f", metrics.get("train_r2", -1))
    LOGGER.info("   R² gap       : %.4f", metrics.get("r2_gap", -1))
    LOGGER.info("   CV R² mean   : %.4f ± %.4f",
                metrics.get("cv_r2_mean", -1),
                metrics.get("cv_r2_std", -1))
    LOGGER.info("   Saved to     : %s", PROCESSED_DATASET_PATH)
    LOGGER.info("   Reports      : %s", REPORT_DIR)
    LOGGER.info("=" * 60)

    return metrics


if __name__ == "__main__":
    result = train()
    print("\n" + "=" * 40)
    print(f"  MAE        : {result['mae']:.4f}")
    print(f"  Test  R²   : {result.get('test_r2', 'N/A')}")
    print(f"  Train R²   : {result.get('train_r2', 'N/A')}")
    print(f"  R² Gap     : {result.get('r2_gap', 'N/A')}")
    print(f"  CV R² mean : {result.get('cv_r2_mean', 'N/A')} ± {result.get('cv_r2_std', 'N/A')}")
    print(f"  Reports    : {REPORT_DIR}")
    print("=" * 40)